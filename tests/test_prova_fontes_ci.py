import errno
import socket
import ssl
from urllib.error import HTTPError, URLError

import prova_fontes_ci as prova
import pytest


def http(codigo):
    return HTTPError("https://example.invalid/", codigo, "erro", {}, None)


def simular(monkeypatch, exc):
    def abrir(self):
        if exc is not None:
            raise exc

    monkeypatch.setattr(prova.Transparencia, "_abrir", abrir)


@pytest.mark.parametrize("erro", [
    http(408), http(429), http(503), TimeoutError(), prova.SemTempo(), ConnectionResetError(),
    URLError(socket.gaierror()), URLError(OSError(errno.ENETUNREACH, "sem rota")), URLError(TimeoutError()),
])
def test_indisponibilidade_externa_avisa(monkeypatch, capsys, erro):
    simular(monkeypatch, erro)
    prova.main()
    assert "::warning::" in capsys.readouterr().out


@pytest.mark.parametrize("erro", [
    http(401), http(403), http(404), URLError(ssl.SSLCertVerificationError()), TypeError(), KeyError(),
    RuntimeError(), ValueError("formato"), AttributeError(), FileNotFoundError(), URLError("desconhecido"),
])
def test_codigo_formato_acesso_e_certificado_reprovam(monkeypatch, erro):
    simular(monkeypatch, erro)
    with pytest.raises(type(erro)):
        prova.main()


def test_sucesso_sem_aviso(monkeypatch, capsys):
    simular(monkeypatch, None)
    prova.main()
    assert "::warning::" not in capsys.readouterr().out
