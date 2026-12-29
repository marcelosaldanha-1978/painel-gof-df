"""Proteções de publicação e calendário. Nenhum acesso ao Drive ou ao Portal."""

import datetime as dt
import json
import shutil
import subprocess
from pathlib import Path

import gof_google
import gof_ponte_tg as pt
import gof_portal as portal
import gof_regua_tg as reg
import pytest
from test_rp_controle import DATA, UGS, entrada, r6, rp

FLUXO = Path(__file__).resolve().parents[1] / ".github/workflows/montagem.yml"


@pytest.mark.parametrize("codigo", [0, 2, 124])
@pytest.mark.parametrize("leitor", ["gof_regua_tg.py", "gof_rp_por_ano.py", "gof_ponte_tg.py"])
def test_erro_do_tg_reprova_o_passo_e_aciona_a_reserva(tmp_path, leitor, codigo):
    texto = FLUXO.read_text(encoding="utf8")
    trecho = next(t for t in texto.split("      - name:") if "python " + leitor in t)
    # o passo reprova (outcome = failure) sem parar a execução; a montagem recebe TG_OK=nao e usa a última leitura aprovada
    assert "continue-on-error: true" in trecho and "set -o pipefail" in trecho and "        id: " in trecho
    comando = next(linha.strip() for linha in trecho.splitlines() if "python " + leitor in linha)
    bash = Path("C:/Program Files/Git/bin/bash.exe")
    sh = str(bash) if bash.exists() else shutil.which("bash")
    assert sh
    teste = f"set -eo pipefail\npython() {{ return {codigo}; }}\n{comando}\necho LIBERADO\n"
    r = subprocess.run([sh, "--noprofile", "--norc", "-c", teste], cwd=tmp_path, text=True, capture_output=True)
    assert (r.returncode == 0) == (codigo == 0)
    assert ("LIBERADO" in r.stdout) == (codigo == 0)
    if codigo:
        assert "::error::" in r.stdout


def test_falha_do_tg_publica_com_reserva_e_mantem_o_alarme():
    y = FLUXO.read_text(encoding="utf8")
    assert "if: steps.b1.outcome == 'success'" in y and "if: steps.regua.outcome == 'success'" in y
    assert "TG_OK: ${{ steps.rp.outcome == 'success' && 'sim' || 'nao' }}" in y and "extra=(--tg-falhou)" in y
    alarme = y[y.index("  alarme:"):]
    assert "needs: [montar, publicar]" in alarme and "outputs.reserva == 'sim'" in alarme and "exit 1" in alarme


@pytest.mark.parametrize("dia,erro", [("2026-12-25", True), ("2026-12-25", False), ("2026-12-24", False)])
def test_mesmo_dia_reenvio_com_regua_inalterada(tmp_path, monkeypatch, dia, erro):
    monkeypatch.setenv("GOF_RECALCULAR", "1")
    g = entrada(v48="0,00")
    alvo, fonte = tmp_path / "r6", tmp_path / "r1"
    alvo.write_text(json.dumps(r6(g)), encoding="utf8")
    fonte.write_text(json.dumps(g), encoding="utf8")
    antigo = alvo.read_bytes()
    linhas = [
        "UG Executora\tNE CCor\t531110100\t631100000\t631200000\t631300000\t631530000",
        "",
        "\t".join(["Movim. Líquido"] * 7),
    ]
    for u in UGS:
        val = "12,00\t9,99\t0,00\t2,00\t0,01" if erro and u == "160285" else "12,00\t10,00\t0,00\t2,00\t0,00"
        linhas.extend([u + "\t" + u + "000012025NE000001\t" + val, u + "\tTotal\t" + val])
    monkeypatch.setattr(gof_google, "token", lambda: "simulado")
    monkeypatch.setattr(pt, "listar_pasta", lambda _, **kw: {dia + "_rpnp_por_ne.csv": "r6"})
    monkeypatch.setattr(pt, "_get", lambda *_: "\n".join(linhas).encode())
    rc = rp.main(["--regua", str(fonte), "--saida", str(alvo)])
    assert json.loads(fonte.read_bytes())["data_dado"] == DATA
    if erro or dia == "2026-12-24":
        assert rc == 2 and alvo.read_bytes() == antigo
    else:
        assert rc == 0 and json.loads(alvo.read_bytes())["data_dado"] == DATA


def test_regua_recalculo_anterior_recusado(tmp_path, monkeypatch):
    monkeypatch.setenv("GOF_RECALCULAR", "1")
    alvo = tmp_path / "r1"
    alvo.write_text(json.dumps(entrada(v48="0,00")), encoding="utf8")
    antigo = alvo.read_bytes()
    monkeypatch.setattr(gof_google, "token", lambda: "simulado")
    monkeypatch.setattr(pt, "listar_pasta", lambda _, **kw: {"2026-12-24_" + k + ".csv": k for k in reg.CHAVES})
    monkeypatch.setattr(pt, "_get", lambda *_: pytest.fail("não deveria baixar corte velho"))
    assert reg.main(["--saida", str(alvo)]) == 2
    assert alvo.read_bytes() == antigo


@pytest.mark.parametrize(
    "instante,fim",
    [
        ("2026-12-26T00:00:00+00:00", "2026-12-25"),
        ("2027-01-01T02:59:59+00:00", "2026-12-31"),
        ("2027-01-01T03:00:00+00:00", "2027-01-01"),
    ],
)
def test_portal_data_local(tmp_path, monkeypatch, instante, fim):
    utc = dt.datetime.fromisoformat(instante)

    class Relogio(dt.datetime):
        @classmethod
        def now(cls, tz=None):
            assert tz is not None
            return utc.astimezone(tz)

    monkeypatch.setattr(portal.dt, "datetime", Relogio)
    monkeypatch.setattr(portal.tr, "coletar", lambda *_: ([], []))
    monkeypatch.setattr(portal.gp, "gerar_extrato", lambda *a: {"fonte": a[-1], "ne": []})
    assert portal.main(["--saida", str(tmp_path)]) == 0
    resumo = json.loads((tmp_path / portal.ARQ).read_bytes())
    assert resumo["fonte"].endswith("em " + fim)
    assert resumo["meta"]["janela"][-1] == fim
    assert resumo["meta"]["coletado_em"].startswith(fim)
    assert resumo["meta"]["coletado_em"].endswith("-03:00")
    assert (tmp_path / fim / portal.ARQ).exists()
