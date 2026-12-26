"""Prova de acesso e de formato da página pública, sem executar a coleta de produção."""
import errno
import socket
import ssl
from time import monotonic
from urllib.error import HTTPError, URLError

from gof_pagina_publica import SemTempo, Transparencia


def main():
    # Uma única abertura com validação das colunas e do formulário. Não usar a rotina da montagem,
    # que absorve erros na reserva e pode classificar uma exceção do programa como falha de rede.
    try:
        Transparencia(limite=15, tentativas=1, ate=monotonic() + 30)._abrir()
    except HTTPError as exc:
        if exc.code not in (408, 429, 500, 502, 503, 504):
            raise
        print(f"::warning::Página de contratos indisponível (HTTP {exc.code}). Sem nova tentativa.")
    except (SemTempo, TimeoutError):
        print("::warning::Prazo esgotado ao consultar a página de contratos.")
    except (URLError, ConnectionError, socket.gaierror, ssl.SSLEOFError) as exc:
        causa = exc.reason if isinstance(exc, URLError) else exc
        if not isinstance(causa, (TimeoutError, ConnectionError, socket.gaierror, ssl.SSLEOFError)) and not (
            isinstance(causa, OSError) and causa.errno in {errno.ENETUNREACH, errno.EHOSTUNREACH, errno.ENETDOWN}
        ):
            raise
        print(f"::warning::Sem conexão com a página de contratos ({type(causa).__name__}).")
    else:
        print("Página de contratos acessível, formulário e colunas reconhecidos.")


if __name__ == "__main__":
    main()
