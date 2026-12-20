"""Descoberta sem lista fixa: CSV + PNCP e retenção conservadora de sobreposições."""
from collections import defaultdict
from datetime import date, timedelta
import json
import re
import unicodedata
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from contingencia_df_previa import centavos, data_csv, decimal_centavos, digitos, identidade, numero

ORGAO = "00394452000103"
UNIDADES = {"160336", "160285", "160529"}
BASE_API = "https://pncp.gov.br/api/consulta/v1/contratos"
CAMPOS = {"Processo", "Objeto", "Tipo", "Situação", "Unidade Gestora Origem do Contrato", "Receita / Despesa"}
SERVICOS = {
    "agua_esgoto": ("abastecimento de agua", "fornecimento de agua", "esgoto", "esgotamento"),
    "refrigeracao": ("refrigeracao", "ar condicionado", "climatizacao"),
    "energia": ("energia eletrica", "fornecimento de energia"),
    "telefonia": ("telefonia", "telefonico"),
}


def txt(s):
    return " ".join("".join(c for c in unicodedata.normalize("NFKD", str(s or "").lower())
                            if not unicodedata.combining(c)).split())


def familia(s):
    x = txt(s)
    return {k for k, tokens in SERVICOS.items() if any(t in x for t in tokens)}


def overlap(novo_inicio, novo_fim, antigo_inicio, antigo_fim):
    return (not antigo_fim or antigo_fim >= novo_inicio) and (not antigo_inicio or novo_fim >= antigo_inicio)


def em_conflito(r, b, ini, fim):
    if not overlap(ini, fim, b.get("vigencia_inicio"), b.get("vigencia_fim")):
        return False
    objeto = txt(r.get("Objeto"))
    anterior = txt(b.get("objeto"))
    cnpj = identidade(r)
    return bool((cnpj and cnpj == digitos(b.get("documento")))
                or familia(objeto) & familia(anterior)
                or (len(objeto) >= 14 and (objeto == anterior or anterior.startswith(objeto[:70]))))


def identificar(ug, rows, registros_pncp, anteriores, hoje):
    """Retorna evidências positivas e motivos de retenção; não cria nem apaga contratos."""
    evidencias, pendencias = {}, {}
    if ug not in UNIDADES or not rows:
        return evidencias, pendencias
    pncp, csv = defaultdict(list), defaultdict(list)
    for r in registros_pncp:
        uni = (r.get("unidadeOrgao") or {}).get("codigoUnidade")
        if str(uni) == ug and r.get("anoContrato") and r.get("numeroContratoEmpenho"):
            n = str(r["numeroContratoEmpenho"])
            # A API costuma fornecer o número sem ano; não acrescente duas vezes.
            n = n if "/" in n else f"{n}/{r['anoContrato']}"
            pncp[numero(n)].append(r)
    for r in rows:
        csv[numero(r.get("Número Contrato"))].append(r)
    base_n = {numero(b.get("numero")) for b in anteriores}
    selecionados = []
    for n, rr in csv.items():
        if not n or n in base_n:
            continue
        if len(rr) != 1:
            pendencias[n] = "csv_numero_ambiguo"
            continue
        r = rr[0]
        try:
            ini, fim = data_csv(r["Vig. Início"]), data_csv(r["Vig. Fim"])
            if fim and fim < hoje:
                continue
            if (not CAMPOS.issubset(r) or not txt(r["Objeto"]) or not digitos(r["Processo"])
                    or not re.fullmatch(ug + r"(?:\s*[-–].*)?", r["Unidade Gestora Origem do Contrato"].strip())):
                pendencias[n] = "identidade_ou_origem_nao_homologada"
                continue
            if not ini or not fim or ini > hoje or ini > fim or txt(r["Situação"]) != "ativo" or txt(r["Receita / Despesa"]) != "despesa":
                pendencias[n] = "vigencia_ou_situacao_exige_revisao"
                continue
            if len(pncp[n]) != 1:
                pendencias[n] = "sem_registro_pncp_unico_no_recorte"
                continue
            p = pncp[n][0]
            fid, cnpj = p.get("numeroControlePNCP"), identidade(r)
            if (not isinstance(fid, str) or not re.fullmatch(r"\d{14}-2-\d{6}/\d{4}", fid)
                    or len(cnpj) != 14 or cnpj != digitos(p.get("niFornecedor"))
                    or digitos(r["Processo"]) != digitos(p.get("processo"))
                    or ini != p.get("dataVigenciaInicio") or fim != p.get("dataVigenciaFim")
                    or centavos(r["Valor Global"]) != decimal_centavos(p.get("valorGlobal"))):
                pendencias[n] = "csv_e_pncp_divergem"
                continue
            if any(em_conflito(r, b, ini, fim) for b in anteriores):
                pendencias[n] = "possivel_sobreposicao_com_base"
                continue
            selecionados.append((n, r, fid, ini, fim))
        except (KeyError, TypeError, ValueError, ArithmeticError):
            pendencias[n] = "dado_invalido_ou_ausente"
    ids = defaultdict(list)
    for item in selecionados:
        ids[item[2]].append(item[0])
    for n, r, fid, ini, fim in selecionados:
        outros = [item for item in selecionados if item[0] != n]
        if len(ids[fid]) != 1 or any(
                overlap(ini, fim, outro[3], outro[4])
                and (identidade(r) == identidade(outro[1]) or familia(r["Objeto"]) & familia(outro[1]["Objeto"]))
                for outro in outros):
            pendencias[n] = "possivel_duplicidade_ou_sobreposicao_entre_novos"
            continue
        evidencias[(ug, n)] = {"numero": r["Número Contrato"], "cnpj": identidade(r), "inicio": ini, "fim": fim,
                                "centavos": centavos(r["Valor Global"]), "id_pncp": fid, "tratamento": "incluir",
                                "rotulo_publico": "Registro reconfirmado por UG, processo, fornecedor, vigência e valor"}
    return evidencias, pendencias


def coletar_pncp(ug, hoje, dias=45):
    """Janela limitada; quando incompleta, não afirma que um contrato não existe."""
    if ug not in UNIDADES or not 1 <= dias <= 60:
        raise ValueError("recorte PNCP inválido")
    fim = date.fromisoformat(hoje)
    ini = fim - timedelta(days=dias)
    registros = []
    for pagina in range(1, 7):
        query = urlencode({"dataInicial": ini.strftime("%Y%m%d"), "dataFinal": fim.strftime("%Y%m%d"),
                           "cnpjOrgao": ORGAO, "codigoUnidadeAdministrativa": ug,
                           "pagina": pagina, "tamanhoPagina": 50})
        try:
            with urlopen(BASE_API + "?" + query, timeout=12) as r:
                if r.status == 204:
                    return registros, True
                d = json.load(r)
            registros.extend(d["data"])
            if pagina >= d["totalPaginas"]:
                return registros, True
        except (URLError, OSError, ValueError, KeyError, TypeError):
            return [], False
    return [], False
