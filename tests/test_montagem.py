# -*- coding: utf-8 -*-
"""Montagem do painel pelo motor (gof_painel.main): idade do dado em dias úteis, Portal como reserva do B1 (só com o TG
parado e o Portal mais atual) e a mescla do extrato do Portal. Dados FICTÍCIOS (tests/dados/exemplo_df)."""
import datetime as dt
import json
from pathlib import Path

import gof_painel as gp

RAIZ = Path(__file__).resolve().parents[1]
EXTRATO = RAIZ / "tests" / "dados" / "exemplo_df" / "extrato_ficticio.json"  # data_execucao 2026-11-23 (segunda)


def test_dias_uteis_pula_fim_de_semana():
    sex, seg, ter = dt.date(2026, 11, 6), dt.date(2026, 11, 9), dt.date(2026, 11, 10)
    assert gp.dias_uteis(sex, dt.date(2026, 11, 7)) == 0  # sabado
    assert gp.dias_uteis(sex, seg) == 1  # TG de sexta continua fresco na segunda
    assert gp.dias_uteis(sex, ter) == 2
    assert gp.dias_uteis(sex, dt.date(2026, 11, 11)) == 3  # ai passa do limite
    assert gp.dias_uteis(seg, sex) == 0  # ordem invertida nao e negativa


def _portal(tmp_path, data):
    ext = {"versao": 1, "data_execucao": data, "origem": "ficticio", "campos": list(gp.CAMPOS_EXTRATO),
           "ne": [{"documento": "160336000012026NE900099", "ug": "160336", "data": "24/11/2026", "valor": 1.0, "modalidade": ""}]}
    p = tmp_path / "portal.json"
    p.write_text(json.dumps(ext), encoding="utf-8")
    return p


def _montar(tmp_path, hoje, portal):
    s = tmp_path / ("saida_" + hoje)
    nada = str(tmp_path / "inexistente.json")
    args = ["--extrato", str(EXTRATO), "--extrato-portal", str(portal), "--saida", str(s), "--hoje", hoje,
            "--encerramento", nada, "--liquidacao", nada, "--regua", nada, "--rp-por-ano", nada, "--vedados", nada,
            "--contratos", nada]
    assert gp.main(args) == 0
    return json.load(open(s / "dados.json", encoding="utf-8"))


def test_tg_fresco_fica_mesmo_com_portal_mais_novo(tmp_path):
    d = _montar(tmp_path, "2026-11-25", _portal(tmp_path, "2026-11-24"))  # TG com 2 dias úteis: fresco
    assert d["meta"]["fonte_b1"] == "tg" and d["b1"]["base"] == "liquido" and d["meta"]["data_tg"] == "2026-11-23"


def test_tg_parado_e_portal_mais_atual_entra_a_reserva(tmp_path):
    d = _montar(tmp_path, "2026-11-27", _portal(tmp_path, "2026-11-24"))  # TG com 4 dias úteis
    assert d["meta"]["fonte_b1"] == "portal" and d["b1"]["base"] == "portal" and d["b1"]["ne"] == 1
    assert d["meta"]["fontes"][0]["nome"] == "execucao_portal" and d["meta"]["data_tg"] == "2026-11-23"


def test_tg_parado_mas_portal_mais_velho_fica_o_tg(tmp_path):
    d = _montar(tmp_path, "2026-11-27", _portal(tmp_path, "2026-11-20"))
    assert d["meta"]["fonte_b1"] == "tg" and "nao e mais atual" in d["meta"]["fonte_b1_motivo"]


def test_dados_sem_blocos_do_painel_mae(tmp_path):
    d = _montar(tmp_path, "2026-11-25", _portal(tmp_path, "2026-11-24"))
    assert not {"b3", "b4", "capacidade", "dispensa"} & set(d) and "regra_vinculo" not in d["meta"]
    assert "vinculo_gcalc" not in d["b1"] and d["contratos"]["ausente"] and d["rp_por_ano"]["ausente"]


def test_portal_mesclar_mantem_uma_linha_por_ne():
    import gof_portal as gpo
    antiga = {"documento": "160285000012026NE000015", "ug": "160285", "data": "19/02/2026", "valor": "130810,00"}
    nova = dict(antiga, data="09/11/2026", valor="134772,50")
    outra = {"documento": "160529000012026NE000004", "ug": "160529", "data": "06/02/2026", "valor": "2334,28"}
    r = gpo.mesclar([antiga, outra], [nova])
    assert len(r) == 2
    assert next(x for x in r if x["documento"] == antiga["documento"])["data"] == "09/11/2026"
