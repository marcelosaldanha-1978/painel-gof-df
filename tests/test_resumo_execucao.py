# -*- coding: utf-8 -*-
"""Testes do resumo da execução (23/11/2026). Os do vigia v2 (gof_vigia.py) saíram com ele em 03/12/2026: o vigia
mora na ponte padrão (PonteTG.gs v1.5; tests/test_vigia_ponte.py)."""
import resumo_execucao as r

DADOS = {"meta": {"hoje": "2026-11-23", "fonte_b1": "tg"}, "b1": {"data_dado": "2026-11-19"},
         "regua": {"data_dado": "2026-11-20"}}


def test_resumo_tabela():
    log = "2026-11-24T02:11:28.1Z PONTE: par de 2026-11-20 nada a fazer\nREGUA: dados até 2026-11-20 — em tela R$ 1 | x\n"
    md = r.montar([log], DADOS, "repository_dispatch", "success")
    assert "✅" in md and "evento (ponte do TG)" in md and "até 2026-11-19" in md
    assert "| Ponte | par de 2026-11-20 nada a fazer |" in md
    assert "em tela R$ 1 / x" in md  # barra vertical não quebra a tabela
    assert "| Navegador | — |" in md


def test_resumo_falha_e_sem_dados():
    md = r.montar([], None, "schedule", "failure")
    assert "⛔" in md and "agenda (reserva)" in md and "não publicada" in md
