"""Bloco de contratos como ele sai na página: o JavaScript publicado roda no Node com um documento de mentira (24/12/2026)."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

MOTOR = Path(__file__).resolve().parents[1] / "motor"
pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="sem Node nesta máquina")
HOJE = "2026-12-24"


def tela(omds=None, **bloco):
    """HTML da seção `contratos` para uma OMDS."""
    ct = {"contado_em": HOJE, "data_coleta": HOJE, "ressalvas": [], "por_omds": [
        {"omds": "DF", "rotulo": "DF", "ug": "160336", "quantidade": 1, "teto_total": 0, "contratos": [], **(omds or {})}], **bloco}
    ajuda = "\n".join(x for x in (MOTOR / "gof_painel_modelo.html").read_text(encoding="utf-8").splitlines()
                      if re.match(r"function (esc|rs|mi|n|dbr)\(", x))
    js = """const feitos={};const no=()=>({setAttribute(){},appendChild(){},classList:{add(){}},querySelectorAll:()=>[],innerHTML:''});
const document={getElementById:()=>null,querySelector:()=>no(),querySelectorAll:()=>[],addEventListener(){},
 createElement(){const e=no();Object.defineProperty(e,'id',{set(v){feitos[v]=e;}});return e;}};
const window={innerWidth:1200};const NOME={};function brasao(){return '';}
const D=JSON.parse(process.argv[2]);
%s
%s
process.stdout.write(feitos.contratos.innerHTML);""" % (ajuda, (MOTOR / "gof_painel_v24.js").read_text(encoding="utf-8"))
    r = subprocess.run(["node", "-", json.dumps({"contratos": ct})], input=js, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr[-600:]
    return r.stdout.replace("\u00a0", " ")


def ctr(**k):
    return {"tipo": "Contrato", "numero": "00001/2026", "objeto": "OBJETO", "vigencia_fim": "2028-01-01", "dias_para_vencer": 373,
            "valor_global_teto": 1000.0, "notas": [], "marcas": [], **k}


def test_valor_a_conferir_aparece_no_contrato_e_na_contagem():
    h = tela({"contratos": [ctr(valor_conferir="Valor a conferir, fora do teto: prova.")], "valor_a_conferir": 1})
    assert '<span class="red">valor a conferir</span>' in h and "fora do teto: prova." in h
    assert "1 com valor a conferir, fora do teto" in h and '<span class="vl red">' in h


def test_conferencia_no_contrato_assinado_aparece_com_a_base_e_o_prazo():
    x = '<img src=x onerror="a">'
    h = tela({"contratos": [ctr(valor_global_teto=250263.6, valor_cadastro=45527.54, valor_base="por ano", conferido=["Valor " + x]),
                            ctr(numero="00002/2026", dias_para_vencer=None, prazo_texto="prazo prorrogado " + x, conferido=["Em vigor"])]})
    assert re.search(r'<span class="vl">R\$ 250\.263,60</span>', h) and '<span class="">valor corrigido por ano</span>' in h
    assert "Valor &lt;img" in h and "prazo prorrogado &lt;img" in h and "<img" not in h and "vence em null" not in h


def test_ressalvas_notas_e_motivo_aparecem_com_escape():
    x = '<img src=x onerror="a">'
    h = tela({"contratos": [ctr(notas=["Nota " + x], objeto=x, fornecedor=x)], "a_conferir": [ctr(motivo="prazo " + x)],
              "so_no_compras": [{"numero": x, "fim": "2027-02-10"}], "dou_sem_contrato": [{"numero": x, "texto": x}],
              "fora": [{"numero": x, "prova": x, "visto_em": HOJE}]}, ressalvas=["Ressalva " + x])
    assert "<img" not in h and h.count("&lt;img") == 10
    assert "Ressalva &lt;" in h and "Nota &lt;" in h and "A conferir: prazo &lt;" in h and "(fim em 10/02/2027)" in h


def test_dou_nao_lido_e_dito():
    assert "DOU): não lido nesta montagem" in tela(dou={"estado": "nao_lido"})
    h = tela(dou={"estado": "lido", "de": "2026-08-27", "ate": "2026-12-22", "nao_lidas": ["2026-12-23"]})
    assert "de 27/08 a 22/12" in h and "DOU não lido em: 23/12" in h


def g(fim, valor):
    return {"tipo": "Seguro", "fim": fim, "valor": valor}


def test_garantia_a_vencer_mesmo_com_outra_menor_mais_longa():
    h = tela({"contratos": [ctr(garantias=[g("2027-06-30", 10.0), g("2026-12-31", 500.0), g("2025-01-01", 900.0)])]})
    assert "garantia a vencer</span>" in h and "R$ 500,00 até 31/12/2026 <b class=\"red\">(vence em 7 dias)" in h
    assert "até 30/06/2027" in h and "01/01/2025" not in h and "Vence antes do fim do contrato" in h


def test_garantia_renovada_nao_vira_alerta_e_vencida_vira():
    assert "garantia" not in tela({"contratos": [ctr(garantias=[g("2026-12-31", 500.0), g("2028-06-30", 500.0)])]})
    h = tela({"contratos": [ctr(garantias=[g("2024-12-31", 500.0), g("2025-12-31", 500.0)])]})
    assert "com o contrato em vigor" in h and "com o contrato em vigor" not in tela({"a_conferir": [
        ctr(motivo="prazo vencido", garantias=[g("2025-12-31", 500.0)])]})
    assert "garantia vencida no cadastro" in h and "31/12/2025" in h and "31/12/2024" not in h


def test_mudanca_do_cadastro_e_leitura_antiga_aparecem_com_escape():
    m = [{"em": HOJE, "campo": "fornecedor", "texto": "nome do fornecedor, de A para <img src=x>", "ato": ""}]
    h = tela({"contratos": [ctr(mudancas=m), ctr(numero="00002/2026")], "a_conferir": [ctr(numero="00003/2026", mudancas=m, motivo="x")],
              "resp_antiga": {"quantidade": 2, "de": "2026-11-09"}})
    assert "Mudaram no cadastro nos últimos 15 dias: 2" in h and "de A para &lt;img src=x&gt; (vista em 24/12)" in h and "<img" not in h
    assert "2 contratos com leitura de mais de 30 dias, a mais antiga de 09/11" in h
    assert "Mudaram no cadastro" not in tela({"contratos": [ctr()]}) and "mais de 30 dias" not in tela({"contratos": [ctr()]})
