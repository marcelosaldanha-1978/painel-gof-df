# -*- coding: utf-8 -*-
"""
Teste de MUTAÇÃO do portão 3 (recálculo independente do B1): o portão reprova quando o `dados.json` é adulterado?

Por que existe (14/12/2026): o recálculo só reprovava o que os testes já tinham mostrado reprovar. Faltava provar que ele
«morde» nas trocas que um número certo no lugar errado causa: valor trocado entre OMDS, UG 160 trocada com a 167 na mesma
OMDS e valor deslocado de um mês para outro (o total e a soma dos meses continuam iguais, então só a conferência mês a mês
pega). Cada teste parte de uma montagem VÁLIDA, troca algo e exige código de saída 1.

Agnóstico de OM: as UG, as OMDS e o exercício vêm do config (GOF_CONFIG); os valores são FICTÍCIOS e únicos por UG e mês,
para que qualquer troca mude o resultado. Sem dado do TG e sem dado pessoal (o repositório é público).
"""
import copy
import json
from pathlib import Path

import gof_config as cfg
import gof_painel as gp
import pytest
import recalculo_independente as ri

HOJE = "2026-11-25"  # com a execução de 23/11 (segunda) o TG tem 2 dias úteis: fresco, B1 pela base líquida
CAMPOS_B1_DA_OMDS = ("ne160", "valor160", "ne167", "valor167", "por_mes", "ne_anuladas", "emitido", "total", "ne")


BLOCOS_SO_DO_ESPELHO = ("carteira_gcalc", "pncp_atas", "capacidade", "dispensa")  # módulos próprios de uma OM, fora do comum


@pytest.fixture(autouse=True)
def _config_so_com_o_comum(tmp_path, monkeypatch):
    """Usa o config da OM sem os blocos que só um espelho tem (carteira GCALC, atas, capacidade, dispensa), para que o
    mesmo arquivo de teste valha no padrão e em todos os espelhos. UG, OMDS e exercício continuam os da OM."""
    om = json.loads(Path(cfg.caminho_om()).read_text(encoding="utf-8"))
    for b in BLOCOS_SO_DO_ESPELHO:
        if b in om.get("blocos", {}):
            om["blocos"][b] = False
    p = tmp_path / "om_so_comum.json"  # calendário, metas e brasões resolvem pela pasta config/ do repositório
    p.write_text(json.dumps(om, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setenv("GOF_CONFIG", str(p))


def _extrato():
    """Extrato v2 fictício: 1 NE por UG e mês, valor único (1000 por UG + 37 por mês + centavos próprios), mais 1 anulada."""
    ug = cfg.ug_para_chave_intercalado()
    ano = cfg.exercicio()
    ne, total = [], 0.0
    for i, u in enumerate(ug):
        for m in range(1, 13):
            v = round(1000.0 * (i + 1) + 37.0 * m + 0.11 * (i + 1), 2)
            total += v
            ne.append({"documento": "%s00001%dNE%06d" % (u, ano, 900000 + i * 20 + m), "ug": u,
                       "data": "15/%02d/%d" % (m, ano), "valor": v, "valor_emitido": v, "modalidade": "06"})
    primeira = next(iter(ug))
    ne.append({"documento": "%s00001%dNE%06d" % (primeira, ano, 999999), "ug": primeira, "data": "02/01/%d" % ano,
               "valor": 0.0, "valor_emitido": 500.0, "modalidade": "06"})  # anulada por inteiro
    return {"versao": 2, "data_execucao": "2026-11-23", "origem": [{"arquivo": "ficticio", "sha256": "0" * 64}],
            "base": "liquido_6229201", "total_item23": round(total, 2), "campos": list(gp.CAMPOS_EXTRATO), "ne": ne}


@pytest.fixture
def montagem(tmp_path):
    """Monta o painel com o extrato fictício e devolve (dados, caminho do extrato, pasta)."""
    ext = tmp_path / "extrato.json"
    ext.write_text(json.dumps(_extrato()), encoding="utf-8")
    nada = str(tmp_path / "inexistente.json")
    saida = tmp_path / "saida"
    args = ["--extrato", str(ext), "--saida", str(saida), "--hoje", HOJE, "--encerramento", nada, "--liquidacao", nada,
            "--regua", nada, "--rp-por-ano", nada, "--vedados", nada, "--contratos", nada]
    assert gp.main(args) == 0
    return json.loads((saida / "dados.json").read_text(encoding="utf-8")), ext, tmp_path


def _recalcular(pasta, dados, ext):
    p = pasta / "dados_adulterado.json"
    p.write_text(json.dumps(dados), encoding="utf-8")
    return ri.main(["--dados", str(p), "--extrato", str(ext)])


def test_montagem_valida_confere(montagem):
    dados, ext, pasta = montagem
    assert len(dados["b1"]["omds"]) >= 2  # as trocas abaixo precisam de ao menos 2 OMDS
    assert _recalcular(pasta, dados, ext) == 0


def test_valor_trocado_entre_omds_reprova(montagem):
    """Os números existem no extrato, mas estão na OMDS errada: a soma geral não muda."""
    dados, ext, pasta = montagem
    a, b = dados["b1"]["omds"][0], dados["b1"]["omds"][1]
    for k in CAMPOS_B1_DA_OMDS:
        a[k], b[k] = b[k], a[k]
    assert _recalcular(pasta, dados, ext) == 1


def test_ug160_trocada_com_a_167_na_mesma_omds_reprova(montagem):
    """O total da OMDS continua certo; só a divisão entre UG 160 e 167 está invertida."""
    dados, ext, pasta = montagem
    o = dados["b1"]["omds"][0]
    o["valor160"], o["valor167"] = o["valor167"], o["valor160"]
    o["ne160"], o["ne167"] = o["ne167"], o["ne160"]
    assert _recalcular(pasta, dados, ext) == 1


def test_valores_de_dois_meses_trocados_reprova(montagem):
    """Período trocado: o total e a soma dos meses não mudam; só a conferência mês a mês acusa."""
    dados, ext, pasta = montagem
    pm = dados["b1"]["omds"][0]["por_mes"]
    pm[0], pm[1] = pm[1], pm[0]
    assert _recalcular(pasta, dados, ext) == 1


def test_valor_deslocado_para_o_mes_vizinho_reprova(montagem):
    dados, ext, pasta = montagem
    pm = dados["b1"]["omds"][1]["por_mes"]
    desloca = pm[2]
    pm[2], pm[3] = 0.0, round(pm[3] + desloca, 2)
    assert _recalcular(pasta, dados, ext) == 1


def test_total_e_contagem_adulterados_reprovam(montagem):
    dados, ext, pasta = montagem
    dados["b1"]["total"] = round(dados["b1"]["total"] + 1.0, 2)
    assert _recalcular(pasta, dados, ext) == 1
    dados2 = copy.deepcopy(dados)
    dados2["b1"]["total"] = round(dados2["b1"]["total"] - 1.0, 2)
    dados2["b1"]["ne"] += 1
    assert _recalcular(pasta, dados2, ext) == 1


def test_ruido_abaixo_do_centavo_nao_reprova(montagem):
    """O portão não pode ser sensível demais: diferença de arredondamento (tolerância de R$ 0,01) passa."""
    dados, ext, pasta = montagem
    dados["b1"]["omds"][0]["por_mes"][4] = round(dados["b1"]["omds"][0]["por_mes"][4] + 0.004, 3)
    assert _recalcular(pasta, dados, ext) == 0


def test_fonte_com_valor_trocado_entre_omds_reprova_a_pagina_antiga(montagem):
    """A fonte mudou (dois valores de OMDS diferentes trocados no extrato) e a página não: o recálculo tem de acusar."""
    dados, ext, pasta = montagem
    e = json.loads(ext.read_text(encoding="utf-8"))
    ug = list(cfg.ug_para_chave_intercalado())
    x = next(n for n in e["ne"] if n["ug"] == ug[0] and n["valor"] > 0)
    y = next(n for n in e["ne"] if cfg.ug_para_chave_intercalado()[n["ug"]] != cfg.ug_para_chave_intercalado()[ug[0]]
             and n["valor"] > 0 and n["data"][3:5] == x["data"][3:5])
    x["valor"], y["valor"] = y["valor"], x["valor"]
    x["valor_emitido"], y["valor_emitido"] = x["valor"], y["valor"]
    ext2 = pasta / "extrato_trocado.json"
    ext2.write_text(json.dumps(e), encoding="utf-8")
    assert _recalcular(pasta, dados, ext2) == 1


def test_ordem_das_ne_no_extrato_nao_muda_o_b1(tmp_path):
    """Invariância: o mesmo extrato com as NE em outra ordem gera o mesmo B1 (nada depende da posição da linha)."""
    e = _extrato()
    saidas = []
    for i, ordem in enumerate((e["ne"], list(reversed(e["ne"])))):
        ext = tmp_path / ("e%d.json" % i)
        ext.write_text(json.dumps(dict(e, ne=ordem)), encoding="utf-8")
        nada = str(tmp_path / "inexistente.json")
        saida = tmp_path / ("s%d" % i)
        assert gp.main(["--extrato", str(ext), "--saida", str(saida), "--hoje", HOJE, "--encerramento", nada,
                        "--liquidacao", nada, "--regua", nada, "--rp-por-ano", nada, "--vedados", nada,
                        "--contratos", nada]) == 0
        saidas.append(json.loads((saida / "dados.json").read_text(encoding="utf-8"))["b1"])
    assert saidas[0] == saidas[1]
