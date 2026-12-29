"""Regressões da cobertura de RPNP. Exemplos mínimos e fictícios, sem acessar a rede."""

import datetime as dt
from copy import deepcopy

import gof_avisos
import gof_config as cfg
import gof_http
import gof_painel
import gof_rp_controle as c
import gof_rp_por_ano as rp
import pytest
import recalculo_independente as calc

UGS = sorted(cfg.ug_para_chave_intercalado())
DATA = "2026-12-24"


def amostra(v48="", v47="12,00", v45="2,00", v26="1,00", modo=""):
    g = {"data_dado": DATA, "total": {}, "por_omds": {}}
    rows = ["UG Executora\t15\t26\t43\t45\t47\t48"]
    for u, om in cfg.ug_para_chave_intercalado().items():
        cols = [u, "0,00", v26, "10,00", v45, v47, v48]
        if modo == "sem_coluna":
            cols.pop()
        rows.append("\t".join(cols))
        x = g["por_omds"].setdefault(om, {"por_ug": {}})["por_ug"]
        x[u] = {
            c.CHAVES[k]: (rp.num(v) if v not in ("abc", "") else 0.0)
            for k, v in zip(("26", "43", "45", "48"), (v26, "10,00", v45, v48), strict=True)
        }
    if modo == "sem_coluna":
        rows[0] = rows[0][:-3]
    if modo == "repetida":
        rows.append(rows[1])
    if modo == "estranha":
        rows.append("999999\t0,00")
    if modo == "ausente":
        rows.pop()
    rows[1:1] = ["", "\t".join(["Saldo - R$"] * 7)]
    return g, ("\n".join(rows)).encode()


def entrada(**kw):
    g, b = amostra(**kw)
    c.anexar(g, b)
    return g


def r6(g, saldo="10,00", vl="2,00", bloq="0,00", em="0,00", sub=True):
    cab = "UG Executora\tNE CCor\t531110100\t631100000\t631200000\t631300000\t631530000"
    dados = [cab, "", "\t".join(["Movim. Líquido"] * 7)]
    for u in UGS:
        valores = "\t".join(["12,00", saldo, em, vl, bloq])
        dados.append(u + "\t" + u + "000012025NE000001\t" + valores)
        if sub:
            dados.append(u + "\tTotal\t" + valores)
    return rp.calcular("\n".join(dados).encode(), g, DATA)


@pytest.mark.parametrize(("v", "esperado"), [("", "branco"), ("0,00", "zero"), ("abc", "ilegível")])
def test_estado_original(v, esperado):
    g = entrada(v48=v)
    assert all(x["rp"]["estados"]["48"] == esperado for x in c.unidades(g).values())
    assert (g["total"]["rpnp_bloqueado"] is not None) == (esperado == "zero")


def test_sem_coluna():
    g = entrada(modo="sem_coluna")
    assert all(x["rp"]["estados"]["48"] == "coluna ausente" for x in c.unidades(g).values())


@pytest.mark.parametrize("modo", ["repetida", "estranha", "ausente"])
def test_chaves(modo):
    with pytest.raises(ValueError):
        entrada(modo=modo)


@pytest.mark.parametrize("v47", ["12,01", "11,99"])
def test_um_centavo_na_regua(v47):
    with pytest.raises(ValueError, match="47 divergente"):
        entrada(v47=v47, v48="0,00")


@pytest.mark.parametrize("v26", ["", "abc"])
def test_preservar_sem_exercicio(v26):
    with pytest.raises(ValueError, match="exercício"):
        entrada(v26=v26)


def test_cobertura_completa_e_parcial():
    g = entrada(v48="0,00")
    rp0 = rp.completar_anos(r6(g), 2023)
    c.preparar(g, rp0)
    assert g["cobertura_rp"]["sem_bloqueio"]
    assert sum(bool(r.get("sem_linha")) for r in rp0["por_ug"]) == 12
    assert not calc.conferir_v24({"regua": g, "rp_por_ano": rp0})
    rp0["data_dado"] = "2026-12-23"
    with pytest.raises(ValueError, match="R1 e R6"):
        c.preparar(g, rp0)


@pytest.mark.parametrize("v", ["0,01", "(0,01)", ""])
def test_6312_material_ou_ausente(v):
    g = entrada()
    with pytest.raises(ValueError, match="6312"):
        r6(g, em=v)


def test_6315_branca_nao_confirma_48():
    with pytest.raises(ValueError, match="6315"):
        r6(entrada(v48="0,00"), bloq="")


def test_falta_subtotal():
    with pytest.raises(ValueError, match="subtotal"):
        r6(entrada(), sub=False)


def test_47_sem_48_tambem_compara_com_r6():
    with pytest.raises(ValueError, match="47"):
        r6(entrada(v47="999.999,99"))


def test_retencao_identificada():
    anterior = entrada(v48="0,00")
    g, b = amostra()
    c.anexar(g, b, anterior)
    assert c.unidades(g)[UGS[0]]["rp"]["anterior"]["valores"]["47"] == 12.00
    anterior["controle_rp"]["revisao"] = "abc"
    g, b = amostra()
    c.anexar(g, b, anterior)
    assert c.unidades(g)[UGS[0]]["rp"]["anterior"] is None


@pytest.mark.parametrize("delta", [-0.01, 0.01])
def test_validadores(delta):
    g = entrada(v48="0,00")
    r = r6(g)
    c.preparar(g, r)
    d = {"regua": g, "rp_por_ano": r}
    assert not calc.conferir_v24(d)
    alterado = deepcopy(d)
    alterado["rp_por_ano"]["por_ug"][0]["a_liquidar"] += delta
    assert rp.identidade_regua(alterado["rp_por_ano"], g)
    assert calc.conferir_v24(alterado)
    r["por_ne"][0]["a_liquidar"] += delta
    assert calc.conferir_v24(d)


def test_positivo_sem_48_e_26_parcial():
    g = entrada(v45="", v47="12,00")
    r = r6(g, vl="0,00", bloq="2,00")
    c.preparar(g, r)
    assert not g["cobertura_rp"]["sem_bloqueio"]
    av = gof_avisos.montar(dt.date.fromisoformat(DATA), 2026, g)
    for lista in av["por_omds"].values():
        assert {a["titulo"] for a in lista} == {"RPNP bloqueado", "Liquidado a pagar • parcela 26"}
        assert all(a["valor"] in (1, 2) for a in lista)


def test_prazo_tambem_no_fim_da_leitura():
    class Corpo:
        def read1(self, tamanho):
            return b""

    tempos = iter([1, 0])

    def resta():
        if not next(tempos):
            raise TimeoutError()

    with pytest.raises(TimeoutError):
        gof_http.corpo(Corpo(), resta)


@pytest.mark.parametrize(("a", "b"), [("2026-12-24", "2026-12-28"), ("2026-12-31", "2027-01-04")])
def test_feriado(a, b):
    assert gof_painel.dias_uteis_com_feriados(dt.date.fromisoformat(a), dt.date.fromisoformat(b)) == 1


@pytest.mark.parametrize("alvo", ["48", "valor", "revisao", "regua", "sem_regua", "sem_6315", "aviso"])
def test_conferir_alerta_com_6315_e_sem_48(alvo):
    g = entrada(v45="", v47="12,00")
    r = r6(g, vl="0,00", bloq="2,00")
    c.preparar(g, r)
    d = {
        "meta": {"hoje": DATA},
        "avisos": gof_avisos.montar(dt.date.fromisoformat(DATA), 2026, g, rp=r),
        "regua": g,
        "rp_por_ano": r,
    }
    assert not calc.conferir_v24(d)
    if alvo == "48":
        next(iter(c.unidades(g).values()))["rp"]["bloqueio_r6"] = None
    elif alvo == "valor":
        for lista in d["avisos"]["por_omds"].values():
            for aviso in lista:
                if aviso["titulo"] == "RPNP bloqueado":
                    aviso["valor"] = 999
    elif alvo == "revisao":
        del r["controle"]["revisao"]
    elif alvo == "sem_regua":
        del d["regua"]
    elif alvo == "regua":
        del g["controle_rp"]
    elif alvo == "sem_6315":
        r["por_ne"][0]["sem_6315"] = True
    else:
        for lista in d["avisos"]["por_omds"].values():
            lista[:] = [a for a in lista if a["titulo"] != "RPNP bloqueado"]
    assert calc.conferir_v24(d)


@pytest.mark.parametrize("v", ["0,001", "(0,001)", "-0,001"])
def test_recusar_fracao_centavo(v):
    with pytest.raises(ValueError):
        r6(entrada(v48="0,00"), bloq=v)


def ensaio_sinal(conta, neg, par):
    cab = ["531110100", "531210000", "631100000", "631200000", "631300000", "631400000", "631510000", "631980000"]

    def linha(u, ne, dia, cols):
        return "\t".join([u, ne, "FICTICIO", dia] + [cols.get(k, "0,00") for k in cab])

    rows = [
        "\t".join(["UG Executora", "NE CCor", "NE CCor - Favorecido", "Conta Contábil", *cab]),
        "",
        "\t".join(["", "", "", "NE - Dia Emissão"] + ["Movim. Líquido"] * 8),
    ]
    for u in UGS:
        ne = u + "000012025NE000001"
        val = {"531110100": 1200, "631100000": 1000, "631300000": 200}
        if u == UGS[0]:
            val[conta] = val.get(conta, 0) + neg
            mov = {conta: "(" + f"{neg / 100:.2f}".replace(".", ",") + ")"}
            if par:
                mov["631980000"] = "0,01"
                val = {"531110100": 1201, "631100000": 1, "631300000": 200, "631400000": 1000}
            rows.append(linha(u, ne, "11/12/2025", mov))
        rows.append(linha(u, ne, "NAO SE APLICA", {k: f"{v / 100:.2f}".replace(".", ",") for k, v in val.items()}))
        if par and u == UGS[0]:
            val["631980000"] = 1
        if u == UGS[0]:
            val[conta] -= neg
        rows.append(linha(u, "Total", "", {k: f"{v / 100:.2f}".replace(".", ",") for k, v in val.items()}))
    return ("\n".join(rows)).encode()


@pytest.mark.parametrize(
    "conta", ["531110100", "531210000", "631100000", "631200000", "631300000", "631400000", "631510000", "631980000"]
)
@pytest.mark.parametrize("neg", [1, 100])
def test_sinal_antes_da_soma(conta, neg):
    with pytest.raises(ValueError, match="negativo"):
        rp.calcular(ensaio_sinal(conta, neg, False), entrada(v48="0,00"), DATA)


def test_par_cancelamento_6311():
    bruto = ensaio_sinal("631100000", 1, True)
    g, b = amostra(v48="0,00")
    b = b.replace(
        UGS[0].encode() + b"\t0,00\t1,00\t10,00\t2,00\t12,00", UGS[0].encode() + b"\t0,00\t1,00\t0,00\t2,00\t2,00"
    )
    c.unidades(g)[UGS[0]][c.CHAVES["43"]] = 0
    c.anexar(g, b)
    r = rp.calcular(bruto, g, DATA)
    assert r["controle"]["cancelamentos_movimento"] == [{"ne": UGS[0] + "000012025NE000001", "centavos": 1}]
    for misto in [
        bruto.replace(b"FICTICIO", b"DIVERGENTE", 1),
        bruto.replace(b"FICTICIO", b""),
        b"\n".join(bruto.split(b"\n")[:3] + bruto.split(b"\n")[4:]),
        b"\n".join(bruto.split(b"\n")[:4] + bruto.split(b"\n")[5:]),
        bruto.replace(b"NAO SE APLICA", b"10/12/2025", 1),
        bruto.replace(b"11/12/2025", b"11/12/2024", 1),
        bruto.replace(b"NAO SE APLICA", b"", 1),
        bruto.replace(b"Movim. L", b"Saldo L"),
    ]:
        with pytest.raises(ValueError):
            rp.calcular(misto, g, DATA)


@pytest.mark.parametrize("parte", ["por_ne", "por_omds", "cancelamentos", "remover", "corte"])
def test_confronto_com_o_extrato_rp(parte):
    g = entrada(v48="0,00")
    origem = r6(g)
    r = deepcopy(origem)
    c.preparar(g, r)
    d = {"regua": g, "rp_por_ano": r}
    assert not calc.conferir_extrato_rp(d, origem)
    if parte == "por_ne":
        del r["por_ne"]
        assert calc.conferir_v24(d)
    elif parte == "por_omds":
        r["por_omds"].pop()
        assert calc.conferir_v24(d)
    elif parte == "cancelamentos":
        r["controle"]["cancelamentos_movimento"].append({"ne": "FICTICIA", "centavos": 1})
    elif parte == "remover":
        del d["rp_por_ano"]
    else:
        r["data_dado"] = "2026-12-23"
    assert calc.conferir_extrato_rp(d, origem)

def r6_excetuado(g, excetuado="3,00", conta="631810000"):
    """A nota passa parte do saldo a liquidar para a conta dos excetuados do cancelamento automático."""
    cab = "UG Executora\tNE CCor\t531110100\t631100000\t631200000\t631300000\t631530000\t" + conta
    dados = [cab, "", "\t".join(["Movim. Líquido"] * 8)]
    for u in UGS:
        valores = "\t".join(["12,00", "7,00", "0,00", "2,00", "0,00", excetuado])
        dados.append(u + "\t" + u + "000012025NE000001\t" + valores)
        dados.append(u + "\tTotal\t" + valores)
    return rp.calcular("\n".join(dados).encode(), g, DATA)


@pytest.mark.parametrize("conta", ["631810000", "631820000"])
def test_excetuado_do_cancelamento_compoe_o_item_43(conta):
    g = entrada(v48="0,00")
    r = r6_excetuado(g, conta=conta)
    c.preparar(g, r)
    assert all((x["a_liquidar"], x["excetuado"]) == (7.0, 3.0) for x in r["por_ug"])
    assert not calc.conferir_v24({"regua": g, "rp_por_ano": r})


@pytest.mark.parametrize("excetuado", ["2,99", "3,01", "(3,00)"])
def test_excetuado_errado_e_recusado(excetuado):
    with pytest.raises(ValueError):
        r6_excetuado(entrada(v48="0,00"), excetuado=excetuado)


@pytest.mark.parametrize("onde", ["por_ug", "detalhe"])
@pytest.mark.parametrize("delta", [-0.01, 0.01])
def test_recalculo_acusa_um_centavo_no_excetuado(onde, delta):
    g = entrada(v48="0,00")
    r = r6_excetuado(g)
    c.preparar(g, r)
    alvo = r["por_ug"] if onde == "por_ug" else r["controle"]["detalhe"]
    alvo[0]["excetuado"] += delta
    assert calc.conferir_v24({"regua": g, "rp_por_ano": r})


def test_recalculo_acusa_excetuado_trocado_com_outra_parcela():
    g = entrada(v48="0,00")
    r = r6_excetuado(g)
    c.preparar(g, r)
    alvo = r["por_ug"][0]
    alvo["excetuado"], alvo["em_liquidacao"] = 0.0, alvo["excetuado"]
    assert any("excetuado anual" in e for e in calc.conferir_v24({"regua": g, "rp_por_ano": r}))
