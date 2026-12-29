"""Batimento do vigia no rodapé (D-4 do vigia único, PAINEL GOF DF LOG-191): leitura, validação e frase."""
import datetime as dt
import json

import gof_batimento as gb
import gof_painel as gp
import pytest
import verificar_rodape as vr

AGORA = dt.datetime(2026, 12, 3, 7, 10, tzinfo=gp.BRT)


def test_valida_e_corta_campos():
    d = gb.validar(json.dumps({"om": "DF", "hora": "2026-12-03 06:41", "estado": "OK", "nivel": "OK", "extra": "x",
                               "detalhe": "2026-12-03_regua_por_ug.csv"}).encode())
    assert d == {"om": "DF", "versao": "", "hora": "2026-12-03 06:41", "estado": "OK", "nivel": "OK"}  # detalhe não vai ao público


@pytest.mark.parametrize("bruto", [b"{}", b'{"hora": "03/12 06:41", "estado": "OK"}', b'{"hora": "2026-12-03 06:41"}', b"[1]",
                                   b'{"hora": "2026-12-03 06:41", "estado": "<script>"}',
                                   b'{"hora": "2026-12-03 06:41", "estado": "OK", "nivel": "x"}'])
def test_batimento_invalido_recusado(bruto):
    with pytest.raises(ValueError):
        gb.validar(bruto)


def test_meta_e_frase_em_dia(tmp_path):
    p = tmp_path / "estado.json"
    p.write_text(json.dumps({"hora": "2026-12-03 06:41", "estado": "OK", "nivel": "OK"}), encoding="utf-8")
    vg = gp.vigia_meta(p, AGORA)
    assert vg == {"hora": "2026-12-03 06:41", "estado": "OK", "nivel": "OK", "atrasado": False}
    assert gp.texto_vigia(vg) == "Vigia da ponte: última conferência em 03/12/2026 às 06h41 (tudo em dia)."


def test_todo_estado_do_vigia_tem_frase_e_a_falha_ja_resolvida_e_dita():
    assert set(gp.TEXTO_ESTADO) == set(gb.ESTADOS)
    vg = {"hora": "2026-12-29 13:13", "estado": "MONTAGEM_ATRASADA", "nivel": "FALHA"}
    assert "gerada depois" in gp.texto_vigia(vg, "2026-12-29 17:14") and "gerada depois" not in gp.texto_vigia(vg, "2026-12-29 05:20")
    assert "MONTAGEM" not in gp.texto_vigia(vg)
    assert "abertura do exercício" in gp.texto_vigia(vg, "%d-01-04 07:00" % (gp.EXERCICIO + 1))


def test_batimento_velho_vira_atencao(tmp_path):
    p = tmp_path / "estado.json"
    p.write_text(json.dumps({"hora": "2026-12-02 06:41", "estado": "OK"}), encoding="utf-8")
    vg = gp.vigia_meta(p, AGORA)
    assert vg["atrasado"] is True and "Atenção" in gp.texto_vigia(vg)


def test_sem_arquivo_diz_que_nao_leu(tmp_path):
    vg = gp.vigia_meta(tmp_path / "nao.json", AGORA)
    assert vg == {"ausente": True} and gp.texto_vigia(vg) == "Vigia da ponte: batimento não lido nesta montagem."


def test_rodape_leva_a_frase_e_a_pagina_a_desenha():
    d = {"meta": {"versao_motor": "0.5", "commit": "abc1234", "fontes": [],
                  "vigia": {"hora": "2026-12-03 06:41", "estado": "OK", "atrasado": True}}}
    rd = gp.rodape(d)
    assert rd["vigia"].startswith("Vigia da ponte") and rd["vigia_atrasado"] is True
    assert rd["vigia"] in vr.textos(rd)
    modelo = (gp.Path(gp.__file__).parent / "gof_painel_modelo.html").read_text(encoding="utf-8")
    assert "RD.vigia" in modelo and "vigia-atraso" in modelo


def test_estados_iguais_aos_da_ponte():
    import re
    p = gp.Path(gp.__file__).parents[1] / "ponte" / "PonteTG.gs"
    if not p.exists():
        pytest.skip("a ponte só existe no repositório padrão (no espelho este arquivo é cópia idêntica)")
    gs = p.read_text(encoding="utf-8")
    bloco = gs.split("var PONTE_TG_ESTADOS = {", 1)[1].split("};", 1)[0]
    assert sorted(re.findall(r"^  ([A-Z_]+):", bloco, re.M)) == sorted(gb.ESTADOS)
