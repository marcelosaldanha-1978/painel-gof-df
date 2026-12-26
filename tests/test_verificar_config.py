"""Portão 0 (verificar_config.py) sobre o config/om.json da DF, e prova de que o motor monta, recalcula e verifica com
dados FICTÍCIOS marcados (tests/dados/exemplo_df) e com o extrato vazio."""
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import gof_config as cfg
import pytest
import verificar_config as vc

RAIZ = Path(__file__).resolve().parent.parent
MOTOR = RAIZ / "motor"
DF = RAIZ / "config" / "om.json"
EXTRATO_DF = RAIZ / "tests" / "dados" / "exemplo_df" / "extrato_ficticio.json"
HOJE = dt.date(2026, 11, 24)


def test_config_da_df_passa_no_verificador_e_tem_as_6_ug():
    assert cfg.PASTA_CONFIG / "om.json" == DF
    assert vc.verificar(DF, hoje=HOJE) == []
    om = json.loads(DF.read_text(encoding="utf-8"))
    ugs = {u for o in om["omds"] for u in (o["ug160"], o["ug167"])}
    assert ugs == {"160336", "167336", "160285", "167285", "160529", "167529"}
    assert om["blocos"] == {"rp_por_ano": True, "contratos": True, "vedados_rpnp": True}
    assert om["assinaturas_tg"]["prefixo_assunto"] == "PAINEL-DF-CONF-"


def test_verificador_reprova_config_ruim(tmp_path):
    om = json.loads(DF.read_text(encoding="utf-8"))
    om["omds"][1]["ug160"] = om["omds"][0]["ug160"]  # UG repetida
    om["omds"][2]["ug167"] = "1675299"  # fora do padrão
    om["omds"][0]["ug167"] = "167999"  # sufixo diferente da UG 160
    om["blocos"]["carteira_gcalc"] = True  # bloco do painel-mãe: não existe na DF
    p = tmp_path / "om.json"
    p.write_text(json.dumps(om, ensure_ascii=False), encoding="utf-8")
    texto = " | ".join(vc.verificar(p, hoje=HOJE, raiz_dados=tmp_path))
    assert "UG repetida" in texto
    assert "fora do padrão" in texto
    assert "sufixos diferentes" in texto
    assert "bloco desconhecido: carteira_gcalc" in texto


def test_verificador_reprova_calendario_de_outro_exercicio_e_avisa_vencido(tmp_path):
    om = json.loads(DF.read_text(encoding="utf-8"))
    om["exercicio"] = 2027  # calendário e eventos são de 2026
    p = tmp_path / "om.json"
    p.write_text(json.dumps(om, ensure_ascii=False), encoding="utf-8")
    assert any("outro exercício" in e for e in vc.verificar(p, hoje=HOJE))
    avisos = []
    assert vc.verificar(DF, hoje=dt.date(2027, 1, 5), avisos=avisos) == []
    assert any("vencido" in a for a in avisos)


def _rodar(args, env):
    r = subprocess.run([sys.executable, *args], cwd=RAIZ, env=env, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stdout + r.stderr
    return r.stdout


# A montagem fictícia do B1 exclui o par R1/R6 inteiro para não ler o extrato real do repositório.
def test_df_monta_com_dados_ficticios(tmp_path):
    env = {**os.environ, "GOF_CONFIG": str(DF), "PYTHONUTF8": "1"}
    saida = tmp_path / "saida"
    nada = str(tmp_path / "inexistente.json")
    out = _rodar([str(MOTOR / "gof_painel.py"), "--extrato", str(EXTRATO_DF), "--saida", str(saida), "--hoje", HOJE.isoformat(),
                  "--encerramento", nada, "--liquidacao", nada, "--regua", nada, "--rp-por-ano", nada], env)
    assert "B1: 6 NE" in out
    dados = json.loads((saida / "dados.json").read_text(encoding="utf-8"))
    assert not {"b3", "b4", "capacidade", "dispensa"} & set(dados) and "vinculo_gcalc" not in dados["b1"]
    assert [o["omds"] for o in dados["b1"]["omds"]] == ["DF", "AGR", "AGSP"]
    assert dados["b1"]["total"] == 7030.74 and dados["b1"]["ne"] == 6  # uma NE fictícia anulada por inteiro
    assert dados["b1"]["rotulo_total"] == "Empenhado líquido nas 3 OMDS"
    pagina = (saida / "index.html").read_text(encoding="utf-8")
    assert "<title>Painel GOF-DF</title>" in pagina
    assert 'var NOME={DF:"DF",AGR:"AGR",AGSP:"AGSP"};' in pagina
    assert '<p class="eyebrow">DF · 3 OMDS · 6 UG (160 e 167)</p>' in pagina
    # sem referência regional gerada pela página na DF (o texto das NE, que vem do TG, pode citar a 1ª RM)
    assert "1ª RM" not in re.sub(r'<script type="application/json" id="dados">.*?</script>', "", pagina, flags=re.S)
    _rodar([str(MOTOR / "recalculo_independente.py"), "--dados", str(saida / "dados.json"), "--extrato", str(EXTRATO_DF)], env)
    _rodar([str(MOTOR / "verificar_saida.py"), "--saida", str(saida)], env)


def test_df_monta_com_extrato_vazio_e_mostra_as_6_ug(tmp_path):
    # P-012 do PAINEL GOF DF: antes do 1º par da ponte, a CI prova com o extrato vazio e válido
    env = {**os.environ, "GOF_CONFIG": str(DF), "PYTHONUTF8": "1"}
    saida = tmp_path / "saida"
    nada = str(tmp_path / "inexistente.json")
    vazio = RAIZ / "tests" / "dados" / "extrato_vazio.json"
    _rodar([str(MOTOR / "gof_painel.py"), "--extrato", str(vazio), "--saida", str(saida), "--hoje", HOJE.isoformat(),
            "--encerramento", nada, "--liquidacao", nada, "--regua", nada, "--rp-por-ano", nada], env)
    dados = json.loads((saida / "dados.json").read_text(encoding="utf-8"))
    assert dados["b1"]["total"] == 0 and dados["b1"]["ne"] == 0
    assert [(o["ug160"], o["ug167"]) for o in dados["b1"]["omds"]] == [("160336", "167336"), ("160285", "167285"),
                                                                        ("160529", "167529")]
    _rodar([str(MOTOR / "recalculo_independente.py"), "--dados", str(saida / "dados.json"), "--extrato", str(vazio)], env)
    _rodar([str(MOTOR / "verificar_saida.py"), "--saida", str(saida)], env)


def test_consulta_de_bloco_rejeita_nome_desconhecido():
    import gof_config

    assert gof_config.main(["--bloco", "contratos"]) == 0
    with pytest.raises(SystemExit) as e:
        gof_config.main(["--bloco", "carteira_gcalc"])  # bloco do painel-mãe: desconhecido na DF
    assert e.value.code == 2
