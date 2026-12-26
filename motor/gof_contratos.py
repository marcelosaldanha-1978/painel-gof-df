# -*- coding: utf-8 -*-
"""
gof_contratos.py (v2.1, 24dez2026) — CONTRATOS VIGENTES por OMDS (bloco `contratos`), só com fontes públicas.

As consultas públicas sem senha da API do Contratos.gov.br foram desativadas pelo gestor em dezembro de 2026 (chamado
66265181). Ordem do usuário de 24/12/2026: substituir a rotina antiga de uma vez, sem a API antiga. Cada dado vem de:
  - LISTA, SITUAÇÃO, PRAZO, VALOR, ADITIVOS, GARANTIAS E VÍNCULO COM EMPENHO: página pública de Transparência do
    Contratos.gov.br (gof_pagina_publica.py), lida a cada montagem;
  - CONFERÊNCIA E RESERVA: dados abertos do Compras.gov.br e termos do contrato no PNCP. Divergência vira nota no contrato;
    se a Transparência não responder, as duas fontes atualizam a última leitura boa e trazem os contratos novos;
  - PUBLICAÇÃO: Diário Oficial, por gof_dou.py, quando a leitura estiver ligada no config (`dou_leitura`);
  - GESTOR E FISCAIS: leitura com situação e portaria, feita na sessão do usuário e gravada no arquivo apontado pelo config
    (`responsaveis_leitura`), com data própria; contrato que ela não cobre fica com a última leitura pública da API, de
    09/12/2026, congelada em `dados/contratos/leitura_09dez2026.json` com o artigo do amparo;
  - VALORES DE EMPENHO: sempre do Tesouro Gerencial; daqui sai só o número da NE vinculada.

Regras:
  - vigente = situação «Ativo» e fim da vigência hoje ou depois; só despesa; valor global «como teto»;
  - prazo vencido NÃO é prova de encerramento: o contrato sai das contagens e vai para «a conferir», assim como o de prazo
    indeterminado e o de rescisão registrada no PNCP ou no DOU. Quem deixa a lista pública tem a ficha lida: encerrado sai
    com a situação da ficha; sem resposta, vai para «a conferir»;
  - vale a Transparência; prazo MAIOR em outra fonte vira «prazo a conferir»; menor no Compras (que atrasa) vira nota;
  - valor desmentido pelo extrato do DOU, pelas NE do Tesouro Gerencial, pelo preço do item nos outros contratos da mesma
    licitação ou pelo próprio histórico vira «valor a conferir» e sai do teto: Transparência, PNCP e Compras repetem o mesmo
    cadastro e não servem de prova entre si. Volta com `valor_conferido` em config/contratos_natureza.json;
  - dois serviços contínuos do mesmo fornecedor com períodos sobrepostos: conta o que tem empenho mais recente (no empate, o
    mais antigo); o outro vai para «a conferir» até a conferência em `sobreposicao_conferida` da mesma tabela;
  - contrato com valor ou prazo ilegível na página fica em «a conferir» com a última leitura boa;
  - mudança de prazo, valor, fornecedor, número, início ou UG de origem desde a última leitura vira aviso no cartão por 15 dias,
    sem mexer nas contagens (gof_mudancas.py);
  - a ficha de quem deixou a lista só vale se trouxer o mesmo número e o mesmo fornecedor; lista sem nenhum contrato é recusada,
    salvo se as fichas provarem que todos saíram;
  - unidade que falhou é lida de novo no fim, menos quando o site recusa o acesso (401, 403 ou espera longa em 429). As leituras
    têm prazo total, para o passo da montagem não estourar, e cada uma fica em `leituras.json`, ao lado de contratos.json;
  - contrato em vigor no Compras e ausente da lista pública vira aviso, sem contar (`so_no_compras`);
  - a página pública mistura designações antigas e atuais de gestor e fiscal: nome que só ela traz sai com essa ressalva;
  - fornecedor e CNPJ só com o favorecido liberado no config (na DF, liberado; CPF de pessoa física mascarado); sem a
    liberação, CPF/CNPJ no texto do objeto é apagado e, se o contratado for pessoa física, o objeto inteiro é omitido.
A data da coleta é a da leitura mais antiga da Transparência entre as OMDS, para o vigia da ponte acusar falha parcial.
Nenhuma OMDS lida na Transparência -> arquivo gravado do mesmo modo e código de saída 2.
"""
import datetime as dt
import errno
import json
import re
import socket
import sys as _sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path as _Path

_sys.path.insert(0, str(_Path(__file__).resolve().parent))
import gof_config as cfg  # noqa: E402
import gof_dou  # noqa: E402  (conferência de publicação no DOU)
import gof_http as cap  # noqa: E402  (http com 429 e num pt-BR)
import gof_mudancas as mud  # noqa: E402  (o que mudou no cadastro e o registro das leituras)
import gof_pagina_publica as transp  # noqa: E402  (página pública do Contratos.gov.br)
import gof_vigencia as vig  # noqa: E402  (lei, limite de vigência e termo vigente, 30/11/2026)

# CPF e CNPJ, com ou sem máscara, que apareçam no texto do objeto (dado de pessoa não vai à página)
RE_DOC = re.compile(r"\b\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}\b|\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b")
OBJETO_PF = "(objeto omitido: contratado pessoa física)"
RAIZ = _Path(__file__).resolve().parents[1]
GUARDADO = RAIZ / "dados" / "contratos" / "leitura_09dez2026.json"
COMPRAS = "https://dadosabertos.compras.gov.br/modulo-contratos/1.2_consultarContratos_FimVigencia"
PNCP = "https://pncp.gov.br/api"
ORGAO = "52121"          # Comando do Exército: com o 52904 as UG 167 voltam vazias
ANOS_ATRAS, FIM_JANELA = 3, "2100-01-01"   # fim de vigência no Compras: há contrato cadastrado até 2099
PAGINA = 500
REDE_COMPRAS = {"tentativas": 2, "limite": 45}
REDE_PNCP = {"tentativas": 2, "limite": 25}   # o PNCP às vezes prende a conexão: desiste cedo e segue
TEMPO_TERMOS = 180       # segundos por OMDS para as consultas ao PNCP; o que não couber fica para a próxima montagem
JANELA_TERMOS = 45       # dias: a Transparência já traz os aditivos; o PNCP confere quem venceu ou está para vencer
JANELA_RESERVA = 120     # dias: sem a Transparência, o PNCP passa a ser a fonte dos aditivos
SAIDOS_MAXIMO = 0.5      # mais que isto da carteira anterior fora da lista = leitura estranha, não é baixa de contrato
DIAS_NOVO = 15             # por quanto tempo o contrato novo leva a marca
DIAS_FORA = 60           # por quanto tempo o encerrado continua relacionado
SONDAGEM = 180           # segundos que precisam restar da página para, antes da repescagem, sondar a rede e a segunda via
VALIDADE_RESERVA = 2     # dias: idade máxima da cópia usada no lugar da leitura direta (`contratos_reserva`)
# o passo da montagem tem 900 s, contados aqui desde o início: página pública até 540 s, PNCP até 660 s, tudo até 780 s
TEMPO_PAGINA, TEMPO_PNCP, TEMPO_TOTAL = 540, 660, 780
ESPERA_REPESCAGEM = 30   # segundos antes de ler de novo a unidade que falhou
IDADE_RESPONSAVEIS = 30  # dias: leitura de gestor e fiscais mais velha que isto é dita na tela
ERROS = (RuntimeError, OSError, ValueError, TypeError, AttributeError, KeyError, IndexError)
FUSO = dt.timezone(dt.timedelta(hours=-3))  # America/Sao_Paulo (sem horário de verão desde 2019)

FAIXAS = ((90, "até 90 dias"), (180, "91 a 180 dias"), (365, "181 a 365 dias"))


def faixa(dias):
    return next((r for lim, r in FAIXAS if dias <= lim), "mais de 365 dias")


def pessoa_fisica(c):
    """Fornecedor pessoa física pelo tipo ou pelo documento de 11 dígitos (o nome e o documento nunca saem daqui)."""
    f = c.get("fornecedor") or {}
    if not isinstance(f, dict):
        return False
    tipo = str(f.get("tipo") or "").upper()
    doc = re.sub(r"\D", "", str(f.get("cnpj_cpf_idgener") or ""))
    mascarado = re.fullmatch(r"\*{3}\.?\d{3}\.?\d{3}-?\*{2}", str(f.get("cnpj_cpf_idgener") or "").strip())
    return "FISICA" in tipo.replace("Í", "I") or len(doc) == 11 or bool(mascarado)


def objeto_publico(c):
    """Objeto até 200 caracteres, sem CPF/CNPJ no texto; contratado pessoa física -> objeto omitido."""
    if pessoa_fisica(c):
        return OBJETO_PF
    return RE_DOC.sub("[documento omitido]", (c.get("objeto") or "").strip())[:200]


def fornecedor(c, modo_cpf):
    """Nome e documento do contratado (CPF conforme o modo do config)."""
    f = c.get("fornecedor") or {}
    if not isinstance(f, dict):
        return "", ""
    return (cfg.mascarar_cpf(str(f.get("nome") or "").strip(), modo_cpf),
            cfg.mascarar_cpf(str(f.get("cnpj_cpf_idgener") or "").strip(), modo_cpf))


ORDEM_PAPEL = [("gestor", 1, "Gestor"), ("fiscal tecnico", 2, "Fiscal técnico"), ("fiscal técnico", 2, "Fiscal técnico"),
               ("fiscal administrativo", 3, "Fiscal administrativo"), ("fiscal setorial", 4, "Fiscal setorial"),
               ("fiscal requisitante", 5, "Fiscal requisitante"), ("fiscal", 6, "Fiscal")]
PARTICULAS = {"de", "da", "do", "das", "dos", "e"}


def papel(funcao):
    """'Fiscal Técnico Substituto' -> (2, 'Fiscal técnico', True); None se não for gestor nem fiscal (Dec. 11.246, arts. 21 a 24)."""
    f = str(funcao or "").strip().lower()
    for chave, ordem, rotulo in ORDEM_PAPEL:
        if f.startswith(chave):
            return ordem, rotulo, "substitut" in f
    return None


def nome_sem_cpf(usuario):
    """'***.123.456-** - FULANO DE TAL' -> 'Fulano de Tal' (nunca grava dígito nem asterisco)."""
    n = str(usuario or "").split(" - ", 1)[-1]
    n = " ".join(w for w in n.replace("*", " ").split() if not any(ch.isdigit() for ch in w))
    return " ".join(w.lower() if w.lower() in PARTICULAS and i else w.capitalize() for i, w in enumerate(n.split()))


def responsaveis(lista):
    """Designações ativas de gestor e fiscais -> (linhas em ordem decrescente, alertas). Substituto na linha do titular."""
    if not isinstance(lista, list):
        raise ValueError("responsáveis fora do formato")
    tit, sub = {}, {}
    for r in lista:
        if not isinstance(r, dict) or str(r.get("situacao") or "").lower() != "ativo":
            continue
        pp = papel(r.get("funcao_id"))
        nome = nome_sem_cpf(r.get("usuario"))
        if not pp or not nome:
            continue
        item = {"nome": nome, "bi": str(r.get("portaria") or "").strip()[:80]}
        (sub if pp[2] else tit).setdefault(pp[:2], []).append(item)
    def bloco(chave, rotulo, falta):
        ts, ss = tit.get(chave, []), sub.get(chave, [])
        if ts:
            return [dict(x, papel=rotulo, subst=[s["nome"] for s in ss] if i == 0 else []) for i, x in enumerate(ts)]
        if ss:  # só substituto designado: a linha diz que falta o titular
            return [{"papel": rotulo, "nome": None, "falta": falta, "motivo": "sem titular",
                     "subst": [s["nome"] for s in ss], "bi": ss[0]["bi"]}]
        return []

    def vazio(rotulo, falta):
        return [{"papel": rotulo, "nome": None, "falta": falta, "motivo": "não cadastrado", "subst": [], "bi": ""}]

    # Linhas fixas (30/11/2026): gestor e fiscal técnico obrigatórios (vermelho); administrativo em cinza,
    # porque só pesa nos serviços com mão de obra dedicada. «Fiscal» sem tipo ocupa a linha do técnico.
    G, T, A, S, Q, F = ((1, "Gestor"), (2, "Fiscal técnico"), (3, "Fiscal administrativo"),
                        (4, "Fiscal setorial"), (5, "Fiscal requisitante"), (6, "Fiscal"))
    linhas = bloco(G, "Gestor", "red") or vazio("Gestor", "red")
    tec = bloco(T, "Fiscal técnico", "red")
    gen = bloco(F, "Fiscal (tipo não informado)", "red")
    linhas += (tec + gen) if tec else (gen or vazio("Fiscal técnico", "red"))
    linhas += bloco(A, "Fiscal administrativo", "grey") or vazio("Fiscal administrativo", "grey")
    linhas += bloco(S, "Fiscal setorial", "grey") + bloco(Q, "Fiscal requisitante", "grey")
    gest = [k for k in set(tit) | set(sub) if k[0] == 1]
    fisc = [k for k in set(tit) | set(sub) if k[0] > 1]
    if not tit and not sub:
        return linhas, ["Sem gestor nem fiscal cadastrado"]
    alertas = []
    if not gest:
        alertas.append("Sem gestor ativo")
    elif not any(k in tit for k in gest):
        alertas.append("Gestor só substituto, sem titular")
    if not fisc:
        alertas.append("Sem fiscal ativo")
    elif not any(k in tit for k in fisc):
        alertas.append("Fiscal só substituto, sem titular")
    return linhas, alertas


def com_boletim(lista, boletim):
    """Completa a leitura do cadastro com o titular que só está no boletim interno (config `designacoes_boletim`).
    -> (lista, funções completadas). Titular da mesma função no cadastro prevalece: o boletim nunca troca nome cadastrado."""
    def grupo(funcao):
        return {6: 2}.get(papel(funcao)[0], papel(funcao)[0])  # «Fiscal» sem tipo ocupa a linha do técnico
    tem = {grupo(x.get("funcao_id")) for x in lista if str(x.get("situacao") or "").lower() == "ativo"
           and papel(x.get("funcao_id")) and not papel(x.get("funcao_id"))[2] and nome_sem_cpf(x.get("usuario"))}
    novos = [x for x in boletim or [] if grupo(x["funcao_id"]) not in tem]
    return lista + [dict(x, situacao="Ativo") for x in novos], [x["funcao_id"].lower() for x in novos]


# ---------------------------------------------------------------- leitura das fontes de conferência
def ler_compras(ug160, ug167, hoje):
    """Contratos do Compras.gov.br da OMDS, pelo fim da vigência: a unidade 160 como gestora e as duas como origem.
    -> lista sem repetição. Resposta fora do formato, página faltando ou total que não fecha -> ValueError."""
    ini, fim = hoje.replace(year=hoje.year - ANOS_ATRAS, day=1), FIM_JANELA
    vistos, out = set(), []
    for campo, ug in (("codigoUnidadeGestora", ug160), ("codigoUnidadeGestoraOrigemContrato", ug160),
                      ("codigoUnidadeGestoraOrigemContrato", ug167)):
        pagina, paginas, lidos, total = 1, 1, 0, 0
        while pagina <= paginas:
            d = cap.http("%s?pagina=%d&tamanhoPagina=%d&codigoOrgao=%s&%s=%s&dataVigenciaFinalMin=%s&dataVigenciaFinalMax=%s"
                         % (COMPRAS, pagina, PAGINA, ORGAO, campo, ug, ini, fim), **REDE_COMPRAS)
            if not isinstance(d, dict) or not isinstance(d.get("resultado"), list):
                raise ValueError("resposta do Compras fora do formato")
            total, paginas = int(d.get("totalRegistros") or 0), int(d.get("totalPaginas") or 0)
            lidos += len(d["resultado"])
            for r in d["resultado"]:
                k = json.dumps(r, sort_keys=True)
                if k not in vistos:
                    vistos.add(k)
                    out.append(r)
            pagina += 1
        if lidos != total:
            raise ValueError("Compras informou %d registro(s) e entregou %d" % (total, lidos))
    return out


def _controle(numero, tipo):
    """'00394452000103-2-010552/2026' -> ('00394452000103', '2026', 10552); None se não for do tipo pedido."""
    m = re.fullmatch(r"(\d{14})-%d-(\d+)/(\d{4})" % tipo, str(numero or ""))
    return (m.group(1), m.group(3), int(m.group(2))) if m else None


def ler_termos(controle):
    """Termos (aditivos, apostilas, rescisões) do contrato no PNCP; [] quando não há."""
    k = _controle(controle, 2)
    d = cap.http("%s/pncp/v1/orgaos/%s/contratos/%s/%d/termos" % ((PNCP,) + k), **REDE_PNCP) if k else None
    return [t for t in d or [] if isinstance(t, dict)]


def ler_origem(controle, controle_compra):
    """Contrato novo: -> (data de assinatura, amparo legal) do PNCP, no formato que gof_vigencia lê."""
    k = _controle(controle, 2)
    c = cap.http("%s/pncp/v1/orgaos/%s/contratos/%s/%d" % ((PNCP,) + k), **REDE_PNCP) if k else None
    q = _controle(controle_compra or (c or {}).get("numeroControlePncpCompra"), 1)  # o Compras às vezes não traz a compra
    p = cap.http("%s/consulta/v1/orgaos/%s/compras/%s/%d" % ((PNCP,) + q), **REDE_PNCP) if q else None
    return (c or {}).get("dataAssinatura"), amparo_pncp(((p or {}).get("amparoLegal") or {}).get("nome"))


def amparo_pncp(nome):
    """'Lei 14.133/2021, Art. 75, IV, f' -> 'LEI 14.133/2021 - Artigo: 75 - Inciso: IV - Alinea: F'."""
    partes = [p.strip() for p in str(nome or "").split(",") if p.strip()]
    if not partes:
        return ""
    out = [partes[0].upper()]
    for p in partes[1:]:
        art = re.match(r"(?i)art\.?\s*(\d+)", p)
        if art:
            out.append("Artigo: " + art.group(1))
        elif re.fullmatch(r"[IVXLC]+", p):
            out.append("Inciso: " + p)
        elif re.fullmatch(r"(?i)(al[ií]nea\s+)?[\"'“]?[a-z][\"'”]?", p):
            out.append("Alinea: " + re.sub(r"(?i)al[ií]nea|\W", "", p).upper())
    return " - ".join(out)


# ---------------------------------------------------------------- regras
def br(iso):
    return "/".join(reversed(str(iso or "")[:10].split("-")))


def documento(ni):
    """Documento do Compras (só dígitos) no formato da página: CNPJ com pontuação; CPF fica para a máscara do config."""
    n = re.sub(r"\D", "", str(ni or ""))
    return "%s.%s.%s/%s-%s" % (n[:2], n[2:5], n[5:8], n[8:12], n[12:]) if len(n) == 14 else str(ni or "").strip()


def mesmo_documento(a, b):
    """Compara documentos já mascarados: na base o CPF está como ***.ddd.ddd-**."""
    return re.sub(r"\D", "", cfg.mascarar_cpf(documento(a))) == re.sub(r"\D", "", cfg.mascarar_cpf(documento(b)))


def chave(numero, doc):
    """Número e fornecedor (documento já mascarado): identifica o contrato entre fontes que não têm o mesmo id."""
    return str(numero), re.sub(r"\D", "", cfg.mascarar_cpf(documento(doc)))


def dia(v):
    try:
        return dt.date.fromisoformat(str(v or "")[:10])
    except ValueError:
        return None


def por_numero(linhas, ug160):
    """Linhas do Compras da própria OMDS, de despesa -> {número: [linhas]}. Outra gestora com origem nossa fica de fora."""
    out = {}
    for r in linhas:
        if isinstance(r, dict) and str(r.get("codigoUnidadeGestora")) == str(ug160) and r.get("receitaDespesa") == "D":
            out.setdefault(str(r.get("numeroContrato") or ""), []).append(r)
    return out


def melhor(linhas):
    """Entre as linhas repetidas do mesmo contrato (origem 160 e 167): a não excluída de prazo mais longo."""
    validas = [r for r in linhas if not r.get("contratoExcluido")]
    return max(validas, key=lambda r: (str(r.get("dataVigenciaFinal") or ""), str(r.get("dataHoraInclusao") or "")),
               default=None)


def prazo_do_termo(termos):
    """Termo do PNCP com o fim de vigência mais distante -> (fim, 'TA 00001/2026, de 23/12/2026') ou None."""
    ts = [t for t in termos if dia(t.get("dataVigenciaFim")) and t.get("tipoTermoContratoNome") in vig.TIPOS_TERMO]
    if not ts:
        return None
    # o primeiro termo que alcançou esse fim é o que prorrogou; apostila posterior só o repete
    fim = max(str(t["dataVigenciaFim"])[:10] for t in ts)
    t = min((t for t in ts if str(t["dataVigenciaFim"])[:10] == fim), key=lambda t: str(t.get("dataAssinatura") or ""))
    rot = "TA" if t["tipoTermoContratoNome"] == "Termo Aditivo" else "Apostila"
    return fim, "%s %s, de %s" % (rot, t.get("numeroTermoContrato") or "s/n", br(t.get("dataAssinatura")))


def rescisao(termos):
    return next((t for t in termos if "rescis" in str(t.get("tipoTermoContratoNome") or "").lower()), None)


def reais(v):
    return f"{v:,.2f}".replace(",", "#").replace(".", ",").replace("#", ".")


def artigo_do_amparo(texto):
    """'LEI 14.133/2021 - Artigo: 74 - Inciso: I' -> ' - Artigo: 74 - Inciso: I' (a página pública só traz a lei)."""
    m = re.search(r" - Artigo:.*", str(texto or ""))
    return m.group(0) if m else ""


def montar_registro(r, o, hoje, ctx, antes, artigo):
    """Registro da Transparência -> contrato publicado, já enquadrado."""
    pessoais, ug, n = ctx["pessoais"], str(o["ug160"]), r["numero"]
    if pessoais["favorecido"]:
        objeto = cfg.mascarar_cpf(" ".join(str(r.get("objeto") or "").split()), pessoais["cpf"])[:200]
    else:
        objeto = objeto_publico(r)
    c = {"numero": n, "tipo": r["tipo"], "objeto": objeto, "vigencia_inicio": r["vigencia_inicio"],
         "vigencia_fim": r["vigencia_fim"], "valor_global_teto": r["valor_global"], "situacao_api": r["situacao"],
         "id_api": r["id"], "ug_origem": r.get("ug_origem"), "processo": r.get("processo"), "fim_lido": r["vigencia_fim"],
         "controle_pncp": r["controle_pncp"], "notas": [], "marcas": [],
         "empenhos": [{"ug": e["ug"], "ne": e["ne"]} for e in r["empenhos"]
                      if re.fullmatch(r"\d{6}", str(e.get("ug"))) and re.fullmatch(r"\d{4}NE\d{6}", str(e.get("ne")))],
         "garantias": [g for g in r["garantias"] if g.get("fim")], "artigo": artigo}
    c["fornecedor"], c["documento"] = fornecedor(r, pessoais["cpf"])
    # do DOU e do PNCP: valem até a próxima leitura da mesma fonte; valor a conferir: até o cadastro mudar ou ser confirmado
    for k in ("trava", "trava_dou", "dou", "valor_dou", "valor_conferir", "valor_conferir_de", "valor_conferir_ano", "ne_maior_ano"):
        if (antes or {}).get(k):
            c[k] = antes[k]
    if n in ((ctx["tab"].get("sobreposicao_conferida") or {}).get(ug) or {}):
        c["sobreposicao_ok"] = True
    hist = r["historico"]
    c["indicios_valor"] = indicios_do_historico(hist, r["valor_global"])
    ult = [h for h in hist if h.get("valor_global")][-1:]
    if r["valor_global"] and ult and not c["indicios_valor"] and abs(ult[0]["valor_global"] - r["valor_global"]) > 0.01:
        c["notas"].append("O último registro do histórico traz valor global de R$ %s." % reais(ult[0]["valor_global"]))
    # a página data o termo de encerramento com o dia da consulta, e há assinatura digitada no futuro: não servem de referência
    ts = [h for h in hist if h.get("data_assinatura") and h["data_assinatura"] <= hoje.isoformat()
          and "encerramento" not in str(h.get("tipo") or "").lower()]
    t = max(ts, key=lambda h: h["data_assinatura"], default=None)
    c["termos"] = [" ".join(str(h.get(k) or "") for k in ("tipo", "numero")) for h in hist]  # para dizer se a mudança tem termo novo
    c["ultimo_termo"], c["ultimo_ato"] = (t["data_assinatura"], [t["tipo"], t["numero"]]) if t else (None, None)
    orig = next((h for h in hist if h["tipo"] == r["tipo"] and h["numero"] == n), None)
    api = dict(r, objeto=objeto, amparo_legal=str(r.get("amparo_legal") or "") + artigo,
               data_assinatura=(orig or {}).get("data_assinatura"))
    if r["vigencia_inicio"] and r["vigencia_fim"]:
        tab = ctx["tab"]
        c["vigencia"] = vig.enquadrar(api, hist, hoje, (tab.get("por_ug") or {}).get(ug, {}).get(n),
                                      (tab.get("conferir") or {}).get("%s:%s" % (ug, n)),
                                      (tab.get("regime_conferido") or {}).get(vig.chave_regime(ug, api)))
    if any("rescis" in str(h["tipo"]).lower() for h in hist):
        c["trava"] = {"fonte": "Transparência", "texto": "termo de rescisão no histórico, com situação ainda «Ativo»"}
    elif (c.get("trava") or {}).get("fonte") == "Transparência":
        c.pop("trava")
    return c


def recente(c, hoje):
    """Contrato com vigência iniciada há pouco e que entrou na lista nos últimos dias."""
    entrou, inicio = dia(c.get("entrou_em")), dia(c.get("vigencia_inicio"))
    return bool(entrou and inicio and (hoje - entrou).days <= DIAS_NOVO and (entrou - inicio).days <= 45)


def por_gestores(c, r, ctx, hoje):
    """Gestor e fiscais: leitura com situação (quando houver), a de 09/12 ou, no contrato novo, os nomes da página pública."""
    chave, lidos, guardado = str(c["id_api"]), ctx["resp"], ctx["guardado"]["contratos"]
    if lidos and chave in lidos["contratos"]:
        lista = [x for x in lidos["contratos"][chave] if not x.get("data_inicio") or str(x["data_inicio"])[:10] <= hoje.isoformat()]
        passadas = [x for x in lista if x.get("data_fim") and str(x["data_fim"])[:10] < hoje.isoformat()]
        atuais, do_boletim = com_boletim([x for x in lista if x not in passadas],
                                         (ctx["boletim"] or {"contratos": {}})["contratos"].get(chave))
        c["responsaveis"], c["alertas_resp"] = responsaveis(atuais)
        c["resp_data"] = lidos["lido_em"]
        if passadas:  # «Ativo» no cadastro com data de fim já passada: não conta como designação vigente
            c["resp_nota"] = "A conferir: designação com fim já vencido no cadastro: %s." % "; ".join(
                "%s (%s), até %s" % (nome_sem_cpf(x.get("usuario")), str(x.get("funcao_id")).lower(), br(x["data_fim"]))
                for x in passadas)
        if do_boletim:
            c["resp_nota"] = " ".join(filter(None, [c.get("resp_nota"), "Do boletim interno citado, sem titular dessa função no "
                                                    "Contratos.gov.br: %s." % " e ".join(do_boletim)]))
        return
    pagina = [x for x in (r or {}).get("responsaveis") or [] if papel(x.get("funcao_id"))]
    if chave in guardado:
        g = guardado[chave]
        c["responsaveis"], c["alertas_resp"], c["resp_data"] = g["responsaveis"], g["alertas_resp"], ctx["guardado"]["lido_em"]
        if c["alertas_resp"] and pagina:
            vistos = {n for x in g["responsaveis"] for n in [x.get("nome")] + list(x.get("subst") or []) if n}
            extra = ["%s (%s)" % (nome_sem_cpf(x["usuario"]), str(x["funcao_id"]).lower()) for x in pagina
                     if nome_sem_cpf(x["usuario"]) and nome_sem_cpf(x["usuario"]) not in vistos]
            if extra:
                c["resp_nota"] = ("A página pública lista também %s, sem dizer se a designação está ativa."
                                  % ", ".join(dict.fromkeys(extra)))
    elif r is not None:
        c["responsaveis"], c["alertas_resp"] = responsaveis([dict(x, situacao="Ativo") for x in pagina])
        c["resp_data"] = hoje.isoformat()
        if pagina:
            c["resp_nota"] = "Nomes da página pública, que não diz quais designações estão ativas."
    else:
        c["resp_nota"] = "ainda sem leitura pública para este contrato"


def valor_compras(linha):
    """Valor global do Compras; nulo ou ilegível -> None (nulo não é zero)."""
    try:
        return round(float(linha["valorGlobal"]), 2)
    except (KeyError, TypeError, ValueError):
        return None


def do_fornecedor(linhas, c):
    return [x for x in linhas if mesmo_documento(x.get("niFornecedor"), c.get("documento"))]


def conferir(c, linhas, termos, hoje):
    """Contrato lido na Transparência contra o Compras (`linhas` do mesmo número; None = não lido) e o PNCP."""
    fim = c["vigencia_fim"]
    maiores = []
    if linhas is not None:
        do_forn = do_fornecedor(linhas, c)
        x = melhor(do_forn)
        if do_forn and x is None:
            c["notas"].append("Registro excluído no Compras.gov.br; a página pública mantém o contrato ativo.")
        elif x is None:
            c["notas"].append("Não localizado no Compras.gov.br%s." % (" com este fornecedor" if linhas else ""))
        else:
            cf, valor = str(x.get("dataVigenciaFinal") or "")[:10], valor_compras(x)
            if fim and dia(cf) and cf > fim:
                maiores.append(("o Compras.gov.br", cf, ""))
            elif fim and dia(cf) and cf < fim:
                c["notas"].append("O Compras.gov.br ainda registra fim em %s." % br(cf))
            if valor is not None and abs(valor - c["valor_global_teto"]) > 0.01:
                c["notas"].append("O Compras.gov.br registra valor global de R$ %s." % reais(valor))
    t = prazo_do_termo(termos or [])
    if fim and t and t[0] > fim:
        maiores.append(("o PNCP", t[0], " (%s)" % t[1]))
    for fonte, f, ato in maiores:
        c["notas"].append("Prazo a conferir: %s registra fim em %s%s." % (fonte, br(f), ato))
    if maiores:
        c["marcas"].append(["prazo a conferir", "orange"])
    travar(c, termos)


def travar(c, termos):
    """Rescisão registrada no PNCP fica guardada: a falha do PNCP no dia seguinte não devolve o contrato aos vigentes."""
    if termos is None:
        return
    x = rescisao(termos)
    if x:
        c["trava"] = {"fonte": "PNCP", "texto": "termo de rescisão de %s no PNCP" % br(x.get("dataAssinatura"))}
    elif (c.get("trava") or {}).get("fonte") == "PNCP":
        c.pop("trava")


def sustentar(c, linhas, termos, coleta):
    """Sem a Transparência: última leitura boa atualizada pelo Compras e pelo PNCP. Só aceita prazo MAIOR."""
    c = dict(c, notas=[], marcas=[], situacao_api=None)  # sem a página pública, a situação de hoje não é conhecida
    c.setdefault("fim_lido", c.get("vigencia_fim"))
    fim, opcoes = c.get("vigencia_fim"), []
    x = melhor(do_fornecedor(linhas or [], c))
    if x is not None:
        cf, valor = str(x.get("dataVigenciaFinal") or "")[:10], valor_compras(x)
        if dia(cf):
            opcoes.append((cf, 0, "Compras.gov.br", "prazo do Compras.gov.br, sem o número do termo"))
        if valor is not None and abs(valor - c["valor_global_teto"]) > 0.01:
            c["notas"].append("O Compras.gov.br registra valor global de R$ %s; mantido o lido em %s." % (reais(valor), br(coleta)))
    t = prazo_do_termo(termos or [])
    if t:
        opcoes.append((t[0], 1, "PNCP", t[1]))
    if fim and opcoes and max(opcoes)[0] > fim:
        novo, _, fonte, ato = max(opcoes)
        c["vigencia_fim"] = novo
        c["prazo_nota"] = "Prazo atualizado pelo %s: de %s para %s." % (fonte, br(c["fim_lido"]), br(novo))
        if c.get("vigencia"):
            c["vigencia"] = dict(c["vigencia"], termo=ato)
    if c.get("prazo_nota"):
        c["notas"].insert(0, c["prazo_nota"])
        c["marcas"].append(["prazo atualizado", ""])
    travar(c, termos)
    return c


def do_compras(x):
    """Contrato que só o Compras traz (sem a Transparência) -> registro no mesmo formato, com o que ele informa."""
    compra = str(x.get("idCompra") or "")
    valor = valor_compras(x)
    return {"id": None, "numero": x.get("numeroContrato"), "tipo": x.get("nomeTipo"), "objeto": x.get("objeto"),
            "situacao": None, "categoria": x.get("nomeCategoria"), "modalidade": x.get("nomeModalidadeCompra"),
            "licitacao_numero": "%s/%s" % (compra[-9:-4], compra[-4:]) if len(compra) >= 9 else "", "amparo_legal": "",
            "fornecedor": {"nome": x.get("nomeRazaoSocialFornecedor"), "cnpj_cpf_idgener": documento(x.get("niFornecedor"))},
            "vigencia_inicio": (dia(x.get("dataVigenciaInicial")) or "") and str(x["dataVigenciaInicial"])[:10],
            "vigencia_fim": (dia(x.get("dataVigenciaFinal")) or "") and str(x["dataVigenciaFinal"])[:10],
            "valor_global": valor if valor is not None else 0.0,
            "ilegivel": "" if valor is not None else "valor não informado no Compras.gov.br", "controle_pncp": x.get("numeroControlePncpContrato"),
            "historico": [], "garantias": [], "empenhos": [], "responsaveis": []}


def valores_tg(raiz=None):
    """{NE: valor} do Tesouro Gerencial: empenhos do exercício (último extrato) e restos a pagar inscritos."""
    pasta, out = _Path(raiz or RAIZ / "dados"), {}
    try:
        for x in json.loads((pasta / "encerramento" / "rp_por_ano.json").read_text(encoding="utf-8"))["por_ne"]:
            out[x["ne"]] = out.get(x["ne"], 0.0) + float(x["inscrito"])
    except ERROS as e:
        print("CONTRATOS: restos a pagar do TG não lidos (%s)" % type(e).__name__)
    try:
        ext = json.loads((pasta / "execucao" / "ultimo.json").read_text(encoding="utf-8"))
        out.update({x["documento"]: float(x["valor"]) for x in ext["ne"]})
    except ERROS as e:
        print("CONTRATOS: extrato do TG não lido (%s)" % type(e).__name__)
    return out


def indicios_do_historico(hist, valor):
    """Valor global que o próprio histórico desmente. Casos que motivaram (24/12/2026, AGSP): aditivo de acréscimo gravado com
    o valor do acréscimo no lugar do global, e global menor que o acréscimo declarado no termo."""
    termos = [h for h in hist if h.get("valor_global")]
    out = []
    if len(termos) > 1 and termos[-1]["valor_global"] < 0.5 * termos[-2]["valor_global"]:
        out.append("no histórico, o valor global caiu de R$ %s para R$ %s no último termo" % (
            reais(termos[-2]["valor_global"]), reais(termos[-1]["valor_global"])))
    maior = max((h.get("acrescimo") or 0 for h in hist), default=0)
    if valor is not None and maior > valor:
        out.append("um aditivo declara acréscimo de R$ %s, maior que o valor global" % reais(maior))
    return out


def conferir_valor(c, tg, hoje):
    """Valor do cadastro contra o que não o copia: extrato do DOU, NE do Tesouro Gerencial, preço do item e histórico. O caso que
    motivou a regra (24/12/2026): R$ 844.020.000,00 no cadastro e no PNCP, R$ 844.020,00 no DOU e na NE. Divergiu -> «valor a
    conferir», fora do teto, e assim fica se a prova faltar no dia seguinte (a NE sai do TG na virada do exercício): só sai
    quando o cadastro muda, quando o DOU ou a NE repete o valor (o DOU só com as NE à vista, se a prova veio delas), ou com
    registro em `valor_conferido` da tabela de naturezas (aplicar_valor).

    A NE pode ser parcial, e NE de 10% do valor é comum: acusa casas decimais exatas a partir de 100 vezes, ou empenhos de um
    só ano que passem do valor global em mais de um quarto. Diferença menor para cima vira nota."""
    v, provas = c["valor_global_teto"], list(c.get("indicios_valor") or [])
    antes, de, ano_antes = (c.pop(k, None) for k in ("valor_conferir", "valor_conferir_de", "valor_conferir_ano"))
    d = c.get("valor_dou")
    if d and (c.get("ultimo_termo") or "") > (d.get("data") or ""):
        d = None  # termo posterior ao extrato pode ter mudado o valor
    if d and round(d["valor"] * 100) != round(v * 100):
        provas.insert(0, "%s traz R$ %s" % (d["texto"][0].upper() + d["texto"][1:], reais(d["valor"])))
    por_ano = {}
    for e in c.get("empenhos") or []:
        x = tg.get("%s00001%s" % (e["ug"], e["ne"])) or 0
        if x > 0:
            por_ano.setdefault(e["ne"][:4], []).append(x)
    nes = [x for xs in por_ano.values() for x in xs]
    soma, igual = sum(nes), any(round(x * 100) == round(v * 100) for x in [sum(nes), *nes, *map(sum, por_ano.values())] if x)
    c["valor_provado"] = "DOU" if d and round(d["valor"] * 100) == round(v * 100) else "NE" if igual else "NE parcial" if nes else None
    ano, maior = max(((a, sum(xs)) for a, xs in por_ano.items()), key=lambda z: z[1], default=(None, 0))
    if maior > 0:
        c["ne_maior_ano"] = [ano, round(maior, 2)]
    if soma > 0 and any(abs(v / soma / z - 1) < 0.001 for z in (100, 1000, 10000, 0.1, 0.01, 0.001)):
        provas.append("as NE vinculadas somam R$ %s no Tesouro Gerencial" % reais(soma))
        c["valor_conferir_ano"] = ano
    elif maior > 1.25 * v:
        provas.append("as NE de %s vinculadas somam R$ %s no Tesouro Gerencial, mais que o valor global" % (ano, reais(maior)))
        c["valor_conferir_ano"] = ano
    elif maior > 1.02 * v:
        c["notas"] = [x for x in c.get("notas") or [] if not x.startswith("As NE de ")] + [
            "As NE de %s vinculadas somam R$ %s, acima do valor global." % (ano, reais(maior))]
    if provas:
        c["valor_conferir"] = "Valor a conferir, fora do teto: o cadastro traz R$ %s; %s." % (reais(v), "; ".join(provas))
        c["valor_conferir_de"] = v
    # o DOU igual não apaga prova que veio das NE de um ano enquanto elas não forem relidas: o extrato nasce do mesmo cadastro
    elif antes and de == v and not (igual or (c["valor_provado"] == "DOU" and (not ano_antes or ano_antes in por_ano))):
        c["valor_conferir"], c["valor_conferir_de"] = antes, v
        if ano_antes:
            c["valor_conferir_ano"] = ano_antes


def do_cadastro(c):
    """Desfaz o que a conferência pôs no contrato: as regras e a comparação do dia partem sempre do valor do cadastro."""
    c = dict(c)
    if "valor_cadastro" in c:
        c["valor_global_teto"] = c.pop("valor_cadastro")
    for k in ("valor_base", "conferido", "prazo_texto", "ne_acima"):
        c.pop(k, None)
    return c


def conferencia(tab, campo, ug, c):
    """Registro da tabela de naturezas para este contrato -> (registro, o que mudou no cadastro desde então); (None, "") sem ele."""
    x = ((tab.get(campo) or {}).get(str(ug)) or {}).get(c["numero"])
    if not x or x["id"] != c.get("id_api"):  # o número pode repetir entre instrumentos
        return None, ""
    mudou = []
    if "cadastro" in x and abs(x["cadastro"] - c["valor_global_teto"]) > 0.01:
        mudou.append("o valor, de R$ %s para R$ %s" % (reais(x["cadastro"]), reais(c["valor_global_teto"])))
    fim = c.get("vigencia_fim") or None  # sem a página pública, o Compras e o PNCP podem ter trazido prazo maior
    if fim != x["fim"]:
        mudou.append("o fim do prazo, de %s para %s" % tuple(br(f) if f else "indeterminado" for f in (x["fim"], fim)))
    if (c.get("ultimo_termo") or "") != x["termo"]:
        mudou.append("o último termo, agora de %s" % (br(c.get("ultimo_termo")) or "data não informada"))
    return x, "; ".join(mudou)


def aplicar_valor(c, ug, tab):
    """Valor provado no contrato assinado (tabela `valor_conferido`) no lugar do valor do cadastro, que continua escrito no
    cartão. Vale só enquanto o cadastro for o que foi conferido: mudou o valor, o prazo ou o termo, ou saiu no DOU extrato
    posterior com outro valor -> volta a «valor a conferir», com o valor novo à vista. Empenho acima do valor provado não o
    desmente, mas é avisado. `valor` nulo: sem prova, fora do teto."""
    x, mudou = conferencia(tab, "valor_conferido", ug, c)
    if not x:
        return
    v, provado, d = c["valor_global_teto"], x["valor"], c.get("valor_dou") or {}
    novo_dou = d.get("data", "") > x["em"] and (provado is None or abs(d["valor"] - provado) > 0.01)
    if novo_dou:
        mudou = "; ".join(filter(None, [mudou, "%s traz R$ %s" % (d["texto"], reais(d["valor"]))]))
    if mudou and (provado is None or abs(v - provado) > 0.01 or novo_dou):
        c.setdefault("valor_conferir", "Valor a conferir, fora do teto: o cadastro traz R$ %s." % reais(v))
        c["conferido"].append("Mudou depois da conferência de %s: %s. Conferir de novo%s." % (
            br(x["em"]), mudou, "" if provado is None else "; o valor provado até então era de R$ %s" % reais(provado)))
        return
    for k in ("valor_conferir", "valor_conferir_de", "valor_conferir_ano"):
        c.pop(k, None)
    if provado is None:
        c["valor_conferir"] = "Valor fora do teto: o cadastro traz R$ %s; %s" % (reais(v), x["texto"])
        return
    igual = abs(v - provado) <= 0.01
    if not igual:
        c["valor_cadastro"], c["valor_global_teto"] = v, provado
    if x.get("base"):
        c["valor_base"] = x["base"]
    c["conferido"].append("Valor conferido em %s: %s%s" % (
        br(x["em"]), "" if igual else "o cadastro traz R$ %s; " % reais(v), x["texto"]))
    ano, maior = c.get("ne_maior_ano") or (None, 0)
    if maior > 1.02 * provado:
        c["ne_acima"] = True
        c["notas"] = [n for n in c.get("notas") or [] if not n.startswith("As NE de ")]
        c["conferido"].append("As NE de %s vinculadas somam R$ %s, acima do valor conferido." % (ano, reais(maior)))


def recontar_contrato(c, hoje):
    """Dias, faixa e enquadramento contados de hoje; prazo indeterminado fica sem dias."""
    fim = dia(c.get("vigencia_fim"))
    c["dias_para_vencer"] = (fim - hoje).days if fim else None
    c["faixa"] = faixa(c["dias_para_vencer"]) if fim else "prazo indeterminado"
    if fim and c.get("vigencia"):
        c["vigencia"] = vig.atualizar(c["vigencia"], fim, hoje)
    return c


def ano_ne(c):
    return max((e["ne"][:4] for e in c.get("empenhos") or []), default="")


def sobrepostos(vigentes):
    """Dois serviços contínuos do mesmo fornecedor com períodos em comum: um pode ter substituído o outro, e somar os dois contaria
    o mesmo serviço duas vezes (água e esgoto do AGSP, 24/12/2026). Conta o que tem o empenho de ano mais recente; no empate, o
    mais antigo. -> [(o que sai, o que fica)]"""
    def corrente(x):
        return str((x.get("vigencia") or {}).get("natureza") or "").startswith(("serviço contínuo", "serviço público em monopólio"))
    cs = sorted((c for c in vigentes if corrente(c) and c.get("documento") and not c.get("sobreposicao_ok")),
                key=lambda c: c.get("vigencia_inicio") or "")
    saem = {}
    for i, a in enumerate(cs):
        for b in cs[i + 1:]:
            if a["documento"] == b["documento"] and (b.get("vigencia_inicio") or "") < (a.get("vigencia_fim") or "") \
                    and id(a) not in saem and id(b) not in saem:
                sai, fica = (a, b) if ano_ne(b) > ano_ne(a) else (b, a)
                saem[id(sai)] = sai, fica
    def final(c):
        return final(saem[id(c)][1]) if id(c) in saem else c
    return [(sai, final(fica)) for sai, fica in saem.values()]


def precos_fora(regs):
    """{id: aviso} do contrato cujo item tem preço unitário 10, 100 ou 1000 vezes o dos outros contratos do mesmo fornecedor na
    mesma licitação. Caso que motivou (24/12/2026): R$ 7,96 num contrato do AGSP e R$ 0,796 nos demais, com o total mil vezes
    maior. O preço tem de se repetir em pelo menos dois outros contratos para servir de referência."""
    grupos, out = {}, {}
    for r in regs:
        for i in r.get("itens") or []:
            if i["unitario"]:
                k = r["fornecedor"]["cnpj_cpf_idgener"], r["licitacao_numero"], r["modalidade"], i["item"]
                grupos.setdefault(k, {}).setdefault(i["unitario"], set()).add(r["id"])
    for precos in grupos.values():
        for u, ids in precos.items():
            ref = [(w, n) for w, n in ((w, len(outros - ids)) for w, outros in precos.items()) if n >= 2
                   and any(abs(u / w / z - 1) < 0.001 for z in (10, 100, 1000, 0.1, 0.01, 0.001))]
            if len(ids) == 1 and ref:
                w, n = max(ref, key=lambda x: x[1])
                out[next(iter(ids))] = ("o item tem preço unitário de R$ %s, e em %d outros contratos do mesmo fornecedor na mesma "
                                        "licitação ele é de R$ %s" % (unitario(u), n, unitario(w)))
    return out


def unitario(v):
    """7.96 -> '7,96'; 0.796 -> '0,796'."""
    return (("%.4f" % v).rstrip("0").rstrip(".") if round(v, 2) != v else "%.2f" % v).replace(".", ",")


def fechar(ident, contratos, fora, hoje, pessoais, dou=None, tg=None):
    """Entrada da OMDS com as contagens. Vai para «a conferir», sem baixa: prazo vencido ou indeterminado, rescisão, e
    contrato que saiu da lista pública sem a ficha responder. A tabela `situacao_conferida` diz o que o contrato assinado
    prova: em vigor (volta às contagens, sem dias a vencer quando o prazo não tem data) ou o motivo certo de ficar fora.
    `dou`: None = desligado; False = recontagem, não mexe no DOU."""
    tab = vig.tabela()
    contratos, sem_contrato = gof_dou.conferir(ident["ug"], [do_cadastro(c) for c in contratos], fora, dou, hoje)
    vigentes, a_conferir, provados = [], [], set()
    for c in contratos:
        recontar_contrato(c, hoje)
        c.pop("motivo", None)
        mud.avisar(c, hoje)
        if dou is not False:
            conferir_valor(c, tg or {}, hoje)
        c["conferido"] = []
        aplicar_valor(c, ident["ug"], tab)
        s, mudou = conferencia(tab, "situacao_conferida", ident["ug"], c)
        if s and (mudou or hoje.isoformat() > s.get("ate", "9999")):
            c["conferido"].append("Situação a conferir de novo: a leitura de %s %s." % (
                br(s["em"]), "não vale mais, porque mudou no cadastro %s" % mudou if mudou else "valia até %s" % br(s["ate"])))
            s = None
        if c.get("trava"):
            c["motivo"] = c["trava"]["texto"]
        elif c.get("saiu") or c.get("ilegivel"):
            c["motivo"] = c.get("saiu") or c["ilegivel"]
        elif s and not s["em_vigor"]:
            c["motivo"] = "%s (conferido em %s)" % (s["texto"], br(s["em"]))
        elif s and (s.get("prazo") or c["dias_para_vencer"] is not None and c["dias_para_vencer"] >= 0):
            provados.add(id(c))
            c["conferido"].append("Em vigor, conferido em %s: %s" % (br(s["em"]), s["texto"]))
            if s.get("prazo"):  # sem data de fim que valha: não entra nos vencimentos
                c["prazo_texto"], c["dias_para_vencer"], c["faixa"] = s["prazo"], None, s["prazo"]
        elif c["dias_para_vencer"] is None:
            c["motivo"] = "prazo indeterminado no cadastro (só admitido em serviço público em monopólio)"
        elif c["dias_para_vencer"] < 0:
            c["motivo"] = ("prazo vencido em %s e situação ainda «Ativo», sem prorrogação localizada" if c.get("situacao_api")
                           else "prazo vencido em %s, sem prorrogação nem encerramento localizados") % br(c["vigencia_fim"])
        (a_conferir if c.get("motivo") else vigentes).append(c)
    for c, fica in sobrepostos([c for c in vigentes if id(c) not in provados]):
        c["motivo"] = ("possível sobreposição com o contrato %s, do mesmo fornecedor: os dois constam «Ativo» para serviço contínuo; "
                       "só %s entra nas contagens%s" % (
                           fica["numero"], "o que tem empenho mais recente" if ano_ne(fica) > ano_ne(c) else "o mais antigo",
                           ", e o valor dele também está a conferir, fora do teto" if fica.get("valor_conferir") else ""))
    a_conferir += [c for c in vigentes if c.get("motivo")]
    vigentes = [c for c in vigentes if not c.get("motivo")]
    for c in vigentes + a_conferir:
        if not c["conferido"]:
            c.pop("conferido")
        if not pessoais["favorecido"]:
            for k in ("fornecedor", "documento", "responsaveis", "alertas_resp", "resp_data", "resp_nota", "ultimo_bom"):
                c.pop(k, None)
            if c.get("mudancas"):  # o aviso escrito traz o nome: refeito sem ele
                c["mudancas"] = [m for m in c["mudancas"] if m["campo"] not in mud.PESSOAIS]
                mud.avisar(c, hoje)

    def ordem(c):
        return c.get("vigencia_fim") or "9999", c["numero"] or "", c.get("id_api") or 0
    cs = sorted(vigentes, key=ordem)
    dias = [c["dias_para_vencer"] for c in cs if c["dias_para_vencer"] is not None]
    velhas = [c["resp_data"] for c in cs if dia(c.get("resp_data")) and (hoje - dia(c["resp_data"])).days > IDADE_RESPONSAVEIS]
    return dict(ident, indisponivel=False, contratos=cs, a_conferir=sorted(a_conferir, key=ordem),
                fora=sorted(fora, key=lambda x: x["numero"]), dou_sem_contrato=sem_contrato, quantidade=len(cs),
                teto_total=round(sum(c["valor_global_teto"] for c in cs if not c.get("valor_conferir")), 2),
                valor_a_conferir=sum(bool(c.get("valor_conferir")) for c in cs),
                vencem_90=sum(d <= 90 for d in dias),
                vencem_180=sum(d <= 180 for d in dias),
                vencem_365=sum(d <= 365 for d in dias),
                resp_data=min((c["resp_data"] for c in cs if c.get("resp_data")), default=None),
                resp_antiga={"quantidade": len(velhas), "de": min(velhas)} if velhas else None,
                mudaram=sum(bool(c.get("mudancas")) for c in vigentes + a_conferir),
                no_limite=sum(bool((c.get("vigencia") or {}).get("acao")) for c in cs))


class Pncp:
    """Consultas ao PNCP com prazo total: ele é lento, e a montagem não pode esperar por ele."""

    def __init__(self, termos=ler_termos, origem=ler_origem, segundos=TEMPO_TERMOS):
        self.termos, self.origem, self.fim, self.falhas = termos, origem, time.monotonic() + segundos, 0

    def _um(self, f, args):
        if time.monotonic() > self.fim:
            return None
        try:
            return f(*args)
        except (RuntimeError, OSError, ValueError, TypeError, AttributeError):
            return None

    def varios(self, f, pedidos):
        """{chave: argumentos} -> {chave: resposta}; a que falhou não entra e conta em `falhas`."""
        with ThreadPoolExecutor(4) as ex:
            rs = dict(zip(pedidos, ex.map(lambda a: self._um(f, a), pedidos.values()), strict=True))
        self.falhas += sum(r is None for r in rs.values())
        return {k: r for k, r in rs.items() if r is not None}


class Fontes:
    """As quatro leituras de uma montagem. Cada uma pode falhar sozinha; os testes trocam o que precisam."""

    def __init__(self, lista=None, ficha=None, compras=None, pncp=None, inicio=None, outra_via=None):
        t, self.inicio = transp.Transparencia, time.monotonic() if inicio is None else inicio
        ate = self.inicio + TEMPO_PAGINA
        self.lista = lista or (lambda ug: t(ate=ate).lista(ug))
        self.ficha = ficha or (lambda id_: t(limite=30, tentativas=2, ate=ate).ficha(id_))
        self.compras = compras or ler_compras
        self.outra_via = outra_via or (lambda: None)  # chamada antes de reler o que a rede não deixou ler
        self.pncp = pncp or (lambda: Pncp(segundos=min(TEMPO_TERMOS, self.inicio + TEMPO_PNCP - time.monotonic())))

    def ha_tempo(self, folga=0):
        return time.monotonic() + max(folga, ESPERA_REPESCAGEM) < self.inicio + TEMPO_PAGINA


# ---------------------------------------------------------------- carteira de cada OMDS
def nao_bate(f, c):
    """A ficha lida é do contrato procurado? -> '' ou o que não bate. Número ou fornecedor corrigido no cadastro é aceito quando o
    processo e o início da vigência são os mesmos."""
    difere = ["o número %s" % f["numero"]] if f["numero"] != c["numero"] else []
    if c.get("documento") and not mesmo_documento(f["fornecedor"]["cnpj_cpf_idgener"], c["documento"]):
        difere.append("outro fornecedor")
    if len(difere) == 1 and f.get("processo") and (f["processo"], f["vigencia_inicio"]) == (c.get("processo"), c.get("vigencia_inicio")):
        return ""
    return " e ".join(difere)


def saidos(o, regs, antes, fontes, hoje):
    """Quem estava na carteira e não está mais na lista pública. -> (registros ainda ativos, sem resposta, encerrados)."""
    na_lista, pares = {r["id"] for r in regs}, {chave(r["numero"], fornecedor(r, "mascarado")[1]) for r in regs}
    ids, trocadas = {c["id_api"]: c for c in antes if c.get("id_api") and c["id_api"] not in na_lista}, {}
    recusas = []

    def um(id_):
        if recusas:  # o site recusou uma ficha: não se insiste com as outras
            return None
        try:
            f = fontes.ficha(id_)
            trocadas[id_] = nao_bate(f, ids[id_])
            return None if trocadas[id_] else f
        except transp.Recusada as e:
            recusas.append(e)
            print("CONTRATOS: %s: ficha recusada pelo site; as demais não foram pedidas" % o["rotulo"])
        except ERROS:
            pass
        return None

    def ler(quais):
        with ThreadPoolExecutor(3) as ex:
            return dict(zip(quais, ex.map(um, quais), strict=True))
    # lista que encolheu demais só vale se as fichas explicarem as saídas; amostra primeiro, para não esperar por um site fora do ar
    muitos, ordem = len(ids) > SAIDOS_MAXIMO * len([c for c in antes if c.get("id_api")]), list(ids)
    fichas = ler(ordem[:6])
    if not (muitos and not any(fichas.values())):
        fichas.update(ler(ordem[6:]))
    if muitos and sum(fichas.get(i) is None for i in ordem) > SAIDOS_MAXIMO * len(ordem):
        if recusas:
            raise recusas[0]
        raise ValueError("lista pública sem %d dos %d contratos da leitura anterior, e as fichas não explicam" % (len(ids), len(antes)))
    ativos, mudos, fora = [], [], []
    for c in antes:  # entrou pelo Compras, sem o id do cadastro: tem de aparecer na lista, com o mesmo número e fornecedor
        if not c.get("id_api") and chave(c["numero"], c.get("documento")) not in pares:
            mudos.append(dict(c, saiu="lido no Compras.gov.br e não localizado na página pública"))
    for id_, c in ids.items():
        f = fichas.get(id_)
        if trocadas.get(id_):
            mudos.append(dict(c, saiu="saiu da lista pública, e a ficha lida em %s não é a deste contrato: traz %s" % (br(hoje.isoformat()), trocadas[id_])))
        elif f is None:
            mudos.append(dict(c, saiu="saiu da lista pública e a ficha não respondeu na leitura de %s" % br(hoje.isoformat())))
        elif f["situacao"] == "Ativo" and f["ug"] == str(o["ug160"]):
            ativos.append(f)
        else:
            resc = next((h["data_assinatura"] for h in f["historico"] if "rescis" in str(h["tipo"]).lower()), None)
            prova = "transferido para a UG %s" % f["ug"] if f["ug"] != str(o["ug160"]) else (
                "situação «%s» na ficha pública%s" % (f["situacao"], ", com rescisão de %s" % br(resc) if resc else ""))
            fora.append({"numero": c["numero"], "id_api": id_, "prova": prova, "visto_em": hoje.isoformat()})
    if not regs and (ativos or mudos):
        raise ValueError("lista pública sem nenhum contrato, e as fichas não provam que todos saíram")
    return ativos, mudos, fora


def sem_leitura(r, antes, o, hoje, ctx, artigo):
    """Contrato com valor ou prazo ilegível na página: fica em «a conferir», com a última leitura boa quando ela existe."""
    if antes:
        return dict({k: v for k, v in antes.items() if k != "saiu"}, situacao_api=r["situacao"], notas=[], marcas=[], ilegivel="%s ilegível na página pública; valem os dados "
                    "da leitura anterior" % r["ilegivel"])
    c = montar_registro(dict(r, valor_global=r["valor_global"] or 0.0), o, hoje, ctx, None, artigo)
    c["ilegivel"], c["sem_base"] = "%s ilegível na página pública" % r["ilegivel"], True
    por_gestores(c, r, ctx, hoje)
    return c


def em_vigor_no_compras(o, compras, hoje):
    return any(not x.get("contratoExcluido") and str(x.get("dataVigenciaFinal") or "")[:10] >= hoje.isoformat()
               for xs in por_numero(compras or [], o["ug160"]).values() for x in xs)


def so_no_compras(entrada, compras, tab, hoje):
    """Contratos em vigor pelo Compras.gov.br que a lista pública não traz: ela só mostra os ativos, e a baixa pode não ter
    chegado ao Compras. Aviso, sem contar. Baixa já conferida na ficha: `fora_conferido` da tabela de naturezas."""
    nossos = {chave(c["numero"], c.get("documento")) for c in entrada["contratos"] + entrada["a_conferir"]}
    baixados = {x["numero"] for x in entrada["fora"]} | set((tab.get("fora_conferido") or {}).get(str(entrada["ug"])) or {})
    out = []
    for n, xs in sorted(por_numero(compras, entrada["ug"]).items()):
        for x in {chave(n, y.get("niFornecedor")): y for y in xs if not y.get("contratoExcluido")}.values():
            fim = str(x.get("dataVigenciaFinal") or "")[:10]
            if dia(fim) and fim >= hoje.isoformat() and n not in baixados \
                    and chave(n, x.get("niFornecedor")) not in nossos and (n, "") not in nossos:
                out.append({"numero": n, "fim": fim})
    return out


def avisos_em_vigor(entrada, hoje):
    """Sem o Compras: ficam os avisos da última leitura dele, até o fim de cada contrato."""
    return [x for x in entrada.get("so_no_compras") or [] if x["fim"] >= hoje.isoformat()]


def termos_de(contratos, pncp, hoje, janela):
    """Termos do PNCP de quem venceu, está para vencer ou tem rescisão guardada de lá -> {posição: termos}."""
    limite = (hoje + dt.timedelta(days=janela)).isoformat()
    return pncp.varios(pncp.termos, {i: (c["controle_pncp"],) for i, c in enumerate(contratos)
                                     if _controle(c.get("controle_pncp"), 2) and c.get("vigencia_fim")
                                     and (c["vigencia_fim"] <= limite or (c.get("trava") or {}).get("fonte") == "PNCP")})


def pela_transparencia(o, regs, anterior, compras, fontes, ctx, hoje):
    """Caminho principal: a lista pública manda; as outras fontes conferem. -> (contratos, fora)."""
    antes = (anterior.get("contratos") or []) + (anterior.get("a_conferir") or [])
    regs = [r for r in regs if r["receita_despesa"] == "Despesa"]
    if not regs and (not anterior or em_vigor_no_compras(o, compras, hoje)):
        raise ValueError("lista pública sem nenhum contrato de despesa")
    ativos, mudos, fora = saidos(o, regs, antes, fontes, hoje)
    regs = regs + ativos
    por_id = {c["id_api"]: c for c in antes if c.get("id_api")}
    sem_id = {chave(c["numero"], c.get("documento")): c for c in antes if not c.get("id_api")}
    for r in regs:  # o mesmo contrato, que tinha entrado pelo Compras
        x = sem_id.get(chave(r["numero"], fornecedor(r, "mascarado")[1]))
        if x and r["id"] not in por_id:
            por_id[r["id"]] = x
    guardado, pncp = ctx["guardado"]["contratos"], fontes.pncp()
    artigos = {r["id"]: (guardado.get(str(r["id"])) or {}).get("artigo") or (por_id.get(r["id"]) or {}).get("artigo") or ""
               for r in regs}
    # artigo do amparo: a página só traz a lei; o de contrato novo vem da compra no PNCP e fica guardado
    sem = [r for r in regs if not artigos[r["id"]] and str(r["id"]) not in guardado and _controle(r["controle_pncp"], 2)]
    for id_, (_, amparo) in pncp.varios(pncp.origem, {r["id"]: (r["controle_pncp"], None) for r in sem}).items():
        artigos[id_] = artigo_do_amparo(amparo)
    contratos, fora_do_preco = [], precos_fora(regs)
    for r in regs:
        if r.get("ilegivel"):
            contratos.append(sem_leitura(r, por_id.get(r["id"]), o, hoje, ctx, artigos[r["id"]]))
            continue
        c = montar_registro(r, o, hoje, ctx, por_id.get(r["id"]), artigos[r["id"]])
        c["entrou_em"] = (por_id.get(r["id"]) or {}).get("entrou_em") or (
            hoje.isoformat() if anterior and r["id"] not in por_id else None)
        if recente(c, hoje):
            c["marcas"].append(["novo", ""])
        if r["id"] in fora_do_preco:
            c["indicios_valor"].append(fora_do_preco[r["id"]])
        por_gestores(c, r, ctx, hoje)
        antigo = por_id.get(r["id"])
        c["mudancas"] = ((antigo or {}).get("mudancas") or []) + mud.comparar(antigo, c, hoje)
        contratos.append(c)
    linhas = por_numero(compras, o["ug160"]) if compras is not None else None
    termos = termos_de(contratos, pncp, hoje, JANELA_TERMOS)
    for i, c in enumerate(contratos):
        conferir(c, linhas.get(c["numero"], []) if linhas is not None else None, termos.get(i), hoje)
    ctx["falhas_pncp"].append(pncp.falhas)
    corte = (hoje - dt.timedelta(days=DIAS_FORA)).isoformat()
    vivos = {r["id"] for r in regs} | {x["id_api"] for x in fora}
    fora += [x for x in anterior.get("fora") or [] if x.get("id_api") not in vivos and (x.get("visto_em") or "") >= corte]
    return contratos + mudos, fora


def pela_reserva(o, anterior, coleta, compras, fontes, ctx, hoje):
    """Sem a Transparência: última leitura boa, com prazo maior e contratos novos do Compras e do PNCP."""
    antes = [dict(c) for c in (anterior.get("contratos") or []) + (anterior.get("a_conferir") or [])]
    fora, pncp = list(anterior.get("fora") or []), fontes.pncp()
    linhas = por_numero(compras, o["ug160"]) if compras is not None else {}
    ficha = {chave(c["numero"], c.get("documento")) for c in antes} | {(x["numero"], "") for x in fora}
    for c in antes:
        if not c.get("controle_pncp"):
            c["controle_pncp"] = (melhor(do_fornecedor(linhas.get(c["numero"], []), c)) or {}).get("numeroControlePncpContrato")
    termos = termos_de(antes, pncp, hoje, JANELA_RESERVA)
    contratos = [sustentar(c, linhas.get(c["numero"]), termos.get(i), coleta) for i, c in enumerate(antes)]
    for c in contratos:
        resp = ctx.get("resp") or {}
        if (str(c.get("id_api")) in resp.get("contratos", {}) and dia(resp.get("lido_em"))
                and (c.get("resp_data") or "") <= resp["lido_em"] <= hoje.isoformat()):
            c.pop("resp_nota", None)
            por_gestores(c, None, ctx, hoje)
    ficha |= {(c["numero"], "") for c in antes if not c.get("documento")}
    por_chave = {}  # o mesmo número pode ser de dois fornecedores: um contrato para cada
    for n, xs in sorted(linhas.items()):
        for y in xs:
            if chave(n, y.get("niFornecedor")) not in ficha and (n, "") not in ficha:
                por_chave.setdefault(chave(n, y.get("niFornecedor")), []).append(y)
    novos = [(k, do_compras(x)) for k, x in ((k, melhor(ys)) for k, ys in por_chave.items())
             if x and str(x.get("dataHoraInclusao") or "")[:10] >= (coleta or "")
             and (dia(x.get("dataVigenciaFinal")) or hoje) >= hoje]
    origem = pncp.varios(pncp.origem, {k: (r["controle_pncp"], None) for k, r in novos if _controle(r["controle_pncp"], 2)})
    for k, r in novos:
        assinatura, amparo = origem.get(k, (None, ""))
        r["amparo_legal"] = re.sub(r" - Artigo:.*", "", amparo or "")
        r["historico"] = [{"tipo": r["tipo"], "numero": r["numero"], "data_assinatura": str(assinatura or "")[:10] or None,
                           "vigencia_fim": r["vigencia_fim"]}]
        c = montar_registro(r, o, hoje, ctx, None, artigo_do_amparo(amparo))
        c["notas"], c["marcas"] = ["Contrato novo, lido no Compras.gov.br."], [["novo", ""]]
        if r["ilegivel"]:
            c["ilegivel"] = r["ilegivel"]
        por_gestores(c, None, ctx, hoje)
        contratos.append(c)
    ctx["falhas_pncp"].append(pncp.falhas)
    return contratos, fora


def uma_omds(o, anterior, data_anterior, fontes, ctx, hoje):
    """-> (entrada da OMDS, leituras {transparencia, compras}, avisos)."""
    ident, pessoais, avisos = {"omds": o["chave"], "rotulo": o["rotulo"], "ug": o["ug160"]}, ctx["pessoais"], []
    coleta = anterior.get("coleta") or data_anterior
    leituras = {"transparencia": False, "compras": False, "motivo": "", "contratos": 0}
    regs, lido_em, situacao = None, hoje.isoformat(), "não foi lida nesta montagem"
    try:
        regs = fontes.lista(o["ug160"])
        leituras["contratos"] = len(regs)
    except ERROS as e:
        leituras["motivo"] = mud.motivo(e)
        print("CONTRATOS: %s sem leitura da Transparência (%s)" % (o["rotulo"], type(e).__name__))
        copia = ctx["reserva"]
        if copia and str(o["ug160"]) in copia["contratos"] and copia["lido_em"] >= (coleta or ""):
            regs, lido_em = copia["contratos"][str(o["ug160"])], copia["lido_em"]
            avisos.append("página pública lida pela cópia de reserva, de %s." % br(lido_em))
    try:
        compras = fontes.compras(o["ug160"], o["ug167"], hoje)
    except ERROS as e:
        print("CONTRATOS: %s sem leitura do Compras (%s)" % (o["rotulo"], type(e).__name__))
        compras = None
    leituras["compras"] = compras is not None
    if regs is not None:
        try:
            cs, fora = pela_transparencia(o, regs, anterior, compras, fontes, ctx, hoje)
            leituras["transparencia"] = True
            entrada = dict(fechar(ident, cs, fora, hoje, pessoais, ctx["dou"], ctx["tg"]), coleta=lido_em)
            entrada["so_no_compras"] = (so_no_compras(entrada, compras, ctx["tab"], hoje) if compras is not None
                                        else avisos_em_vigor(anterior, hoje))
            return entrada, leituras, avisos
        except ERROS as e:
            print("CONTRATOS: %s: leitura da Transparência recusada (%s)" % (o["rotulo"], type(e).__name__))
            situacao, leituras["motivo"] = "respondeu com a lista incompleta, que foi recusada", mud.motivo(e)
    if not (anterior.get("contratos") or anterior.get("a_conferir") or compras):
        return dict(ident, indisponivel=True, contratos=[]), leituras, [
            "a página pública respondeu sem nenhum contrato e não há leitura anterior." if regs == [] else "nenhuma fonte de contratos respondeu."]
    cs, fora = pela_reserva(o, anterior, coleta, compras, fontes, ctx, hoje)
    avisos = ["a página pública do Contratos.gov.br %s; %s." % (situacao,
        "valem os dados de %s, com prazos e contratos novos conferidos no Compras.gov.br e no PNCP" % br(coleta)
        if compras is not None else "o Compras.gov.br também não respondeu; valem os dados de %s, com os dias recontados" % br(coleta))]
    entrada = dict(fechar(ident, cs, fora, hoje, pessoais, ctx["dou"], ctx["tg"]), coleta=coleta)
    entrada["so_no_compras"] = so_no_compras(entrada, compras, ctx["tab"], hoje) if compras is not None else avisos_em_vigor(anterior, hoje)
    return entrada, leituras, avisos


def ler_json(origem, rotulo, valida):
    """Leitura opcional ligada no config (https ou arquivo): vazia, ausente ou fora do formato -> None, sem derrubar nada."""
    if not origem:
        return None
    try:
        d = cap.http(origem, tentativas=2, limite=40) if str(origem).startswith("https://") else json.loads(
            (RAIZ / origem).read_text(encoding="utf-8"))  # caminho relativo parte da raiz do repositório
        if d.get("versao") != 1 or not isinstance(d["contratos"], dict) or not dia(d["lido_em"]) or not valida(d):
            raise ValueError("fora do formato ou da validade")
        return d
    except ERROS as e:
        print("CONTRATOS: %s não usado (%s)" % (rotulo, type(e).__name__))
        return None


def montar(hoje, anterior=None, fontes=None, config=None, guardado=None, dou=None, resp=None, reserva=None, tg=None,
           boletim=None):
    """-> dict de contratos.json. `anterior`: o contratos.json vigente; `guardado`: artigo do amparo e responsáveis de
    09/12/2026; `dou`: leitura do Diário Oficial; `resp`: gestor e fiscais com situação; `reserva`: cópia da página pública;
    `tg`: {NE: valor} do Tesouro Gerencial; `boletim`: titulares que só estão no boletim interno."""
    fontes, anterior = fontes or Fontes(), anterior or {}
    ctx = {"pessoais": cfg.dados_pessoais(config), "tab": vig.tabela(), "dou": dou, "resp": resp, "reserva": reserva, "tg": tg,
           "boletim": boletim,
           "guardado": guardado or json.loads(GUARDADO.read_text(encoding="utf-8"))}
    antes = {x["omds"]: dict(x, **{k: [do_cadastro(c) for c in x.get(k) or []] for k in ("contratos", "a_conferir")})
             for x in anterior.get("por_omds") or [] if not x.get("indisponivel")}
    omds = list(cfg.omds(config))

    registro, compras_lido = [], {}

    def guardar_compras(ug160, ug167, h):  # a repescagem só repete o Compras se ele também falhou
        if ug160 not in compras_lido:
            compras_lido[ug160] = fontes.compras(ug160, ug167, h)
        return compras_lido[ug160]

    def uma(o, repescagem=False):
        a, t0, falhas = antes.get(o["chave"]) or {}, time.monotonic(), []
        fs = Fontes(fontes.lista, fontes.ficha, guardar_compras, fontes.pncp)
        p = uma_omds(o, a if a.get("ug") == o["ug160"] else {}, anterior.get("data_coleta"), fs, dict(ctx, falhas_pncp=falhas), hoje)
        x = {"em": dt.datetime.now(FUSO).isoformat(timespec="minutes"), "ug": o["ug160"], "omds": o["rotulo"],
             "resultado": "lida" if p[1]["transparencia"] and not p[1]["motivo"] else "não lida", "motivo": p[1]["motivo"],
             "via": "segunda" if cap.VIA and cap.site_de(transp.PAGINA) in cap.VIA.sites else "direta", "contratos": p[1]["contratos"],
             "segundos": round(time.monotonic() - t0), "repescagem": repescagem}
        registro.append(x)
        return (*p, sum(falhas))
    with ThreadPoolExecutor(3) as ex:
        partes = list(ex.map(uma, omds))
    faltam = [i for i, p in enumerate(partes) if p[1]["motivo"] and p[1]["motivo"] != "recusa"]
    if faltam and fontes.ha_tempo():
        time.sleep(ESPERA_REPESCAGEM)
        if any(partes[i][1]["motivo"] == "rede" for i in faltam) and fontes.ha_tempo(SONDAGEM):
            fontes.outra_via()
        with ThreadPoolExecutor(3) as ex:
            for i, p in zip(faltam, ex.map(lambda i: uma(omds[i], True), faltam), strict=True):
                recuperou_compras = (p[1]["compras"] and not partes[i][1]["compras"]
                                      and (not partes[i][1]["transparencia"] or p[1]["transparencia"]))
                if (p[1]["transparencia"] and not p[1]["motivo"]) or recuperou_compras:
                    partes[i] = p
    por_omds = [p[0] for p in partes]
    por_texto = {}
    for o, p in zip(omds, partes, strict=True):
        for a in p[2]:
            por_texto.setdefault(a, []).append(o["rotulo"])
    ressalvas = ["%s: %s" % (", ".join(rs), a) for a, rs in por_texto.items()]
    sem_compras = [o["rotulo"] for o, p in zip(omds, partes, strict=True) if p[1]["transparencia"] and not p[1]["compras"]]
    if sem_compras:
        ressalvas.append("Compras.gov.br não respondeu (%s): prazos e valores sem a segunda conferência hoje." % ", ".join(sem_compras))
    if sum(p[3] for p in partes):
        ressalvas.append("PNCP: %d consulta(s) sem resposta nesta montagem." % sum(p[3] for p in partes))
    datas = [x["coleta"] for x in por_omds if x.get("coleta")]
    pessoais = ctx["pessoais"]
    r = {"data_coleta": min(datas, default=anterior.get("data_coleta") or hoje.isoformat()), "contado_em": hoje.isoformat(),
         "por_omds": por_omds, "ressalvas": ressalvas,
         "lidas": sum(p[1]["transparencia"] for p in partes), "leituras": registro,
         "fonte": "página pública de Transparência do Contratos.gov.br; conferência no Compras.gov.br e no PNCP",
         "regra": "vigente = situação «Ativo» e fim da vigência hoje ou depois; prazo vencido ou indeterminado fica em «a "
                  "conferir», sem baixa, salvo se o contrato assinado provar que está em vigor; valor global como teto do instrumento; "
                  + ("com fornecedor e documento (CPF %s); " % pessoais["cpf"] if pessoais["favorecido"]
                     else "sem fornecedor nem CNPJ; ")
                  + "valor de empenho não exibido (a execução vem do TG)"}
    if dou:
        r["dou"] = {k: v for k, v in dou.items() if k not in ("extratos", "a_ler")}
    return cfg.mascarar_cpf_json(r)  # última barreira: nenhum texto de fora leva CPF inteiro à página nem derruba o portão


def recontar(d, hoje):
    """Arquivo de outro dia (o passo da coleta caiu): dias, faixas e contagens refeitos para hoje, sem mudar os dados."""
    if not isinstance(d, dict) or d.get("ausente") or d.get("contado_em") == hoje.isoformat():
        return d
    favorecido = {"favorecido": True, "cpf": "mascarado"}  # o que o config veta já saiu quando o arquivo foi gravado
    por = []
    for x in d.get("por_omds") or []:
        if not x.get("indisponivel"):
            cs = [dict(c) for c in (x.get("contratos") or []) + (x.get("a_conferir") or [])]
            ident = {k: x[k] for k in ("omds", "rotulo", "ug", "coleta") if k in x}
            x = dict(fechar(ident, cs, x.get("fora") or [], hoje, favorecido, dou=False), dou_sem_contrato=x.get("dou_sem_contrato") or [],
                     so_no_compras=avisos_em_vigor(x, hoje))
        por.append(x)
    return dict(d, por_omds=por, contado_em=hoje.isoformat())


PROVAS = {cap.site_de(u): u for u in (transp.PAGINA, COMPRAS + "?codigoOrgao=52121", PNCP + "/pncp/v1/orgaos/00394452000103/contratos/2026/1")}
SEM_ROTA = {errno.ENETUNREACH, errno.EHOSTUNREACH, errno.ENETDOWN}


def alcanca(url, limite=45, tentativas=2):
    """Este servidor chega ao site? Só tempo esgotado, nome não resolvido ou falta de rota contam como não. Resposta HTTP,
    conexão derrubada ou erro no TLS vêm de lá e podem ser recusa: na dúvida, não se usa a segunda via."""
    for _ in range(tentativas):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"user-agent": transp.AGENTE}),
                                        timeout=limite, context=cap.TLS):
                return True
        except urllib.error.HTTPError as e:
            cap.codigo_do_site(e, url)
            return True
        except Exception as e:  # noqa: BLE001 (a sondagem não derruba a leitura)
            causa = getattr(e, "reason", e)
            if not isinstance(causa, (TimeoutError, socket.gaierror)) and getattr(causa, "errno", None) not in SEM_ROTA:
                return True
    return False


def via_responde(via, site=None):
    """Um pedido ao site (a página pública, se nenhum for dito) pela segunda via, em 20 s -> "" se respondeu bem, ou o motivo."""
    resta, pagina = cap.ate(time.monotonic() + 20), cap.site_de(transp.PAGINA)
    site = site or pagina
    try:
        url, mais = via.rota(PROVAS[site])
        with urllib.request.urlopen(urllib.request.Request(url, headers={"user-agent": transp.AGENTE, **mais}),
                                    timeout=resta(), context=cap.TLS) as r:
            boa = r.headers.get("x-via") == "site" and (site != pagina or b"csrf-token" in cap.corpo(r, resta))
            return "" if boa else "resposta fora do formato"
    except urllib.error.HTTPError as e:
        do = str((e.headers or {}).get("x-via"))[:30]
        if do == "site" and e.code in (401, 403, 429):
            cap.RECUSOU.add(site)
        elif do == "site" and e.code < 500 and site != pagina:  # a consulta de prova vai sem filtros: 400 e 404 são o site respondendo
            return ""
        return "HTTP %s, %s" % (e.code, do)
    except Exception as e:  # noqa: BLE001 (é a reserva: a falha dela não derruba a leitura)
        return type(e).__name__


def ligar_via(base, tentativas=2):
    """Decide de novo, site a site: passa pela segunda via o que a rede daqui não alcança e ela alcança.
    Site que recusou nesta montagem fica de fora; se foi a página pública, nada é ligado."""
    cap.VIA, pagina = None, cap.site_de(transp.PAGINA)
    if not base or pagina in cap.RECUSOU:
        return
    sites, via = [s for s in PROVAS if s not in cap.RECUSOU], cap.Via(base)
    with ThreadPoolExecutor(3) as ex:
        chega = dict(zip(sites, ex.map(lambda s: alcanca(PROVAS[s], tentativas=tentativas), sites), strict=True))
        fora = [s for s in sites if not chega[s]]
        if not fora or pagina in cap.RECUSOU:  # a recusa pode ter vindo na sondagem
            return
        motivos = dict(zip(fora, ex.map(lambda s: via_responde(via, s), fora), strict=True))
    for s, motivo in motivos.items():
        print("::warning::contratos: servidor sem rede para %s e a segunda via não respondeu (%s)" % (s[8:-1], motivo) if motivo
              else "CONTRATOS: este servidor não alcança %s; leitura pela segunda via" % s[8:-1])
    boas = {s for s, motivo in motivos.items() if not motivo}
    if boas and pagina not in cap.RECUSOU:
        cap.VIA = cap.Via(base, boas)


def provar_via(base, leituras):
    """Montagem que leu direto faz um pedido só pela segunda via: o acesso fica provado antes do dia em que fizer falta.
    Só diz no log. Sem leitura direta boa, ou com recusa do site, não pede nada."""
    direta = any(x["via"] == "direta" and x["resultado"] == "lida" for x in leituras)
    if not base or not direta or cap.site_de(transp.PAGINA) in cap.RECUSOU:
        return
    motivo = via_responde(cap.Via(base))
    print("::warning::contratos: a segunda via não respondeu (%s)" % motivo if motivo else "CONTRATOS: segunda via pronta")


def main(argv=None):
    import argparse

    ap = argparse.ArgumentParser(description="bloco contratos: contratos vigentes por OMDS, só com fontes públicas")
    ap.add_argument("--saida", default="../dados/contratos/contratos.json")
    ap.add_argument("--dou", default=None, help="JSON da leitura do DOU (https ou arquivo); padrão: dou_leitura do config")
    ap.add_argument("--cache", default=None)
    ap.add_argument("--hoje", default=None, help="AAAA-MM-DD (padrão: hoje)")
    ap.add_argument("--sem-transparencia", action="store_true", help="ensaio: monta como se a página pública estivesse fora")
    o, inicio = ap.parse_args(argv), time.monotonic()
    if not cfg.bloco_ligado("contratos"):
        print("CONTRATOS: bloco desligado no config; nada a fazer")
        return 0
    cap.CACHE = o.cache
    hoje = dt.date.fromisoformat(o.hoje) if o.hoje else dt.datetime.now(FUSO).date()
    saida, c = _Path(o.saida), cfg.carregar()
    anterior = None
    if saida.exists():
        try:
            anterior = json.loads(saida.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            print("CONTRATOS: coleta anterior ilegível (%s)" % type(e).__name__)

    def fechada(ug):
        raise RuntimeError("ensaio sem a Transparência")
    cap.PRAZO, cap.VIA, via = inicio + TEMPO_TOTAL, None, "" if o.sem_transparencia else c.get("contratos_via")
    cap.RECUSOU.clear()
    ligar_via(via)
    r = montar(hoje, anterior, Fontes(lista=fechada if o.sem_transparencia else None, inicio=inicio,
                                      outra_via=lambda: ligar_via(via, 1)),
               tg=valores_tg(), dou=gof_dou.ler(o.dou or c.get("dou_leitura"), hoje),
               resp=ler_json(c.get("responsaveis_leitura"), "leitura de responsáveis", lambda d: d["lido_em"] <= hoje.isoformat()),
               boletim=ler_json(c.get("designacoes_boletim"), "designações do boletim interno", lambda d: d["lido_em"] <= hoje.isoformat()),
               reserva=ler_json(c.get("contratos_reserva"), "cópia de reserva",
                                lambda d: 0 <= (hoje - dia(d["lido_em"])).days <= VALIDADE_RESERVA))
    cap.PRAZO = cap.VIA = None
    lidas, leituras = r.pop("lidas"), r.pop("leituras", [])
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    print("CONTRATOS: %s — %d vigente(s), %d a conferir, %d fora, %d ressalva(s)" % (
        r["data_coleta"], sum(len(x["contratos"]) for x in r["por_omds"]),
        sum(len(x.get("a_conferir") or []) for x in r["por_omds"]), sum(len(x.get("fora") or []) for x in r["por_omds"]),
        len(r["ressalvas"])))
    for x in r["por_omds"]:
        for c in (x.get("contratos") or []) + (x.get("a_conferir") or []):
            for m in c.get("mudancas") or []:
                if m["em"] == hoje.isoformat():
                    print("CONTRATOS: %s %s mudou no cadastro: %s" % (x["rotulo"], c["numero"], m["texto"]))
    if not o.sem_transparencia:  # ensaio não entra na medida
        dias = []
        try:
            dias = mud.precisa_segunda_via(mud.registrar(saida.parent / "leituras.json", leituras, hoje), hoje)
        except OSError as e:  # a carteira já está gravada: o registro não derruba o passo
            print("CONTRATOS: registro das leituras não gravado (%s)" % type(e).__name__)
        provar_via(via, leituras)
        if dias:
            print("::warning::contratos: unidade sem leitura por defeito de rede em %s, mesmo com a segunda via" % ", ".join(map(br, dias)))
    if not lidas:
        print("CONTRATOS: página pública não lida em nenhuma OMDS; carteira sustentada pela reserva")
        return 2
    return 0


if __name__ == "__main__":
    _sys.exit(main())
