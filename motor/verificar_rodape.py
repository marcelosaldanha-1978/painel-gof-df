# -*- coding: utf-8 -*-
"""
verificar_rodape.py (v1, 02dez2026) — portão do rodapé «Fontes e método» (P-021 do PAINEL GOF DF), antes de cada publicação.

O rodapé é gerado pelo motor em `meta.rodape` (gof_painel.rodape) e o navegador só o desenha. Este portão reprova se:
  - uma fonte não tem nome de bloco, caminho, data do dado (AAAA-MM-DD) ou sha256 (64 hex);
  - dois itens das fontes têm o mesmo caminho ou o mesmo bloco (nome de arquivo repetido sem qualificador);
  - um texto do rodapé tem palavra repetida em sequência («etiqueta etiqueta», «Etiqueta: etiqueta»);
  - a versão não traz o commit do código (meta.commit, 7 a 40 hex) ou é só o literal da versão do motor;
  - o texto cita assinatura («assinatura «X»») ou ponte («ponte «X»») que não está no config da OM, ou cita pendência
    de outro projeto («P-041»);
  - a frase de dado pessoal não é a que o config manda (gof_config.frase_dado_pessoal);
  - o index.html não desenha o rodapé a partir de meta.rodape.
Uso: python verificar_rodape.py --saida <pasta com dados.json e index.html>. Sai com código 1 em qualquer falha.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gof_config as cfg  # noqa: E402

RE_DATA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
RE_SHA = re.compile(r"^[0-9a-f]{64}$")
RE_COMMIT = re.compile(r"^[0-9a-f]{7,40}$")
RE_DUPLA = re.compile(r"\b([^\W\d_]{2,})[\s:,;]+\1\b", re.I | re.U)  # só palavras (sem números: «2026, 2026» é legítimo)  # palavra repetida em sequência (espaço, dois-pontos, vírgula)
RE_NOME = re.compile(r"\b(assinaturas?|ponte|pela)\s+((?:«[^»]+»(?:,\s*|\s+e\s+)?)+)", re.I)
RE_PENDENCIA = re.compile(r"\bP-\d{3}\b")


def textos(rd):
    out = [rd.get("dado_pessoal") or "", rd.get("versao") or "", rd.get("vigia") or ""] + list(rd.get("linhas") or [])
    for f in rd.get("fontes") or []:
        out.append("%s: %s" % (f.get("bloco") or "", f.get("caminho") or ""))
    return out


def verificar(dados, pagina=None, config=None):
    """-> lista de falhas (vazia = aprovado)."""
    falhas = []
    m = dados.get("meta") or {}
    rd = m.get("rodape")
    if not isinstance(rd, dict):
        return ["meta.rodape ausente: o rodapé tem de ser gerado pelo motor"]
    fontes = rd.get("fontes") or []
    if not fontes:
        falhas.append("rodapé sem fontes")
    for i, f in enumerate(fontes, 1):
        if not str(f.get("bloco") or "").strip():
            falhas.append("fonte %d sem nome de bloco" % i)
        if not str(f.get("caminho") or "").strip():
            falhas.append("fonte %d sem caminho" % i)
        if not RE_DATA.match(str(f.get("data_dado") or "")):
            falhas.append("fonte %d (%s) sem data do dado" % (i, f.get("bloco")))
        if not RE_SHA.match(str(f.get("sha256") or "")):
            falhas.append("fonte %d (%s) sem sha256" % (i, f.get("bloco")))
    for campo in ("caminho", "bloco"):
        vistos = [str(f.get(campo) or "") for f in fontes]
        rep = sorted({v for v in vistos if v and vistos.count(v) > 1})
        if rep:
            falhas.append("fontes com o mesmo %s, sem qualificador: %s" % (campo, ", ".join(rep)))
    for t in textos(rd):
        d = RE_DUPLA.search(t)
        if d:
            falhas.append("palavra repetida no rodapé: «%s»" % d.group(0))
        if RE_PENDENCIA.search(t):
            falhas.append("rodapé cita pendência de projeto: %s" % RE_PENDENCIA.search(t).group(0))
    commit = str(m.get("commit") or "")
    versao = str(rd.get("versao") or "")
    if not RE_COMMIT.match(commit):
        falhas.append("versão sem o commit do código (meta.commit = %r)" % (m.get("commit"),))
    elif commit not in versao:
        falhas.append("versão do rodapé sem o commit %s: %r" % (commit, versao))
    if versao.strip() in ("", "Motor v%s" % m.get("versao_motor")):
        falhas.append("versão do rodapé é texto fixo: %r" % versao)
    aceitos = cfg.nomes_do_config(config)
    for t in rd.get("linhas") or []:
        for mm in RE_NOME.finditer(t):
            for nome in re.findall(r"«([^»]+)»", mm.group(2)):
                if nome not in aceitos:
                    falhas.append("rodapé cita %s «%s», que não está no config da OM" % (mm.group(1).lower(), nome))
    esperada = cfg.frase_dado_pessoal(config)
    if rd.get("dado_pessoal") != esperada:
        falhas.append("frase de dado pessoal incoerente com o config: %r (esperada %r)" % (rd.get("dado_pessoal"), esperada))
    if pagina is not None:
        if "D.meta.rodape" not in pagina:
            falhas.append("index.html não desenha o rodapé a partir de meta.rodape")
        outra = "Sem dado pessoal por construção." if esperada != "Sem dado pessoal por construção." else None
        fora = re.sub(r'<script type="application/json" id="dados">.*?</script>', "", pagina, flags=re.S)
        if outra and outra in fora:
            falhas.append("index.html traz frase fixa de dado pessoal: %r" % outra)
    return falhas


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", required=True)
    o = ap.parse_args(argv)
    s = Path(o.saida)
    dados = json.loads((s / "dados.json").read_text(encoding="utf-8"))
    pagina = (s / "index.html").read_text(encoding="utf-8")
    falhas = verificar(dados, pagina)
    if falhas:
        print("RODAPE: %d falha(s)" % len(falhas))
        for f in falhas:
            print("  - " + f)
        return 1
    rd = dados["meta"]["rodape"]
    print("RODAPE: ok (%d fontes com bloco, data e sha256; %s; nomes do config; %s)"
          % (len(rd["fontes"]), rd["versao"], rd["dado_pessoal"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
