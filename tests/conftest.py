# -*- coding: utf-8 -*-
"""Torna motor/ importavel pelos testes (CI do painel-gof-df)."""
import json
import os
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
MOTOR = str(RAIZ / "motor")
if MOTOR not in sys.path:
    sys.path.insert(0, MOTOR)

# A suite testa o motor com a configuracao da DF (config/om.json). Os modulos leem o config na importacao: isto precisa
# rodar antes de qualquer import do motor.
CONFIG_REFERENCIA = RAIZ / "config" / "om.json"
os.environ["GOF_CONFIG"] = str(CONFIG_REFERENCIA)


@pytest.fixture
def sem_favorecido(tmp_path, monkeypatch):
    """O config da DF com o favorecido desligado: prova que o motor corta pessoa quando o config não libera."""
    om = json.loads(CONFIG_REFERENCIA.read_text(encoding="utf-8"))
    om["dados_pessoais"] = {"favorecido": False, "cpf": "mascarado"}
    p = tmp_path / "om_sem_favorecido.json"  # calendário, metas e brasões resolvem pela pasta config/
    p.write_text(json.dumps(om, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setenv("GOF_CONFIG", str(p))
    return p


@pytest.fixture(autouse=True)
def repescagem_sem_espera(monkeypatch):
    """A segunda leitura da unidade que falhou espera 30 s na montagem de verdade; nos testes, não."""
    import gof_contratos  # depois de o GOF_CONFIG acima estar posto

    monkeypatch.setattr(gof_contratos, "ESPERA_REPESCAGEM", 0)


@pytest.fixture(autouse=True)
def segunda_via_fora_dos_testes(monkeypatch):
    """O config traz a segunda via dos contratos; nenhum teste vai a ela nem mede a rede de verdade."""
    import gof_contratos

    monkeypatch.setattr(gof_contratos.cap, "VIA", None)
    monkeypatch.setattr(gof_contratos.cap, "RECUSOU", set())
    monkeypatch.setattr(gof_contratos, "alcanca", lambda *a, **k: True)
    monkeypatch.setattr(gof_contratos, "provar_via", lambda *a: None)
