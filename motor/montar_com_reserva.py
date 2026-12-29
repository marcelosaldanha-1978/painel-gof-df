# -*- coding: utf-8 -*-
"""
montar_com_reserva.py (v1, 29dez2026) — monta a página com a leitura nova e, se ela não passar, com a última aprovada.

Até 29/12/2026 qualquer divergência em um bloco do Tesouro Gerencial parava a página inteira, contratos junto (parada de
29/12, conta 6318). Agora cada CONJUNTO de dados tem reserva: a última leitura aprovada, que é a do commit atual.
  tg        execução, liquidação, régua, restos a pagar e aviso 8: andam juntos, porque se conferem entre si
  publicas  contratos e Portal da Transparência
Ordem: tudo novo; TG na reserva; públicas na reserva; as duas na reserva. Vale a primeira que passar em TODOS os portões de
portao.sh; nenhum portão é afrouxado. Se nem a última leitura aprovada passar, o defeito é do código: sai com erro e nada
é publicado. A leitura recusada não é apagada: fica na pasta temporária da execução.
dados/vigia/montagem.json diz à página o que ficou na reserva e desde quando; `reserva=sim` no GITHUB_OUTPUT mantém o alarme.
Uso: python motor/montar_com_reserva.py --saida saida [--tg-falhou] [--hoje AAAA-MM-DD]
"""
import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CONJUNTOS = {"tg": ("dados/execucao", "dados/liquidacao", "dados/encerramento"),
             "publicas": ("dados/contratos/contratos.json", "dados/portal/extrato_portal.json")}
SITUACAO = "dados/vigia/montagem.json"
ORDEM = ((), ("tg",), ("publicas",), ("tg", "publicas"))


def _copiar(origem, destino):
    """Deixa `destino` igual a `origem` (arquivo ou pasta); ausente na origem = ausente no destino."""
    if destino.is_dir():
        shutil.rmtree(destino)
    elif destino.exists():
        destino.unlink()
    if origem.is_dir():
        shutil.copytree(origem, destino)
    elif origem.exists():
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(origem, destino)


def guardar(raiz, tmp):
    """Cópias da leitura nova (árvore de trabalho) e da aprovada (commit atual) em tmp/nova e tmp/aprovada."""
    caminhos = [c for cs in CONJUNTOS.values() for c in cs]
    for c in caminhos:
        _copiar(raiz / c, tmp / "nova" / c)
    no_commit = [c for c in caminhos if subprocess.run(["git", "ls-tree", "HEAD", "--", c], cwd=raiz, check=True,
                                                       capture_output=True, text=True).stdout.strip()]
    (tmp / "aprovada").mkdir(parents=True, exist_ok=True)
    if no_commit:
        pacote = tmp / "aprovada.tar"
        subprocess.run(["git", "archive", "-o", str(pacote), "HEAD", "--", *no_commit], cwd=raiz, check=True)
        shutil.unpack_archive(str(pacote), str(tmp / "aprovada"), filter="data")


def por_no_lugar(raiz, tmp, reserva):
    for nome, caminhos in CONJUNTOS.items():
        for c in caminhos:
            _copiar(tmp / ("aprovada" if nome in reserva else "nova") / c, raiz / c)


def registrar(raiz, reserva, hoje):
    """Situação para a página. `desde` traz, por conjunto, o primeiro dia seguido na reserva."""
    p = raiz / SITUACAO
    antes = {}
    try:
        antes = json.loads(subprocess.run(["git", "show", "HEAD:" + SITUACAO], cwd=raiz, check=True, capture_output=True,
                                          text=True).stdout)
    except (subprocess.CalledProcessError, ValueError):
        antes = {}
    ja = antes.get("desde") if isinstance(antes.get("desde"), dict) else {}
    desde = {parte: ja.get(parte) or hoje for parte in sorted(reserva)}
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"partes": sorted(reserva), "desde": desde}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def montar(raiz, saida, hoje, tg_falhou, portao):
    """-> reserva usada (tupla), ou None se nenhuma combinação passou. `portao(saida, hoje)` devolve True se aprovou."""
    tmp = Path(tempfile.mkdtemp(prefix="leituras_"))
    guardar(raiz, tmp)
    for reserva in ORDEM:
        if tg_falhou and "tg" not in reserva:
            continue
        por_no_lugar(raiz, tmp, reserva)
        registrar(raiz, reserva, hoje)
        print("MONTAGEM: tentando com %s" % ("tudo novo" if not reserva else "última leitura aprovada de " + " e ".join(reserva)), flush=True)
        if portao(saida, hoje):
            if reserva:
                print("MONTAGEM: publicável com reserva de %s; leitura recusada em %s" % (" e ".join(reserva), tmp / "nova"))
            return reserva
    return None


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", required=True)
    ap.add_argument("--tg-falhou", action="store_true", help="um passo do TG saiu com erro: nem tentar a leitura nova dele")
    ap.add_argument("--hoje", default=dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))).date().isoformat())
    o = ap.parse_args(argv)

    def portao(saida, hoje):
        return subprocess.run(["bash", "motor/portao.sh", saida, hoje], cwd=RAIZ).returncode == 0

    reserva = montar(RAIZ, o.saida, o.hoje, o.tg_falhou, portao)
    if reserva is None:
        print("MONTAGEM: nem a última leitura aprovada passou nos portões; nada a publicar", file=sys.stderr)
        return 1
    destino = os.environ.get("GITHUB_OUTPUT")
    if destino:
        with open(destino, "a", encoding="utf-8") as f:
            f.write("reserva=%s\n" % ("sim" if reserva else "nao"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
