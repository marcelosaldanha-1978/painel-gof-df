"""As tabelas derivadas de config/om.json (as 3 OMDS e as 6 UG da DF) saem exatamente como o motor e a página esperam,
inclusive na ordem. Os valores abaixo são fixos de propósito: uma mudança no config/om.json que altere UG, rótulo ou
ordem tem de aparecer aqui, revista à mão."""
import datetime as dt

import gof_config as cfg

DF_REGUA_OM = {"285": "AGR", "336": "DF", "529": "AGSP"}
DF_ORDEM = ["DF", "AGR", "AGSP"]
DF_RECALC_UGS = {"160336": "DF", "167336": "DF", "160285": "AGR", "167285": "AGR", "160529": "AGSP", "167529": "AGSP"}
DF_OMDS = ["DF", "AGR", "AGSP"]
DF_ROTULO_POR_CHAVE = {"DF": "DF", "AGR": "AGR", "AGSP": "AGSP"}
DF_TR_UGS = {"160336": "DF", "160285": "AGR", "160529": "AGSP", "167336": "DF", "167285": "AGR", "167529": "AGSP"}
DF_FERIADOS = {dt.date(2026, 11, 20), dt.date(2026, 12, 25)}
DF_FER_ANO = {dt.date(2026, 1, 1), dt.date(2026, 2, 16), dt.date(2026, 2, 17), dt.date(2026, 4, 3), dt.date(2026, 4, 21),
              dt.date(2026, 5, 1), dt.date(2026, 6, 4), dt.date(2026, 9, 7), dt.date(2026, 10, 12), dt.date(2026, 11, 2),
              dt.date(2026, 11, 15), dt.date(2026, 11, 20), dt.date(2026, 12, 25)}
DF_NOME_JS = 'var NOME={DF:"DF",AGR:"AGR",AGSP:"AGSP"};'
DF_ORDEM_JS = 'var ORDEM=["DF","AGR","AGSP"];'


def _itens(d):
    return list(d.items())  # compara também a ordem


def test_tabelas_derivadas_da_df():
    assert cfg.carregar()["id"] == "df"
    assert _itens(cfg.rotulo_por_sufixo()) == _itens(DF_REGUA_OM)
    assert cfg.ordem_rotulos() == DF_ORDEM
    assert _itens(cfg.ug_para_chave_intercalado()) == _itens(DF_RECALC_UGS)
    assert cfg.chaves_omds() == DF_OMDS
    assert cfg.rotulos_curtos_diferentes() == {}
    assert _itens(cfg.rotulo_por_chave()) == _itens(DF_ROTULO_POR_CHAVE)
    assert _itens(cfg.ug_para_chave_160_depois_167()) == _itens(DF_TR_UGS)
    assert cfg.feriados() == DF_FERIADOS
    assert cfg.feriados_ano() == DF_FER_ANO
    assert cfg.exercicio() == 2026


def test_seis_ug_tres_omds():
    assert len(DF_RECALC_UGS) == 6 and len(set(DF_RECALC_UGS.values())) == 3
    assert sorted(cfg.ug_nome()) == ["160285", "160336", "160529"]  # UASG = UG 160 nas 3 OMDS


def test_grafia_js_da_df():
    assert "var NOME=%s;" % cfg.js_objeto(cfg.rotulo_por_chave()) == DF_NOME_JS
    assert "var ORDEM=%s;" % cfg.js_lista(cfg.ordem_rotulos()) == DF_ORDEM_JS


def test_modulos_usam_o_config():
    import gof_painel as gp
    import gof_ponte_tg as ponte
    import gof_regua_tg as regua
    import gof_transparencia as tr
    import recalculo_independente as rec
    assert regua.OM == DF_REGUA_OM and regua.ORDEM == DF_ORDEM and regua.FER == DF_FER_ANO
    assert rec.UGS == DF_RECALC_UGS
    assert gp.OMDS == DF_OMDS and gp.ROTULO_OMDS == {} and gp.FERIADOS == DF_FERIADOS
    assert ponte.OMDS_ROTULO == DF_ROTULO_POR_CHAVE
    assert _itens(tr.UGS) == _itens(DF_TR_UGS)
