"""Vigia único dentro da ponte padrão (PonteTG.gs v1.5 e v1.6; PAINEL GOF DF, LOG-186 e 189 a 191): funções puras no Node.

Cobre cada estado da máquina, a ordem de prioridade, o aviso só na mudança, o «OK» diário, o disparo com lote completo
e até 3 tentativas, a marca da busca curta, o calendário igual ao do motor e a regra de data do dado igual à do motor.
"""
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "motor"))
import gof_config as cfg  # noqa: E402
import gof_ponte_tg as pt  # noqa: E402

RODAR = RAIZ / "ponte" / "testes" / "rodar.js"
CONFIGS = {"df": RAIZ / "ponte" / "config" / "df.gs", "baaplog": RAIZ / "ponte" / "config" / "baaplog.gs"}
CONFIG_DF = CONFIGS["df"]


def chamar(fn, *args, config=CONFIG_DF):
    r = subprocess.run(["node", str(RODAR), "chamar", str(config), fn, json.dumps(list(args))],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def nomes_do_dia(dia, chaves=None):
    todas = {"emissao": "emissao_sem_pessoa.tsv", "info": "info_complementar.tsv", "regua_por_ug": "regua_por_ug.csv",
             "credito_por_nc": "credito_por_nc.csv", "credito_movimento": "credito_movimento.csv",
             "rpnp_por_ne": "rpnp_por_ne.csv", "a_liquidar_natureza": "a_liquidar_natureza.csv", "rpnp_info": "rpnp_info.tsv"}
    return ["%s_%s" % (dia, n) for k, n in todas.items() if chaves is None or k in chaves]


FONTES_EM_DIA = {"execucao_tg": "2026-12-02", "liquidacao": "2026-12-02", "regua": "2026-12-02", "rp_por_ano": "2026-12-02",
                 "vedados_rpnp": "2026-12-02"}


def entrada(agora="2026-12-03 08:00", nomes=None, fontes=None, disparo="feito", pagina_ok=True, gmail=None, erro=None,
            portal="2026-11-27", contratos="2026-12-03"):
    if disparo == "feito":
        disparo = {"entrega": "2026-12-03", "estado": "feito", "tentativas": 0, "hora": "2026-12-03 06:41"}
    pg = {"ok": True, "fontes": dict(FONTES_EM_DIA if fontes is None else fontes), "data_portal": portal,
          "contratos_coleta": contratos} if pagina_ok else {"ok": False, "erro": "HTTP 404"}
    return {"agora": agora, "config": "$CONFIG", "feriados": "$FERIADOS",
            "nomes": nomes_do_dia("2026-12-03") + nomes_do_dia("2026-12-02") if nomes is None else nomes,
            "pagina": pg, "gmailHoje": gmail or [], "ponteErro": erro, "disparo": disparo}


def classificar(e, config=CONFIG_DF):
    # "$CONFIG" dentro de um objeto não é trocado pelo rodar.js: troca aqui pela leitura da config
    cfg_js = chamar("ponteTGVigiaCfg_", "$CONFIG", config=config)  # sanidade: a config carrega
    assert cfg_js["JANELA"] == [5, 13]
    r = subprocess.run(["node", "-e", """
const {carregar} = require(%s); const ctx = carregar(%s); const e = %s;
e.config = ctx.PONTE_TG_CONFIG; e.feriados = ctx.PONTE_TG_FERIADOS;
process.stdout.write(JSON.stringify(ctx.ponteTGVigiaClassificar_(e)));""" % (json.dumps(str(RODAR)), json.dumps(str(config)), json.dumps(e))],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


# ---------------------------------------------------------------- calendário e datas iguais às do motor
def test_feriados_iguais_aos_do_motor():
    js = chamar("ponteTGFaltam_", [], {"ASSINATURAS": []}, "2026-01-01")  # carrega o arquivo
    assert js == []
    r = subprocess.run(["node", "-e", "const {carregar}=require(%s);process.stdout.write(JSON.stringify(carregar(null).PONTE_TG_FERIADOS))"
                        % json.dumps(str(RODAR))], capture_output=True, text=True, encoding="utf-8")
    js = json.loads(r.stdout)
    assert sorted(x for x in js if x.startswith("2026-")) == sorted(d.isoformat() for d in cfg.feriados_ano())
    assert len([x for x in js if x.startswith("2027-")]) == 13 and "2027-03-26" in js  # Sexta-feira Santa de 2027


@pytest.mark.parametrize("entrega", ["2026-11-28", "2026-11-29", "2026-11-30", "2026-12-01", "2026-12-03", "2026-11-21",
                                     "2026-11-23", "2026-12-07"])
def test_data_do_dado_igual_a_do_motor(entrega):
    assert chamar("ponteTGDataDoDado_", entrega) == pt.dia_util_anterior(dt.date.fromisoformat(entrega)).isoformat()


@pytest.mark.parametrize("hoje,esperado", [
    ("2026-12-03", True), ("2026-11-28", True),   # quinta; sábado (sexta foi útil)
    ("2026-11-30", False), ("2026-11-29", False),  # segunda (domingo); domingo (sábado)
    ("2026-11-21", False), ("2026-11-20", True),   # sábado depois do feriado de 20/11; o próprio feriado (19/11 útil)
])
def test_lote_esperado_pela_regra_medida(hoje, esperado):
    assert chamar("ponteTGLoteEsperado_", hoje, "$FERIADOS") is esperado


def test_dias_uteis_pulam_feriado_e_fim_de_semana():
    assert chamar("ponteTGDiasUteis_", "2026-11-19", "2026-11-23", "$FERIADOS") == 1  # 20 feriado, 21-22 fim de semana, 23
    assert chamar("ponteTGDiasUteis_", "2026-12-03", "2026-12-03", "$FERIADOS") == 0


# ---------------------------------------------------------------- estados, um por um
@pytest.mark.parametrize("om", ["df", "baaplog"])
def test_ok_dia_normal(om):
    r = classificar(entrada(), CONFIGS[om])
    assert r["estado"] == "OK" and r["nivel"] == "OK"


def test_pagina_inacessivel_vem_primeiro():
    r = classificar(entrada(pagina_ok=False, erro="trava"))
    assert r["estado"] == "PAGINA_INACESSIVEL" and r["nivel"] == "FALHA" and "404" in r["detalhe"]


def test_disparo_recusado():
    d = {"entrega": "2026-12-03", "estado": "recusado", "tentativas": 3, "ultimo": "montagem: falha HTTP 401 (fica a agenda)"}
    r = classificar(entrada(disparo=d, fontes=dict.fromkeys(FONTES_EM_DIA, "2026-12-01")))
    assert r["estado"] == "DISPARO_RECUSADO" and "401" in r["detalhe"]


def test_disparo_recusado_uma_vez_ainda_espera():
    d = {"entrega": "2026-12-03", "estado": "recusado", "tentativas": 1, "ultimo": "montagem: falha HTTP 502"}
    velhas = dict.fromkeys(FONTES_EM_DIA, "2026-12-01")
    assert classificar(entrada(disparo=d, fontes=velhas))["estado"] == "AGUARDANDO_MONTAGEM"
    assert classificar(entrada(disparo=d))["estado"] == "OK"  # página já em dia (montagem da agenda): nada a esperar


def test_montagem_atrasada_depois_do_prazo():
    velhas = dict.fromkeys(FONTES_EM_DIA, "2026-12-01")
    assert classificar(entrada(agora="2026-12-03 07:06", fontes=velhas))["estado"] != "MONTAGEM_ATRASADA"  # 06h41 + 25 min
    assert classificar(entrada(agora="2026-12-03 07:07", fontes=velhas))["estado"] == "MONTAGEM_ATRASADA"


def test_montagem_no_prazo_nao_alarma():
    velhas = dict.fromkeys(FONTES_EM_DIA, "2026-12-01")
    assert classificar(entrada(agora="2026-12-03 07:00", fontes=velhas,
                               disparo={"entrega": "2026-12-03", "estado": "feito", "hora": "2026-12-03 06:50"}))["estado"] == "AGUARDANDO_MONTAGEM"


def test_bloco_parado_nomeia_o_bloco():
    f = dict(FONTES_EM_DIA, regua="2026-12-01")
    r = classificar(entrada(fontes=f))
    assert r["estado"] == "BLOCO_PARADO" and "regua" in r["detalhe"] and "esperado 2026-12-02" in r["detalhe"]


def test_ponte_com_erro():
    r = classificar(entrada(erro="TRAVA DE ISOLAMENTO: x"))
    assert r["estado"] == "PONTE_NAO_GRAVOU" and "TRAVA" in r["detalhe"]


def test_email_do_dia_sem_arquivo_depois_de_uma_hora():
    nomes = [n for n in nomes_do_dia("2026-12-03") if "regua" not in n] + nomes_do_dia("2026-12-02")
    g = [{"assunto": "PAINEL-DF-CONF-Execucao Credito e RPNP por UG (v1.0", "minutos": 61}]
    r = classificar(entrada(nomes=nomes, gmail=g))
    assert r["estado"] == "PONTE_NAO_GRAVOU" and "regua_por_ug" in r["detalhe"]
    g[0]["minutos"] = 30
    assert classificar(entrada(nomes=nomes, gmail=g))["estado"] == "TG_INCOMPLETO"  # dentro da hora: ainda não é falha da ponte


def test_aguardando_e_tg_nao_entregou():
    nomes = nomes_do_dia("2026-12-02")
    ontem = {"entrega": "2026-12-02", "estado": "feito", "hora": "2026-12-02 06:41"}
    f = FONTES_EM_DIA.copy()
    f.update(dict.fromkeys(f, "2026-12-01"))
    r = classificar(entrada(agora="2026-12-03 06:00", nomes=nomes, disparo=ontem, fontes=f))
    assert r["estado"] == "AGUARDANDO_TG" and r["nivel"] == "AVISO"
    r = classificar(entrada(agora="2026-12-03 07:00", nomes=nomes, disparo=ontem, fontes=f))
    assert r["estado"] == "TG_NAO_ENTREGOU" and r["nivel"] == "FALHA"


def test_sem_lote_esperado_na_segunda_nao_alarma():
    nomes = nomes_do_dia("2026-11-28")
    sab = {"entrega": "2026-11-28", "estado": "feito", "hora": "2026-11-28 06:41"}
    f = dict.fromkeys(FONTES_EM_DIA, "2026-11-27")
    assert classificar(entrada(agora="2026-11-30 09:00", nomes=nomes, disparo=sab, fontes=f, contratos="2026-11-30"))["estado"] == "OK"


def test_tg_incompleto_nomeia_a_assinatura():
    nomes = [n for n in nomes_do_dia("2026-12-03") if "credito_por_nc" not in n] + nomes_do_dia("2026-12-02")
    r = classificar(entrada(nomes=nomes))
    assert r["estado"] == "TG_INCOMPLETO" and "credito_por_nc" in r["detalhe"]
    r = classificar(entrada(agora="2026-12-03 06:30", nomes=nomes))  # antes do limite das 07h: espera, sem e-mail
    assert r["estado"] == "AGUARDANDO_TG" and "credito_por_nc" in r["detalhe"]


def test_sem_token_e_fonte_parada():
    d = {"entrega": "2026-12-03", "estado": "sem_token", "tentativas": 0}
    assert classificar(entrada(agora="2026-12-03 06:50", disparo=d))["estado"] == "DISPARO_SEM_TOKEN"
    r = classificar(entrada(contratos="2026-11-27"))
    assert r["estado"] == "FONTE_PARADA" and "contratos" in r["detalhe"]
    r = classificar(entrada(portal="2026-11-10"))
    assert r["estado"] == "FONTE_PARADA" and "Portal" in r["detalhe"]


# ---------------------------------------------------------------- aviso só na mudança e «OK» diário
OK = {"estado": "OK", "nivel": "OK"}
FALHA = {"estado": "TG_NAO_ENTREGOU", "nivel": "FALHA"}
AGUARDA = {"estado": "AGUARDANDO_TG", "nivel": "AVISO"}


@pytest.mark.parametrize("anterior,atual,ok_dia,agora,tipo", [
    ("OK", FALHA, "2026-12-02", "2026-12-03 07:10", "mudanca"),
    ("TG_NAO_ENTREGOU", FALHA, "2026-12-02", "2026-12-03 08:10", ""),           # mesma falha: silêncio
    ("TG_NAO_ENTREGOU", OK, "2026-12-02", "2026-12-03 09:10", "normal"),         # voltou ao normal
    ("OK", AGUARDA, "2026-12-02", "2026-12-03 05:10", ""),                       # espera: sem e-mail
    ("OK", OK, "2026-12-02", "2026-12-03 07:10", "ok_diario"),
    ("OK", OK, "2026-12-03", "2026-12-03 08:10", ""),                            # «OK» já mandado hoje
    ("OK", OK, "2026-12-02", "2026-12-03 06:10", ""),                            # antes do limite
    ("OK", OK, "2026-11-27", "2026-11-28 08:10", ""),                            # sábado: sem «OK»
    (None, OK, None, "2026-12-03 05:10", ""),                                    # primeira passada, cedo
])
def test_avisar(anterior, atual, ok_dia, agora, tipo):
    r = chamar("ponteTGVigiaAvisar_", anterior, atual, ok_dia, agora, "$FERIADOS", "$CONFIG")
    assert r["tipo"] == tipo


def test_espera_nao_grava_estado():
    assert chamar("ponteTGVigiaAvisar_", "OK", AGUARDA, None, "2026-12-03 05:10", "$FERIADOS", "$CONFIG")["gravarEstado"] is False


def test_mensagem_tem_hora_no_assunto_e_no_corpo():
    r = {"estado": "TG_INCOMPLETO", "nivel": "AVISO", "detalhe": "faltam 1 de 8: credito_por_nc", "acao": "conferir"}
    m = chamar("ponteTGVigiaMensagem_", "$CONFIG", r, "mudanca", "2026-12-03 07:12", ["x"])
    assert m["assunto"] == "[Painel GOF DF] AVISO – vigia das 07h12"
    assert "Vigia das 07h12 de 03/12/2026" in m["texto"] and "credito_por_nc" in m["texto"] and "Lembrete: x" in m["texto"]
    assert "github.io/painel-gof-df/" in m["texto"]


def test_lembretes_de_outubro_e_janeiro():
    assert chamar("ponteTGLembretes_", "2026-10-05") and chamar("ponteTGLembretes_", "2027-01-04")
    assert chamar("ponteTGLembretes_", "2026-12-03") == []


# ---------------------------------------------------------------- disparo: lote completo, hora, tentativas
def test_dispara_so_com_lote_completo_antes_das_7h():
    pend = {"entrega": "2026-12-03", "estado": "pendente", "tentativas": 0}
    meio = nomes_do_dia("2026-12-03", {"emissao", "info", "regua_por_ug"})
    assert chamar("ponteTGDeveDisparar_", pend, meio, "$CONFIG", "2026-12-03", 5) is False
    assert chamar("ponteTGDeveDisparar_", pend, nomes_do_dia("2026-12-03"), "$CONFIG", "2026-12-03", 5) is True
    assert chamar("ponteTGDeveDisparar_", pend, meio, "$CONFIG", "2026-12-03", 7) is True       # 07h: com o que houver
    assert chamar("ponteTGDeveDisparar_", dict(pend, entrega="2026-12-02"), meio, "$CONFIG", "2026-12-03", 5) is True


def test_tres_tentativas_e_depois_para():
    pend = {"entrega": "2026-12-03", "estado": "pendente", "tentativas": 0}
    for i in range(1, 4):
        pend = chamar("ponteTGAposDisparo_", pend, "montagem: falha HTTP 401 (fica a agenda)", "2026-12-03 07:0%d" % i)
        assert pend["estado"] == "recusado" and pend["tentativas"] == i
    assert chamar("ponteTGDeveDisparar_", pend, nomes_do_dia("2026-12-03"), "$CONFIG", "2026-12-03", 9) is False
    ok = chamar("ponteTGAposDisparo_", dict(pend, tentativas=1), "montagem: acionada", "2026-12-03 08:00")
    assert ok["estado"] == "feito" and ok["hora"] == "2026-12-03 08:00"
    assert chamar("ponteTGDeveDisparar_", ok, nomes_do_dia("2026-12-03"), "$CONFIG", "2026-12-03", 9) is False
    assert chamar("ponteTGAposDisparo_", pend, "montagem: sem token, fica a agenda", "x")["estado"] == "sem_token"


@pytest.mark.parametrize("texto,limpo", [
    ("gravado o par de 2026-12-03 (1765 linhas) | regua_por_ug: gravado 2026-12-03 (CPF mascarado)", True),
    ("par de 2026-12-03 já gravado | regua_por_ug: 2026-12-03 já gravado; rpnp_info: sem e-mail", True),
    ("entregas de dias diferentes (emissão 2026-12-03, informação 2026-12-02); aguarda o par | x", False),
    ("par: erro Error: y | z", False),
    ("anexos de 2026-12-03 pequenos demais (NE 3, linhas 4); nada gravado | z", False),
])
def test_marca_so_avanca_com_passada_limpa(texto, limpo):
    assert chamar("ponteTGResultadoLimpo_", texto) is limpo


def test_dias_gravados_ignoram_arquivos_de_controle():
    assert chamar("ponteTGDiasGravados_", ["2026-12-03_info_complementar.tsv", "vigia_estado.json", "chegadas.csv",
                                           "2026-12-02_regua_por_ug.csv"]) == ["2026-12-02", "2026-12-03"]


def test_leitura_da_pagina_publicada(tmp_path):
    texto = (RAIZ / "dados" / "painel" / "ultimo" / "dados.json").read_text(encoding="utf-8")
    d = json.loads(texto)
    a = tmp_path / "args.json"
    a.write_text(json.dumps([texto]), encoding="utf-8")
    r = subprocess.run(["node", str(RODAR), "chamar", str(CONFIG_DF), "ponteTGLerDadosPagina_", "@" + str(a)],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    r = json.loads(r.stdout)
    assert r["ok"] and r["fontes"]["execucao_tg"] == d["meta"]["fontes"][0]["data_dado"]
    assert r["contratos_coleta"] == d["contratos"]["data_coleta"]


@pytest.mark.parametrize("js,motivo", [
    ("PONTE_TG_CONFIG.SITE_DADOS = 'http://x/dados.json';", "SITE_DADOS"),
    ("PONTE_TG_CONFIG.SITE_DADOS = 'https://marcelosaldanha-1978.github.io/painel-gof-baaplog/dados.json';", "repositório da OM"),
    ("PONTE_TG_CONFIG.VIGIA.BLOCOS.xyz = ['regua'];", "fora das ASSINATURAS"),
    ("PONTE_TG_CONFIG.VIGIA.JANELA = [13, 5];", "JANELA"),
])
def test_trava_dos_campos_do_vigia(tmp_path, js, motivo):
    p = tmp_path / "c.gs"
    p.write_text(CONFIG_DF.read_text(encoding="utf-8") + "\n" + js, encoding="utf-8")
    r = subprocess.run(["node", str(RODAR), "config", str(p)], capture_output=True, text=True, encoding="utf-8")
    assert any(motivo in x for x in json.loads(r.stdout)["problemas"])


def test_atraso_diz_o_que_faltou_do_tg():
    nomes = [n for n in nomes_do_dia("2026-12-03") if "regua" not in n] + nomes_do_dia("2026-12-02")
    # régua de 02/12 (dado de 01/12) não chegou à página; a de hoje não veio do TG: o detalhe diz as duas coisas
    r = classificar(entrada(nomes=nomes, fontes=dict(FONTES_EM_DIA, regua="2026-11-30"),
                            disparo={"entrega": "2026-12-02", "estado": "feito", "hora": "2026-12-02 06:41"}))
    # só a régua está madura para julgar (o resto do lote de hoje ainda está no prazo): todos os julgados atrasados
    assert r["estado"] == "MONTAGEM_ATRASADA" and "faltam do TG hoje: regua_por_ug" in r["detalhe"]


def test_par_sem_parceiro_e_tg_incompleto_nao_ponte():
    nomes = [n for n in nomes_do_dia("2026-12-03") if "emissao" not in n and "info_" not in n] + nomes_do_dia("2026-12-02")
    assunto = [a for a in _assuntos() if a["chave"] == "emissao"][0]["assunto"]
    g = [{"assunto": assunto, "minutos": 90}]
    r = classificar(entrada(nomes=nomes, gmail=g))
    assert r["estado"] == "TG_INCOMPLETO" and "info" in r["detalhe"]


def _assuntos():
    r = subprocess.run(["node", "-e", "const {carregar}=require(%s);process.stdout.write(JSON.stringify(carregar(%s).PONTE_TG_CONFIG.ASSINATURAS))"
                        % (json.dumps(str(RODAR)), json.dumps(str(CONFIG_DF)))], capture_output=True, text=True, encoding="utf-8")
    return json.loads(r.stdout)


def test_novas_e_vistos_por_id():
    msgs = [{"id": "b"}, {"id": "a"}, {"id": "c"}]
    assert chamar("ponteTGNovas_", msgs, ["a", "b"]) == [{"id": "c"}]
    assert chamar("ponteTGNovas_", msgs, []) == msgs
    assert chamar("ponteTGVistosApos_", msgs) == ["a", "b", "c"]


def test_erro_do_texto_da_passada():
    assert chamar("ponteTGErroDoTexto_", "par: erro Error: y | regua_por_ug: gravado 2026-12-03") == "par: erro Error: y"
    # recusa de propósito (MIN_NE, janeiro): segura a marca, mas não é falha da ponte
    assert chamar("ponteTGErroDoTexto_", "anexos de 2026-12-03 pequenos demais (NE 3); nada gravado | z") is None
    assert chamar("ponteTGErroDoTexto_", "par de 2026-12-03 já gravado | regua_por_ug: 2026-12-03 já gravado") is None


def test_datas_com_hora_e_lixo():
    assert chamar("ponteTGDiasUteis_", "2026-12-01T06:00:00", "2026-12-03 08:00", "$FERIADOS") == 2
    assert chamar("ponteTGDiasUteis_", "lixo", "2026-12-03", "$FERIADOS") == 0


def test_sequencia_de_um_dia_sem_falso_normal():
    """Passada a passada (Classificar + Avisar), alarme persistente não pode gerar «voltou ao normal» pelas esperas."""
    falta = [n for n in nomes_do_dia("2026-12-03") if "credito_por_nc" not in n] + nomes_do_dia("2026-12-02")
    ontem = {"entrega": "2026-12-02", "estado": "feito", "hora": "2026-12-02 06:41"}
    velhas = dict.fromkeys(FONTES_EM_DIA, "2026-12-01")
    passos = [
        ("2026-12-03 05:00", {"nomes": nomes_do_dia("2026-12-02"), "disparo": ontem, "fontes": velhas}),
        ("2026-12-03 06:00", {"nomes": falta, "disparo": ontem, "fontes": velhas}),
        ("2026-12-03 07:00", {"nomes": falta, "disparo": {"entrega": "2026-12-03", "estado": "feito", "hora": "2026-12-03 07:00"},
                                  "fontes": velhas}),
        ("2026-12-03 08:00", {"nomes": falta, "disparo": {"entrega": "2026-12-03", "estado": "feito", "hora": "2026-12-03 07:00"}}),
        ("2026-12-03 09:00", {"nomes": nomes_do_dia("2026-12-03") + nomes_do_dia("2026-12-02"),
                                  "disparo": {"entrega": "2026-12-03", "estado": "feito", "hora": "2026-12-03 08:30"}}),
    ]
    anterior, ok_dia, tipos, estados = "OK", "2026-12-02", [], []
    for agora, kw in passos:
        r = classificar(entrada(agora=agora, **kw))
        a = chamar("ponteTGVigiaAvisar_", anterior, r, ok_dia, agora, "$FERIADOS", "$CONFIG")
        estados.append(r["estado"])
        tipos.append(a["tipo"])
        if a["gravarEstado"]:
            anterior = chamar("ponteTGVigiaChave_", r)  # como o vigia real grava (v1.6)
        if a["tipo"] == "ok_diario":
            ok_dia = agora[:10]
    assert estados == ["AGUARDANDO_TG", "AGUARDANDO_TG", "TG_INCOMPLETO", "TG_INCOMPLETO", "OK"]
    assert tipos == ["", "", "mudanca", "", "normal"]


def test_recusado_de_vez_mas_ja_montado_pela_agenda_nao_alarma():
    d = {"entrega": "2026-12-03", "estado": "recusado", "tentativas": 3, "ultimo": "montagem: falha HTTP 401"}
    assert classificar(entrada(disparo=d))["estado"] == "OK"  # página já tem o dado de 02/12 (agenda das 07:33)
    velhas = dict.fromkeys(FONTES_EM_DIA, "2026-12-01")
    assert classificar(entrada(disparo=d, fontes=velhas))["estado"] == "DISPARO_RECUSADO"


def test_destinatario_vem_do_email_do_tg():
    msgs = [{"para": "Fulano <A.B@x.com>"}, {"para": "c@y.org"}, {"para": ""}, {"para": "a.b@x.com, c@y.org"},
            {"para": '"x@y.z" <a.b@x.com>'}]
    assert chamar("ponteTGDestinatario_", msgs) == "a.b@x.com"  # o mais frequente; o de dentro de <...>
    assert chamar("ponteTGDestinatario_", []) == ""


# ---------------------------------------------------------------- lote anterior que faltou (v1.6, LOG-194)
@pytest.mark.parametrize("hoje,anterior", [
    ("2026-12-07", "2026-12-05"),  # segunda: o último lote esperado foi o de sábado
    ("2026-12-06", "2026-12-05"),  # domingo
    ("2026-12-05", "2026-12-04"),  # sábado
    ("2026-12-28", "2026-12-25"),  # segunda depois do Natal: 25/12 tem lote (24/12 é útil); 26 a 28 não
])
def test_lote_anterior(hoje, anterior):
    assert chamar("ponteTGLoteAnterior_", hoje, "$FERIADOS") == anterior


def _sem_sabado(**kw):
    # pasta com o lote de sexta e sem o de sábado; página com o dado de quinta (o lote de sexta traz o de quinta)
    nomes = nomes_do_dia("2026-12-04") + nomes_do_dia("2026-12-03")
    sexta = {"entrega": "2026-12-04", "estado": "feito", "hora": "2026-12-04 06:41"}
    f = dict.fromkeys(FONTES_EM_DIA, "2026-12-03")
    return entrada(nomes=nomes, disparo=sexta, fontes=f, contratos="2026-12-07", **kw)


def test_sabado_sem_lote_segue_em_alarme_na_segunda():
    r = classificar(_sem_sabado(agora="2026-12-07 08:00"))
    assert r["estado"] == "TG_NAO_ENTREGOU" and "2026-12-05" in r["detalhe"]
    # domingo também (antes, voltava a OK e mandava «voltou ao normal»)
    assert classificar(_sem_sabado(agora="2026-12-06 10:00"))["estado"] == "TG_NAO_ENTREGOU"


def test_lote_de_terca_cobre_o_sabado_que_faltou():
    e = _sem_sabado(agora="2026-12-08 08:00")
    e["nomes"] = nomes_do_dia("2026-12-08") + e["nomes"]
    e["disparo"] = {"entrega": "2026-12-08", "estado": "feito", "hora": "2026-12-08 06:41"}
    e["pagina"]["fontes"] = dict.fromkeys(FONTES_EM_DIA, "2026-12-07")
    e["pagina"]["contratos_coleta"] = "2026-12-08"
    assert classificar(e)["estado"] == "OK"


def test_lote_anterior_incompleto_nomeia_a_assinatura():
    e = _sem_sabado(agora="2026-12-07 08:00")
    e["nomes"] = [n for n in nomes_do_dia("2026-12-05") if "regua_por_ug" not in n] + e["nomes"]
    e["disparo"] = {"entrega": "2026-12-05", "estado": "feito", "hora": "2026-12-05 06:41"}
    e["pagina"]["fontes"] = dict.fromkeys(FONTES_EM_DIA, "2026-12-04")
    r = classificar(e)
    assert r["estado"] == "TG_INCOMPLETO" and "regua_por_ug" in r["detalhe"] and "2026-12-05" in r["detalhe"]


def test_lote_anterior_completo_segue_ok_na_segunda():
    e = _sem_sabado(agora="2026-12-07 08:00")
    e["nomes"] = nomes_do_dia("2026-12-05") + e["nomes"]
    e["disparo"] = {"entrega": "2026-12-05", "estado": "feito", "hora": "2026-12-05 06:41"}
    e["pagina"]["fontes"] = dict.fromkeys(FONTES_EM_DIA, "2026-12-04")
    assert classificar(e)["estado"] == "OK"


def test_assinatura_nova_sem_historico_nao_acusa_lote_antigo():
    e = _sem_sabado(agora="2026-12-07 08:00")
    e["nomes"] = nomes_do_dia("2026-12-05", chaves=("emissao", "info", "regua_por_ug", "credito_por_nc",
                 "credito_movimento", "rpnp_por_ne", "a_liquidar_natureza")) + [n for n in e["nomes"] if "rpnp_info" not in n]
    e["disparo"] = {"entrega": "2026-12-05", "estado": "feito", "hora": "2026-12-05 06:41"}
    e["pagina"]["fontes"] = dict.fromkeys(FONTES_EM_DIA, "2026-12-04")
    assert classificar(e)["estado"] == "OK"  # rpnp_info nunca entregou: é chave nova, não lote faltante


def test_lote_anterior_e_o_de_hoje_faltam():
    e = _sem_sabado(agora="2026-12-08 08:00")  # terça: falta o de hoje e o de sábado
    r = classificar(e)
    assert r["estado"] == "TG_NAO_ENTREGOU" and "chegou até 08:00" in r["detalhe"]  # o de hoje vem primeiro
    assert "ponte não gravou" in classificar(_sem_sabado(agora="2026-12-07 08:00"))["detalhe"]


# ---------------------------------------------------------------- segunda falha seguida avisa de novo (v1.6, LOG-196)
def _passadas(seq):
    """Roda a sequência (agora, entrada) como o vigia real: grava a chave quando o aviso manda. -> tipos de e-mail."""
    anterior, ok_dia, tipos = None, "2026-12-03", []
    for agora, e in seq:
        r = classificar(e)
        a = chamar("ponteTGVigiaAvisar_", anterior, r, ok_dia, agora, "$FERIADOS", "$CONFIG")
        tipos.append((agora, r["estado"], a["tipo"]))
        if a["tipo"] == "ok_diario":
            ok_dia = agora[:10]
        if a["gravarEstado"]:
            anterior = chamar("ponteTGVigiaChave_", r)
    return tipos


def test_falha_de_sabado_arrastada_nao_repete_mas_nova_falha_na_terca_avisa():
    sab = _sem_sabado(agora="2026-12-05 08:00")
    sab["pagina"]["contratos_coleta"] = "2026-12-05"
    seq = [("2026-12-05 08:00", sab), ("2026-12-06 08:00", _sem_sabado(agora="2026-12-06 08:00")),
           ("2026-12-07 08:00", _sem_sabado(agora="2026-12-07 08:00")), ("2026-12-08 08:00", _sem_sabado(agora="2026-12-08 08:00"))]
    tipos = [t for _, _, t in _passadas(seq)]
    # sábado avisa; domingo e segunda são o mesmo lote (silêncio); terça falta um lote NOVO: avisa de novo
    assert tipos == ["mudanca", "", "", "mudanca"]


def test_falha_de_hoje_vira_a_do_lote_anterior_sem_repetir():
    # 05/12 sem lote: às 08h do sábado é «o de hoje»; no domingo é «o lote anterior»: mesmo lote, sem segundo e-mail
    sab = _sem_sabado(agora="2026-12-05 08:00")
    assert chamar("ponteTGVigiaChave_", classificar(sab)) == chamar("ponteTGVigiaChave_", classificar(_sem_sabado(agora="2026-12-06 08:00")))


def test_chave_antiga_sem_dia_vale_como_mudanca_uma_vez():
    atual = {"estado": "TG_NAO_ENTREGOU", "nivel": "FALHA", "ref": "2026-12-05"}
    assert chamar("ponteTGVigiaAvisar_", "TG_NAO_ENTREGOU", atual, None, "2026-12-06 08:00", "$FERIADOS", "$CONFIG")["tipo"] == "mudanca"
    assert chamar("ponteTGVigiaAvisar_", "TG_NAO_ENTREGOU@2026-12-05", atual, None, "2026-12-06 09:00", "$FERIADOS", "$CONFIG")["tipo"] == ""
    ok = {"estado": "OK", "nivel": "OK"}
    assert chamar("ponteTGVigiaAvisar_", "TG_NAO_ENTREGOU@2026-12-05", ok, None, "2026-12-08 08:00", "$FERIADOS", "$CONFIG")["tipo"] == "normal"


# ---------------------------------------------------------------- feriados de fim de ano (medido: 20/11/2026, feriado, entregou)
@pytest.mark.parametrize("hoje,esperado", [
    ("2026-11-20", True),   # feriado depois de dia útil: o TG entregou às 03h (Gmail e estudo v0.3)
    ("2026-11-21", False),  # sábado depois do feriado: sem lote (medido)
    ("2026-12-25", True), ("2026-12-26", False), ("2027-01-01", True), ("2027-01-02", False),
])
def test_lote_em_feriado_segue_o_medido_em_20_11(hoje, esperado):
    assert chamar("ponteTGLoteEsperado_", hoje, "$FERIADOS") is esperado


def test_natal_sem_lote_um_aviso_so_ate_o_lote_de_29_12():
    def e(agora, nomes, entrega, dado):
        x = entrada(agora=agora, nomes=nomes, fontes=dict.fromkeys(FONTES_EM_DIA, dado), contratos=agora[:10], portal="2026-12-22",
                    disparo={"entrega": entrega, "estado": "feito", "hora": entrega + " 06:41"})
        return x
    base = nomes_do_dia("2026-12-24") + nomes_do_dia("2026-12-23")
    seq = [("2026-12-25 08:00", e("2026-12-25 08:00", base, "2026-12-24", "2026-12-23")),
           ("2026-12-26 08:00", e("2026-12-26 08:00", base, "2026-12-24", "2026-12-23")),
           ("2026-12-28 08:00", e("2026-12-28 08:00", base, "2026-12-24", "2026-12-23")),
           ("2026-12-29 08:00", e("2026-12-29 08:00", nomes_do_dia("2026-12-29") + base, "2026-12-29", "2026-12-28"))]
    r = _passadas(seq)
    assert [t for _, _, t in r] == ["mudanca", "", "", "normal"]
    assert r[0][1] == "TG_NAO_ENTREGOU" and r[2][1] == "TG_NAO_ENTREGOU" and r[3][1] == "OK"


def test_lembrete_nas_vesperas_de_25_12_e_01_01():
    assert "25/12" in chamar("ponteTGLembretes_", "2026-12-23")[0]
    assert "01/01" in chamar("ponteTGLembretes_", "2026-12-30")[0]
    assert chamar("ponteTGLembretes_", "2026-12-24") == []


def test_ref_de_cada_alarme():
    # erro persistente da ponte: sem dia (um aviso só, mesmo que dure dias)
    assert "ref" not in classificar(entrada(erro="trava de isolamento recusou"))
    # e-mail do dia sem arquivo: dia de hoje (é um e-mail novo a cada dia)
    g = [{"assunto": "PAINEL-DF-CONF-Execucao Credito e RPNP por UG (v1.0, x)", "minutos": 90}]
    nomes = [n for n in nomes_do_dia("2026-12-03") if "regua_por_ug" not in n] + nomes_do_dia("2026-12-02")
    r = classificar(entrada(nomes=nomes, gmail=g))
    assert r["estado"] == "PONTE_NAO_GRAVOU" and r["ref"] == "2026-12-03"
    # montagem atrasada: dia da entrega julgada (avisa uma vez por lote)
    f = dict.fromkeys(FONTES_EM_DIA, "2026-12-01")
    r = classificar(entrada(agora="2026-12-03 08:00", fontes=f))
    assert r["estado"] == "MONTAGEM_ATRASADA" and r["ref"] == "2026-12-03"
    # sem token: dia da entrega gravada
    d = {"entrega": "2026-12-03", "estado": "sem_token", "tentativas": 0}
    assert classificar(entrada(agora="2026-12-03 06:50", disparo=d))["ref"] == "2026-12-03"
