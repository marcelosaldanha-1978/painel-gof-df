"""Teste isolado das figuras. Não usa o conteúdo gerado como entrada."""

import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]
GERAR = BASE / "docs/figuras/gerar.py"


def hashes(pasta):
    return {
        arq.name: hashlib.sha256(arq.read_bytes()).hexdigest()
        for arq in pasta.glob("gof-*.svg")
    }


class Figuras(unittest.TestCase):
    def chamar(self, destino, *opcoes, sucesso=True):
        resultado = subprocess.run(
            [
                sys.executable,
                "-B",
                str(GERAR),
                "--institucional",
                str(destino),
                "--documentos",
                str(BASE),
                *opcoes,
            ],
            cwd=destino.parent,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(resultado.returncode == 0, sucesso, resultado.stderr)

    def test_regeneracao(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "primeiro", Path(tmp) / "segundo"
            self.chamar(a)
            self.chamar(b)
            referencia = hashes(a)
            self.assertEqual(len(referencia), 136)
            self.assertEqual(referencia, hashes(b))
            self.assertEqual(referencia, hashes(BASE / "docs/img"))
            antes = {f.name: f.stat().st_mtime_ns for f in a.iterdir()}
            self.chamar(a)
            self.assertEqual(antes, {f.name: f.stat().st_mtime_ns for f in a.iterdir()})

    def test_conferencia_nao_grava(self):
        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp) / "imagens"
            self.chamar(pasta, "--conferir", sucesso=False)
            self.assertFalse(pasta.exists())
            self.chamar(pasta)
            sentinela = pasta / "hero.svg"
            sentinela.write_bytes(b"arquivo historico de teste")
            self.chamar(pasta, "--conferir")
            imagem = pasta / "gof-hero.svg"
            imagem.write_bytes(b"alteracao de teste")
            self.chamar(pasta, "--conferir", sucesso=False)
            self.assertEqual(imagem.read_bytes(), b"alteracao de teste")
            self.chamar(pasta)
            self.chamar(pasta, "--conferir")
            self.assertEqual(sentinela.read_bytes(), b"arquivo historico de teste")
            extra = pasta / "gof-extra.svg"
            extra.write_bytes(b"extra")
            self.chamar(pasta, "--conferir", sucesso=False)
            self.assertTrue(extra.exists())


if __name__ == "__main__":
    unittest.main()
