# -*- coding: utf-8 -*-
"""gof_http.py — cliente HTTP das APIs públicas que a montagem lê (Compras.gov.br e PNCP).

Repete com espera crescente (e respeita o Retry-After em HTTP 429), cache opcional por URL e TLS sem a troca de chaves
pós-quântica, que o servidor do Contratos.gov.br derrubava em 30/11/2026. `num()` lê número pt-BR. Saiu do antigo gof_capacidade.py
(painel-mãe) em 30/11/2026, com o mesmo código, para o painel da DF não carregar a coleta de atas.
"""
import hashlib
import json
import os
import ssl
import time
import urllib.error
import urllib.request

ESPERA_MAXIMA = 60  # segundos: um Retry-After longo não prende a montagem
PRAZO = None  # time.monotonic() em que toda leitura tem de ter acabado (opcional): protege o tempo do passo da montagem
CACHE = None  # pasta de cache (opcional): cada URL respondida uma vez por coleta


def contexto_tls():
    """TLS sem a troca de chaves pós-quântica (X25519MLKEM768), padrão do OpenSSL 3.5 do Python 3.14 do GitHub Actions.
    Medido em 30/11/2026: com ela, o servidor do Contratos.gov.br derrubava a conexão
    («Connection reset by peer»; curl --curves X25519MLKEM768 = 000); sem ela, 200. Do PC (OpenSSL 3.0) nunca falhou.
    Onde o Python tem set_groups, os grupos ficam X25519, P-256 e P-384; sem ele (Python 3.14 do runner, medido em
    30/11/2026), set_ecdh_curve deixa só P-256. A verificação do certificado segue ligada."""
    ctx = ssl.create_default_context()
    if hasattr(ctx, "set_groups"):
        ctx.set_groups("X25519:P-256:P-384")
    else:
        ctx.set_ecdh_curve("prime256v1")
    return ctx


TLS = contexto_tls()


def _resta(limite):
    """Segundos para a próxima espera de rede, dentro do PRAZO."""
    resta = limite if PRAZO is None else min(limite, PRAZO - time.monotonic())
    if resta <= 0:
        raise TimeoutError("prazo total das leituras esgotado")
    return resta


def corpo(r, resta):
    """Corpo da resposta, em pedaços: `resta()` levanta exceção quando o prazo acaba, mesmo com o servidor respondendo aos poucos."""
    partes = []
    while True:
        resta()
        x = r.read1(1 << 16)
        if not x:
            if getattr(r, "length", None):  # read1 não acusa a conexão que caiu no meio
                raise OSError("resposta interrompida")
            return b"".join(partes)
        partes.append(x)


def http(url, tentativas=8, limite=120):
    if CACHE:
        arq = os.path.join(CACHE, hashlib.sha256(url.encode()).hexdigest() + ".json")
        if os.path.exists(arq):
            return json.load(open(arq, encoding="utf-8"))
    for i in range(tentativas):
        try:
            req = urllib.request.Request(url, headers={"accept": "application/json", "user-agent": "leitor-de-dados-publicos"})
            with urllib.request.urlopen(req, timeout=_resta(limite), context=TLS) as r:
                if r.status == 204:  # sem conteúdo (PNCP: contrato sem termo): resposta boa, não é falha
                    return None
                d = json.loads((r.read() if PRAZO is None else corpo(r, lambda: _resta(limite))).decode("utf-8"))
            if CACHE:
                with open(arq, "w", encoding="utf-8") as fo:
                    json.dump(d, fo, ensure_ascii=False)
            return d
        except Exception as e:  # noqa: BLE001 (rede pública instável; repete com espera)
            if i == tentativas - 1:
                raise RuntimeError("falha em %s: %s" % (url, e)) from e
            espera = 2 * (i + 1)
            if getattr(e, "code", None) == 429:  # limite de taxa da API: respeita Retry-After ou espera crescente
                ra = (getattr(e, "headers", None) or {}).get("Retry-After")
                espera = min(int(ra), ESPERA_MAXIMA) if ra and str(ra).isdigit() else 15 * (i + 1)
            if PRAZO is not None and time.monotonic() + espera >= PRAZO:
                raise RuntimeError("falha em %s: %s" % (url, e)) from e
            time.sleep(espera)


def num(v):
    if v is None or v == "":
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip()
    neg = s.startswith("-")
    s = s.lstrip("-").replace(".", "").replace(",", ".")
    return -float(s) if neg else float(s)
