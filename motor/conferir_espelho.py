# -*- coding: utf-8 -*-
"""
conferir_espelho.py (v1, 02dez2026) — o espelho está igual ao padrão no que tem de ser igual? (regra 5 do PAINEL GOF DF)

Por que existe: em 02/12/2026 o rodapé do espelho mostrava «Motor v0.4» e o do padrão «Motor v0.5» com a mesma base
comum; a divergência passou pela sincronização inicial como «só texto». Replicar não pode depender de alguém lembrar:
esta conferência roda na CI e acusa sozinha.

Lê do config da OM (config/om.json ou GOF_CONFIG):
  "padrao_repo": "dono/painel-gof-df"        -> este repositório é ESPELHO: compara com a main do padrão e REPROVA
                                                (código 1) se algo de IDENTICOS ou a VERSAO_MOTOR divergir;
  "espelhos": ["dono/painel-gof-baaplog", ...] -> este repositório é o PADRÃO: compara com a main de cada espelho e
                                                só AVISA (o espelho atrasado é lembrete, não erro do padrão).
Sem nenhum dos dois campos: nada a conferir.
Compara (1) os arquivos de IDENTICOS, sem considerar CRLF; (2) a VERSAO_MOTOR do motor/gof_painel.py.
Repositórios públicos: lê por raw.githubusercontent.com, sem token. Falha de rede avisa e sai 0 (não segura a CI por
falha do GitHub). Uso: python motor/conferir_espelho.py
"""
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gof_config as cfg  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
# Código comum que padrão e espelhos têm de ter IGUAL, byte a byte (sem CRLF). Arquivo comum que ainda guarda módulo
# próprio do espelho entremeado (gof_painel.py, portao.sh, ci.yml, ...; P-097 do GCALC) fica fora até ser separado;
# dele só se confere a VERSAO_MOTOR. Arquivo novo de código comum entra nesta lista no mesmo PR que o cria.
IDENTICOS = (
    "motor/conferir_espelho.py",
    "motor/contratos_a_classificar.py",
    "motor/gof_avisos.py",
    "motor/gof_estado_tela.py",
    "motor/gof_painel_modelo.html",
    "motor/gof_painel_v24.js",
    "motor/gof_regua_tg.py",
    "motor/gof_rp_por_ano.py",
    "motor/gof_vedados_rpnp.py",
    "motor/gof_vigencia.py",
    "motor/gof_batimento.py",
    "motor/prova_navegador.py",
    "motor/resumo_execucao.py",
    "motor/verificar_rodape.py",
    "motor/verificar_saida.py",
    "tests/test_batimento.py",
    "tests/test_conferir_espelho.py",
    "tests/test_contratos_responsaveis.py",
    "tests/test_estado_tela.py",
    "tests/test_mutacao_portao.py",
    "tests/test_resumo_execucao.py",
)
RE_VERSAO = re.compile(r'^VERSAO_MOTOR\s*=\s*"([^"]+)"', re.M)


def normalizar(texto):
    return texto.replace("\r\n", "\n")


def versao_motor(texto):
    m = RE_VERSAO.search(texto or "")
    return m.group(1) if m else None


def comparar(ler_local, ler_remoto):
    """-> lista de divergências. ler_*(caminho) devolve o texto do arquivo ou None se não existir."""
    out = []
    for c in IDENTICOS:
        a, b = ler_local(c), ler_remoto(c)
        if a is None or b is None:
            out.append("%s: %s" % (c, "falta aqui" if a is None else "falta no outro repositório"))
        elif normalizar(a) != normalizar(b):
            out.append("%s: conteúdo diferente" % c)
    va, vb = versao_motor(ler_local("motor/gof_painel.py")), versao_motor(ler_remoto("motor/gof_painel.py"))
    if va != vb:
        out.append("VERSAO_MOTOR: aqui %s, no outro %s" % (va, vb))
    return out


def ler_local(caminho):
    p = RAIZ / caminho
    return p.read_text(encoding="utf-8") if p.exists() else None


def leitor_remoto(repo, ramo="main", tentativas=3):
    """Leitor de arquivo da main de um repositório público. Erro de rede persistente levanta OSError."""
    def ler(caminho):
        url = "https://raw.githubusercontent.com/%s/%s/%s" % (repo, ramo, caminho)
        for i in range(tentativas):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"user-agent": "painel-gof"}),
                                            timeout=30) as r:
                    return r.read().decode("utf-8")
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    return None
                if i == tentativas - 1:
                    raise OSError("HTTP %s em %s" % (e.code, url)) from e
            except urllib.error.URLError as e:
                if i == tentativas - 1:
                    raise OSError("%s em %s" % (e.reason, url)) from e
            time.sleep(2 * (i + 1))
        return None
    return ler


def main():
    om = cfg.carregar()
    padrao, espelhos = om.get("padrao_repo"), list(om.get("espelhos") or [])
    if not padrao and not espelhos:
        print("ESPELHO: config sem «padrao_repo» nem «espelhos»; nada a conferir")
        return 0
    alvos = [(padrao, True)] if padrao else [(e, False) for e in espelhos]
    rc = 0
    for repo, bloqueia in alvos:
        try:
            div = comparar(ler_local, leitor_remoto(repo))
        except OSError as e:
            print("::warning::ESPELHO: não consegui ler %s (%s); conferência pulada" % (repo, e))
            continue
        if not div:
            print("ESPELHO: igual a %s (%d arquivos e a VERSAO_MOTOR)" % (repo, len(IDENTICOS)))
            continue
        nivel = "error" if bloqueia else "warning"
        quem = ("este espelho está diferente do padrão %s: replicar (regra 5)" % repo if bloqueia else
                "o espelho %s está diferente do padrão: replicar no mesmo trabalho (regra 5-b)" % repo)
        print("::%s::ESPELHO: %s — %s" % (nivel, quem, "; ".join(div)))
        if bloqueia:
            rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
