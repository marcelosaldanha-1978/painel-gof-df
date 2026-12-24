# -*- coding: utf-8 -*-
"""Segunda via da leitura dos contratos: quando liga, por onde vai e o que não pode ser confundido com recusa do site."""
import email.message
import importlib.util
import io
import json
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


@pytest.mark.parametrize("alcanca, base, liga", [(False, BASE, True), (True, BASE, False), (False, "", False), (False, None, False)])
def test_liga_so_sem_rede_e_com_endereco(ensaio, monkeypatch, alcanca, base, liga):
    monkeypatch.setattr(C, "alcanca", lambda: alcanca)
    C.ligar_via(base)
    assert bool(C.cap.VIA) == liga


def test_sem_comprovante_segue_pela_direta(monkeypatch, capsys):
    for k in ("GOF_VIA_ENSAIO", "ACTIONS_ID_TOKEN_REQUEST_URL", "ACTIONS_ID_TOKEN_REQUEST_TOKEN"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(C, "alcanca", lambda: False)
    C.ligar_via(BASE)
    assert C.cap.VIA is None and "sem comprovante" in capsys.readouterr().out


def test_comprovante_vem_do_github_e_falha_nao_mostra_segredo(monkeypatch):
    monkeypatch.delenv("GOF_VIA_ENSAIO", raising=False)
    monkeypatch.setenv("ACTIONS_ID_TOKEN_REQUEST_URL", "https://gh.invalid/t?v=1")
    monkeypatch.setenv("ACTIONS_ID_TOKEN_REQUEST_TOKEN", "segredo")
    pedidos = []

    def abrir(req, timeout):
        pedidos.append((req.full_url, req.get_header("Authorization")))
        return io.BytesIO(json.dumps({"value": "abc"}).encode())
    monkeypatch.setattr(C.cap.urllib.request, "urlopen", abrir)
    v = C.cap.Via(BASE)
    assert v.comprovante() == v.comprovante() == "abc"  # guardado por alguns minutos: um pedido só
    assert pedidos == [("https://gh.invalid/t?v=1&audience=gof-df-via-contratos", "Bearer segredo")]
    monkeypatch.setattr(C.cap.urllib.request, "urlopen", lambda *a, **k: (_ for _ in ()).throw(OSError("segredo")))
    with pytest.raises(OSError) as e:
        C.cap.Via(BASE).comprovante()
    assert "segredo" not in str(e.value)


@pytest.mark.parametrize("falha, chega", [(erro(403), True), (erro(503), True), (TimeoutError("t"), False),
                                          (urllib.error.URLError("dns"), False), (C.http.client.BadStatusLine("x"), False)])
def test_recusa_do_site_conta_como_rede_boa(monkeypatch, falha, chega):
    def abrir(*a, **k):
        raise falha
    monkeypatch.setattr(ORIGINAL.urllib.request, "urlopen", abrir)
    assert ORIGINAL.alcanca() is chega


def test_recusa_pela_via_so_quando_veio_do_site(ensaio, monkeypatch):
    monkeypatch.setattr(P.time, "sleep", lambda s: None)
    monkeypatch.setattr(C.cap, "VIA", C.cap.Via(BASE))

    def tentar(e):
        def f():
            raise e
        return P.Transparencia()._repetir(f)
    with pytest.raises(P.Recusada):
        tentar(erro(403, x_via="site"))
    for e in (erro(403), erro(511, x_via="sem-comprovante")):  # defeito do caminho: não é recusa, a repescagem ainda vale
        with pytest.raises(RuntimeError) as x:
            tentar(e)
        assert not isinstance(x.value, P.Recusada)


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


def test_prova_da_reserva_nunca_derruba_e_diz_o_motivo(ensaio, monkeypatch, capsys):
    class R(io.BytesIO):
        headers = {"x-via": "site"}
    monkeypatch.setattr(ORIGINAL.urllib.request, "urlopen", lambda *a, **k: R(b'<meta name="csrf-token">'))
    assert ORIGINAL.provar_via(BASE) is True and ORIGINAL.provar_via("") is None
    for e in (erro(511, x_via="sem-comprovante"), TimeoutError("t")):
        def abrir(*a, _e=e, **k):
            raise _e
        monkeypatch.setattr(ORIGINAL.urllib.request, "urlopen", abrir)
        assert ORIGINAL.provar_via(BASE) is False
    t = capsys.readouterr().out
    assert "pronta" in t and "HTTP 511, sem-comprovante" in t and "TimeoutError" in t


def test_montagem_da_o_comprovante_ao_passo_dos_contratos():
    yml = (C.RAIZ / ".github" / "workflows" / "montagem.yml").read_text(encoding="utf-8")
    assert "id-token: write" in yml[yml.index("  montar:"):yml.index("  publicar:")]
