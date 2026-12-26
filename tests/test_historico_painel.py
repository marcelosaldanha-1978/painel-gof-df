"""Executa só a cópia e o manifesto de montagem.yml, sem comandos de Git ou publicação."""
import hashlib
import os
import shutil
import subprocess
from pathlib import Path
from textwrap import dedent

import pytest

RAIZ = Path(__file__).resolve().parents[1]
FLUXO = RAIZ / ".github/workflows/montagem.yml"
ARQUIVOS = ("dados.json", "index.html")


def gravar(pasta, dia, antes=""):
    bash = "bash"
    if os.name == "nt":
        # No Windows, preferir o Bash do Git ao iniciador do WSL.
        bash = str(Path(shutil.which("git")).resolve().parents[1] / "bin/bash.exe")
    fluxo = FLUXO.read_text(encoding="utf-8")
    inicio = fluxo.index('          mkdir -p "dados/painel/$hoje"')
    fim = fluxo.index("          git add dados/painel", inicio)
    trecho = dedent(fluxo[inicio:fim])
    assert "git " not in trecho
    script = 'set -euo pipefail\nhoje="$1"\n' + antes + "\n" + trecho
    return subprocess.run([bash, "--noprofile", "--norc", "-c", script, "historico", dia],
                          cwd=pasta, capture_output=True, text=True, encoding="utf-8", errors="replace")


def preparar(pasta, versao):
    saida = pasta / "saida"
    saida.mkdir(exist_ok=True)
    for nome in ARQUIVOS:
        (saida / nome).write_bytes(f"amostra {nome} {versao}\n".encode())
    return {nome: (saida / nome).read_bytes() for nome in ARQUIVOS}


def test_manifesto_nao_inclui_a_si_mesmo(tmp_path):
    """Primeira montagem, repetição idêntica, carga nova e dia seguinte, sem reescrever o anterior."""
    historico = tmp_path / "dados/painel"
    esperado = {}
    for dia, versao in (("2026-12-25", 1), ("2026-12-25", 1), ("2026-12-25", 2), ("2026-12-26", 3)):
        dados = preparar(tmp_path, versao)
        r = gravar(tmp_path, dia)
        assert r.returncode == 0, r.stderr
        # O vigia HC02 usa a linha com o nome literal ./index.html.
        lista = "".join(f"{hashlib.sha256(b).hexdigest()}  ./{nome}\n" for nome, b in dados.items())
        esperado[dia] = {**dados, "SHA256SUMS": lista.encode()}
        for data, conteudos in esperado.items():
            for nome, corpo in conteudos.items():
                assert (historico / data / nome).read_bytes() == corpo
        for nome, corpo in dados.items():
            assert (historico / "ultimo" / nome).read_bytes() == corpo


@pytest.mark.parametrize("falha", [
    'command cp "$@"; printf x >> "dados/painel/$hoje/index.html"',
    'if [[ "$3" == dados/painel/ultimo/ ]]; then command cp "$2" "$3"; else command cp "$@"; fi',
])
def test_copia_danificada_interrompe_antes_do_registro(tmp_path, falha):
    preparar(tmp_path, 1)
    # Simula um HTML alterado ou uma cópia que informa sucesso, mas omite o JSON de ultimo.
    antes = 'cp() { ' + falha + '; }'
    r = gravar(tmp_path, "2026-12-25", antes)
    assert r.returncode != 0
    assert not (tmp_path / "dados/painel/2026-12-25/SHA256SUMS").exists()
