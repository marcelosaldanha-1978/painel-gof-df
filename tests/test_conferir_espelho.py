# -*- coding: utf-8 -*-
"""Conferência espelho × padrão (regra 5 do PAINEL GOF DF): arquivos de IDENTICOS e VERSAO_MOTOR. Sem rede: leitores
falsos em memória. Igual no padrão e em todo espelho (está em IDENTICOS)."""
import conferir_espelho as ce


def _leitor(base):
    return lambda c: base.get(c)


def _base():
    b = dict.fromkeys(ce.IDENTICOS, "x = 1\n")
    b["motor/gof_painel.py"] = 'VERSAO_MOTOR = "0.5"  # comentario\n'
    return b


def test_igual_sem_divergencia_e_crlf_nao_conta():
    a, b = _base(), _base()
    b["motor/gof_regua_tg.py"] = "x = 1\r\n"
    assert ce.comparar(_leitor(a), _leitor(b)) == []


def test_versao_do_motor_diferente_acusa():
    a, b = _base(), _base()
    b["motor/gof_painel.py"] = 'VERSAO_MOTOR = "0.4"\n'
    assert ce.comparar(_leitor(a), _leitor(b)) == ["VERSAO_MOTOR: aqui 0.5, no outro 0.4"]


def test_arquivo_diferente_ou_ausente_acusa():
    a, b = _base(), _base()
    b["motor/verificar_saida.py"] = "x = 2\n"
    del b["motor/gof_vigencia.py"]
    div = ce.comparar(_leitor(a), _leitor(b))
    assert "motor/verificar_saida.py: conteúdo diferente" in div
    assert "motor/gof_vigencia.py: falta no outro repositório" in div


def test_lista_inclui_o_proprio_conferidor_e_existe_aqui():
    assert "motor/conferir_espelho.py" in ce.IDENTICOS and "tests/test_conferir_espelho.py" in ce.IDENTICOS
    faltam = [c for c in ce.IDENTICOS if ce.ler_local(c) is None]
    assert faltam == []
    assert ce.versao_motor(ce.ler_local("motor/gof_painel.py"))
