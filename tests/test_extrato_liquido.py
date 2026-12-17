# -*- coding: utf-8 -*-
"""B1 na base LÍQUIDA (contas 6229201xx = item 23 do TG) a partir do extrato sem pessoa, e as 6 UG da DF na coleta."""
import json

import gof_extrato_tg as gx
import gof_painel as gp
import gof_transparencia as tr
import pytest


def _linha(ne, ug, emit, liq, desc="", dia="10/03/2026"):
    return {"ne": ne, "ug": ug, "dia_emissao": dia, "emissao_522920101": emit, "empenhado_liquido_6229201": liq,
            "modalidade": "12", "descricao": desc}


def test_extrato_confere_item23_e_aborta_se_diverge():
    liq = {"160285000012026NE000001": _linha("160285000012026NE000001", "160285", "100,00", "100,00", desc="TEXTO LIVRE"),
           "160285000012026NE000002": _linha("160285000012026NE000002", "160285", "50,00", "0,00")}
    ch = {"160285000012026NE000001": {"chave": "16028505900092025 - UASG MINUTA: 160285", "item23": 100.0},
          "160285000012026NE000002": {"chave": "SEM INFORMACAO", "item23": 0.0}}
    ext = gx.gerar(liq, ch, "2026-11-09", [])
    assert ext["versao"] == 2 and ext["total_item23"] == 100.0 and ext["base"] == "liquido_6229201"
    assert all(set(x) == set(gx.CAMPOS) for x in ext["ne"])  # sem descrição, favorecido nem vínculo
    assert "TEXTO LIVRE" not in json.dumps(ext)
    ch["160285000012026NE000001"]["item23"] = 90.0
    with pytest.raises(ValueError, match="item 23"):
        gx.gerar(liq, ch, "2026-11-09", [])


def test_extrato_recusa_ug_fora_da_om():
    liq = {"160238000012026NE000001": _linha("160238000012026NE000001", "160238", "1,00", "1,00")}
    with pytest.raises(ValueError, match="UG fora das 6 da OM"):
        gx.gerar(liq, {"160238000012026NE000001": {"chave": "", "item23": 1.0}}, "2026-11-09", [])


def test_b1_liquido_anuladas_fora_da_contagem_e_apoio():
    ext = {"versao": 2, "base": "liquido_6229201", "data_execucao": "2026-11-09", "ne": [
        {"documento": "A", "ug": "160285", "data": "10/03/2026", "valor": 100.0, "valor_emitido": 120.0},
        {"documento": "B", "ug": "167285", "data": "11/03/2026", "valor": 0.0, "valor_emitido": 80.0},
        {"documento": "C", "ug": "160336", "data": "12/04/2026", "valor": 30.0, "valor_emitido": 30.0}]}
    regs = gp.ler_extrato(ext)
    assert gp.base_do_extrato(ext) == "liquido"
    b1 = gp.bloco_b1(regs, "2026-11-09", "liquido")
    assert b1["total"] == 130.0 and b1["ne"] == 2 and b1["base"] == "liquido"
    assert b1["apoio"] == {"emissao_bruta": 230.0, "ne_emitidas": 3, "ne_anuladas": 1, "nota": b1["apoio"]["nota"]}
    assert "LÍQUIDO" in b1["fonte"] and "líquido" in b1["rotulo_total"]
    json.dumps(b1)


def test_extrato_v1_declara_emissao_bruta():
    ext = {"versao": 1, "data_execucao": "2026-11-06", "ne": [
        {"documento": "A", "ug": "160529", "data": "10/03/2026", "valor": 100.0}]}
    b1 = gp.bloco_b1(gp.ler_extrato(ext), "2026-11-06", gp.base_do_extrato(ext))
    assert b1["base"] == "emissao" and "EMISSÃO BRUTA" in b1["fonte"] and "apoio" not in b1


def test_coleta_do_portal_inclui_a_ug_167_de_cada_omds():
    assert tr.UGS == {"160336": "DF", "160285": "AGR", "160529": "AGSP", "167336": "DF", "167285": "AGR", "167529": "AGSP"}


def test_portal_sem_chave_nao_coleta(monkeypatch):
    monkeypatch.delenv("PORTAL_TRANSPARENCIA_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="ausente"):
        tr.coletar(None, None)


# ---------------------------------------------------------------- HTTP 401: interrompe na primeira ocorrencia (16/12/2026)
class _Resp401:
    status_code = 401

    def json(self):
        return {}


def test_portal_http_401_interrompe_a_coleta_na_primeira_requisicao(monkeypatch):
    import datetime as dt

    import requests
    chamadas = []
    monkeypatch.setenv("PORTAL_TRANSPARENCIA_API_KEY", "chave-ficticia-de-teste")
    monkeypatch.setattr(tr, "PAUSA", 0)
    monkeypatch.setattr(requests, "get", lambda *a, **k: chamadas.append(1) or _Resp401())
    with pytest.raises(tr.ChaveRecusada, match="401"):
        tr.coletar(dt.date(2026, 12, 14), dt.date(2026, 12, 15))  # 2 dias uteis x todas as UG: so 1 requisicao pode sair
    assert len(chamadas) == 1


def test_portal_main_com_chave_recusada_retorna_1_e_nao_grava(monkeypatch, tmp_path, capsys):
    import gof_portal as gpo

    def _recusa(*a, **k):
        raise tr.ChaveRecusada("HTTP 401 em 160336 2026-12-14 p1")
    monkeypatch.setattr(tr, "coletar", _recusa)
    assert gpo.main(["--saida", str(tmp_path / "portal"), "--desde", "2026-12-14", "--ate", "2026-12-15"]) == 1
    assert "chave recusada" in capsys.readouterr().out
    assert not (tmp_path / "portal" / "extrato_portal.json").exists()


# ---------------------------------------------------------------- reforco por COMPORTAMENTO (16/12/2026)
# Estes testes nao citam a classe nova: falham no codigo antigo pelo que ele FAZ (centenas de requisicoes contra uma chave
# recusada) e travam o que NAO pode mudar (503 e 429 seguem virando falha de par, sem interromper a coleta).
def _resp(codigo):
    class R:
        status_code = codigo

        def json(self):
            return []
    return R()


def test_portal_chave_recusada_gasta_uma_requisicao_so_ate_o_main(monkeypatch, tmp_path, capsys):
    import gof_portal as gpo
    import requests
    chamadas = []
    monkeypatch.setenv("PORTAL_TRANSPARENCIA_API_KEY", "chave-ficticia-de-teste")
    monkeypatch.setattr(tr, "PAUSA", 0)
    monkeypatch.setattr(tr.time, "sleep", lambda s: None)
    monkeypatch.setattr(requests, "get", lambda *a, **k: chamadas.append(1) or _resp(401))
    saida = tmp_path / "portal"
    assert gpo.main(["--saida", str(saida), "--desde", "2026-12-14", "--ate", "2026-12-15"]) == 1
    assert len(chamadas) == 1, "chave recusada: nem os demais pares nem a segunda tentativa podem consultar o Portal"
    assert not (saida / "extrato_portal.json").exists()
    assert "PORTAL:" in capsys.readouterr().out


@pytest.mark.parametrize("codigo", [503, 429])
def test_portal_erro_nao_401_segue_virando_falha_de_par_sem_interromper(monkeypatch, codigo):
    import datetime as dt

    import requests
    chamadas = []
    ug_ruim = next(iter(tr.UGS))

    def _get(*a, **k):
        chamadas.append(k["params"]["unidadeGestora"])
        return _resp(codigo) if k["params"]["unidadeGestora"] == ug_ruim else _resp(200)
    monkeypatch.setenv("PORTAL_TRANSPARENCIA_API_KEY", "chave-ficticia-de-teste")
    monkeypatch.setattr(tr, "PAUSA", 0)
    monkeypatch.setattr(tr.time, "sleep", lambda s: None)
    monkeypatch.setattr(requests, "get", _get)
    regs, falhas = tr.coletar(dt.date(2026, 12, 14), dt.date(2026, 12, 14))  # 1 dia util: a coleta nao pode parar na UG que falhou
    assert [f["ug"] for f in falhas] == [ug_ruim]
    assert set(chamadas) == set(tr.UGS), "as demais UG precisam ter sido consultadas"
