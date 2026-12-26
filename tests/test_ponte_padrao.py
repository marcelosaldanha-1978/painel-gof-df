"""Ponte do TG padrão (ponte/PonteTG.gs, código único de todas as OM) — funções puras rodadas no Node e a saída lida
pelas funções `ler` do motor. Amostras em tests/dados/ponte: CSV reais do TG com título, filtro e cabeçalho verbatim,
NE e valores reais (dado público) e o favorecido trocado por nome e documento FICTÍCIOS (o repositório é público).

Fecha a P-090 (GCALC) e o corte por posição da ponte da DF: o favorecido da Emissão sai pelo nome do cabeçalho, com a
coluna companheira sem rótulo (CPF/CNPJ); sem a coluna, nada é gravado."""
import copy
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import gof_config as cfg
import gof_ponte_tg as pt
import gof_rp_por_ano as rp
import gof_vedados_rpnp as vd
import pytest

RAIZ = Path(__file__).resolve().parent.parent
PONTE = RAIZ / "ponte"
GS = PONTE / "PonteTG.gs"
RODAR = PONTE / "testes" / "rodar.js"
CONFIG_DF = PONTE / "config" / "df.gs"
DADOS = Path(__file__).resolve().parent / "dados" / "ponte"
EMISSAO = DADOS / "emissao_df.csv"
RPNP = DADOS / "rpnp_por_ne_baaplog.csv"
A_LIQUIDAR = DADOS / "a_liquidar_natureza_df.csv"
OM_DF = RAIZ / "config" / "om.json"
# CPF inteiro (11 dígitos, com ou sem pontuação), fora da máscara ***.ddd.ddd-**
RE_CPF_INTEIRO = re.compile(r"(?<![\d*])\d{3}[.\s]?\d{3}[.\s]?\d{3}[-./\s]?\d{2}(?![\d*])")

NODE = shutil.which("node")
if not NODE:
    if os.environ.get("CI"):
        raise RuntimeError("Node ausente no CI: a ponte padrão precisa ser testada")
    pytestmark = pytest.mark.skip("Node ausente nesta máquina")


def node(*args, ok=True):
    r = subprocess.run([NODE, str(RODAR), *map(str, args)], capture_output=True, text=True, encoding="utf-8")
    if ok:
        assert r.returncode == 0, r.stderr
        return json.loads(r.stdout) if r.stdout else None
    assert r.returncode != 0, "devia falhar e gravou: %s" % r.stdout
    return r.stderr


def config_alterado(tmp_path, js):
    p = tmp_path / "cfg.gs"
    p.write_text(CONFIG_DF.read_text(encoding="utf-8") + "\n" + js + "\n", encoding="utf-8")
    return node("config", p)["problemas"]


def csv_alterado(tmp_path, origem, troca):
    t = origem.read_bytes().decode("latin-1")
    p = tmp_path / origem.name
    p.write_bytes(troca(t).encode("latin-1"))
    return p


# ---------------------------------------------------------------- código único e configuração

def test_codigo_unico_sem_nada_de_om():
    """O PonteTG.gs é idêntico em todas as OM: nenhum nome, pasta, prefixo, repositório ou conta de uma OM."""
    gs = GS.read_text(encoding="utf-8")
    for proibido in ("PAINEL-DF-CONF-", "GOF-BaApLog-CONF-", "PONTE_TG_SEM_PESSOA", "marcelosaldanha", "painel-df",
                     "painel-gof-", "gof-painel-leitura", "claude-workspace"):
        assert proibido not in gs, proibido
    assert "var PONTE_TG_CONFIG" not in gs  # a configuração mora só no arquivo da OM


def test_config_df_completa_e_igual_ao_om_json():
    r = node("config", CONFIG_DF)
    assert r["problemas"] == []
    c, om = r["config"], json.loads(OM_DF.read_text(encoding="utf-8"))
    assert c["PASTA"] == cfg.pasta_ponte(OM_DF) == om["assinaturas_tg"]["pasta_drive"]
    assert c["PREFIXO"] == om["assinaturas_tg"]["prefixo_assunto"]
    assert c["FAVORECIDO"] == ("mascarar" if cfg.dados_pessoais(OM_DF)["favorecido"] else "cortar")
    assert c["REPO"].endswith("/painel-gof-df")
    assert {s["chave"] for s in c["ASSINATURAS"]} == {"emissao", "info", "regua_por_ug", "credito_por_nc",
                                                      "credito_movimento", "rpnp_por_ne", "a_liquidar_natureza", "rpnp_info"}


@pytest.mark.parametrize("js, motivo", [
    ("PONTE_TG_CONFIG.PASTA = 'PONTE_TG_SEM_PESSOA';", "pasta da OM BaApLog"),
    ("PONTE_TG_CONFIG.PREFIXO = 'GOF-BaApLog-CONF-';", "prefixo colide com o da OM BaApLog"),
    ("PONTE_TG_CONFIG.REPO = 'marcelosaldanha-1978/painel-gof-baaplog';", "repositório da OM BaApLog"),
    ("PONTE_TG_CONFIG.CONTA_SERVICO = 'gof-painel-leitura@claude-workspace-mcp-486219.iam.gserviceaccount.com';",
     "conta de serviço da OM BaApLog"),
    ("PONTE_TG_CONFIG.CONTA_SERVICO = 'x@claude-workspace-mcp-486219.iam.gserviceaccount.com';",
     "projeto do Google Cloud da OM BaApLog"),
    ("PONTE_TG_CONFIG.CONTA_SERVICO = 'A_PREENCHER';", "campo CONTA_SERVICO não preenchido"),
    ("PONTE_TG_CONFIG.FAVORECIDO = 'completo';", "FAVORECIDO tem de ser"),
    ("PONTE_TG_CONFIG.ASSINATURAS[5].assunto = 'PAINEL-DF-CONF-RPNP por NE';", "assunto sem versão fixa"),
    ("PONTE_TG_CONFIG.ASSINATURAS[5].assunto = 'GOF-BaApLog-CONF-RPNP por NE 2026 (v1.1';", "assunto sem o prefixo"),
    ("PONTE_TG_CONFIG.ASSINATURAS.push({chave: 'outra', assunto: 'PAINEL-DF-CONF-X (v1.0'});", "chave desconhecida"),
    ("PONTE_TG_CONFIG.ASSINATURAS.splice(1, 1);", "emissão e informação complementar andam juntas"),
    ("PONTE_TG_CONFIG.MIN_NE = 0;", "MIN_NE tem de ser"),
    ("PONTE_TG_CONFIG.MIN_NE = -5;", "MIN_NE tem de ser"),
    ("PONTE_TG_CONFIG.MIN_NE = '5';", "MIN_NE tem de ser"),
    ("PONTE_TG_CONFIG.MIN_NE = 2.5;", "MIN_NE tem de ser"),
    ("PONTE_TG_CONFIG.MIN_NE = NaN;", "MIN_NE tem de ser"),
])
def test_trava_recusa_config_errada(tmp_path, js, motivo):
    problemas = config_alterado(tmp_path, js)
    assert any(motivo in p for p in problemas), problemas


# ---------------------------------------------------------------- Emissão (B1): corte pelo cabeçalho (P-090)

@pytest.mark.parametrize("modo", ["cortar", "mascarar"])
def test_emissao_sem_pessoa_no_leiaute_do_motor(tmp_path, modo):
    r = node("emissao", EMISSAO, modo, tmp_path)
    assert r["cortadas"] == [3, 4]  # nome e CPF/CNPJ: o rótulo e a companheira sem rótulo
    texto = (tmp_path / "emissao_sem_pessoa.tsv").read_text(encoding="utf-8")
    assert "FICTICIO" not in texto and "99" * 6 not in texto
    linhas_ne = [ln for ln in pt._tsv(texto) if len(ln) > 2 and pt.RE_NE.match(ln[2])]
    assert linhas_ne and all(len(ln) == 11 for ln in linhas_ne)
    agregado = pt.agregar_emissao(texto)  # a leitura da montagem
    assert r["nNe"] == len(linhas_ne)  # linhas com NE (várias por NE)
    assert len(agregado) == len({ln[2] for ln in linhas_ne}) > 0
    fav = tmp_path / "favorecido_por_ne.tsv"
    if modo == "cortar":
        assert r["favorecidos"] is None and not fav.exists()
    else:
        ft = fav.read_text(encoding="utf-8")
        favs = pt.ler_favorecidos(ft)
        assert len(favs) == r["favorecidos"] > 0
        assert set(favs) <= set(agregado)
        assert not RE_CPF_INTEIRO.search(ft), "CPF inteiro no arquivo do favorecido"
        assert "***." in ft  # as amostras têm CPF fictício: ele chega mascarado


def test_emissao_igual_nos_dois_modos(tmp_path):
    node("emissao", EMISSAO, "cortar", tmp_path / "c")
    node("emissao", EMISSAO, "mascarar", tmp_path / "m")
    assert (tmp_path / "c" / "emissao_sem_pessoa.tsv").read_bytes() == (tmp_path / "m" / "emissao_sem_pessoa.tsv").read_bytes()


def test_emissao_sem_rotulo_do_favorecido_nada_gravado(tmp_path):
    """P-090: o corte por posição gravaria o arquivo; o corte pelo cabeçalho recusa."""
    p = csv_alterado(tmp_path, EMISSAO, lambda t: t.replace('"NE CCor - Favorecido"', '"NE CCor - Beneficiario"', 1))
    erro = node("emissao", p, "cortar", tmp_path / "s", ok=False)
    assert "coluna do favorecido não encontrada" in erro
    assert not (tmp_path / "s").exists()


def _emissao_com_colunas(t, contas=("622920105", "622920107"), valores=None):
    """Acrescenta colunas de conta ao CSV da Emissão (cabeçalho de 3 linhas + dados), como o TG faz no encerramento."""
    out, fase = [], 0
    for ln in t.split("\r\n"):
        if ln.startswith('"UG Executora"'):
            ln += "".join('\t"%s"' % c for c in contas)
            fase = 1
        elif fase in (1, 2):
            ln += '\t"x"' * len(contas)
            fase += 1
        elif fase == 3 and ln.strip():
            ne = ln.split("\t")[2]
            ln += "".join("\t" + v for v in (valores or {}).get(ne, [""] * len(contas)))
        out.append(ln)
    return "\r\n".join(out)


@pytest.mark.parametrize("troca, motivo", [
    (lambda t: t.replace('"522920102"\t', '"Outra coisa"\t', 1), "rótulo que não é conta"),
    (lambda t: t.replace('"522920102"\t', '"522920101"\t', 1), "conta repetida"),
    (lambda t: t.replace('"UG Executora"', '"UG Emitente"', 1), "primeira coluna trocada"),
    (lambda t: re.sub(r'"62292010(\d)"', r'"52292019\1"', t), "nenhuma conta 6229201xx"),
])
def test_emissao_leiaute_mudado_nada_gravado(tmp_path, troca, motivo):
    """Cabeçalho que não é o do leiaute sem pessoa (rótulo estranho, conta repetida, sem 6229201xx): nada é gravado."""
    p = csv_alterado(tmp_path, EMISSAO, troca)
    erro = node("emissao", p, "cortar", tmp_path / "s", ok=False)
    assert "leiaute sem pessoa diferente" in erro, motivo
    assert not (tmp_path / "s").exists()


def test_emissao_com_conta_nova_e_gravada_e_o_motor_le(tmp_path):
    """P-019 (v1.8): na virada o TG traz as contas 622920105 e 622920107; a ponte grava e o motor soma pelo código."""
    node("emissao", EMISSAO, "cortar", tmp_path / "a")
    antes = pt.agregar_emissao((tmp_path / "a" / "emissao_sem_pessoa.tsv").read_text(encoding="utf-8"))
    ne = sorted(n for n, v in antes.items() if v["c101"] > 100)[0]
    valores = {ne: ["100,00", ""]}  # R$ 100 a mais na 105, só para provar que a coluna nova entra na soma
    p = csv_alterado(tmp_path, EMISSAO, lambda t: _emissao_com_colunas(t, valores=valores))
    r = node("emissao", p, "cortar", tmp_path / "v")
    texto = (tmp_path / "v" / "emissao_sem_pessoa.tsv").read_text(encoding="utf-8")
    depois = pt.agregar_emissao(texto)
    assert r["nNe"] > 0 and set(depois) == set(antes)
    assert all(len(ln) == 13 for ln in pt._tsv(texto) if len(ln) > 2 and pt.RE_NE.match(ln[2]))
    assert depois[ne]["c105"] == 100.0 and depois[ne]["liq"] == round(antes[ne]["liq"] + 100, 2)
    for n in set(antes) - {ne}:
        assert depois[n] == antes[n]


def _sem_ou_trocando_colunas(t, fora=(), troca=None):
    """Tira colunas de conta (pelo código) e/ou troca duas de lugar no CSV da Emissão, do cabeçalho em diante."""
    cab = [ln for ln in t.split("\r\n") if ln.startswith('"UG Executora"')][0].split("\t")
    tirar = {cab.index('"%s"' % c) for c in fora}
    par = [cab.index('"%s"' % c) for c in troca] if troca else None
    out, dentro = [], False
    for ln in t.split("\r\n"):
        dentro = dentro or ln.startswith('"UG Executora"')
        c = ln.split("\t")
        if dentro and len(c) == len(cab):
            if par:
                c[par[0]], c[par[1]] = c[par[1]], c[par[0]]
            ln = "\t".join(x for i, x in enumerate(c) if i not in tirar)
        out.append(ln)
    return "\r\n".join(out)


@pytest.mark.parametrize("fora, troca", [
    (("522920102", "522920104", "622920102"), None),          # contas zeradas somem (janeiro)
    ((), ("622920101", "622920104")),                           # mesmas contas em outra ordem
    (("522920102", "522920104", "622920102"), ("622920101", "622920103")),
])
def test_emissao_com_colunas_a_menos_ou_em_outra_ordem(tmp_path, fora, troca):
    """O TG só traz coluna de conta com valor: coluna que some ou muda de lugar não derruba a ponte nem muda a leitura."""
    node("emissao", EMISSAO, "cortar", tmp_path / "a")
    a = pt.agregar_emissao((tmp_path / "a" / "emissao_sem_pessoa.tsv").read_text(encoding="utf-8"))
    p = csv_alterado(tmp_path, EMISSAO, lambda t: _sem_ou_trocando_colunas(t, fora, troca))
    assert node("emissao", p, "cortar", tmp_path / "t")["nNe"] > 0
    b = pt.agregar_emissao((tmp_path / "t" / "emissao_sem_pessoa.tsv").read_text(encoding="utf-8"))
    chaves = ("liq", "e101", "c101", "c103", "c104")
    assert {n: [v[k] for k in chaves] for n, v in a.items()} == {n: [v[k] for k in chaves] for n, v in b.items()}
    if "622920102" in fora:  # só some porque está zerada na amostra
        assert all(v["c102"] == 0.0 for v in a.values())


def test_min_ne_declarado_vale_e_invalido_volta_ao_padrao(tmp_path):
    for js, esperado in (("PONTE_TG_CONFIG.MIN_NE = 5;", 5), ("delete PONTE_TG_CONFIG.MIN_NE;", 100),
                         ("PONTE_TG_CONFIG.MIN_NE = 0;", 100)):
        p = tmp_path / "cfg.gs"
        p.write_text(CONFIG_DF.read_text(encoding="utf-8") + "\n" + js + "\n", encoding="utf-8")
        assert node("chamar", p, "ponteTGMinNe_", '["$CONFIG"]') == esperado


def test_emissao_com_conta_trocada_por_outra(tmp_path):
    """Conta 5229201xx diferente das de hoje é aceita; as 6229201xx seguem iguais."""
    p = csv_alterado(tmp_path, EMISSAO, lambda t: t.replace('"522920102"\t', '"522920103"\t', 1))
    r = node("emissao", p, "cortar", tmp_path / "t")
    assert r["nNe"] > 0
    node("emissao", EMISSAO, "cortar", tmp_path / "a")
    a = pt.agregar_emissao((tmp_path / "a" / "emissao_sem_pessoa.tsv").read_text(encoding="utf-8"))
    b = pt.agregar_emissao((tmp_path / "t" / "emissao_sem_pessoa.tsv").read_text(encoding="utf-8"))
    assert {n: v["liq"] for n, v in a.items()} == {n: v["liq"] for n, v in b.items()}  # as 6229201xx não mudaram
    assert all(v["e102"] == 0.0 for v in b.values())


# ---------------------------------------------------------------- RPNP por NE (bloco rp_por_ano)

def _config_ugs_da_amostra():
    """Config da DF com as UG da amostra (BaApLog) no lugar das da DF, para o `ler` aceitar as linhas."""
    om = copy.deepcopy(cfg.carregar(OM_DF))
    texto = RPNP.read_bytes().decode("latin-1")
    sufixos = sorted(set(re.findall(r"^\"?16[07](\d{3})\"?\t", texto, re.M)))
    assert sufixos
    om["omds"] = [{"chave": "U" + s, "rotulo": s, "rotulo_curto": s, "ordem": i + 1, "ug160": "160" + s,
                   "ug167": "167" + s, "uasg": "160" + s, "nota_ug": s} for i, s in enumerate(sufixos)]
    return om


def test_rpnp_cortar_aceito_pelo_motor_sem_favorecido(tmp_path):
    saida = tmp_path / "rpnp.csv"
    r = node("pessoa", RPNP, "rpnp_por_ne", "cortar", saida)
    assert r["cortadas"] == [3]
    b = saida.read_bytes()
    assert b"FICTICIO" not in b
    linhas_ne, _avisos = rp.ler(b, permitir_favorecido=False, config=_config_ugs_da_amostra())  # portão P-RP-4
    assert len(linhas_ne) > 0


def test_rpnp_mascarar_mantem_favorecido_que_o_motor_le(tmp_path):
    saida = tmp_path / "rpnp.csv"
    r = node("pessoa", RPNP, "rpnp_por_ne", "mascarar", saida)
    assert r["cortadas"] == []
    b = saida.read_bytes()
    assert b"FICTICIO" in b
    with pytest.raises(ValueError, match="P-RP-4"):
        rp.ler(b, permitir_favorecido=False, config=_config_ugs_da_amostra())
    linhas_ne, _ = rp.ler(b, permitir_favorecido=True, config=_config_ugs_da_amostra(), guardar_favorecido=True)
    assert len(linhas_ne) > 0


def test_rpnp_sem_coluna_do_favorecido_nada_gravado(tmp_path):
    """O RPNP por NE sabidamente traz o favorecido: sem a coluna para cortar, a ponte recusa (exigeCorte)."""
    p = csv_alterado(tmp_path, RPNP, lambda t: t.replace('"NE CCor - Favorecido"', '"NE CCor - Outro"', 1))
    erro = node("pessoa", p, "rpnp_por_ne", "cortar", tmp_path / "s.csv", ok=False)
    assert "coluna do favorecido não encontrada" in erro


# ---------------------------------------------------------------- A liquidar por natureza (aviso 8, vedados_rpnp)

def test_a_liquidar_cortar_sem_favorecido_e_lido_pelo_motor(tmp_path):
    saida = tmp_path / "al.csv"
    r = node("pessoa", A_LIQUIDAR, "a_liquidar_natureza", "cortar", saida)
    assert r["cortadas"] == [3]
    b = saida.read_bytes()
    assert b"FICTICIO" not in b
    out = vd.ler(b, permitir_favorecido=False)  # portão P-VD-2
    assert len(out) > 0 and all(re.fullmatch(r"\d{8}", nd) for _ug, _ne, nd, _a in out)


def test_a_liquidar_mascarar_como_vem_do_tg_e_mesma_leitura(tmp_path):
    """DF (decisão do usuário, 01/12/2026): dados como vêm do TG, só o CPF mascarado; o motor lê o mesmo que sem a coluna."""
    r = node("pessoa", A_LIQUIDAR, "a_liquidar_natureza", "mascarar", tmp_path / "m.csv")
    node("pessoa", A_LIQUIDAR, "a_liquidar_natureza", "cortar", tmp_path / "c.csv")
    assert r["cortadas"] == []
    b = (tmp_path / "m.csv").read_bytes()
    assert b"FICTICIO" in b and not RE_CPF_INTEIRO.search(b.decode("utf-8"))
    with pytest.raises(ValueError, match="P-VD-2"):
        vd.ler(b, permitir_favorecido=False)
    assert vd.ler(b, permitir_favorecido=True) == vd.ler((tmp_path / "c.csv").read_bytes(), permitir_favorecido=False)


def test_sem_cabecalho_das_contas_nada_gravado(tmp_path):
    p = tmp_path / "vazio.csv"
    p.write_bytes('"Título"\r\n"UG Executora"\t"NE CCor - Favorecido"\t"Conta"\r\n'.encode("latin-1"))
    erro = node("pessoa", p, "a_liquidar_natureza", "cortar", tmp_path / "s.csv", ok=False)
    assert "cabeçalho com as contas não encontrado" in erro


# ---------------------------------------------------------------- máscara de CPF igual à do motor

def test_mascara_igual_a_do_motor(tmp_path):
    casos = ["12345678901", "123.456.789-01", "123 456 789 01", "123.456.789/01", "12.345.678/0001-90",
             "FULANO 123.456.789-01 X", "160285000012026NE000001", "***.456.789-**"]
    p = tmp_path / "m.csv"
    linhas = ['"T"', '"UG Executora"\t"NE CCor - Favorecido"\t"622920101"\t"622920102"']
    linhas += ['"160285"\t"%s"\t"1,00"\t"0,00"' % c for c in casos]
    p.write_bytes(("\r\n".join(linhas) + "\r\n").encode("latin-1"))
    saida = tmp_path / "s.csv"
    node("pessoa", p, "rpnp_por_ne", "mascarar", saida)
    got = [ln[1] for ln in pt._tsv(saida.read_text(encoding="utf-8"))[2:]]
    assert got == [cfg.mascarar_cpf(c) for c in casos]


# ---------------------------------------------------------------- casos da auditoria independente (v1.1)

def test_a_liquidar_sem_rotulo_do_favorecido_nada_gravado(tmp_path):
    """Achado 1: rótulo novo que o RE_PESSOA não reconhece; a v0.9 recusava e a padrão também recusa."""
    p = csv_alterado(tmp_path, A_LIQUIDAR, lambda t: t.replace('"NE CCor - Favorecido"', '"NE CCor - Beneficiario"', 1))
    erro = node("pessoa", p, "a_liquidar_natureza", "cortar", tmp_path / "s.csv", ok=False)
    assert "coluna do favorecido não encontrada" in erro
    assert not (tmp_path / "s.csv").exists()


def test_dispensa_do_corte_so_quando_a_om_declara(tmp_path):
    p = csv_alterado(tmp_path, A_LIQUIDAR, lambda t: t.replace('"NE CCor - Favorecido"', '"NE CCor"', 1))
    r = node("pessoa", p, "a_liquidar_natureza", "cortar", tmp_path / "s.csv", "dispensa")
    assert r["cortadas"] == []
    node("pessoa", p, "rpnp_por_ne", "cortar", tmp_path / "r.csv", "dispensa", ok=False)  # o RPNP não é dispensável


def test_linha_com_largura_diferente_do_cabecalho_nada_gravado(tmp_path):
    """Achado 3: linha curta passaria sem corte; agora a ponte recusa o arquivo."""
    def troca(t):
        ls = t.splitlines()  # indiferente a CRLF ou LF
        i = next(k for k, ln in enumerate(ls) if "FAVORECIDO FICTICIO" in ln)
        campos = ls[i].split("\t")
        ls.insert(i, "\t".join(campos[:11]))
        return "\r\n".join(ls) + "\r\n"
    p = csv_alterado(tmp_path, EMISSAO, troca)
    erro = node("emissao", p, "mascarar", tmp_path / "s", ok=False)
    assert "colunas e cabeçalho com 13" in erro


def test_emissao_documento_escolhido_pelo_conteudo(tmp_path):
    """Achado 8: se o TG trouxer o documento antes do nome, o arquivo do favorecido não troca os dois."""
    def troca(t):
        out, trocas = [], 0
        for ln in t.splitlines():  # indiferente a CRLF ou LF
            c = ln.split("\t")
            if len(c) == 13 and "FICTICIO" in c[3]:
                c[3], c[4] = c[4], c[3]
                trocas += 1
            out.append("\t".join(c))
        assert trocas > 0  # sem troca, o teste passaria pelo motivo errado
        return "\r\n".join(out) + "\r\n"
    p = csv_alterado(tmp_path, EMISSAO, troca)
    node("emissao", p, "mascarar", tmp_path / "s")
    favs = pt.ler_favorecidos((tmp_path / "s" / "favorecido_por_ne.tsv").read_text(encoding="utf-8"))
    assert favs and all("FICTICIO" in f["favorecido"] for f in favs.values())


@pytest.mark.parametrize("js, motivo", [
    ("delete PONTE_TG_CONFIG.OUTRAS_OM;", "OUTRAS_OM tem de ser declarada"),
    ("PONTE_TG_CONFIG.OUTRAS_OM[0].REPO = 'x/painel-gof-df';", "repositório da OM BaApLog"),
    ("PONTE_TG_CONFIG.DISPENSA_CORTE = ['rpnp_por_ne'];", "DISPENSA_CORTE só vale"),
])
def test_trava_v11(tmp_path, js, motivo):
    assert any(motivo in p for p in config_alterado(tmp_path, js)), js


# ---------------------------------------------------------------- a regra do favorecido (decisão do usuário, 01/12/2026)

def test_regra_sem_campo_vale_mascarar(tmp_path):
    """A regra: os dados como vêm do TG, só com o CPF mascarado. Sem o campo FAVORECIDO, a configuração é válida."""
    assert config_alterado(tmp_path, "delete PONTE_TG_CONFIG.FAVORECIDO;") == []
    p = tmp_path / "m.gs"
    p.write_text(CONFIG_DF.read_text(encoding="utf-8") + "\ndelete PONTE_TG_CONFIG.FAVORECIDO;\n", encoding="utf-8")
    r = subprocess.run([NODE, "-e", "const r=require(process.argv[1]);const c=r.carregar(process.argv[2]);"
                        "process.stdout.write(require('vm').runInContext('ponteTGModo_(PONTE_TG_CONFIG)',c))", str(RODAR), str(p)],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.stdout == "mascarar", r.stderr


def test_cortar_e_excecao_com_motivo(tmp_path):
    assert any("MOTIVO_CORTAR" in p for p in config_alterado(tmp_path, "PONTE_TG_CONFIG.FAVORECIDO = 'cortar';"))
    assert config_alterado(tmp_path, "PONTE_TG_CONFIG.FAVORECIDO = 'cortar'; PONTE_TG_CONFIG.MOTIVO_CORTAR = 'x';") == []


# ---------------------------------------------------------------- informação complementar (texto livre com CPF; 02/12/2026)

# Amostra SINTÉTICA no leiaute da assinatura «NE Informação Complementar» (vírgula): título, linha vazia, cabeçalho,
# 2 NE. Nomes e CPF fictícios (52998224725 e 111.444.777-35 são CPF de exemplo, com DV válido). A chave tem 17 dígitos.
INFO_SINTETICA = (
    "PAINEL-DF-CONF-NE Informacao Complementar (v1.0, 25nov2026),,,,,,,,,\r\n"
    ",,,,,,,,,\r\n"
    "Ano Lançamento,UG Executora,,NE - Modalidade Licitação,,NE,NE - Informação Complementar,Item Informação,23,Total\r\n"
    '2026,160285,AGR,08,DISPENSA,160285000012026NE000101,12345678901234567 - UASG MINUTA: 160285,'
    '"DIARIA FULANO DE TAL FICTICIO 52998224725 MISSAO X",100,"1.234,56"\r\n'
    '2026,160285,AGR,08,DISPENSA,160285000012026NE000102,SEM INFORMACAO,'
    '"AJUDA DE CUSTO BELTRANO FICTICIO CPF 111.444.777-35",0,"10,00"\r\n'
)


def test_info_complementar_mascara_cpf_e_preserva_chave(tmp_path):
    """O «Item Informação» traz nome e CPF de pessoa física: a ponte grava com o CPF mascarado; a chave segue intacta."""
    ent = tmp_path / "info.csv"
    ent.write_bytes(INFO_SINTETICA.encode("latin-1"))
    sai = tmp_path / "info_complementar.tsv"
    assert node("info", ent, sai)["linhas"] == 5
    texto = sai.read_text(encoding="utf-8")
    assert not RE_CPF_INTEIRO.search(texto), "CPF inteiro na informação complementar gravada"
    assert "***.982.247-**" in texto and "***.444.777-**" in texto
    info = pt.ler_info(texto)
    assert info["160285000012026NE000101"]["chave"] == "12345678901234567 - UASG MINUTA: 160285"
    assert info["160285000012026NE000102"]["chave"] == "SEM INFORMACAO"


def test_motor_ler_info_mascara_cpf_segunda_barreira():
    """Mesmo se a ponte gravar o CPF inteiro (versão antiga), o motor mascara a descrição ao ler."""
    linhas = [linha.split(",") for linha in INFO_SINTETICA.replace('"', "").replace("1.234,56", "1234.56").replace("10,00", "10")
              .strip().split("\r\n")]
    tsv = "\n".join("\t".join(campos[:10]) for campos in linhas)
    info = pt.ler_info(tsv)
    assert info["160285000012026NE000101"]["desc"] == "DIARIA FULANO DE TAL FICTICIO ***.982.247-** MISSAO X"
    assert "***.444.777-**" in info["160285000012026NE000102"]["desc"]


# ---------------------------------------------------------------- relatórios copiados (régua e crédito; 02/12/2026)

def test_copiar_mascara_cpf_na_descricao_da_nc(tmp_path):
    """A «NC - Descrição» é texto livre com CPF: a cópia sai com o CPF mascarado; NC, data e valor intactos."""
    ent = tmp_path / "credito_movimento.csv"
    linha = ('160285,2026NC000123,"PAGTO DIARIA FICTICIO CPF 529.982.247-25 E 11144477735 PRAZO 31/12/2026",'
             '"1.234.567,89"\r\n')
    ent.write_bytes(b"\xff\xfe" + ("UG Executora,NC,NC - Descrição,Valor\r\n" + linha).encode("utf-16-le"))
    sai = tmp_path / "saida.csv"
    node("copiar", ent, sai)
    t = sai.read_text(encoding="utf-8")
    assert not RE_CPF_INTEIRO.search(t), "CPF inteiro na cópia"
    assert "***.982.247-**" in t and "***.444.777-**" in t
    for intacto in ("2026NC000123", "31/12/2026", "1.234.567,89", "160285"):
        assert intacto in t


def test_saneamento_so_toca_texto_livre_com_cpf():
    """ponteTGSanearPasta regrava só a informação complementar (UTF-8) e as cópias do TG; o resto já sai mascarado."""
    r = subprocess.run([NODE, "-e", "const r=require(process.argv[1]);const c=r.carregar(null);"
                        "const n=['2026-12-01_info_complementar.tsv','2026-12-01_credito_movimento.csv','2026-12-01_regua_por_ug.csv',"
                        "'2026-12-01_credito_por_nc.csv','2026-12-01_emissao_sem_pessoa.tsv','2026-12-01_favorecido_por_ne.tsv',"
                        "'2026-12-01_rpnp_por_ne.csv','2026-12-01_a_liquidar_natureza.csv','x_info_complementar.tsv'];"
                        "process.stdout.write(JSON.stringify(n.map(x=>c.ponteTGSanearTipo_(x))))", str(RODAR)],
                       capture_output=True, text=True, encoding="utf-8")
    assert json.loads(r.stdout) == ["utf8", "tg", "tg", "tg", None, None, None, None, None], r.stderr


# ---------------------------------------------------------------- auditoria às cegas do LOG-142 (02/12/2026)

def _mascarar(texto):
    r = subprocess.run([NODE, "-e", "const r=require(process.argv[1]);const c=r.carregar(null);"
                        "process.stdout.write(c.ponteTGMascararCpf_(process.argv[2]))", str(RODAR), texto],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return r.stdout


def test_mascara_nao_junta_celulas_nem_toca_valor_decimal():
    """No texto inteiro, tabulação e quebra de linha não são separador; ddddddddd.dd é valor, não CPF."""
    assert _mascarar("123\t456\t789\t01") == "123\t456\t789\t01"
    assert _mascarar("123\n456\n789\n01") == "123\n456\n789\n01"
    assert _mascarar('"(123456789.01)"') == '"(123456789.01)"'
    assert _mascarar("CPF 529.982.247-25") == "CPF ***.982.247-**"
    assert _mascarar("CPF 529 982 247 25") == "CPF ***.982.247-**"
    assert _mascarar("CPF 52998224725.") == "CPF ***.982.247-**."


def test_copiar_le_utf8_sem_bom_sem_corromper_acento(tmp_path):
    ent = tmp_path / "regua.csv"
    ent.write_bytes("UG,NC - Descrição,Valor\r\n160285,DIÁRIA FICTÍCIA 52998224725,10\r\n".encode())
    sai = tmp_path / "saida.csv"
    node("copiar", ent, sai)
    t = sai.read_text(encoding="utf-8")
    assert "Descrição" in t and "DIÁRIA FICTÍCIA ***.982.247-**" in t


# ---------------------------------------------------------------- v1.4: só CPF de verdade no texto livre (02/12/2026)

def test_texto_livre_so_mascara_cpf_valido(tmp_path):
    """Decisão do usuário: só o CPF é mascarado; o resto do texto vem igual ao TG (código de 11 dígitos sem DV de CPF fica)."""
    ent = tmp_path / "info.csv"
    ent.write_bytes(INFO_SINTETICA.replace("MISSAO X", "MISSAO X CODIGO 12345678901").encode("latin-1"))
    sai = tmp_path / "info.tsv"
    node("info", ent, sai)
    t = sai.read_text(encoding="utf-8")
    assert "CODIGO 12345678901" in t and "***.982.247-**" in t and "***.444.777-**" in t


def test_saneamento_inclui_rpnp_info():
    r = subprocess.run([NODE, "-e", "const r=require(process.argv[1]);const c=r.carregar(null);"
                        "process.stdout.write(String(c.ponteTGSanearTipo_('2026-12-03_rpnp_info.tsv')))", str(RODAR)],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.stdout == "utf8", r.stderr


def test_motor_objeto_so_mascara_cpf_valido():
    tsv = "\n".join(["\t".join(["2025", "160336", "DF", "06", "DISPENSA", "160336000012025NE000001", "12345678901234567",
                                "OBJETO CODIGO 12345678901 E CPF 529.982.247-25", "10", "10"])])
    d = pt.ler_info(tsv)["160336000012025NE000001"]["desc"]
    assert d == "OBJETO CODIGO 12345678901 E CPF ***.982.247-**"


def test_texto_livre_pega_cpf_com_hifen_e_ponto_como_o_motor():
    """Auditoria às cegas (02/12): a ponte mascara no texto livre o mesmo que o motor (mascarar_cpf_dv)."""
    for caso in ("CPF 529-982-247-25 X", "CPF 529982247.25 X", "CPF 529.982.247-25 X", "COD 12345678901 X",
                 "VALOR 123456789.01 X", "CHAVE 12345678901234567 X"):
        r = subprocess.run([NODE, "-e", "const r=require(process.argv[1]);const c=r.carregar(null);"
                            "process.stdout.write(c.ponteTGMascararCpfTexto_(process.argv[2]))", str(RODAR), caso],
                           capture_output=True, text=True, encoding="utf-8")
        assert r.stdout == cfg.mascarar_cpf_dv(caso), (caso, r.stdout)


def test_config_baaplog_valida_e_completa():
    """BaApLog no padrão (LOG-321/322 do GCALC): mesma ponte, configuração própria, favorecido mascarado, mesmas assinaturas."""
    r = node("config", PONTE / "config" / "baaplog.gs")
    assert r["problemas"] == []
    c = r["config"]
    assert c["FAVORECIDO"] == "mascarar" and c["REPO"].endswith("/painel-gof-baaplog")
    df = node("config", CONFIG_DF)["config"]
    assert {s["chave"] for s in c["ASSINATURAS"]} == {s["chave"] for s in df["ASSINATURAS"]}
    assert all(s["assunto"].startswith(c["PREFIXO"]) and "(v" in s["assunto"] for s in c["ASSINATURAS"])


def test_cabecalho_da_ponte_traz_a_versao_vigente():
    """O topo do cabeçalho do PonteTG.gs tem de ser a versão de PONTE_TG_VERSAO (a v1.7 saiu com o cabeçalho na v1.6)."""
    texto = GS.read_text(encoding="utf-8")
    topo = re.match(r"/\*\*\s*\* PonteTG\.gs \(v(\d+\.\d+), (\d{2}[a-z]{3}\d{4})", texto)  # só a 1ª linha do cabeçalho
    const = re.search(r"PONTE_TG_VERSAO = 'PonteTG v(\d+\.\d+) \((\d{2}[a-z]{3}\d{4})\)'", texto)
    assert topo and const
    assert topo.groups() == const.groups()


@pytest.mark.parametrize("n", [0, 1, 99, 100, 101])
def test_p019_transporte_df_so_com_prova_no_par(n):
    em, inf = [], []
    for i in range(n):
        ne = f"160336000012027NE{i + 1:06}"
        em.append(["160336", "", ne, "04/01/2027", "1,00", "1,00"])
        inf.append(["2027", "160336", "", "", "", ne, "", "", "1,00", "1,00"])
    em.append(["160336", "", "Total", "", f"{n},00", f"{n},00"])
    inf.append(["Total", "", "", "", "", "", "", "", f"{n},00", f"{n},00"])
    assert node("chamar", CONFIG_DF, "ponteTGParSuficiente_", json.dumps(["$CONFIG", em, inf]))
    assert not node("chamar", CONFIG_DF, "ponteTGParSuficiente_", json.dumps(["$CONFIG", em, []]))


def test_p019_minimo_por_ne_distinta_sem_contar_movimentos_ou_titulos():
    ne = "160336000012027NE000001"
    em = [["160336", "", ne]] * 3
    inf = [["", "", "", "", "", ne]] * 3
    assert not node("chamar", CONFIG_DF, "ponteTGParSuficiente_", json.dumps([{"MIN_NE": 2}, em, inf]))
    assert not node("chamar", CONFIG_DF, "ponteTGParSuficiente_", json.dumps(["$CONFIG", [], []]))
