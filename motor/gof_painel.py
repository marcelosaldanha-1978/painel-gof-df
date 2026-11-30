# -*- coding: utf-8 -*-
"""
gof_painel.py (v0.5, 30nov2026) — motor do painel GOF-DF (herdado do painel-mãe GOF-BaApLog em 26/11/2026).

Python determinístico: lê as fontes, calcula os blocos e grava um `dados.json` e um `index.html` único, com os dados
embutidos, sem pedido externo. O navegador só desenha e calcula a idade do dado; nenhum número nasce no navegador.

Blocos (config/om.json liga os opcionais):
  B1           empenhado LÍQUIDO por OMDS (contas 6229201xx = item 23 do TG), UG 160 e 167 separadas, ritmo mensal; a
               emissão bruta (522920101) fica como apoio. Vem do EXTRATO SEM PESSOA (`--extrato`, gerado pela ponte do
               TG em gof_ponte_tg.py). O Portal da Transparência é reserva (`--extrato-portal`), só com o TG parado.
  encerramento marcos da Portaria do encerramento, com a contagem de dias úteis (config/calendario).
  liquidacao   empenhos a liquidar por OMDS e por NE, com o favorecido liberado no config (CPF mascarado).
  regua        crédito em tela, RPNP e etiqueta de cada UG pela data da Portaria (gof_estado_tela.py).
  rp_por_ano   restos a pagar por ano de inscrição (gof_rp_por_ano.py).
  contratos    contratos vigentes e responsáveis (gof_contratos.py).
  avisos       avisos do encerramento por OMDS e UG (gof_avisos.py), com o aviso 8 (vedados_rpnp).

v0.5 (30/11/2026): saem os blocos do painel-mãe que a DF não usa (carteira GCALC, atas do PNCP, capacidade em atas,
dispensa, pendências do coordenador e o vínculo NE -> pregão), e a leitura direta do CSV do TG com pessoa.
Uso: python motor/gof_painel.py --extrato dados/execucao/ultimo.json --saida saida [--hoje AAAA-MM-DD]
"""
import argparse
import datetime as dt
import hashlib
import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gof_avisos  # noqa: E402
import gof_config as cfg  # noqa: E402
import gof_estado_tela  # noqa: E402
import gof_transparencia as tr  # noqa: E402

VERSAO_MOTOR = "0.5"  # gravada em meta; a página mostra no rodapé
DIAS_UTEIS_FRESCO = 2  # até 2 dias úteis o dado do TG é fresco; depois, o Portal pode entrar como reserva
# OMDS, rótulos, exercício e calendário vêm de config/om.json: nada da OM fica fixo no código
OMDS = cfg.chaves_omds()
UG_CONFIG = {o["chave"]: (o["ug160"], o.get("ug167")) for o in cfg.omds()}  # UG sem NE ainda aparece no card
ROTULO_OMDS = cfg.rotulos_curtos_diferentes()
EXERCICIO = cfg.exercicio()
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def sha256(caminho):
    return hashlib.sha256(Path(caminho).read_bytes()).hexdigest()


def dias_uteis(desde, ate):
    """Dias uteis (seg a sex) entre duas datas, excluido o dia inicial e incluido o final. Sem feriados (declarado)."""
    if desde is None or ate is None or ate <= desde:
        return 0
    n, d = 0, desde
    while d < ate:
        d += dt.timedelta(days=1)
        if d.weekday() < 5:
            n += 1
    return n


# Calendário do encerramento do exercício (config/calendario/encerramento_<ano>.json), só o que toca a UGE.
FERIADOS = cfg.feriados()
FERIADOS_2026 = FERIADOS  # nome antigo, mantido para compatibilidade
MARCOS_ENCERRAMENTO = cfg.marcos_encerramento()
NORMA_ENCERRAMENTO = cfg.calendario()["diploma"]


def dias_uteis_com_feriados(desde, ate, feriados=FERIADOS):
    """Dias úteis depois de `desde` até `ate` (inclusive), sem sábado, domingo e os feriados nacionais listados."""
    if ate <= desde:
        return 0
    n, d = 0, desde
    while d < ate:
        d += dt.timedelta(days=1)
        if d.weekday() < 5 and d not in feriados:
            n += 1
    return n


def bloco_encerramento(hoje, leitura=None):
    """Marcos da Portaria 399-SEF com a contagem de dias úteis e, se houver, a leitura de NE a liquidar há mais de 60 dias."""
    marcos = []
    for data, ev, texto in MARCOS_ENCERRAMENTO:
        d = dt.date.fromisoformat(data)
        marcos.append({"data": data, "evento": ev, "texto": texto, "vencido": d < hoje,
                       "dias_uteis": dias_uteis_com_feriados(hoje, d), "dias_corridos": (d - hoje).days})
    enc = {"norma": NORMA_ENCERRAMENTO, "marcos": marcos,
           "feriados_considerados": sorted(f.isoformat() for f in FERIADOS),
           "dias_uteis_ate_limite_ne": marcos[0]["dias_uteis"], "ne60": None, "rpnp": None, "credito_por_ugr": None, "vedadas": None}
    if leitura:
        enc["ne60"] = {"fonte": leitura.get("fonte"), "posicao_siafi": leitura.get("posicao_siafi"), "hoje": leitura.get("hoje"),
                       "regra": leitura.get("regra"), "total": leitura.get("total"), "por_omds": leitura.get("por_omds"),
                       "maiores": (leitura.get("ne") or [])[:10]}
        enc["rpnp"] = leitura.get("rpnp")
        enc["vedadas"] = leitura.get("vedadas")
        enc["credito_por_ugr"] = leitura.get("credito_por_ugr")
    return enc


# ------------------------------------------------------------------ B1 execucao
BASES_B1 = {
    "liquido": ("Tesouro Gerencial, empenhado LÍQUIDO (contas 6229201xx = item 23 «despesas empenhadas»: emissão + reforço "
                "− anulação), NE emitidas em %d, UG 160xxx e 167xxx" % EXERCICIO, "Empenhado líquido nas %d OMDS" % len(OMDS)),
    "emissao": ("Tesouro Gerencial, conta 522920101 (EMISSÃO BRUTA, sem reforço nem anulação), NE emitidas em %d, "
                "UG 160xxx e 167xxx" % EXERCICIO, "Emissão bruta nas %d OMDS (não é o empenhado líquido)" % len(OMDS)),
    "portal": ("Portal da Transparência (RESERVA): valor da NE no Portal, que mistura emissão e valor atualizado; "
               "não comparável ao líquido do TG", "Valor das NE no Portal (reserva; base mista)"),
}


def bloco_b1(regs, data_dado, base="emissao"):
    """Empenhado por OMDS (UG 160 e 167 separadas) e por mes de emissao. regs = saída de ler_extrato.
    base: "liquido" (extrato v2 do TG), "emissao" (extrato v1) ou "portal". Na base liquida, NE com valor 0,00
    (anulada por inteiro) nao entra na contagem de NE; o valor emitido vai ao apoio."""
    por = {o: {"omds": o, "rotulo": ROTULO_OMDS.get(o, o), "ug160": UG_CONFIG[o][0], "ug167": UG_CONFIG[o][1], "ne160": 0, "valor160": 0.0,
               "ne167": 0, "valor167": 0.0, "por_mes": [0.0] * 12, "ne_anuladas": 0, "emitido": 0.0} for o in OMDS}
    docs = set()
    for r in regs:
        if r["documento"] in docs:
            raise ValueError("NE repetida na entrada (CSV duplicado?): %s" % r["documento"])
        docs.add(r["documento"])
        ug = r["_ug"]
        o = por[tr.UGS[ug]]
        v = tr._num(r["valor"])
        lado = "160" if ug.startswith("160") else "167"
        o["ug" + lado] = ug
        if r.get("_emitido") is not None:
            o["emitido"] += r["_emitido"]
        if base == "liquido" and v == 0.0:
            o["ne_anuladas"] += 1
            continue
        o["ne" + lado] += 1
        o["valor" + lado] += v
        d = tr._data(r.get("data"))
        if d and d.year == EXERCICIO:
            o["por_mes"][d.month - 1] += v
    linhas = []
    for o in OMDS:
        x = por[o]
        x["valor160"], x["valor167"] = round(x["valor160"], 2), round(x["valor167"], 2)
        x["total"] = round(x["valor160"] + x["valor167"], 2)
        x["ne"] = x["ne160"] + x["ne167"]
        x["por_mes"] = [round(v, 2) for v in x["por_mes"]]
        x["emitido"] = round(x["emitido"], 2) if base == "liquido" else None
        linhas.append(x)
    fonte, rotulo = BASES_B1[base]
    out = {"fonte": fonte, "base": base, "rotulo_total": rotulo,
           "data_dado": data_dado, "omds": linhas, "total": round(sum(x["total"] for x in linhas), 2),
           "ne": sum(x["ne"] for x in linhas),
           "marco": cfg.texto("b1_marco"),
           "lastro": "exato (TG, conferido ao centavo com o item 23)" if base == "liquido" else
                     ("exato (TG), mas é emissão bruta" if base == "emissao" else "reserva com lacunas")}
    if base == "liquido":
        out["apoio"] = {"emissao_bruta": round(sum(x["emitido"] for x in linhas), 2),
                        "ne_emitidas": len(docs), "ne_anuladas": sum(x["ne_anuladas"] for x in linhas),
                        "nota": "Líquido = emissão + reforço − anulação. A emissão bruta não soma os reforços nem desconta "
                                "as anulações (inclusive de NE anuladas e reemitidas). O ritmo mensal usa o mês de emissão da NE."}
    return out


# ------------------------------------------------------------------ extrato sem pessoa (ponte para a nuvem)
CAMPOS_EXTRATO = ("documento", "ug", "data", "valor", "modalidade")


def _br(v):
    """1234.5 -> '1.234,50' (formato do CSV do TG, que o leitor espera)."""
    return f"{v:,.2f}".replace(",", "#").replace(".", ",").replace("#", ".")


def gerar_extrato(regs, data_execucao, origem):
    """Extrato SEM PESSOA (formato v1, base emissão): uma linha por NE. Usado pelo Portal (reserva). Sem favorecido nem texto."""
    linhas = [{"documento": r["documento"], "ug": r["_ug"], "data": r.get("data"), "valor": round(tr._num(r["valor"]), 2),
               "modalidade": r.get("modalidade") or ""} for r in regs]
    return {"versao": 1, "data_execucao": data_execucao, "origem": origem, "campos": list(CAMPOS_EXTRATO), "ne": linhas}


def ler_extrato(extrato):
    """Extrato -> regs no formato do leitor. Versão 2: valor = LÍQUIDO e valor_emitido no _emitido."""
    return [{"documento": x["documento"], "valor": _br(x["valor"]), "data": x["data"], "_ug": x["ug"], "_nome": tr.UGS[x["ug"]],
             "modalidade": x.get("modalidade", ""), "_emitido": x.get("valor_emitido")} for x in extrato["ne"]]


def base_do_extrato(extrato):
    return "liquido" if extrato.get("versao") == 2 and extrato.get("base") == "liquido_6229201" else "emissao"


# ------------------------------------------------------------------ montagem e HTML
def montar(regs, data_execucao, hoje, fontes, base="emissao"):
    idade_b1 = dias_uteis(dt.date.fromisoformat(data_execucao), hoje)
    return {"meta": {"versao_motor": VERSAO_MOTOR, "base_b1": base, "hoje": hoje.isoformat(), "fase": "A", "fontes": fontes,
                     "fonte_b1": "tg", "idade_b1_dias_uteis": idade_b1, "b1_fresco": idade_b1 <= DIAS_UTEIS_FRESCO,
                     "dias_uteis_fresco": DIAS_UTEIS_FRESCO},
            "b1": bloco_b1(regs, data_execucao, base)}



def json_canonico(dados):
    return json.dumps(dados, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def render_html(dados):
    corpo = json_canonico(dados)
    h = hashlib.sha256(corpo.encode("utf-8")).hexdigest()
    # brasões das OM (config/brasoes_<om>.json: PNG 128 px em data URI); bloco próprio, fora do hash dos dados
    pb = cfg.brasoes_caminho()
    brasoes = pb.read_text(encoding="utf-8").replace("</", "<\\/") if pb and pb.exists() else "{}"
    ref = cfg.referencia_regional() or {}
    cal = cfg.calendario()
    # textos e tabelas da OM injetados no modelo (config/om.json e calendário)
    trocas = {"__NOME_JS__": cfg.js_objeto(cfg.rotulo_por_chave()), "__ORDEM_JS__": cfg.js_lista(cfg.ordem_rotulos()),
              "__UGNOME_JS__": cfg.js_objeto(cfg.ug_nome()), "__EYEBROW__": html.escape(cfg.texto("eyebrow"), quote=False),
              "__TITULO_H1__": html.escape(cfg.texto("titulo"), quote=False),
              "__NORMA_CURTA__": html.escape(cal.get("diploma_curto", ""), quote=False),
              "__NORMA_RODAPE__": html.escape(cal.get("diploma_rodape", ""), quote=False),
              "__REF_REGIONAL__": html.escape(ref.get("resumo", ""), quote=False)}
    modelo = Path(__file__).with_name("gof_painel_modelo.html").read_text(encoding="utf-8")
    for k, v in trocas.items():
        modelo = modelo.replace(k, v)
    # blocos do encerramento (restos a pagar por ano, contratos, liquidação por NE): JS próprio, antes do fim do script
    js = Path(__file__).with_name("gof_painel_v24.js").read_text(encoding="utf-8")
    fim = modelo.rindex("})();\n</script>")
    modelo = modelo[:fim] + js + modelo[fim:]
    # texto livre (objeto de contrato, favorecido) não pode casar com marcador nem abrir tag: os dados entram por último,
    # numa passada só, com «<» escapado no JSON
    modelo = (modelo.replace("__BRASOES__", brasoes).replace("__HASH__", h)
              .replace("__TITULO__", html.escape(cfg.texto("titulo_pagina"))))
    return modelo.replace("__DADOS__", corpo.replace("<", "\\u003c"))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Motor do painel GOF-DF")
    ap.add_argument("--extrato", required=True, help="extrato SEM PESSOA da execução (gof_ponte_tg.py -> dados/execucao)")
    ap.add_argument("--extrato-portal", default=None, help="extrato SEM PESSOA do Portal (gof_portal.py); reserva do B1")
    ap.add_argument("--encerramento", default="dados/encerramento/ultimo.json",
                    help="leitura SEM PESSOA de NE a liquidar há mais de 60 dias (TG); ausente = só o calendário")
    ap.add_argument("--liquidacao", default="dados/liquidacao/ultimo.json",
                    help="liquidação por OMDS gerada todo dia pela ponte do TG (gof_ponte_tg.py); ausente = sem o bloco")
    ap.add_argument("--regua", default="dados/encerramento/regua.json",
                    help="crédito em tela e régua por OMDS (gof_regua_tg.py); ausente = sem o bloco")
    ap.add_argument("--rp-por-ano", default="dados/encerramento/rp_por_ano.json",
                    help="RPNP por ano de inscrição (gof_rp_por_ano.py); só com o bloco rp_por_ano ligado")
    ap.add_argument("--vedados", default="dados/encerramento/vedados_rpnp.json",
                    help="aviso 8: diárias, ajuda de custo e suprimento a liquidar (gof_vedados_rpnp.py); bloco vedados_rpnp")
    ap.add_argument("--contratos", default="dados/contratos/contratos.json",
                    help="contratos vigentes (gof_contratos.py); só com o bloco contratos ligado")
    ap.add_argument("--saida", required=True)
    ap.add_argument("--hoje", default=dt.date.today().isoformat())
    o = ap.parse_args(argv)
    hoje = dt.date.fromisoformat(o.hoje)
    ext = json.load(open(o.extrato, encoding="utf-8"))
    regs = ler_extrato(ext)
    data_exec = ext["data_execucao"]
    fonte_b1, motivo_b1, data_portal, base = "tg", None, None, base_do_extrato(ext)
    fontes = [{"nome": "execucao_tg", "arquivo": Path(o.extrato).name, "sha256": sha256(o.extrato), "data_dado": data_exec,
               "nota": "extrato sem pessoa"}]
    # o Portal só substitui o TG parado há mais de DIAS_UTEIS_FRESCO dias úteis E mais atual que ele
    if o.extrato_portal and Path(o.extrato_portal).exists():
        ext_p = json.load(open(o.extrato_portal, encoding="utf-8"))
        data_portal = ext_p.get("data_execucao")
        idade_tg = dias_uteis(dt.date.fromisoformat(data_exec), hoje)
        if idade_tg > DIAS_UTEIS_FRESCO and data_portal and data_portal > data_exec:
            regs = ler_extrato(ext_p)
            fonte_b1, data_exec, base = "portal", data_portal, "portal"
            motivo_b1 = "TG parado ha %d dias uteis e Portal mais atual (%s > %s)" % (idade_tg, data_portal, ext["data_execucao"])
            fontes = [{"nome": "execucao_portal", "arquivo": Path(o.extrato_portal).name, "sha256": sha256(o.extrato_portal),
                       "data_dado": data_exec, "nota": "RESERVA: Portal da Transparencia, lacunas e atraso de ~7 dias; extrato sem pessoa"}]
        else:
            motivo_b1 = "TG fresco (%d dias uteis)" % idade_tg if idade_tg <= DIAS_UTEIS_FRESCO else "TG parado, mas Portal nao e mais atual (%s <= %s)" % (data_portal, data_exec)
    dados = montar(regs, data_exec, hoje, fontes, base=base)
    dados["meta"].update({"fonte_b1": fonte_b1, "fonte_b1_motivo": motivo_b1, "data_portal": data_portal,
                          "data_tg": ext["data_execucao"]})
    leitura = json.load(open(o.encerramento, encoding="utf-8")) if o.encerramento and Path(o.encerramento).exists() else None
    dados["encerramento"] = bloco_encerramento(hoje, leitura)
    # Encerramento do exercício (Portaria 399-SEF): liquidação diária (ponte) e crédito em tela/régua (leitura datada)
    for chave, caminho in (("liquidacao", o.liquidacao), ("regua", o.regua)):
        dados[chave] = json.load(open(caminho, encoding="utf-8")) if caminho and Path(caminho).exists() else None
        if chave == "regua" and dados[chave]:  # etiqueta de cada UG/OMDS pela data da Portaria (decisão de 26/11/2026)
            gof_estado_tela.aplicar(dados[chave], hoje, MARCOS_ENCERRAMENTO,
                                    cfg.carregar().get("prorrogacoes_tela") or [])
        if dados[chave]:
            dados["meta"]["fontes"].append({"nome": chave, "arquivo": Path(caminho).name, "sha256": sha256(caminho),
                                            "data_dado": dados[chave].get("data_dado")})
    # blocos opcionais: a chave só entra no dados.json com o bloco ligado no config
    for bloco, caminho, data_campo, ressalva in (
            ("rp_por_ano", o.rp_por_ano, "data_dado",
             "Restos a pagar por ano de inscrição: a leitura do TG por NE ainda não chegou ou não passou na conferência "
             "(soma por NE = item 43 da régua); a página segue com a régua."),
            ("contratos", o.contratos, "data_coleta",
             "Contratos vigentes: coleta ainda não disponível (API pública fora do ar ou não coletada).")):
        if not cfg.bloco_ligado(bloco):
            continue
        try:
            lido = json.load(open(caminho, encoding="utf-8")) if caminho and Path(caminho).exists() else None
        except (OSError, ValueError):
            lido = None  # arquivo ilegível: o bloco sai com ressalva e a página publica
        if isinstance(lido, dict):
            dados[bloco] = lido
            dados["meta"]["fontes"].append({"nome": bloco, "arquivo": Path(caminho).name, "sha256": sha256(caminho),
                                            "data_dado": lido.get(data_campo)})
        else:
            dados[bloco] = {"ausente": True, "ressalva": ressalva}
    # avisos do encerramento por OMDS e UG, recalculados a cada montagem (decisão do usuário de 26/11/2026, opção B)
    rp_ok = dados.get("rp_por_ano") if isinstance(dados.get("rp_por_ano"), dict) else None
    ved = None
    if cfg.bloco_ligado("vedados_rpnp") and o.vedados and Path(o.vedados).exists():
        try:
            ved = json.load(open(o.vedados, encoding="utf-8"))
            dados["meta"]["fontes"].append({"nome": "vedados_rpnp", "arquivo": Path(o.vedados).name,
                                            "sha256": sha256(o.vedados), "data_dado": ved.get("data_dado")})
        except (OSError, ValueError):
            ved = None  # ilegível: o aviso 8 não sai e a página publica
    dados["avisos"] = gof_avisos.montar(hoje, cfg.exercicio(), dados.get("regua"), dados.get("liquidacao"), rp_ok,
                                        cfg.calendario(), gof_estado_tela.data_recolhimento(MARCOS_ENCERRAMENTO), ved)
    s = Path(o.saida)
    s.mkdir(parents=True, exist_ok=True)
    (s / "dados.json").write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    (s / "index.html").write_text(render_html(dados), encoding="utf-8")
    print("B1: %d NE, R$ %.2f | blocos: %s" % (dados["b1"]["ne"], dados["b1"]["total"],
                                             ", ".join(k for k in dados if k not in ("meta", "b1") and dados[k])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
