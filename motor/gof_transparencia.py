# -*- coding: utf-8 -*-
"""
gof_transparencia.py — reserva do B1: empenhos (fase 1) das 6 UG do painel pela API do Portal da Transparência.

SOMENTE LEITURA. A chave da API vem de PORTAL_TRANSPARENCIA_API_KEY (segredo do repositório); NUNCA é impressa nem gravada.
Só entra no painel quando o TG está parado há mais de 2 dias úteis e o Portal é mais atual (gof_portal.py e gof_painel.py).
Saiu do antigo gcalc_transparencia.py (painel-mãe) em 30/11/2026, sem o vínculo NE -> pregão da carteira GCALC, que a DF
não usa. Biblioteca padrão + requests.
"""
import datetime as dt
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gof_config as cfg  # noqa: E402

BASE = "https://api.portaldatransparencia.gov.br/api-de-dados"
# UG -> OMDS (config/om.json): toda consulta inclui a UG secundária 167xxx
UGS = cfg.ug_para_chave_160_depois_167()
POR_PAGINA = 15
MAX_PAGINAS = 40  # teto de seguranca; se atingido, a coleta ABORTA o dia (nunca trunca em silencio)
PAUSA = 0.75


class Truncado(RuntimeError):
    pass


class ChaveRecusada(RuntimeError):
    """HTTP 401: a chave foi recusada (bloqueio por excesso de requisicoes, 8 h; e-mail do Portal de 15/12/2026) ou e invalida.
    Interrompe a coleta inteira na primeira ocorrencia: repetir os demais pares so gasta requisicoes contra uma chave suspensa."""


def chave_api():
    """Chave da API pela variável de ambiente. Nunca é impressa."""
    return os.environ.get("PORTAL_TRANSPARENCIA_API_KEY", "").strip()


def _pega(sess, headers, ug, dia, pag):
    import requests  # import tardio: os testes rodam sem rede
    for i in range(4):
        time.sleep(PAUSA)
        r = requests.get(BASE + "/despesas/documentos", headers=headers, timeout=60,
                         params={"unidadeGestora": ug, "dataEmissao": dia.strftime("%d/%m/%Y"), "fase": 1, "pagina": pag})
        if r.status_code == 200:
            return r.json()
        if r.status_code == 401:
            raise ChaveRecusada("HTTP 401 em %s %s p%d" % (ug, dia, pag))
        if r.status_code == 429:
            time.sleep(30 * (i + 1))
            continue
        if r.status_code in (400, 500, 502, 503, 504) and i < 3:
            # o Portal devolve 400/5xx esporadicos em pedidos validos (medido em 07/11/2026 no painel-mãe: 1 em ~2.700)
            time.sleep(5 * (i + 1))
            continue
        raise RuntimeError("HTTP %s em %s %s p%d" % (r.status_code, ug, dia, pag))
    raise RuntimeError("429 persistente em %s %s" % (ug, dia))


def coletar(inicio, fim, ugs=UGS):
    """Empenhos (fase 1) das UG, de `inicio` a `fim` (dias uteis). Devolve (registros, falhas)."""
    chave = chave_api()
    if not chave:
        raise RuntimeError("PORTAL_TRANSPARENCIA_API_KEY ausente")
    headers = {"chave-api-dados": chave, "Accept": "application/json"}
    regs, falhas = [], []
    dia = inicio
    while dia <= fim:
        if dia.weekday() < 5:
            for ug, nome in ugs.items():
                pag = 1
                try:
                    while True:
                        if pag > MAX_PAGINAS:
                            raise Truncado("mais de %d paginas em %s %s" % (MAX_PAGINAS, ug, dia))
                        d = _pega(None, headers, ug, dia, pag)
                        if not d:
                            break
                        regs += [dict(x, _ug=ug, _nome=nome) for x in d]
                        if len(d) < POR_PAGINA:
                            break
                        pag += 1
                except ChaveRecusada:
                    raise  # nao vira falha de par: interrompe a coleta (ver a classe)
                except (OSError, RuntimeError, ValueError, KeyError) as e:  # rede (requests herda de OSError), HTTP e JSON: registrada, nunca silenciada
                    falhas.append({"ug": ug, "dia": dia.isoformat(), "erro": str(e)[:120]})
        dia += dt.timedelta(days=1)
    return regs, falhas


def _data(s):
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return dt.datetime.strptime(str(s or "").strip(), fmt).date()
        except ValueError:
            continue
    return None


def _num(s):
    try:
        return float(str(s).replace(".", "").replace(",", "."))
    except (TypeError, ValueError):
        return 0.0
