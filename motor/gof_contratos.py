# -*- coding: utf-8 -*-
"""
gof_contratos.py (v0.1, 24nov2026) — CONTRATOS VIGENTES por OMDS (bloco `contratos`).

Fonte: API pública do Contratos.gov.br, `/contrato/ug/{ug}` (sem login), pelas UGs 160 e 167 de cada OMDS do config, quando cadastradas.
Usa `http()` (repetição e espera em HTTP 429, cache opcional, TLS ajustado) e `num()` de gof_http.py.

Regras (especificação P-003 do PAINEL GOF DF):
  - vigente = `vigencia_fim` >= hoje (não `situacao == "Ativo"`: «ativo» não é «vigente»);
  - só despesa; campos exibidos: número, tipo, objeto (200 car.), vigência, dias para vencer, faixa, valor global
    «como teto» (o valor do instrumento, não o que foi executado);
  - fornecedor e CNPJ só com o favorecido liberado no config (na DF, liberado; CPF de pessoa física mascarado); sem a
    liberação, CPF/CNPJ no texto do objeto é apagado e, se o contratado for pessoa física, o objeto inteiro é omitido;
  - o empenhado que a API informa NÃO é exibido (indício; diverge do TG). Contratos × execução virá do TG.
Falha da API numa OMDS -> ficam os contratos da coleta anterior dela, com ressalva e a data (`manter_anterior`); sem
coleta anterior, a OMDS sai com `indisponivel` e ressalva. As demais seguem. Falha em todas -> nada escrito.
"""
import datetime as dt
import re
import sys as _sys
from pathlib import Path as _Path

_sys.path.insert(0, str(_Path(__file__).resolve().parent))
import gof_config as cfg  # noqa: E402
import gof_http as cap  # noqa: E402  (http com 429 e num pt-BR)
import gof_vigencia as vig  # noqa: E402  (lei, limite de vigência e termo vigente, 30/11/2026)

# CPF e CNPJ, com ou sem máscara, que apareçam no texto do objeto (dado de pessoa não vai à página)
RE_DOC = re.compile(r"\b\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}\b|\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b")
OBJETO_PF = "(objeto omitido: contratado pessoa física)"
TENTATIVAS = 3  # a API pública cai; menos tentativas para não estourar o tempo da montagem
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


def vigentes(lista, hoje, pessoais=None):
    """Registros da API -> contratos de despesa vigentes em `hoje`, só com os campos publicados, por fim de vigência."""
    if not isinstance(lista, list):
        raise ValueError("resposta da API fora do formato (esperada lista de contratos)")
    pessoais = pessoais or {"favorecido": False, "cpf": "mascarado"}
    out = []
    for c in lista:
        if not isinstance(c, dict) or c.get("receita_despesa") != "Despesa":
            continue
        try:
            fim = dt.date.fromisoformat((c.get("vigencia_fim") or "")[:10])
        except ValueError:
            continue  # sem data de fim legível: não se afirma vigência
        if fim < hoje:
            continue
        dias = (fim - hoje).days
        if pessoais["favorecido"]:
            objeto = cfg.mascarar_cpf((c.get("objeto") or "").strip(), pessoais["cpf"])[:200]
        else:
            objeto = objeto_publico(c)
        reg = {
            "numero": c.get("numero"), "tipo": c.get("tipo"), "objeto": objeto,
            "vigencia_inicio": (c.get("vigencia_inicio") or "")[:10] or None, "vigencia_fim": fim.isoformat(),
            "dias_para_vencer": dias, "faixa": faixa(dias), "valor_global_teto": round(cap.num(c.get("valor_global")), 2),
            "situacao_api": c.get("situacao"), "id_api": c.get("id"),
        }
        if pessoais["favorecido"]:
            reg["fornecedor"], reg["documento"] = fornecedor(c, pessoais["cpf"])
        # campos da API que o enquadramento usa; saem antes de gravar (montar)
        reg["_api"] = {k: c.get(k) for k in ("tipo", "numero", "amparo_legal", "data_assinatura", "vigencia_inicio",
                                              "vigencia_fim", "categoria", "modalidade", "licitacao_numero")}
        reg["_api"]["objeto"] = objeto  # o texto já sem CPF/CNPJ: a presunção só lê as palavras do objeto
        out.append(reg)
    return sorted(out, key=lambda x: (x["vigencia_fim"], x["numero"] or ""))


def coletar(ug):
    return cap.http(cap.CTR + "/contrato/ug/%s" % ug, tentativas=TENTATIVAS)


def coletar_resp(id_api):
    return cap.http(cap.CTR + "/contrato/%s/responsaveis" % id_api, tentativas=TENTATIVAS)


def coletar_hist(id_api):
    return cap.http(cap.CTR + "/contrato/%s/historico" % id_api, tentativas=TENTATIVAS)


def coletar_omds(ugs, ler, hoje, pessoais):
    """Consulta cada UG e consolida por ID; uma falha impede substituir a coleta da OMDS."""
    registros, falhas = {}, {}
    for ug in ugs:
        try:
            atuais = vigentes(ler(ug), hoje, pessoais=pessoais)
        except (RuntimeError, OSError, ValueError, TypeError, AttributeError) as erro:
            falhas[ug] = str(erro)[-80:]
            continue
        for c in atuais:
            ident = c["id_api"]
            # Sem ID, só deduplicamos cópias iguais. Mesmo número sem ID e dados
            # divergentes não autoriza escolher uma versão ou somar as duas.
            chave = ("id", str(ident)) if ident not in (None, "") else ("numero", c["numero"])
            anterior = registros.get(chave)
            if anterior is None:
                registros[chave] = (c, [ug])
                continue
            outro, fontes = anterior
            if {k: v for k, v in outro.items() if k != "id_api"} != {k: v for k, v in c.items() if k != "id_api"}:
                falhas[ug] = "registros divergentes para o mesmo contrato"
            elif ug not in fontes:
                fontes.append(ug)
    saida = [dict(c, ugs_api=fontes) for c, fontes in registros.values()]
    return sorted(saida, key=lambda c: (c["vigencia_fim"], c["numero"] or "")), falhas


def montar(hoje, ler=coletar, config=None, ler_resp=None, ler_hist=None):
    """-> dict de contratos.json; `ler(ug)` devolve a lista da API (trocável nos testes).
    Responsáveis (gestor e fiscais, sem CPF) só com o favorecido liberado no config; `ler_resp(id)` trocável nos testes."""
    if ler_resp is None and ler is coletar:
        ler_resp = coletar_resp
    if ler_hist is None and ler is coletar:
        ler_hist = coletar_hist
    tab = vig.tabela()
    if not cfg.dados_pessoais(config)["favorecido"]:
        ler_resp = None
    por_omds, ressalvas = [], []
    for o in cfg.omds(config):
        ugs = list(dict.fromkeys(ug for ug in (o["ug160"], o.get("ug167")) if ug))
        base = {"omds": o["chave"], "rotulo": o["rotulo"], "ug": o["ug160"], "ugs_consultadas": ugs}
        cs, falhas_ug = coletar_omds(ugs, ler, hoje, cfg.dados_pessoais(config))
        if falhas_ug:
            por_omds.append(dict(base, indisponivel=True, contratos=[], ugs_com_falha=list(falhas_ug)))
            detalhe = "; ".join(f"UG {ug}: {erro}" for ug, erro in falhas_ug.items())
            ressalvas.append("%s: API do Contratos.gov.br não respondeu (%s)" % (o["rotulo"], detalhe))
            continue
        if ler_resp:
            falhas = 0
            for c in cs:
                try:
                    c["responsaveis"], c["alertas_resp"] = responsaveis(ler_resp(c["id_api"]))
                except (RuntimeError, OSError, ValueError, TypeError, AttributeError):
                    falhas += 1
            if falhas:
                ressalvas.append("%s: responsáveis de %d contrato(s) não lidos" % (o["rotulo"], falhas))
        falhas = 0
        for c in cs:
            api = c.pop("_api")
            ug_regra = c["ugs_api"][0]
            hist = []
            if ler_hist:
                try:
                    hist = ler_hist(c["id_api"])
                except (RuntimeError, OSError, ValueError, TypeError, AttributeError):
                    falhas += 1
            try:
                c["vigencia"] = vig.enquadrar(api, hist, hoje,
                                              (tab.get("por_ug") or {}).get(str(ug_regra), {}).get(c["numero"]),
                                              (tab.get("conferir") or {}).get("%s:%s" % (ug_regra, c["numero"])),
                                              (tab.get("regime_conferido") or {}).get(vig.chave_regime(ug_regra, api)))
            except (ValueError, TypeError) as e:
                ressalvas.append("%s: enquadramento do contrato %s falhou (%s)" % (o["rotulo"], c["numero"], str(e)[-60:]))
        if falhas:
            ressalvas.append("%s: histórico de %d contrato(s) não lido (termo vigente pode faltar)" % (o["rotulo"], falhas))
        por_omds.append(dict(base, indisponivel=False, contratos=cs, quantidade=len(cs),
                             teto_total=round(sum(c["valor_global_teto"] for c in cs), 2),
                             vencem_90=sum(c["dias_para_vencer"] <= 90 for c in cs),
                             vencem_180=sum(c["dias_para_vencer"] <= 180 for c in cs),
                             vencem_365=sum(c["dias_para_vencer"] <= 365 for c in cs),
                             no_limite=sum(bool((c.get("vigencia") or {}).get("acao")) for c in cs)))
    if por_omds and all(x["indisponivel"] for x in por_omds):
        raise RuntimeError("API do Contratos.gov.br indisponível para todas as OMDS: " + " | ".join(ressalvas))
    return {"data_coleta": hoje.isoformat(), "por_omds": por_omds, "ressalvas": ressalvas,
            "fonte": "API pública do Contratos.gov.br (/contrato/ug/{ug}), UGs 160 e 167 cadastradas de cada OMDS",
            "regra": "vigente = fim da vigência na data da coleta ou depois; valor global como teto do instrumento; "
                     + ("com fornecedor e documento (CPF %s); " % cfg.dados_pessoais(config)["cpf"]
                        if cfg.dados_pessoais(config)["favorecido"] else "sem fornecedor nem CNPJ; ")
                     + "empenhado da API não exibido (a execução vem do TG)"}


def manter_anterior(novo, anterior):
    """Falha passageira da API numa OMDS não apaga da página os contratos que ela já tinha (02/12/2026: um HTTP 500
    na UG da DF tirou 17 contratos do ar até a montagem seguinte). A OMDS que veio `indisponivel` recebe de volta a
    entrada inteira da coleta anterior (mesma UG), com o campo `coleta` (a data em que foi lida) e uma ressalva na
    página; os prazos ficam contados naquela data. Sem coleta anterior boa da OMDS, segue «indisponível»."""
    bons = {x.get("omds"): x for x in (anterior or {}).get("por_omds") or [] if not x.get("indisponivel")}
    for i, x in enumerate(novo["por_omds"]):
        a = bons.get(x["omds"])
        if not (x.get("indisponivel") and a and a.get("ug") == x.get("ug")):
            continue
        coleta = a.get("coleta") or (anterior or {}).get("data_coleta")
        novo["por_omds"][i] = dict(a, coleta=coleta, ugs_falha_na_tentativa=x.get("ugs_com_falha", []))
        rot = x.get("rotulo") or x["omds"]
        novo["ressalvas"] = [r for r in novo["ressalvas"] if not r.startswith("%s: API do Contratos.gov.br não respondeu" % rot)]
        d = "/".join(reversed(str(coleta or "").split("-"))) or "data não registrada"
        novo["ressalvas"].append("%s: a API do Contratos.gov.br não respondeu nesta coleta; mantidos os %d contrato(s) "
                                 "da coleta de %s (prazos contados naquela data)" % (rot, len(a.get("contratos") or []), d))
    return novo


def validar_ids_unicos(colecao):
    """Valida também a combinação de coletas novas com snapshots preservados."""
    vistos = set()
    for o in colecao["por_omds"]:
        for c in o.get("contratos", []):
            ident = c.get("id_api")
            if ident in (None, ""):
                continue
            if str(ident) in vistos:
                raise ValueError("ID de contrato repetido na coleção final; UGs precisam de conferência")
            vistos.add(str(ident))


def main(argv=None):
    import argparse
    import json
    from pathlib import Path

    ap = argparse.ArgumentParser(description="bloco contratos (mínimo): contratos vigentes por OMDS")
    ap.add_argument("--saida", default="../dados/contratos/contratos.json")
    ap.add_argument("--cache", default=None)
    ap.add_argument("--hoje", default=None, help="AAAA-MM-DD (padrão: hoje)")
    o = ap.parse_args(argv)
    if not cfg.bloco_ligado("contratos"):
        print("CONTRATOS: bloco desligado no config; nada a fazer")
        return 0
    cap.CACHE = o.cache
    hoje = dt.date.fromisoformat(o.hoje) if o.hoje else dt.datetime.now(FUSO).date()
    saida = Path(o.saida)
    try:
        r = montar(hoje)
    except RuntimeError as e:
        print("CONTRATOS: falhou (%s); arquivo vigente mantido" % e)
        return 2
    if saida.exists():  # falha passageira numa OMDS: fica o que a coleta anterior tinha dela
        try:
            r = manter_anterior(r, json.loads(saida.read_text(encoding="utf-8")))
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
            print("CONTRATOS: coleta anterior ilegível (%s); segue só a de hoje" % e)
    try:
        validar_ids_unicos(r)
    except ValueError as e:
        print("CONTRATOS: falhou (%s); arquivo vigente mantido" % e)
        return 2
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    print("CONTRATOS: %s — %d contrato(s) vigente(s), %d ressalva(s)"
          % (r["data_coleta"], sum(len(x["contratos"]) for x in r["por_omds"]), len(r["ressalvas"])))
    return 0


if __name__ == "__main__":
    _sys.exit(main())
