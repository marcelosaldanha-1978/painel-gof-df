# -*- coding: utf-8 -*-
"""
gof_batimento.py (v1, 03dez2026) — batimento do vigia da ponte, para o rodapé da página (D-4 do vigia único, PAINEL GOF DF
LOG-191).

O vigia mora na ponte do TG (Apps Script, PonteTG.gs v1.5) e, a cada passada (de hora em hora, 05h às 13h), grava
`vigia_estado.json` na pasta da ponte: {om, versao, hora 'AAAA-MM-DD HH:mm', estado, nivel, detalhe}. Este passo da
montagem o lê pela conta de serviço (só leitura) e o guarda em dados/vigia/estado.json; o motor mostra a hora no rodapé
e marca o batimento velho. Assim a página acusa o vigia parado, e o vigia acusa a página parada.
Falha (rede, Drive, arquivo ausente ou ilegível) nunca derruba a montagem: mantém o arquivo anterior e sai 0.
Uso: python gof_batimento.py --saida ../dados/vigia/estado.json
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

NOME = "vigia_estado.json"
RE_HORA = re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$")
CAMPOS = ("om", "versao", "hora", "estado", "nivel", "detalhe")


def validar(bruto):
    """bytes do arquivo da pasta -> dict só com os campos conhecidos; ValueError se não for o batimento do vigia."""
    d = json.loads(bruto.decode("utf-8"))
    if not isinstance(d, dict) or not RE_HORA.match(str(d.get("hora") or "")) or not str(d.get("estado") or "").strip():
        raise ValueError("batimento sem hora 'AAAA-MM-DD HH:mm' ou sem estado")
    return {k: str(d.get(k) or "")[:300] for k in CAMPOS}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", required=True)
    o = ap.parse_args(argv)
    saida = Path(o.saida)
    try:
        import gof_google
        import gof_ponte_tg as pt

        tok = gof_google.token()
        arquivos = pt.listar_pasta(tok)
        if NOME not in arquivos:
            print("BATIMENTO: %s ainda não existe na pasta (vigia não instalado?); anterior mantido" % NOME)
            return 0
        d = validar(pt._get("https://www.googleapis.com/drive/v3/files/%s?alt=media" % arquivos[NOME], tok))
    except (OSError, ValueError, RuntimeError, KeyError) as e:
        print("BATIMENTO: falhou (%s: %s); anterior mantido" % (type(e).__name__, e))
        return 0
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    print("BATIMENTO: vigia %s às %s (%s)" % (d["om"], d["hora"], d["estado"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
