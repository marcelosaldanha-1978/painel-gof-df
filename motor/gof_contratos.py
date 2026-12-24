# -*- coding: utf-8 -*-
"""
gof_contratos.py (v1.0, 24dez2026) — CONTRATOS VIGENTES por OMDS (bloco `contratos`), só com fontes públicas abertas.

As consultas públicas sem senha do Contratos.gov.br foram desativadas pelo gestor em dezembro de 2026 (chamado 66265181).
Ordem do usuário de 24/12/2026: adaptar a rotina às fontes indicadas pelo gestor e retirar a API antiga. Cada dado vem de:
  - LISTA, PRAZO FINAL E VALOR: dados abertos do Compras.gov.br (`modulo-contratos`), lidos a cada montagem. As UG 167 só
    respondem pela unidade de ORIGEM do contrato; por isso são três consultas por OMDS;
  - ADITIVO QUE MUDOU O PRAZO: termos do contrato no PNCP, só para os que vencem em até `JANELA_TERMOS` dias, os novos e os
    divergentes; para contrato novo, também a data de assinatura e o amparo legal;
  - GESTOR, FISCAIS, AMPARO, TERMO VIGENTE: última leitura pública do Contratos.gov.br, de 09/12/2026, congelada em
    `dados/contratos/base_contratosgov.json`. Nenhuma fonte aberta traz esses campos atualizados (o repositório de arquivos
    anuais indicado pelo gestor parou em 10/07/2026 e é mais velho que esta base).

Regras:
  - vigente = fim da vigência >= hoje; só despesa; valor global «como teto»; empenhado NÃO é exibido (a execução vem do TG);
  - prazo: vale o MAIOR entre a base, o Compras e os termos do PNCP. O Compras atrasa e adianta em relação à base; quando
    traz prazo menor, fica o da base e a divergência aparece no contrato;
  - valor: fica o da base; diferença no Compras aparece no contrato e só um termo do PNCP com o mesmo valor a confirma;
  - prazo vencido NÃO é prova de encerramento: o contrato sai das contagens e vai para «a conferir». Encerramento provado fica
    em `config/contratos_excecoes.json`;
  - contrato novo entra se foi incluído no Compras depois da leitura da base; o que já existia e a base não trazia vai para
    «a conferir», assim como a possível sobreposição com serviço contínuo do mesmo fornecedor;
  - publicação no DOU: conferida por gof_dou.py, quando a leitura estiver ligada no config (`dou_leitura`); não muda prazo;
  - fornecedor e CNPJ só com o favorecido liberado no config (na DF, liberado; CPF de pessoa física mascarado); sem a
    liberação, CPF/CNPJ no texto do objeto é apagado e, se o contratado for pessoa física, o objeto inteiro é omitido.
Falha do Compras numa OMDS -> fica a carteira da montagem anterior, com os prazos recontados para hoje, ressalva e data.
Falha em todas -> o mesmo, com a data da coleta anterior e código de saída 2 (o vigia da ponte acusa a parada).
"""
import datetime as dt
import json
import re
import sys as _sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path as _Path

_sys.path.insert(0, str(_Path(__file__).resolve().parent))
import gof_config as cfg  # noqa: E402
import gof_dou  # noqa: E402  (conferência de publicação no DOU)
import gof_http as cap  # noqa: E402  (http com 429 e num pt-BR)
import gof_vigencia as vig  # noqa: E402  (lei, limite de vigência e termo vigente, 30/11/2026)

# CPF e CNPJ, com ou sem máscara, que apareçam no texto do objeto (dado de pessoa não vai à página)
RE_DOC = re.compile(r"\b\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}\b|\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b")
OBJETO_PF = "(objeto omitido: contratado pessoa física)"
TENTATIVAS = 3  # a API pública cai; menos tentativas para não estourar o tempo da montagem
RAIZ = _Path(__file__).resolve().parents[1]
BASE = RAIZ / "dados" / "contratos" / "base_contratosgov.json"
EXCECOES = RAIZ / "config" / "contratos_excecoes.json"
COMPRAS = "https://dadosabertos.compras.gov.br/modulo-contratos/1.2_consultarContratos_FimVigencia"
PNCP = "https://pncp.gov.br/api"
ORGAO = "52121"          # Comando do Exército: com o 52904 as UG 167 voltam vazias
ANOS_ATRAS, ANOS_FRENTE = 3, 20   # janela do fim de vigência: alcança contrato com prazo atrasado no Compras
PAGINA = 500
PERDA_MAXIMA = 0.2       # mais que isto da base ausente no Compras = resposta incompleta, não é baixa de contrato
JANELA_TERMOS = 120      # dias: aditivo de prazo só muda a leitura de quem está perto de vencer
REDE_PNCP = {"tentativas": 2, "limite": 25}   # o PNCP às vezes prende a conexão: desiste cedo e segue
TEMPO_TERMOS = 240       # segundos para todas as consultas ao PNCP; o que não couber fica para a próxima montagem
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
    return "FISICA" in tipo.replace("Í", "I") or len(doc) == 11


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
    """Designações ativas de gestor e fiscais -> (linhas em ordem decrescente, alertas). Substituto na linha do titular.
    Hoje nenhuma fonte aberta entrega as designações: a função guarda a regra (30/11/2026) para quando houver acesso."""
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




# ---------------------------------------------------------------- leitura das fontes
def ler_compras(ug160, ug167, hoje):
    """Contratos do Compras.gov.br da OMDS, pelo fim da vigência: a unidade 160 como gestora e as duas como origem.
    -> lista sem repetição. Resposta fora do formato, página faltando ou total que não fecha -> ValueError."""
    ini, fim = hoje.replace(year=hoje.year - ANOS_ATRAS, day=1), hoje.replace(year=hoje.year + ANOS_FRENTE, day=1)
    vistos, out = set(), []
    for campo, ug in (("codigoUnidadeGestora", ug160), ("codigoUnidadeGestoraOrigemContrato", ug160),
                      ("codigoUnidadeGestoraOrigemContrato", ug167)):
        pagina, paginas, lidos, total = 1, 1, 0, 0
        while pagina <= paginas:
            d = cap.http("%s?pagina=%d&tamanhoPagina=%d&codigoOrgao=%s&%s=%s&dataVigenciaFinalMin=%s&dataVigenciaFinalMax=%s"
                         % (COMPRAS, pagina, PAGINA, ORGAO, campo, ug, ini, fim), tentativas=TENTATIVAS)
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


def do_compras(r, pessoais):
    """Contrato que a base não tem: registro publicado, só com o que o Compras informa."""
    c = {"objeto": r.get("objeto"), "fornecedor": {"nome": r.get("nomeRazaoSocialFornecedor"),
                                                    "cnpj_cpf_idgener": documento(r.get("niFornecedor"))}}
    nome, doc = fornecedor(c, pessoais["cpf"])
    return {"numero": r.get("numeroContrato"), "tipo": r.get("nomeTipo"),
            "objeto": cfg.mascarar_cpf(" ".join(str(r.get("objeto") or "").split()))[:200]
            if pessoais["favorecido"] else objeto_publico(c),
            "vigencia_inicio": str(r.get("dataVigenciaInicial") or "")[:10] or None,
            "vigencia_fim": str(r.get("dataVigenciaFinal") or "")[:10],
            "valor_global_teto": round(float(r.get("valorGlobal") or 0), 2), "situacao_api": None, "id_api": None,
            "fornecedor": nome, "documento": doc, "novo": True}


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


def conciliar(c, linha, termos, data_base):
    """Prazo e valor do contrato da base com o Compras e o PNCP. Vale o maior prazo; divergência vira nota."""
    c = dict(c, notas=[], marcas=[])
    base_fim, termo = c["vigencia_fim"], None
    t = prazo_do_termo(termos)
    if linha is None:
        c["notas"].append("Não localizado no Compras.gov.br nesta consulta; mantidos os dados de %s." % br(data_base))
    cf = str((linha or {}).get("dataVigenciaFinal") or "")[:10]
    novo = max(base_fim, cf, t[0] if t else "")
    if novo > base_fim:
        origem = "PNCP" if t and t[0] == novo else "Compras.gov.br"
        termo = t[1] if t and t[0] == novo else "prazo do Compras.gov.br, sem o número do termo"
        c["vigencia_fim"] = novo
        c["notas"].append("Prazo atualizado pelo %s: de %s para %s." % (origem, br(base_fim), br(novo)))
        c["marcas"].append(["prazo atualizado", ""])
    if cf and cf < novo:
        c["notas"].append("O Compras.gov.br registra fim em %s; vale o prazo mais longo, do %s."
                          % (br(cf), "PNCP" if novo > base_fim else "Contratos.gov.br, lido em %s" % br(data_base)))
        if novo == base_fim:  # sem ato do PNCP que explique a diferença
            c["marcas"].append(["prazo divergente", "orange"])
    if linha is not None:
        valor = round(float(linha.get("valorGlobal") or 0), 2)
        if abs(valor - c["valor_global_teto"]) > 0.01:
            confirma = next((x for x in termos if abs(float(x.get("valorGlobal") or 0) - valor) <= 0.01
                             and str(x.get("dataAssinatura") or "")[:10] > data_base), None)
            if confirma:
                c["notas"].append("Valor global atualizado pelo PNCP: de R$ %s para R$ %s."
                                  % (reais(c["valor_global_teto"]), reais(valor)))
                c["valor_global_teto"] = valor
                c["marcas"].append(["valor atualizado", ""])
            else:
                c["notas"].append("O Compras.gov.br registra valor global de R$ %s; mantido o do Contratos.gov.br, lido em %s."
                                  % (reais(valor), br(data_base)))
                c["marcas"].append(["valor divergente", "orange"])
    return c, termo


def reais(v):
    return f"{v:,.2f}".replace(",", "#").replace(".", ",").replace("#", ".")


def contar(c, hoje):
    """Dias para vencer e faixa, contados de hoje."""
    d = (dt.date.fromisoformat(c["vigencia_fim"]) - hoje).days
    c["dias_para_vencer"], c["faixa"] = d, faixa(d)
    return c


def sobreposto(c, outros):
    """Serviço contínuo (ou em monopólio) do mesmo fornecedor com período em comum: pode ser a substituição do anterior."""
    def corrente(x):
        n = str((x.get("vigencia") or {}).get("natureza") or "")
        return n.startswith(("serviço contínuo", "serviço público em monopólio"))
    if not corrente(c):
        return None
    return next((x for x in outros if x["numero"] != c["numero"] and corrente(x)
                 and mesmo_documento(x.get("documento"), c.get("documento"))
                 and x["vigencia_fim"] > (c.get("vigencia_inicio") or "")), None)


def fechar(base, contratos, a_conferir, fora, hoje, pessoais, dou=None):
    """Entrada da OMDS com as contagens. Prazo vencido sai das contagens, sem baixa: vai para «a conferir»."""
    vigentes = []
    contratos, a_conferir, sem_contrato = gof_dou.conferir(base["ug"], contratos, a_conferir, fora, dou)
    for c in contratos:
        contar(c, hoje)
        if c["dias_para_vencer"] < 0:
            c["motivo"] = ("prazo vencido em %s, sem prorrogação nem encerramento localizados nas fontes abertas"
                           % br(c["vigencia_fim"]))
            a_conferir.append(c)
        else:
            vigentes.append(c)
    for c in a_conferir:
        contar(c, hoje)
    for c in vigentes + a_conferir:
        if not pessoais["favorecido"]:
            pf = len(re.sub(r"\D", "", str(c.get("documento") or ""))) in (6, 11)
            c["objeto"] = OBJETO_PF if pf else RE_DOC.sub("[documento omitido]", str(c.get("objeto") or ""))
            for k in ("fornecedor", "documento", "responsaveis", "alertas_resp", "resp_data", "resp_nota"):
                c.pop(k, None)
    def ordem(c):
        return c["vigencia_fim"], c["numero"] or ""
    cs = sorted(vigentes, key=ordem)
    return dict(base, indisponivel=False, contratos=cs, a_conferir=sorted(a_conferir, key=ordem),
                fora=sorted(fora, key=lambda x: x["numero"]), dou_sem_contrato=sem_contrato, quantidade=len(cs),
                teto_total=round(sum(c["valor_global_teto"] for c in cs), 2),
                vencem_90=sum(c["dias_para_vencer"] <= 90 for c in cs),
                vencem_180=sum(c["dias_para_vencer"] <= 180 for c in cs),
                vencem_365=sum(c["dias_para_vencer"] <= 365 for c in cs),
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


def carteira(o, base_omds, linhas, hoje, data_base, exc, tab, pncp, pessoais):
    """Base de 09/12 + Compras de hoje + termos do PNCP -> entrada da OMDS."""
    ug = str(o["ug160"])
    ch = "%s:%%s" % ug
    compras = por_numero(linhas, ug)
    da_base = {c["numero"]: c for c in base_omds.get("contratos") or []}
    achados = {}
    for n, c in da_base.items():
        achados[n] = [r for r in compras.get(n, []) if mesmo_documento(r.get("niFornecedor"), c.get("documento"))]
    faltam = sum(not v for v in achados.values())
    if da_base and faltam > PERDA_MAXIMA * len(da_base):
        raise ValueError("Compras sem %d dos %d contratos da base" % (faltam, len(da_base)))
    fora = [{"numero": n, "prova": exc["fora"][ch % n]["prova"]} for n in da_base if ch % n in exc["fora"]]
    novos = {}
    for n, rs in compras.items():
        r = melhor([x for x in rs if x not in achados.get(n, [])])
        if r and ch % n not in exc["fora"] and dia(r.get("dataVigenciaFinal")) and dia(r["dataVigenciaFinal"]) >= hoje:
            if n not in da_base or not achados[n]:
                novos[n] = r

    # termos do PNCP: só quem está perto de vencer, divergiu ou é novo
    limite = (hoje + dt.timedelta(days=JANELA_TERMOS)).isoformat()
    pedir = {}
    for n, c in da_base.items():
        r = melhor(achados[n])
        if r and ch % n not in exc["fora"] and _controle(r.get("numeroControlePncpContrato"), 2):
            f = str(r.get("dataVigenciaFinal") or "")[:10]
            if min(c["vigencia_fim"], f) <= limite or f != c["vigencia_fim"] \
                    or abs(float(r.get("valorGlobal") or 0) - c["valor_global_teto"]) > 0.01:
                pedir[n] = (r["numeroControlePncpContrato"],)
    termos = pncp.varios(pncp.termos, pedir)
    origem = pncp.varios(pncp.origem, {n: (r.get("numeroControlePncpContrato"), r.get("numeroControlePncpCompra"))
                                       for n, r in novos.items() if _controle(r.get("numeroControlePncpContrato"), 2)})

    natureza, conferir = (tab.get("por_ug") or {}).get(ug, {}), tab.get("conferir") or {}
    contratos, a_conferir = [], []
    for n, c in da_base.items():
        if ch % n in exc["fora"]:
            continue
        ts = termos.get(n, [])
        c, termo = conciliar(c, melhor(achados[n]), ts, data_base)
        c["resp_data"] = data_base
        if c.get("vigencia"):
            c["vigencia"] = vig.atualizar(c["vigencia"], dt.date.fromisoformat(c["vigencia_fim"]), hoje, natureza.get(n),
                                          conferir.get(ch % n), termo)
        fim = rescisao(ts)
        if ch % n in exc["a_conferir"]:  # divergência apontada por outra fonte (DOU, ficha), à espera de esclarecimento
            c["motivo"] = exc["a_conferir"][ch % n]
            a_conferir.append(c)
        elif fim or (achados[n] and melhor(achados[n]) is None):
            c["motivo"] = ("termo de rescisão de %s no PNCP" % br(fim.get("dataAssinatura")) if fim
                           else "registro excluído no Compras.gov.br")
            a_conferir.append(c)
        else:
            contratos.append(c)
    for n, r in sorted(novos.items()):
        c = do_compras(r, pessoais)
        assinatura, amparo = origem.get(n, (None, ""))
        id_compra = str(r.get("idCompra") or "")
        api = {"tipo": c["tipo"], "numero": n, "objeto": c["objeto"], "amparo_legal": amparo, "data_assinatura": assinatura,
               "vigencia_inicio": c["vigencia_inicio"], "vigencia_fim": c["vigencia_fim"], "categoria": r.get("nomeCategoria"),
               "modalidade": r.get("nomeModalidadeCompra"),
               "licitacao_numero": "%s/%s" % (id_compra[-9:-4], id_compra[-4:]) if len(id_compra) >= 9 else ""}
        if c["vigencia_inicio"]:
            c["vigencia"] = vig.enquadrar(api, [], hoje, natureza.get(n), conferir.get(ch % n),
                                          (tab.get("regime_conferido") or {}).get(vig.chave_regime(ug, api)))
            c["vigencia"]["termo"] = "contrato original, pelo Compras.gov.br"
        inclusao = str(r.get("dataHoraInclusao") or "")[:10]
        c["resp_nota"] = "sem consulta pública aberta para este contrato"
        c["notas"], c["marcas"] = ["Incluído no Compras.gov.br em %s." % br(inclusao)], [["novo", ""]]
        antes = sobreposto(c, contratos)
        if ch % n in exc["liberados"]:
            contratos.append(c)
        elif ch % n in exc["a_conferir"]:
            c["motivo"] = exc["a_conferir"][ch % n]
            a_conferir.append(c)
        elif inclusao <= data_base:
            c["motivo"] = "cadastrado em %s e ausente da leitura do Contratos.gov.br de %s" % (br(inclusao), br(data_base))
            a_conferir.append(c)
        elif antes:
            c["motivo"] = "novo no Compras.gov.br; possível sobreposição com o contrato %s, do mesmo fornecedor" % antes["numero"]
            a_conferir.append(c)
        else:
            contratos.append(c)
    return contratos, a_conferir, fora


def excecoes(caminho=None):
    d = json.loads(_Path(caminho or EXCECOES).read_text(encoding="utf-8"))
    return {k: d.get(k) or {} for k in ("fora", "a_conferir", "liberados")}


def montar(hoje, base, ler=ler_compras, pncp=None, config=None, exc=None, anterior=None, dou=None):
    """-> dict de contratos.json. `base`: última leitura pública do Contratos.gov.br; `ler(ug160, ug167, hoje)` e `pncp`
    trocáveis nos testes; `anterior`: o contratos.json vigente, usado quando o Compras não responde para uma OMDS;
    `dou`: leitura do Diário Oficial (gof_dou.ler) ou None, com a conferência desligada."""
    pncp, exc, tab, pessoais = pncp or Pncp(), exc or excecoes(), vig.tabela(), cfg.dados_pessoais(config)
    data_base = base["data_coleta"]
    por_base = {x["omds"]: x for x in base.get("por_omds") or [] if not x.get("indisponivel")}
    por_antes = {x["omds"]: x for x in (anterior or {}).get("por_omds") or [] if not x.get("indisponivel")}
    por_omds, ressalvas, lidas = [], [], 0
    for o in cfg.omds(config):
        ident = {"omds": o["chave"], "rotulo": o["rotulo"], "ug": o["ug160"]}
        b = por_base.get(o["chave"]) or {}
        try:
            cs, ac, fora = carteira(o, b, ler(o["ug160"], o["ug167"], hoje), hoje, data_base, exc, tab, pncp, pessoais)
            por_omds.append(fechar(ident, cs, ac, fora, hoje, pessoais, dou))
            lidas += 1
        except (RuntimeError, OSError, ValueError, TypeError, AttributeError, KeyError) as e:
            a = por_antes.get(o["chave"]) or b
            print("CONTRATOS: %s sem leitura do Compras (%s)" % (o["rotulo"], str(e)[-120:]))
            if not a:
                por_omds.append(dict(ident, indisponivel=True, contratos=[]))
                ressalvas.append("%s: o Compras.gov.br não respondeu nesta coleta." % o["rotulo"])
                continue
            coleta = a.get("coleta") or (anterior or {}).get("data_coleta") if a is not b else data_base
            por_omds.append(dict(recontar(ident, a, hoje, exc, pessoais, dou), coleta=coleta))
            ressalvas.append("%s: o Compras.gov.br não respondeu nesta coleta; mantidos os contratos lidos em %s, com os "
                             "prazos recontados para hoje." % (o["rotulo"], br(coleta)))
    if pncp.falhas:
        ressalvas.append("PNCP: %d consulta(s) de termos sem resposta; aditivo recente pode faltar." % pncp.falhas)
    datas = [x["coleta"] for x in por_omds if x.get("coleta")]
    r = {"data_coleta": hoje.isoformat() if lidas else min(datas, default=data_base), "data_base": data_base,
            "por_omds": por_omds, "ressalvas": ressalvas, "lidas": lidas,
            "fonte": "dados abertos do Compras.gov.br (contratos, UG 160 e origem 167) e termos do PNCP; gestor, fiscais e "
                     "amparo da última leitura pública do Contratos.gov.br",
            "regra": "vigente = fim da vigência hoje ou depois; vale o prazo mais longo entre as fontes; prazo vencido fica em "
                     "«a conferir», sem baixa; valor global como teto do instrumento; "
                     + ("com fornecedor e documento (CPF %s); " % pessoais["cpf"] if pessoais["favorecido"]
                        else "sem fornecedor nem CNPJ; ")
                     + "empenhado não exibido (a execução vem do TG)"}
    if dou:
        r["dou"] = {k: v for k, v in dou.items() if k != "extratos"}
    return r


def recontar(ident, antes, hoje, exc, pessoais, dou=None):
    """Entrada anterior da OMDS com os prazos e o enquadramento contados de hoje."""
    ch = "%s:%%s" % ident["ug"]
    cs, ac = [], [dict(c) for c in antes.get("a_conferir") or [] if ch % c["numero"] not in exc["fora"]]
    fora = {x["numero"]: x for x in antes.get("fora") or []}
    for c in antes.get("contratos") or []:
        if ch % c["numero"] in exc["fora"]:
            fora[c["numero"]] = {"numero": c["numero"], "prova": exc["fora"][ch % c["numero"]]["prova"]}
            continue
        c = dict(c)
        if c.get("vigencia"):
            c["vigencia"] = vig.atualizar(c["vigencia"], dt.date.fromisoformat(c["vigencia_fim"]), hoje)
        cs.append(c)
    return fechar(ident, cs, ac, list(fora.values()), hoje, pessoais, dou)


def main(argv=None):
    import argparse

    ap = argparse.ArgumentParser(description="bloco contratos: contratos vigentes por OMDS, das fontes públicas abertas")
    ap.add_argument("--saida", default="../dados/contratos/contratos.json")
    ap.add_argument("--base", default=str(BASE), help="última leitura pública do Contratos.gov.br (congelada)")
    ap.add_argument("--dou", default=None, help="JSON da leitura do DOU (https ou arquivo); padrão: dou_leitura do config")
    ap.add_argument("--cache", default=None)
    ap.add_argument("--hoje", default=None, help="AAAA-MM-DD (padrão: hoje)")
    o = ap.parse_args(argv)
    if not cfg.bloco_ligado("contratos"):
        print("CONTRATOS: bloco desligado no config; nada a fazer")
        return 0
    cap.CACHE = o.cache
    hoje = dt.date.fromisoformat(o.hoje) if o.hoje else dt.datetime.now(FUSO).date()
    saida = _Path(o.saida)
    anterior = None
    if saida.exists():
        try:
            anterior = json.loads(saida.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            print("CONTRATOS: coleta anterior ilegível (%s); segue a base" % e)
    r = montar(hoje, json.loads(_Path(o.base).read_text(encoding="utf-8")), anterior=anterior,
               dou=gof_dou.ler(o.dou or cfg.carregar().get("dou_leitura"), hoje))
    lidas = r.pop("lidas")
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    print("CONTRATOS: %s — %d vigente(s), %d a conferir, %d fora, %d ressalva(s)" % (
        r["data_coleta"], sum(len(x["contratos"]) for x in r["por_omds"]),
        sum(len(x.get("a_conferir") or []) for x in r["por_omds"]), sum(len(x.get("fora") or []) for x in r["por_omds"]),
        len(r["ressalvas"])))
    if not lidas:
        print("CONTRATOS: Compras.gov.br indisponível para todas as OMDS; carteira anterior recontada para hoje")
        return 2
    return 0


if __name__ == "__main__":
    _sys.exit(main())
