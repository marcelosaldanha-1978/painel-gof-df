# -*- coding: utf-8 -*-
"""
gof_config.py (v1.0, 24nov2026) — configuração da OM do painel (config/om.json): OMDS, UG, calendário, blocos e textos.

Lê `config/om.json` (a OM e as suas OMDS/UG), o calendário do exercício e as metas da Diretriz que ele aponta, e entrega
as tabelas derivadas que os módulos usavam fixas no código (inventário v1.0, §3). Nada de segredo aqui.

Qual configuração: a variável de ambiente GOF_CONFIG (caminho de um om.json); sem ela, `config/om.json` do repositório.
Os caminhos de `metas`, `calendario` e `brasoes` são relativos à pasta do om.json; se não existirem ali, à pasta `config/`.
"""
import datetime as dt
import json
import os
import re
from functools import cache
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PASTA_CONFIG = RAIZ / "config"


def caminho_om():
    return Path(os.environ.get("GOF_CONFIG") or PASTA_CONFIG / "om.json").resolve()


def _resolver(base, rel):
    p = Path(rel)
    if p.is_absolute():
        return p
    for pasta in (base, PASTA_CONFIG):
        if (pasta / p).exists():
            return (pasta / p).resolve()
    return (base / p).resolve()


def _ler(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


@cache
def _carregar(caminho):
    p = Path(caminho)
    om = _ler(p)
    base = p.parent
    cal_p = _resolver(base, om["calendario"])
    om["_caminho"] = str(p)
    om["_calendario_caminho"] = str(cal_p)
    om["_calendario"] = _ler(cal_p)
    if om.get("metas"):
        met_p = _resolver(base, om["metas"])
        om["_metas_caminho"] = str(met_p)
        om["_metas"] = _ler(met_p) if met_p.exists() else None
    if om.get("brasoes"):
        om["_brasoes_caminho"] = str(_resolver(base, om["brasoes"]))
    return om


def carregar(caminho=None):
    """Configuração completa (om.json + calendário + metas), em cache por caminho."""
    return _carregar(str(Path(caminho).resolve() if caminho else caminho_om()))


PASTA_PONTE_PADRAO = "PONTE_TG_SEM_PESSOA"
MODOS_CPF = ("mascarado", "completo")
SEP_CPF = r"[\s.\u2013\u2014]?"          # espaço, ponto ou travessão entre os grupos
SEP_DV = r"[\s.\-\u2013\u2014/]?"        # antes do dígito verificador, também hífen e barra
_RE_CPF = re.compile(r"(?<![\d*])(\d{3})" + SEP_CPF + r"(\d{3})" + SEP_CPF + r"(\d{3})" + SEP_DV + r"(\d{2})(?![\d*])")
# texto de fora (TG, PNCP, contratos): só vale com o DV de CPF conferido (mascarar_cpf_dv). Entre os grupos, até 2
# separadores (espaço, ponto, hífen, travessões, sinal de menos, barra ou sublinhado). Vírgula nunca: «123.456.789,01» e
# «123,456,789.01» são valores, não CPF (auditoria às cegas de 02/12/2026). Ampliado em 02/12/2026 (LOG-148).
SEP_LARGO = SEP_LARGO_DV = r"[\s.\-‐‑‒–—−/_]{0,2}"
_RE_CPF_LARGO = re.compile(r"(?<![\d*])(\d{3})" + SEP_LARGO + r"(\d{3})" + SEP_LARGO + r"(\d{3})" + SEP_LARGO_DV
                           + r"(\d{2})(?![\d*])")
# hash (md5, sha1, sha256…) guardado como texto e imagem embutida (data:…;base64): nunca são CPF e não podem ser
# alterados. Só conta como hash a corrida hexadecimal de tamanho conhecido (um CPF colado em letras a-f não se esconde).
_RE_HASH = re.compile(r"(?<![0-9a-fA-F])[0-9a-fA-F]{32,}(?![0-9a-fA-F])")
_RE_PROTEGIDO = re.compile(r"data:[\w/+.\-]+;base64,[A-Za-z0-9+/=]+|" + _RE_HASH.pattern)
_TAM_HASH = frozenset({32, 40, 56, 64, 96, 128})


def trechos(texto):
    """[(protegido, trecho)] do texto: imagem embutida e hash de tamanho conhecido ficam protegidos; o resto é examinado."""
    texto, out, i = str(texto), [], 0
    for m in _RE_PROTEGIDO.finditer(texto):
        t = m.group(0)
        if not t.startswith("data:") and len(t) not in _TAM_HASH:
            continue
        out += [(False, texto[i:m.start()]), (True, t)]
        i = m.end()
    out.append((False, texto[i:]))
    return out


def dados_pessoais(caminho=None):
    """O que a OM mostra de favorecido (campo `dados_pessoais` do config). REGRA (decisão do usuário, 01/12/2026, LOG-110
    do PAINEL GOF DF): os dados seguem como vêm do TG, só com o CPF mascarado — o painel é ferramenta de gestão de quem o
    opera. Sem o campo, vale a regra (favorecido mostrado); `"favorecido": false` é exceção declarada no config. `favorecido`: nome e documento de quem recebe; `cpf`: «mascarado» (***.456.789-**, padrão do Portal da
    Transparência) ou «completo» (só com a página fora da internet aberta; decisão do usuário, LOG-033 do PAINEL GOF DF)."""
    om = caminho if isinstance(caminho, dict) else carregar(caminho)
    d = om.get("dados_pessoais") or {}
    # «completo» não vale enquanto a página for pública (decisão do usuário, LOG-034 do PAINEL GOF DF): o verificar_config
    # o reprova e, por segurança, aqui ele vira «mascarado» — nada publica CPF inteiro.
    return {"favorecido": bool(d.get("favorecido", True)), "cpf": "mascarado"}


def mascarar_cpf(texto, modo="mascarado"):
    """CPF (11 dígitos, com ou sem pontuação) -> ***.ddd.ddd-** quando o modo é «mascarado»; CNPJ não é tocado."""
    if modo == "completo":
        return texto
    return _RE_CPF.sub(lambda m: "***.%s.%s-**" % (m.group(2), m.group(3)), str(texto))


def recalcular():
    """Disparo manual «recalcular» (02/12/2026): refaz os blocos com dados do MESMO dia do vigente (ex.: depois de mudar
    o código ou a ponte regravar o par). Nunca volta para dado mais velho."""
    import os
    return os.environ.get("GOF_RECALCULAR", "").strip() == "1"


def cpf_valido(digitos):
    """11 dígitos com os dois dígitos verificadores de CPF certos (sequência repetida não conta)."""
    d = [int(c) for c in re.sub(r"\D", "", str(digitos))]
    if len(d) != 11 or len(set(d)) == 1:
        return False
    for n in (9, 10):
        if (sum(d[i] * (n + 1 - i) for i in range(n)) * 10) % 11 % 10 != d[n]:
            return False
    return True


def mascarar_cpf_dv(texto):
    """Só os 11 dígitos com DV de CPF válido viram ***.ddd.ddd-** — para texto vindo de fora (PNCP, contratos), onde
    outros números de 11 dígitos (códigos, catálogos) não podem ser tocados. CPF de MEI vem no próprio nome do fornecedor."""
    def troca(m):
        return "***.%s.%s-**" % (m.group(2), m.group(3)) if cpf_valido(m.group(0)) else m.group(0)
    # hash e imagem embutida, inteiros ou no meio do texto, ficam como estão
    return "".join(t if prot else _RE_CPF_LARGO.sub(troca, t) for prot, t in trechos(texto))


def tem_cpf_inteiro(texto):
    """True se o texto tem 11 dígitos com DV de CPF válido fora de hash e de imagem embutida."""
    return any(cpf_valido(m.group(0)) for prot, t in trechos(texto) if not prot for m in _RE_CPF_LARGO.finditer(t))


def mascarar_cpf_json(obj):
    """Cópia do objeto JSON com mascarar_cpf_dv em todo texto (chaves ficam). Números não são tocados."""
    if isinstance(obj, dict):
        return {k: mascarar_cpf_json(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [mascarar_cpf_json(v) for v in obj]
    if isinstance(obj, str):
        return mascarar_cpf_dv(obj)
    return obj


def pasta_ponte(caminho=None):
    """Nome da pasta privada do Drive que a ponte do TG grava e a montagem lê (`assinaturas_tg.pasta_drive`).

    Sem o campo, vale o nome padrão, que é o da pasta do painel-mãe (BaApLog). Por isso a DF, que roda na mesma conta
    Google, declara pasta própria, e o verificar_config reprova o nome padrão: as duas cadeias não se cruzam."""
    om = caminho if isinstance(caminho, dict) else carregar(caminho)
    return (om.get("assinaturas_tg") or {}).get("pasta_drive") or PASTA_PONTE_PADRAO


def nome_ponte(cfg=None):
    """Nome da ponte do TG da OM (Apps Script; `assinaturas_tg.ponte`), citado nas fontes do rodapé. Sem o campo: None."""
    return ((cfg if isinstance(cfg, dict) else carregar(cfg)).get("assinaturas_tg") or {}).get("ponte")


def nome_assinatura(chave, cfg=None):
    """Nome completo da assinatura do TG (`prefixo_assunto` + `assinaturas_tg.relatorios[chave]`), como está no TG da OM.
    Sem o relatório no config: None (o rodapé não cita nome que o config não tenha)."""
    a = (cfg if isinstance(cfg, dict) else carregar(cfg)).get("assinaturas_tg") or {}
    nome = (a.get("relatorios") or {}).get(chave)
    return (a.get("prefixo_assunto") or "") + nome if nome else None


def nomes_do_config(cfg=None):
    """Todos os nomes de assinatura e de ponte que o config declara (o portão do rodapé só aceita estes)."""
    a = (cfg if isinstance(cfg, dict) else carregar(cfg)).get("assinaturas_tg") or {}
    out = {nome_assinatura(k, cfg) for k in (a.get("relatorios") or {})}
    if a.get("ponte"):
        out.add(a["ponte"])
    return out


def frase_dado_pessoal(cfg=None):
    """Frase do rodapé sobre dado pessoal, gerada do config (`dados_pessoais`; padrão de todos os painéis, 02/12/2026)."""
    if dados_pessoais(cfg)["favorecido"]:
        return "Favorecido identificado; CPF de pessoa física mascarado."
    return "Sem dado pessoal por construção."


def omds(cfg=None):
    """Lista de OMDS na ordem de exibição."""
    cfg = cfg or carregar()
    return sorted(cfg["omds"], key=lambda o: o["ordem"])


# ---------------------------------------------------------------- tabelas derivadas (as que eram fixas no código)
def chaves_omds(cfg=None):
    """gof_painel.OMDS: chaves na ordem."""
    return [o["chave"] for o in omds(cfg)]


def rotulos_curtos_diferentes(cfg=None):
    """gof_painel.ROTULO_OMDS: só as chaves cujo rótulo curto difere da chave."""
    return {o["chave"]: o["rotulo_curto"] for o in omds(cfg) if o.get("rotulo_curto", o["chave"]) != o["chave"]}


def rotulo_por_chave(cfg=None):
    """gof_ponte_tg.OMDS_ROTULO e NOME do HTML: chave -> rótulo."""
    return {o["chave"]: o["rotulo"] for o in omds(cfg)}


def ordem_rotulos(cfg=None):
    """gof_regua_tg.ORDEM e ORDEM do HTML."""
    return [o["rotulo"] for o in omds(cfg)]


def rotulo_por_sufixo(cfg=None):
    """gof_regua_tg.OM: 3 últimos dígitos da UG -> rótulo, em ordem numérica do sufixo."""
    return {o["ug160"][3:]: o["rotulo"] for o in sorted(omds(cfg), key=lambda o: o["ug160"][3:])}


def ug_para_chave_intercalado(cfg=None):
    """recalculo_independente.UGS: UG 160 e 167 de cada OMDS, intercaladas, na ordem."""
    out = {}
    for o in omds(cfg):
        out[o["ug160"]] = o["chave"]
        if o.get("ug167"):
            out[o["ug167"]] = o["chave"]
    return out


def ug_para_chave_160_depois_167(cfg=None):
    """gof_transparencia.UGS: primeiro as UG 160 na ordem, depois as 167."""
    out = {o["ug160"]: o["chave"] for o in omds(cfg)}
    out.update({o["ug167"]: o["chave"] for o in omds(cfg) if o.get("ug167")})
    return out


def ug_nome(cfg=None):
    """UGNOME do HTML: UG 160 -> nota da UG, só onde houver nota."""
    return {o["ug160"]: o["nota_ug"] for o in omds(cfg) if o.get("nota_ug")}


def exercicio(cfg=None):
    return int((cfg or carregar())["exercicio"])


def bloco_ligado(nome, cfg=None):
    return bool(((cfg or carregar()).get("blocos") or {}).get(nome, False))


def janela(nome, padrao=None, cfg=None):
    return ((cfg or carregar()).get("janelas") or {}).get(nome, padrao)


def texto(nome, padrao="", cfg=None):
    return ((cfg or carregar()).get("textos") or {}).get(nome, padrao)


def eyebrow(cfg=None):
    """Linha acima do título, igual para toda OM (pedido do usuário, 02/12/2026): «<sigla> · <N> OMDS · <N> UG (160 e 167)».
    Calculada do config (sigla, OMDS e UG); o antigo `textos.eyebrow` não é mais lido."""
    c = cfg or carregar()
    os_ = omds(c)
    n_ug = len(ug_para_chave_intercalado(c))
    tipos = "160 e 167" if any(o.get("ug167") for o in os_) else "160"
    return "%s · %d OMDS · %d UG (%s)" % (c.get("sigla") or c.get("id", "").upper(), len(os_), n_ug, tipos)


def rp_ano_inicial(cfg=None):
    """Primeiro ano de inscrição que a tabela de restos a pagar mostra em toda OMDS, mesmo zerado (`rp_ano_inicial`).
    Sem o campo: None (só os anos que vierem no dado)."""
    v = (cfg or carregar()).get("rp_ano_inicial")
    return int(v) if v is not None else None


LIMIAR_CONCENTRACAO_PADRAO = 40.0


def limiar_concentracao(cfg=None):
    """% do total acima do qual uma única NE ganha a nota «sem a NE…» nos cartões do resumo (`concentracao_limiar_pct`)."""
    v = (cfg or carregar()).get("concentracao_limiar_pct")
    return float(v) if v is not None else LIMIAR_CONCENTRACAO_PADRAO


def referencia_regional(cfg=None):
    return (cfg or carregar()).get("referencia_regional")


def brasoes_extras(cfg=None):
    """Brasões que acompanham a UG de uma OMDS sem serem OMDS (`omds[].brasoes_extras`; na BaApLog, Cia Cmdo e HCmp,
    vinculados ao Cmdo BaApLog): {rótulo da OMDS: [nomes no arquivo de brasões]}. Sem o campo: {}."""
    return {o["rotulo"]: list(o["brasoes_extras"]) for o in omds(cfg) if o.get("brasoes_extras")}


def calendario(cfg=None):
    return (cfg or carregar())["_calendario"]


def feriados(cfg=None):
    """gof_painel.FERIADOS_2026: feriados do período do encerramento."""
    return {dt.date.fromisoformat(d) for d in calendario(cfg).get("feriados", [])}


def feriados_ano(cfg=None):
    """gof_regua_tg.FER: feriados nacionais do ano (prazo escrito na NC)."""
    return {dt.date.fromisoformat(d) for d in calendario(cfg).get("feriados_ano", [])}


def marcos_encerramento(cfg=None):
    """gof_painel.MARCOS_ENCERRAMENTO: (data, «ev. N», texto) na ordem do calendário."""
    return [(e["data"], "ev. " + e["ev"], e["texto"]) for e in calendario(cfg)["eventos"]]


def brasoes_caminho(cfg=None):
    c = (cfg or carregar()).get("_brasoes_caminho")
    return Path(c) if c else None


def js_objeto(d):
    """Objeto JS com a mesma grafia do modelo: chave sem aspas se for identificador, senão entre aspas."""
    partes = []
    for k, v in d.items():
        chave = k if (k[:1].isalpha() or k[:1] == "_") and k.replace("_", "").isalnum() and k.isascii() else json.dumps(k)
        partes.append("%s:%s" % (chave, json.dumps(v, ensure_ascii=False)))
    return "{" + ",".join(partes) + "}"


def js_lista(xs):
    return "[" + ",".join(json.dumps(x, ensure_ascii=False) for x in xs) + "]"


def main(argv=None):
    """Os workflows perguntam ao config se um bloco está ligado (imprime 1 ou 0)."""
    import argparse

    ap = argparse.ArgumentParser(description="consulta a configuração da OM (config/om.json ou GOF_CONFIG)")
    ap.add_argument("--bloco", required=True, help="nome do bloco em «blocos» (ex.: rp_por_ano, contratos)")
    o = ap.parse_args(argv)
    blocos = carregar().get("blocos") or {}
    if o.bloco not in blocos:  # nome errado não pode virar «desligado» calado
        ap.error("bloco desconhecido no config: %s (há: %s)" % (o.bloco, ", ".join(sorted(blocos)) or "nenhum"))
    print(int(bool(blocos[o.bloco])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
