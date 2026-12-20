"""Prova isolada de persistência entre execuções do Actions; só dados sintéticos."""
import csv
import io
import json
import os
import sys
from pathlib import Path

UGS = ("160336", "160285", "160529")
ARQ = Path(os.environ["RUNNER_TEMP"]) / "prova-df" / "estado.json"
RUN = os.environ["GITHUB_RUN_ID"]


def ler(ug, linhas, total):
    dados = list(csv.DictReader(io.StringIO(linhas)))
    ids = {d["id"] for d in dados if d["ug"] == ug and d["id"]}
    if len(dados) != total or len(ids) != total or not total:
        raise ValueError("UG, quantidade ou identificação inválida")
    return {d["id"]: int(d["valor"]) for d in dados}


def csv_teste(ug, valor, *, truncado=False, duplicado=False):
    return (f"ug,id,valor\n{ug},{ug}-A,{valor}\n" +
            ("" if truncado else f"{ug},{ug}-{'A' if duplicado else 'B'},{valor + 1}\n"))


def atualizar(ug, texto, total, anterior):
    try:
        contratos = ler(ug, texto, total)
        if anterior and not anterior["contratos"].keys() <= contratos.keys():
            raise ValueError("contrato anterior ausente sem confirmação")
    except ValueError:
        if anterior is None:
            raise
        return anterior, "preservada"
    return {"run": RUN, "contratos": contratos}, "atualizada"


def gravar(caminho, dados):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    tmp = caminho.with_suffix(".tmp")
    tmp.write_text(json.dumps(dados, sort_keys=True), encoding="utf-8")
    tmp.replace(caminho)


def main(modo, origem=None):
    if modo == "guardar":
        assert not ARQ.exists()
        cargas = {ug: atualizar(ug, csv_teste(ug, 100), 2, None)[0] for ug in UGS}
        gravar(ARQ, {"esquema": 1, "run": RUN, "ugs": cargas})
        print("PROVA 1: três UGs, seis registros sintéticos; estado salvo.")
        return

    assert modo == "restaurar" and origem and origem != RUN
    raw = ARQ.read_bytes()
    sessao = json.loads(raw)
    assert sessao["esquema"] == 1 and sessao["run"] == origem
    anterior = sessao["ugs"]
    assert set(anterior) == set(UGS)
    assert all(d["run"] == origem for d in anterior.values())
    seguinte, resultados = {}, {}
    for ug in UGS:
        teste = csv_teste(ug, 200, truncado=ug == UGS[1])
        seguinte[ug], resultados[ug] = atualizar(ug, teste, 2, anterior[ug])
    assert resultados == dict(zip(UGS, ("atualizada", "preservada", "atualizada"), strict=True))
    assert json.dumps(seguinte[UGS[1]], sort_keys=True) == json.dumps(anterior[UGS[1]], sort_keys=True)
    assert all(seguinte[ug]["run"] == RUN and seguinte[ug]["contratos"][f"{ug}-A"] == 200
               for ug in (UGS[0], UGS[2]))
    assert sum(len(d["contratos"]) for d in seguinte.values()) == 6
    assert len({i for d in seguinte.values() for i in d["contratos"]}) == 6
    assert atualizar(UGS[1], csv_teste(UGS[1], 999, duplicado=True), 2, anterior[UGS[1]]) == (anterior[UGS[1]], "preservada")
    assert atualizar(UGS[1], csv_teste(UGS[0], 999), 2, anterior[UGS[1]]) == (anterior[UGS[1]], "preservada")
    try:
        atualizar(UGS[1], csv_teste(UGS[1], 999, truncado=True), 2, None)
    except ValueError:
        pass
    else:
        raise AssertionError("carga inválida sem cópia anterior foi aceita")
    assert ARQ.read_bytes() == raw
    gravar(ARQ.with_name("resultado.json"), {"esquema": 1, "run": RUN, "ugs": seguinte})
    assert ARQ.read_bytes() == raw
    print(f"PROVA 2: recuperado run {origem} em run {RUN}.")
    print(json.dumps(resultados, sort_keys=True))
    print("PASSOU: seis IDs únicos; UG truncada preservada; outras duas avançaram; duplicidade, UG incorreta e falta de cópia rejeitadas.")


if __name__ == "__main__":
    main(*sys.argv[1:])
