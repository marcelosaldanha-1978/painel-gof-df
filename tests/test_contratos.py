# -*- coding: utf-8 -*-
"""Testes do bloco contratos mínimo (motor/gof_contratos.py) com registros FICTÍCIOS da API, sem pessoa."""
import datetime as dt
import json

import gof_contratos as C
import pytest

HOJE = dt.date(2026, 11, 24)


def reg(numero, fim, situacao="Ativo", rd="Despesa", valor="1.000,00", forn="EMPRESA FICTICIA LTDA"):
    return {"numero": numero, "tipo": "Contrato", "objeto": "OBJETO FICTICIO " * 30, "receita_despesa": rd,
            "situacao": situacao, "vigencia_inicio": "2025-01-01", "vigencia_fim": fim, "valor_global": valor,
            "fornecedor": {"nome": forn, "cnpj_cpf_idgener": "00.000.000/0001-00"}, "links": {"empenhos": "x"}}


def test_vigente_pela_data_e_nao_pela_situacao():
    lista = [reg("1/2025", "2026-11-23"),                      # ativo, mas vencido ontem: fora
             reg("2/2025", "2026-11-24", situacao="Inativo"),  # inativo na API, mas vigente hoje: dentro
             reg("3/2025", "2027-12-31"), reg("4/2025", "2027-01-01", rd="Receita"), reg("5/2025", "")]
    cs = C.vigentes(lista, HOJE)
    assert [c["numero"] for c in cs] == ["2/2025", "3/2025"]
    assert cs[0]["dias_para_vencer"] == 0 and cs[0]["faixa"] == "até 90 dias"


def test_faixas_teto_e_objeto_curto():
    cs = C.vigentes([reg("9/2024", "2027-05-24", valor="288.914.869,54")], HOJE)
    assert cs[0]["faixa"] == "181 a 365 dias" and cs[0]["valor_global_teto"] == 288914869.54
    assert len(cs[0]["objeto"]) == 200
    assert [C.faixa(d) for d in (90, 91, 180, 181, 365, 366)] == [
        "até 90 dias", "91 a 180 dias", "91 a 180 dias", "181 a 365 dias", "181 a 365 dias", "mais de 365 dias"]


def test_na_df_fornecedor_sim_empenhado_nunca():
    r = C.montar(HOJE, ler=lambda ug: [reg("3/2025", "2027-12-31")], ler_resp=lambda i: [])
    chaves = {k for x in r["por_omds"] for c in x["contratos"] for k in c}
    assert {"fornecedor", "documento"} <= chaves
    assert not chaves & {"cnpj", "empenhado", "empenhado_ano", "links"}


def test_sem_fornecedor_cnpj_nem_empenhado_se_o_config_desliga(sem_favorecido):
    r = C.montar(HOJE, ler=lambda ug: [reg("3/2025", "2027-12-31")])
    s = json.dumps(r, ensure_ascii=False)
    assert "EMPRESA FICTICIA" not in s and "0001-00" not in s
    chaves = {k for x in r["por_omds"] for c in x["contratos"] for k in c}
    assert not chaves & {"fornecedor", "cnpj", "documento", "empenhado", "empenhado_ano", "links"}


def test_api_fora_numa_omds_vira_ressalva():
    def ler(ug):
        if ug == "160285":
            raise RuntimeError("falha em ...: HTTP 503")
        return [reg("3/2025", "2027-06-01")]

    r = C.montar(HOJE, ler=ler)
    agr = next(x for x in r["por_omds"] if x["ug"] == "160285")
    assert agr["indisponivel"] and agr["contratos"] == [] and len(r["ressalvas"]) == 1
    outra = next(x for x in r["por_omds"] if x["ug"] != "160285")
    assert outra["quantidade"] == 1 and outra["vencem_90"] == 0 and outra["vencem_365"] == 1


def test_api_fora_em_todas_nao_escreve():
    def ler(ug):
        raise RuntimeError("fora")

    with pytest.raises(RuntimeError, match="todas"):
        C.montar(HOJE, ler=ler)


# ---- auditoria independente de 24/11 (itens 1, 2 e 8)
def test_cpf_cnpj_no_objeto_sao_apagados_e_pf_omite_objeto():
    a = reg("6/2025", "2027-12-31")
    a["objeto"] = "SERVICO FICTICIO, CNPJ 00.000.000/0001-91, CPF 12345678909 e 123.456.789-09"
    b = reg("7/2025", "2027-12-31")
    b["objeto"] = "LOCACAO DE IMOVEL DE FULANO FICTICIO"
    b["fornecedor"] = {"nome": "FULANO FICTICIO", "cnpj_cpf_idgener": "123.456.789-09", "tipo": "FISICA"}
    cs = {c["numero"]: c for c in C.vigentes([a, b], HOJE)}
    assert "0001-91" not in cs["6/2025"]["objeto"] and "12345678909" not in cs["6/2025"]["objeto"]
    assert "789-09" not in cs["6/2025"]["objeto"]
    assert cs["7/2025"]["objeto"] == C.OBJETO_PF


def test_resposta_fora_do_formato_vira_ressalva():
    r = C.montar(HOJE, ler=lambda ug: {"erro": "x"} if ug == "160285" else [None, reg("3/2025", "2027-12-31")])
    assert len(r["ressalvas"]) == 1 and all(x["indisponivel"] or x["quantidade"] == 1 for x in r["por_omds"])


# ---------------------------------------------------------------- falha passageira mantém a coleta anterior da OMDS
def _coleta(falha_ug=None, data=HOJE):
    def ler(ug):
        if ug == falha_ug:
            raise RuntimeError("falha em ...: HTTP Error 500: Internal Server Error")
        return [reg("3/2025", "2027-06-01")]
    return C.montar(data, ler=ler, ler_resp=lambda i: [])


def test_falha_passageira_mantem_os_contratos_da_coleta_anterior():
    anterior = _coleta()
    novo = C.manter_anterior(_coleta(falha_ug="160285"), anterior)
    x = next(o for o in novo["por_omds"] if o["ug"] == "160285")
    assert not x["indisponivel"] and x["quantidade"] == 1 and x["coleta"] == anterior["data_coleta"]
    assert len(novo["ressalvas"]) == 1 and "mantidos os 1 contrato(s) da coleta de" in novo["ressalvas"][0]
    assert novo["ressalvas"][0].startswith("AGR: ") and "não respondeu nesta coleta" in novo["ressalvas"][0]
    outras = [o for o in novo["por_omds"] if o["ug"] != "160285"]
    assert outras and all("coleta" not in o for o in outras)  # as que responderam ficam com a coleta de hoje
    import recalculo_independente as ri
    assert ri.conferir_v24({"contratos": novo}) == []


def test_sem_coleta_anterior_boa_segue_indisponivel():
    novo = C.manter_anterior(_coleta(falha_ug="160285"), None)
    x = next(o for o in novo["por_omds"] if o["ug"] == "160285")
    assert x["indisponivel"] and len(novo["ressalvas"]) == 1 and "não respondeu (" in novo["ressalvas"][0]
    ruim = _coleta(falha_ug="160285")  # a anterior também falhou nessa OMDS: nada a manter
    assert next(o for o in C.manter_anterior(_coleta(falha_ug="160285"), ruim)["por_omds"] if o["ug"] == "160285")["indisponivel"]


def test_falha_repetida_preserva_a_data_da_ultima_coleta_boa():
    dia1 = _coleta()
    dia2 = C.manter_anterior(_coleta(falha_ug="160285"), dia1)
    dia3 = C.manter_anterior(_coleta(falha_ug="160285"), dia2)
    x = next(o for o in dia3["por_omds"] if o["ug"] == "160285")
    assert x["coleta"] == dia1["data_coleta"] and len(dia3["ressalvas"]) == 1
    volta = C.manter_anterior(_coleta(), dia3)  # a API voltou: some a ressalva e o campo
    assert volta["ressalvas"] == [] and all("coleta" not in o for o in volta["por_omds"])


def _coleta_velha():
    def c(n, fim, dias):
        return {"numero": n, "vigencia_fim": fim, "dias_para_vencer": dias, "faixa": C.faixa(dias),
                "valor_global_teto": 10.0, "vigencia": {}}
    return {"data_coleta": "2026-12-09", "ressalvas": ["outra ressalva"],
            "por_omds": [{"omds": "AGR", "rotulo": "AGR", "ug": "160285", "indisponivel": False,
                          "contratos": [c("44/2025", "2026-12-10", 1), c("1/2026", "2027-03-31", 112)]},
                         {"omds": "DF", "rotulo": "DF", "ug": "160336", "indisponivel": True, "contratos": []}]}


def test_envelhecer_reconta_prazos_e_tira_vencidos():
    r = C.envelhecer(_coleta_velha(), dt.date(2026, 12, 19))
    agr = r["por_omds"][0]
    assert [c["numero"] for c in agr["contratos"]] == ["1/2026"]
    assert agr["contratos"][0]["dias_para_vencer"] == 102 and agr["quantidade"] == 1 and agr["vencem_90"] == 0
    assert agr["vencem_180"] == 1 and agr["teto_total"] == 10.0
    assert r["data_coleta"] == "2026-12-09" and r["recontado_em"] == "2026-12-19"  # o vigia segue lendo a coleta boa
    assert r["ressalvas"][0].startswith("Contratos.gov.br fora do ar desde 10/12/2026 (última coleta boa em 09/12/2026)")
    assert "AGR 44/2025 (fim 10/12/2026)" in r["ressalvas"][0] and r["ressalvas"][1] == "outra ressalva"


def test_envelhecer_guarda_os_retirados_e_nao_repete_a_ressalva():
    r = C.envelhecer(C.envelhecer(_coleta_velha(), dt.date(2026, 12, 19)), dt.date(2026, 12, 21))
    fora = [t for t in r["ressalvas"] if t.startswith(C.PREFIXO_FORA)]
    assert len(fora) == 1 and "AGR 44/2025" in fora[0] and "para 21/12/2026" in fora[0]


def test_envelhecer_nao_mexe_em_coleta_do_dia():
    r = _coleta_velha()
    r["data_coleta"] = "2026-12-19"
    assert C.envelhecer(r, dt.date(2026, 12, 19))["por_omds"][0]["contratos"][0]["dias_para_vencer"] == 1


def test_main_com_api_fora_reconta_o_arquivo(tmp_path, monkeypatch):
    f = tmp_path / "contratos.json"
    f.write_text(json.dumps(_coleta_velha()), encoding="utf-8")
    monkeypatch.setattr(C, "montar", lambda hoje: (_ for _ in ()).throw(RuntimeError("404")))
    assert C.main(["--saida", str(f), "--hoje", "2026-12-19"]) == 2
    r = json.loads(f.read_text(encoding="utf-8"))
    assert r["por_omds"][0]["quantidade"] == 1 and r["ressalvas"][0].startswith(C.PREFIXO_FORA)
