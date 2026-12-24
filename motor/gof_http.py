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
import threading
import time
import urllib.error
import urllib.request

ESPERA_MAXIMA = 60  # segundos: um Retry-After longo não prende a montagem
PRAZO = None  # time.monotonic() em que toda leitura tem de ter acabado (opcional): protege o tempo do passo da montagem
VIA = None  # segunda via (Via), ligada só quando a rede deste servidor não chega aos sites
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


class Via:
    """Segunda via das leituras públicas de contratos: o serviço gof-df-via-contratos, na Cloudflare, faz o mesmo pedido de lá
    e devolve a resposta como veio. Serve à falha de rede deste servidor, nunca à recusa do site. O acesso é pelo comprovante que
    o GitHub emite para a execução (OIDC, vale minutos); GOF_VIA_ENSAIO o substitui em ensaio local."""
    CASAS = (("https://contratos.comprasnet.gov.br/transparencia/", "/transparencia/"),
             ("https://dadosabertos.compras.gov.br/", "/compras/"), ("https://pncp.gov.br/", "/pncp/"))
    PUBLICO, VALE = "gof-df-via-contratos", 120  # segundos de uso de cada comprovante

    def __init__(self, base):
        self.base, self._texto, self._ate, self._trava = base.rstrip("/"), "", 0.0, threading.Lock()

    def comprovante(self):
        with self._trava:
            if time.monotonic() >= self._ate:
                self._texto, self._ate = os.environ.get("GOF_VIA_ENSAIO") or self._pedir(), time.monotonic() + self.VALE
            return self._texto

    def _pedir(self):
        url, chave = os.environ.get("ACTIONS_ID_TOKEN_REQUEST_URL"), os.environ.get("ACTIONS_ID_TOKEN_REQUEST_TOKEN")
        if not url or not chave:
            raise OSError("segunda via: execução sem comprovante")
        req = urllib.request.Request("%s&audience=%s" % (url, self.PUBLICO), headers={"Authorization": "Bearer " + chave})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode("utf-8"))["value"]
        except (OSError, ValueError, KeyError) as e:
            raise OSError("segunda via: comprovante não emitido (%s)" % type(e).__name__) from None

    def rota(self, url):
        for origem, casa in self.CASAS:
            if url.startswith(origem):
                return self.base + casa + url[len(origem):], {"x-via-comprovante": self.comprovante()}
        return url, {}


def rota(url):
    """-> (endereço, cabeçalhos) por onde ler: o próprio site ou, se ligada, a segunda via."""
    return VIA.rota(url) if VIA else (url, {})


def erro_do_site(e):
    """A resposta de erro é do site? Pela segunda via, só a que traz x-via: site; as demais são defeito do caminho."""
    return VIA is None or (getattr(e, "headers", None) or {}).get("x-via") == "site"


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
            onde, mais = rota(url)
            req = urllib.request.Request(onde, headers={"accept": "application/json", "user-agent": "leitor-de-dados-publicos", **mais})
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
