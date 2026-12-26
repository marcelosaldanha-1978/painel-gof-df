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
    e devolve a resposta como veio. Vale só para os `sites` que a rede deste servidor não alcança; os demais seguem direto, e
    site que recusou nunca entra. O acesso é pelo comprovante que o GitHub emite para a execução (OIDC, vale minutos);
    GOF_VIA_ENSAIO o substitui em ensaio local."""
    CASAS = {"https://contratos.comprasnet.gov.br/": "/", "https://dadosabertos.compras.gov.br/": "/compras/",
             "https://pncp.gov.br/": "/pncp/"}
    PUBLICO, VALE, ESPERA = "gof-df-via-contratos", 120, 20  # segundos de uso de cada comprovante e de espera por ele

    def __init__(self, base, sites=None):
        self.base, self.sites = base.rstrip("/"), set(self.CASAS if sites is None else sites)
        self._texto, self._ate, self._trava = "", 0.0, threading.Lock()

    def comprovante(self):
        with self._trava:  # a falha também fica guardada: um leitor espera pelo emissor, os outros não somam esperas
            if time.monotonic() >= self._ate:
                self._texto = os.environ.get("GOF_VIA_ENSAIO") or self._pedir()
                self._ate = time.monotonic() + self.VALE
            if not self._texto:
                raise OSError("segunda via: sem comprovante da execução")
            return self._texto

    def _pedir(self):
        """-> comprovante, ou "" se o GitHub não o emitir."""
        url, chave = os.environ.get("ACTIONS_ID_TOKEN_REQUEST_URL"), os.environ.get("ACTIONS_ID_TOKEN_REQUEST_TOKEN")
        if not url or not chave:
            return ""
        fim = time.monotonic() + self.ESPERA
        if PRAZO is not None:
            fim = min(fim, PRAZO)
        try:
            req = urllib.request.Request("%s&audience=%s" % (url, self.PUBLICO), headers={"Authorization": "Bearer " + chave})
            with urllib.request.urlopen(req, timeout=ate(fim)()) as r:
                return str(json.loads(corpo(r, ate(fim)).decode("utf-8"))["value"])
        except Exception:  # noqa: BLE001 (o texto do erro pode trazer o endereço com a chave: não sai daqui)
            return ""

    def rota(self, url):
        site = site_de(url)
        if site not in self.sites:
            return url, {}
        if site in RECUSOU:  # a recusa do site vale também para as leituras que faltam
            raise urllib.error.HTTPError(url, 403, "o site recusou o acesso nesta montagem", {"x-via": "site"}, None)
        return self.base + self.CASAS[site] + url[len(site):], {"x-via-comprovante": self.comprovante()}


ESPERA_MAXIMA = 60  # limite do leitor de páginas públicas
RECUSOU = set()  # sites que recusaram uma leitura (401, 403 ou 429) nesta montagem: não passam pela segunda via


def site_de(url):
    return next((s for s in Via.CASAS if url.startswith(s)), "")


def ate(fim):
    """-> função que diz quantos segundos restam até `fim`; passou, TimeoutError."""
    def resta():
        s = fim - time.monotonic()
        if s <= 0:
            raise TimeoutError("prazo esgotado")
        return s
    return resta


def rota(url):
    """-> (endereço, cabeçalhos) por onde ler: o próprio site ou, se ligada para ele, a segunda via."""
    site = site_de(url)
    if site and site in RECUSOU:
        raise urllib.error.HTTPError(url, 403, "recusa registrada nesta montagem", {"x-via": "site"}, None)
    return VIA.rota(url) if VIA else (url, {})


def codigo_do_site(e, url, *, registrar=True):
    """Código HTTP que o site respondeu, e a recusa fica anotada. Pela segunda via, só a resposta com x-via: site é do site;
    as demais são defeito do caminho -> None."""
    codigo = getattr(e, "code", None)
    if codigo and VIA and site_de(url) in VIA.sites and (getattr(e, "headers", None) or {}).get("x-via") != "site":
        return None
    if registrar and codigo in (401, 403, 429):
        RECUSOU.add(site_de(url))
    return codigo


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
        resta()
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
        if site_de(url) and site_de(url) in RECUSOU:
            raise RuntimeError("fonte já recusou a leitura nesta montagem")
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
            codigo = codigo_do_site(e, url)
            if codigo in (401, 403, 429) or i == tentativas - 1 or VIA and site_de(url) in VIA.sites & RECUSOU:
                raise RuntimeError("falha em %s: %s" % (url, e)) from e
            espera = 2 * (i + 1)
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
