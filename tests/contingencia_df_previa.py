"""Regras da prévia de contingência, sem acesso a rede, disco ou produção."""
from collections import Counter
from copy import deepcopy
from datetime import date, datetime
from decimal import Decimal
import re

UGS = {"160336": "167336", "160285": "167285", "160529": "167529"}
CAMPO_UG = "Unidade da Prestação do Serviço"
FONTE = "CSV público do Contratos.gov.br"
BASE_FONTE = "API do Contratos.gov.br (base preservada)"


def numero(s):
    return re.sub(r"^0+(?=\d)", "", re.sub(r"\s+", "", str(s or ""))).upper()


def digitos(s):
    return re.sub(r"\D", "", str(s or ""))


def data_csv(s):
    if str(s or "").strip().casefold() in {"", "indeterminado"}:
        return None
    return datetime.strptime(s.strip(), "%d/%m/%Y").date().isoformat()


def centavos(s):
    return round(Decimal(re.sub(r"[^\d,-]", "", str(s)).replace(",", ".")) * 100)


def decimal_centavos(s):
    return round(Decimal(str(s)) * 100)


def identidade(r):
    return digitos(str(r.get("Fornecedor", "")).partition(" - ")[0])


def cruzar(r, e):
    return (
        numero(r["Número Contrato"]) == numero(e["numero"])
        and identidade(r) == e["cnpj"]
        and len(e["cnpj"]) == 14
        and data_csv(r["Vig. Início"]) == e["inicio"]
        and data_csv(r["Vig. Fim"]) == e["fim"]
        and centavos(r["Valor Global"]) == e["centavos"]
    )


def montar(base, coletas, resultados, evidencias, hoje, primaria, retencoes=None):
    if primaria not in {"http_404_simulado", "http_404"}:
        raise ValueError("a prévia não ativa a contingência sem o gatilho de falha")
    dia = date.fromisoformat(hoje)
    retencoes = retencoes or {}
    saida = deepcopy(base)
    saida["contingencia_previa"] = {
        "sem_publicacao": True, "falha_primaria": primaria,
        "data_csv": hoje, "data_base": base["data_coleta"],
        "resumo_ugs": [], "ugs_167_nao_homologadas": list(UGS.values()),
        "adicoes": 0, "pendencias": 0,
    }
    meta = saida["contingencia_previa"]
    # Não repetir o mesmo instrumento na saída, inclusive se a base já trouxer uma colisão.
    ids = [str(c.get("id_api")) for o in base["por_omds"] for c in o["contratos"] if c.get("id_api") is not None]
    if len(ids) != len(set(ids)):
        raise ValueError("base de entrada contém IDs repetidos")
    usados_pncp = set()
    for o in saida["por_omds"]:
        ug = str(o["ug"])
        contratos = o["contratos"]
        o["confirmacao_csv"] = {"situacao": "base_preservada", "data_base": base["data_coleta"],
                                "reconfirmados": 0, "novos": 0, "pendencias": []}
        info = o["confirmacao_csv"]
        rows = coletas.get(ug, [])
        resultado = resultados.get(ug, {})
        ok = (resultado.get("situacao") == "csv_integro_no_recorte"
              and resultado.get("linhas") == len(rows) > 0
              and all(str(r.get(CAMPO_UG, "")).strip().startswith(ug + " -") for r in rows))
        if not ok:
            info["pendencias"].append({"motivo": "csv_ausente_incompleto_ou_ug_incorreta"})
            meta["resumo_ugs"].append({"ug": ug, **info})
            continue
        info.update(situacao="csv_parcial_validado", data_csv=hoje, linhas=len(rows))
        por_num = {}
        for r in rows:
            por_num.setdefault(numero(r["Número Contrato"]), []).append(r)
        base_num = Counter(numero(c["numero"]) for c in contratos)
        for c in contratos:
            n = numero(c["numero"])
            candidatos = por_num.get(n, [])
            if len(candidatos) != 1 or base_num[n] != 1:
                info["pendencias"].append({"contrato": c["numero"], "motivo": "ausente" if not candidatos else "chave_ambigua"})
                continue
            r = candidatos[0]
            doc = digitos(c.get("documento"))
            if len(doc) != 14 or identidade(r) != doc:
                info["pendencias"].append({"contrato": c["numero"], "motivo": "identidade_nao_confirmada"})
                continue
            comparados = {
                "fornecedor": True,
                "vigencia_inicio": data_csv(r["Vig. Início"]) == c["vigencia_inicio"],
                "vigencia_fim": data_csv(r["Vig. Fim"]) == c["vigencia_fim"],
                "valor_global": centavos(r["Valor Global"]) == decimal_centavos(c["valor_global_teto"]),
            }
            c["contingencia"] = {"fonte_valor": BASE_FONTE, "data_valor": base["data_coleta"],
                                  "fonte_confirmacao": FONTE, "data_confirmacao": hoje,
                                  "campos": [k for k, v in comparados.items() if v],
                                  "campos_preservados": [k for k, v in comparados.items() if not v]}
            info["reconfirmados"] += 1
            if c["contingencia"]["campos_preservados"]:
                info["pendencias"].append({"contrato": c["numero"], "motivo": "divergencia_campo_preservado"})
        for n, rr in por_num.items():
            if n in base_num:
                continue
            if len(rr) != 1:
                info["pendencias"].append({"contrato": n, "motivo": "novo_ambiguo"})
                continue
            r = rr[0]
            fim = data_csv(r["Vig. Fim"])
            if fim and fim < hoje:
                continue
            e = evidencias.get((ug, n))
            if not e or not cruzar(r, e):
                info["pendencias"].append({"contrato": r["Número Contrato"], "motivo": retencoes.get((ug, n), "novo_sem_confirmacao_equivalente")})
                continue
            if e["tratamento"] == "sobreposicao":
                info["pendencias"].append({"contrato": e["numero"], "motivo": "sobreposicao_sabesp"})
                continue
            if e["id_pncp"] in usados_pncp or e["id_pncp"] in ids:
                info["pendencias"].append({"contrato": n, "motivo": "id_pncp_repetido"})
                continue
            if not e["inicio"] or e["inicio"] > hoje or (not fim and e["tratamento"] != "indeterminado"):
                info["pendencias"].append({"contrato": n, "motivo": "vigencia_nao_comprovada"})
                continue
            dias = (date.fromisoformat(fim) - dia).days if fim else None
            simb = e["tratamento"] == "indeterminado"
            valor = e["centavos"] / 100
            contratos.append({"numero": e["numero"], "tipo": "Contrato", "objeto": e["rotulo_publico"],
                              "id_api": None, "id_pncp": e["id_pncp"], "vigencia_inicio": e["inicio"],
                              "vigencia_fim": fim, "dias_para_vencer": dias, "situacao_api": "Registro confirmado",
                              "valor_global_teto": 0 if simb else valor, "valor_global_declarado": valor,
                              "contingencia": {"fonte_valor": FONTE + " + PNCP", "data_valor": hoje,
                                               "prazo_indeterminado": simb, "simbolico_fora_do_teto": simb,
                                               "inicio_instrumento": e.get("inicio_instrumento")}})
            usados_pncp.add(e["id_pncp"])
            info["novos"] += 1
        o["quantidade"] = len(contratos)
        o["teto_total"] = sum(decimal_centavos(c["valor_global_teto"]) for c in contratos) / 100
        # Mantém os limites da fotografia anterior; só acrescenta novos contratos com prazo finito.
        novos = [c for c in contratos if c.get("id_pncp") and isinstance(c.get("dias_para_vencer"), int)]
        for limite in (90, 180, 365):
            chave = f"vencem_{limite}"
            o[chave] += sum(c["dias_para_vencer"] <= limite for c in novos)
        meta["resumo_ugs"].append({"ug": ug, **info})
    meta["adicoes"] = sum(x["novos"] for x in meta["resumo_ugs"])
    meta["pendencias"] = sum(len(x["pendencias"]) for x in meta["resumo_ugs"])
    return saida
