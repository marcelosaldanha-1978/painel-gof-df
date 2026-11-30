"""Lista os contratos vigentes que ainda não estão em config/contratos_natureza.json.

Uso pela rotina semanal (segunda-feira): lê a última coleta gravada em dados/contratos/contratos.json, mostra cada
contrato com natureza presumida (UG, número, lei, objeto, natureza presumida) e o trecho JSON a acrescentar na tabela
depois da leitura do objeto, do amparo e dos aditivos. Não grava nada; sai com código 0 mesmo sem pendências.
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CHAVE = {"serviço contínuo": "continuo", "escopo": "escopo", "serviço público em monopólio": "monopolio",
         "escopo (art. 108)": "art108"}


def pendentes(dados):
    """-> lista de dicts dos contratos com natureza presumida, na ordem do arquivo."""
    out = []
    for o in dados.get("por_omds", []):
        for c in o.get("contratos", []):
            v = c.get("vigencia") or {}
            if v.get("presumida"):
                nat = v.get("natureza", "").replace(" (presumida)", "")
                out.append({"ug": o.get("ug"), "omds": o.get("rotulo") or o.get("omds"), "numero": c.get("numero"),
                            "lei": v.get("lei"), "objeto": c.get("objeto"), "presumida": CHAVE.get(nat, nat),
                            "id_api": c.get("id_api")})
    return out


def main(caminho=None):
    p = Path(caminho) if caminho else RAIZ / "dados/contratos/contratos.json"
    lista = pendentes(json.loads(p.read_text(encoding="utf-8")))
    if not lista:
        print("Nenhum contrato fora da tabela.")
        return lista
    print("%d contrato(s) fora da tabela:" % len(lista))
    for x in lista:
        print("- UG %s %s (%s, id %s): presumida %s\n  objeto: %s" % (x["ug"], x["numero"], x["lei"], x["id_api"],
                                                                     x["presumida"], x["objeto"]))
    return lista


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
