"""Três rodadas da salvaguarda; ambiente isolado e sem publicação."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from decimal import Decimal, InvalidOperation
from datetime import date

from prova_recuperacao_csv_real_df import ARQ, BASE, ROOT, RUN, UGS, main as prova

CONFIG = Path(__file__).with_name("rodada_programada_df.json")


def deve_rejeitar(acao, motivo):
    try:
        acao()
    except ValueError:
        return
    raise AssertionError(f"Simulação inválida aceita: {motivo}")


def chave(x):
    return str(x.get("id_api") or "")


def validar_espelho(baseline, doc):
    # Gate conservador, somente para simulação: igualdade dos contratos de referência.
    if doc.get("simulado") is not True or doc.get("http") != 200:
        raise ValueError("origem ou status inesperado")
    grupos = doc["ugs"]
    if set(grupos) != set(UGS):
        raise ValueError("UG faltante ou fora do recorte")
    ids = set()
    for unidade in baseline["por_omds"]:
        ug = str(unidade["ug"])
        original = {chave(x): x for x in unidade["contratos"]}
        presentes = set()
        for c in grupos[ug]:
            ident = chave(c)
            if not ident or ident in ids or ident not in original:
                raise ValueError("ID repetido, ausente ou fora da referência")
            a = original[ident]
            for campo in ("numero", "vigencia_inicio", "vigencia_fim", "documento"):
                if c[campo] != a[campo]:
                    raise ValueError("divergência de identidade ou data")
            try:
                date.fromisoformat(c["vigencia_inicio"])
                if c["vigencia_fim"]:
                    date.fromisoformat(c["vigencia_fim"])
                v = Decimal(str(c["valor_global_teto"]))
                if not v.is_finite() or v != Decimal(str(a["valor_global_teto"])):
                    raise ValueError("valor divergente")
            except (InvalidOperation, TypeError) as e:
                raise ValueError("formato inválido") from e
            ids.add(ident)
            presentes.add(ident)
        if presentes != set(original):
            raise ValueError("carga incompleta")
    if len(ids) != 129:
        raise ValueError("contagem final divergente")


def main():
    cfg = json.loads(CONFIG.read_text())
    etapa = cfg["etapa"]
    anterior = cfg.get("run_anterior")
    if etapa == 1:
        assert anterior is None
        prova("guardar")
    elif etapa == 2:
        assert re.fullmatch(r"[0-9]+", anterior)
        prova("restaurar", anterior)
    elif etapa == 3:
        raw = BASE.read_bytes()
        src = (ROOT / "resultado.json").read_bytes()
        s = json.loads(src)
        assert s["run"] == anterior and anterior != RUN and s["base"] == sha256(raw).hexdigest()
        assert set(s["ugs"]) == set(UGS) and sum(len(x["contratos"]) for x in s["ugs"].values()) == 129
        b = json.loads(raw)
        c = {"http": 200, "simulado": True, "ugs": {str(u["ug"]): u["contratos"] for u in b["por_omds"]}}
        valid = deepcopy(c)
        c["ugs"][UGS[1]].pop()
        deve_rejeitar(lambda: validar_espelho(b, c), "faltante com 200")
        c = deepcopy(valid)
        c["ugs"][UGS[1]].append(c["ugs"][UGS[1]][0])
        deve_rejeitar(lambda: validar_espelho(b, c), "duplicidade com 200")
        c = deepcopy(valid)
        x = c["ugs"][UGS[1]][0]
        x["valor_global_teto"] = str(Decimal(str(x["valor_global_teto"])) + Decimal("1"))
        deve_rejeitar(lambda: validar_espelho(b, c), "valor divergente com 200")
        validar_espelho(b, valid)
        assert BASE.read_bytes() == raw and (ROOT / "resultado.json").read_bytes() == src
        print(json.dumps({"etapa":3,"api_real_nao_consultada":True,"espelho_valido":129,
                          "rejeitados":["incompleto","duplicado","valor_divergente"],
                          "ugs_167_nao_homologadas":True,"sem_publicacao":True}), flush=True)
    else:
        raise ValueError("rodada fora do plano")
    return 0


if __name__ == "__main__":
    sys.exit(main())
