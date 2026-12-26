# -*- coding: utf-8 -*-
"""Segunda via da leitura dos contratos: quando liga, por onde vai e o que não pode ser confundido com recusa do site."""
import email.message
import errno
import http.client
import importlib.util
import io
import json
import socket
import ssl
import urllib.error

import gof_contratos as C
import gof_pagina_publica as P
import pytest

BASE = "https://via.invalid"
_spec = importlib.util.spec_from_file_location("contratos_sem_dubles", C.__file__)
ORIGINAL = importlib.util.module_from_spec(_spec)  # alcanca e provar_via de verdade: o conftest troca as de C
_spec.loader.exec_module(ORIGINAL)


def erro(codigo, **cab):
    h = email.message.Message()
    for k, v in cab.items():
        h[k.replace("_", "-")] = v
    return urllib.error.HTTPError("u", codigo, "erro", h, None)


@pytest.fixture
def ensaio(monkeypatch):
    monkeypatch.setenv("GOF_VIA_ENSAIO", "comprovante")


def test_rota_troca_so_os_tres_sites_e_leva_o_comprovante(ensaio, monkeypatch):
    assert C.cap.rota(P.PAGINA) == (P.PAGINA, {})
    monkeypatch.setattr(C.cap, "VIA", C.cap.Via(BASE + "/"))
    cab = {"x-via-comprovante": "comprovante"}
    assert C.cap.rota(P.PAGINA + "/7") == (BASE + "/transparencia/contratos/7", cab)
    assert C.cap.rota("https://pncp.gov.br/api/x?a=1") == (BASE + "/pncp/api/x?a=1", cab)
    assert C.cap.rota("https://dadosabertos.compras.gov.br/m/1") == (BASE + "/compras/m/1", cab)
    for fora in ("https://exemplo.invalid/x", "https://pncp.gov.br.exemplo.invalid/x"):  # o comprovante não sai daqui
        assert C.cap.rota(fora) == (fora, {})


CONTRATOS, COMPRAS, PNCP = C.cap.Via.CASAS


@pytest.mark.parametrize("fora, base, recusou, via, liga", [
    ({CONTRATOS}, BASE, set(), "", {CONTRATOS}), ({CONTRATOS, PNCP}, BASE, set(), "", {CONTRATOS, PNCP}), ({PNCP}, BASE, set(), "", {PNCP}),
    (set(), BASE, set(), "", None), ({CONTRATOS}, "", set(), "", None), ({CONTRATOS}, None, set(), "", None),
    ({CONTRATOS, PNCP}, BASE, {PNCP}, "", {CONTRATOS}),   # quem recusou não passa pela via
    ({CONTRATOS, PNCP}, BASE, {CONTRATOS}, "", None),
    ({CONTRATOS}, BASE, set(), "HTTP 511", None)])        # serviço com defeito não toma o lugar da leitura direta
def test_liga_site_a_site_so_sem_rede_sem_recusa_e_com_o_servico_bom(ensaio, monkeypatch, fora, base, recusou, via, liga):
    monkeypatch.setattr(C, "alcanca", lambda url, **k: C.cap.site_de(url) not in fora)
    monkeypatch.setattr(C, "via_responde", lambda v, s: via)
    C.cap.RECUSOU.update(recusou)
    C.ligar_via(base)
    assert (C.cap.VIA and C.cap.VIA.sites) == liga


def test_sem_comprovante_segue_pela_direta(monkeypatch, capsys):
    for k in ("GOF_VIA_ENSAIO", "ACTIONS_ID_TOKEN_REQUEST_URL", "ACTIONS_ID_TOKEN_REQUEST_TOKEN"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(C, "alcanca", lambda url, **k: False)
    C.ligar_via(BASE)
    assert C.cap.VIA is None and "não respondeu" in capsys.readouterr().out


@pytest.fixture
def github(monkeypatch):
    monkeypatch.delenv("GOF_VIA_ENSAIO", raising=False)
    monkeypatch.setenv("ACTIONS_ID_TOKEN_REQUEST_URL", "https://gh.invalid/t?v=1")
    monkeypatch.setenv("ACTIONS_ID_TOKEN_REQUEST_TOKEN", "segredo")


def test_comprovante_vem_do_github_uma_vez(github, monkeypatch):
    pedidos = []

    def abrir(req, timeout):
        pedidos.append((req.full_url, req.get_header("Authorization"), timeout <= 20))
        return io.BytesIO(json.dumps({"value": "abc"}).encode())
    monkeypatch.setattr(C.cap.urllib.request, "urlopen", abrir)
    v = C.cap.Via(BASE)
    assert v.comprovante() == v.comprovante() == "abc"
    assert pedidos == [("https://gh.invalid/t?v=1&audience=gof-df-via-contratos", "Bearer segredo", True)]


@pytest.mark.parametrize("falha", [OSError("segredo"), http.client.IncompleteRead(b""), http.client.BadStatusLine("x"), None])
def test_emissor_com_defeito_e_pedido_uma_vez_e_nao_mostra_segredo(github, monkeypatch, falha):
    pedidos = []

    def abrir(*a, **k):
        pedidos.append(1)
        if falha:
            raise falha
        return io.BytesIO(b"[]")  # JSON que não é objeto
    monkeypatch.setattr(C.cap.urllib.request, "urlopen", abrir)
    v = C.cap.Via(BASE)
    for _ in range(5):
        with pytest.raises(OSError) as e:
            v.comprovante()
        assert "segredo" not in str(e.value)
    assert len(pedidos) == 1


@pytest.mark.parametrize("falha, chega, recusa", [(erro(403), True, True), (erro(503), True, False), (TimeoutError("t"), False, False),
                                                  (urllib.error.URLError(socket.gaierror(-2, "dns")), False, False), (http.client.BadStatusLine("x"), True, False),
                                                  (urllib.error.URLError(ConnectionResetError()), True, False),
                                                  (urllib.error.URLError(ssl.SSLEOFError(8, "eof")), True, False), (ValueError("location"), True, False),
                                                  (urllib.error.URLError(OSError(errno.ENETUNREACH, "sem rota")), False, False)])
def test_recusa_do_site_conta_como_rede_boa_e_fica_anotada(monkeypatch, falha, chega, recusa):
    def abrir(*a, **k):
        raise falha
    monkeypatch.setattr(ORIGINAL.urllib.request, "urlopen", abrir)
    assert ORIGINAL.alcanca(P.PAGINA) is chega and (CONTRATOS in C.cap.RECUSOU) is recusa


def test_recusa_pela_via_so_quando_veio_do_site(ensaio, monkeypatch):
    monkeypatch.setattr(P.time, "sleep", lambda s: None)
    monkeypatch.setattr(C.cap, "VIA", C.cap.Via(BASE))

    def tentar(e):
        def f():
            raise e
        return P.Transparencia()._repetir(f)
    for e in (erro(403), erro(511, x_via="sem-comprovante")):  # defeito do caminho: não é recusa, a repescagem ainda vale
        with pytest.raises(RuntimeError) as x:
            tentar(e)
        assert not isinstance(x.value, P.Recusada) and not C.cap.RECUSOU
    with pytest.raises(P.Recusada):
        tentar(erro(403, x_via="site"))
    assert C.cap.RECUSOU == {CONTRATOS}


def test_recusa_vista_na_sondagem_impede_a_via(ensaio, monkeypatch):
    """Página pública recusa e o PNCP está sem rede: a página não é pedida pela via, nem a via liga para o PNCP."""
    def sondar(url, **k):
        if url == P.PAGINA:
            C.cap.RECUSOU.add(CONTRATOS)
        return url == P.PAGINA
    monkeypatch.setattr(C, "alcanca", sondar)
    monkeypatch.setattr(C, "via_responde", lambda *a: pytest.fail("pedido pela via depois da recusa"))
    C.ligar_via(BASE)
    assert C.cap.VIA is None


def test_via_liga_so_para_o_site_que_ela_alcanca(ensaio, monkeypatch):
    monkeypatch.setattr(C, "alcanca", lambda url, **k: False)
    monkeypatch.setattr(C, "via_responde", lambda v, s: "HTTP 502" if s == COMPRAS else "")
    C.ligar_via(BASE)
    assert C.cap.VIA.sites == {CONTRATOS, PNCP}


def test_recusa_recebida_pela_via_encerra_os_pedidos_daquele_site(ensaio, monkeypatch):
    pedidos = []

    def abrir(req, **k):
        pedidos.append(req.full_url)
        raise erro(403, x_via="site")
    monkeypatch.setattr(C.cap.urllib.request, "urlopen", abrir)
    monkeypatch.setattr(C.cap.time, "sleep", lambda s: pytest.fail("insistiu"))
    monkeypatch.setattr(C.cap, "VIA", C.cap.Via(BASE, {PNCP}))
    for _ in range(4):
        with pytest.raises(RuntimeError):
            C.cap.http(PNCP + "x")
    assert len(pedidos) == 1


def test_sem_folga_de_tempo_a_repescagem_vai_direto():
    vezes = []

    def lista(ug):
        vezes.append(ug)
        raise RuntimeError("fora")
    f = C.Fontes(lista=lista, ficha=lambda i: None, compras=lambda a, b, h: [], pncp=lambda: C.Pncp(termos=lambda c: [], origem=None),
                 outra_via=lambda: pytest.fail("sondou sem folga"))
    f.inicio -= C.TEMPO_PAGINA - C.SONDAGEM + 5
    C.montar(C.dt.date(2026, 12, 24), None, f, guardado={"lido_em": "2026-12-09", "contratos": {}})
    assert len(vezes) == 6


def test_recusa_do_compras_e_do_pncp_fica_anotada(monkeypatch):
    def abrir(*a, **k):
        raise erro(403)
    monkeypatch.setattr(C.cap.urllib.request, "urlopen", abrir)
    for u in (COMPRAS, PNCP):
        with pytest.raises(RuntimeError):
            C.cap.http(u + "x", tentativas=1)
    assert C.cap.RECUSOU == {COMPRAS, PNCP}


def test_recusa_numa_unidade_impede_a_via_para_as_outras(ensaio, monkeypatch):
    """Uma unidade recusada e duas sem rede: a repescagem não leva o site recusado à segunda via."""
    monkeypatch.setattr(C, "alcanca", lambda url, **k: False)
    monkeypatch.setattr(C, "via_responde", lambda v, s: "")

    def lista(ug):
        if ug == "160336":
            C.cap.codigo_do_site(erro(403), P.PAGINA)
            raise P.Recusada("403")
        raise RuntimeError("fora")
    f = C.Fontes(lista=lista, ficha=lambda i: None, compras=lambda a, b, h: [], pncp=lambda: C.Pncp(termos=lambda c: [], origem=None),
                 outra_via=lambda: C.ligar_via(BASE))
    C.montar(C.dt.date(2026, 12, 24), None, f, guardado={"lido_em": "2026-12-09", "contratos": {}})
    assert C.cap.VIA is None


def test_repescagem_tenta_a_via_so_se_a_falha_foi_de_rede():
    def montar(falha):
        ligou, primeira = [], set()

        def lista(ug):
            if ug not in primeira:
                primeira.add(ug)
                raise falha
            return []
        f = C.Fontes(lista=lista, ficha=lambda i: None, compras=lambda a, b, h: [], pncp=lambda: C.Pncp(termos=lambda c: [], origem=None),
                     outra_via=lambda: ligou.append(1))
        C.montar(C.dt.date(2026, 12, 24), None, f, guardado={"lido_em": "2026-12-09", "contratos": {}})
        return len(ligou)
    assert montar(RuntimeError("fora")) == 1 and montar(P.Recusada("403")) == 0


def test_prova_da_reserva_nunca_derruba_diz_o_motivo_e_respeita_a_recusa(ensaio, monkeypatch, capsys):
    class R(io.BytesIO):
        headers = {"x-via": "site"}
    pedidos, boa = [], [{"via": "direta", "resultado": "lida"}]

    def responder(x):
        def abrir(req, **k):
            pedidos.append(req.full_url)
            if isinstance(x, Exception):
                raise x
            return R(x)
        monkeypatch.setattr(ORIGINAL.urllib.request, "urlopen", abrir)
    responder(b'<meta name="csrf-token">')
    ORIGINAL.provar_via(BASE, boa)
    assert "pronta" in capsys.readouterr().out
    for x, texto in ((erro(511, x_via="sem-comprovante"), "HTTP 511, sem-comprovante"), (TimeoutError("t"), "TimeoutError"), (b"x", "formato")):
        responder(x)
        ORIGINAL.provar_via(BASE, boa)
        assert texto in capsys.readouterr().out
    n = len(pedidos)
    ORIGINAL.provar_via("", boa)
    ORIGINAL.provar_via(BASE, [{"via": "direta", "resultado": "não lida"}])
    ORIGINAL.provar_via(BASE, [{"via": "segunda", "resultado": "lida"}])
    C.cap.RECUSOU.add(CONTRATOS)
    ORIGINAL.provar_via(BASE, boa)
    assert len(pedidos) == n


def test_consulta_de_prova_e_das_previstas_no_servico():
    assert set(ORIGINAL.PROVAS) == set(C.cap.Via.CASAS) and "codigoOrgao=52121" in ORIGINAL.PROVAS[COMPRAS]


def test_montagem_da_o_comprovante_ao_passo_dos_contratos():
    yml = (C.RAIZ / ".github" / "workflows" / "montagem.yml").read_text(encoding="utf-8")
    assert "id-token: write" in yml[yml.index("  montar:"):yml.index("  publicar:")]
