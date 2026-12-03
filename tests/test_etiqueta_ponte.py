"""Alerta da troca de etiqueta dentro da ponte padrão (PonteTG.gs v1.7; PAINEL GOF DF, LOG-073 e LOG-200).

Funções puras no Node. Na CI: amostra FICTÍCIA no leiaute exato do TG (três linhas de cabeçalho, vírgula, número
brasileiro). Na máquina do titular, também as quatro entregas reais da DF de 29/11 a 03/12/2026 («Crédito e empenho por
UG PI ND e UGR», sem favorecido; sha256 no LEIAME da conferência manual), postas em tests/dados/etiqueta/ e fora do Git
(o .gitignore só versiona amostra fictícia). Esperado, como na conferência manual com o script do LOG-073: alerta em
01/12 (2 células) e em 02/12 (3 células), nada em 03/12. Sem os arquivos reais, esses testes são pulados.
"""
import csv
import io
import json
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
RODAR = RAIZ / "ponte" / "testes" / "rodar.js"
CONFIG_DF = RAIZ / "ponte" / "config" / "df.gs"
CONFIG_BAAPLOG = RAIZ / "ponte" / "config" / "baaplog.gs"
DADOS = RAIZ / "tests" / "dados" / "etiqueta"
UGS = ["160285", "160336", "160529", "167285", "167336", "167529"]


_JS = """
const {carregar} = require(process.argv[1]); const ctx = carregar(process.argv[2]);
let t = ''; process.stdin.on('data', d => t += d).on('end', () => {
  const a = JSON.parse(t).map(x => x === '$CONFIG' ? ctx.PONTE_TG_CONFIG : x);
  process.stdout.write(JSON.stringify(ctx[process.argv[3]].apply(null, a)));
});"""


def chamar(fn, *args, config=CONFIG_DF):
    # argumentos pelo stdin: os CSV reais passam do limite de linha de comando do Windows
    r = subprocess.run(["node", "-e", _JS, str(RODAR), str(config), fn], input=json.dumps(list(args)),
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def linhas(dia):
    texto = (DADOS / f"{dia}_credito_por_nc.csv").read_text(encoding="utf-8")
    sep = chamar("ponteTGSeparador_", texto)
    return list(csv.reader(io.StringIO(texto), delimiter=sep))


def celulas(dia):
    r = chamar("ponteTGEtiquetaCelulas_", linhas(dia), UGS)
    assert r["erro"] is None, r["erro"]
    return r["celulas"]


REAIS = ("2026-11-29", "2026-12-01", "2026-12-02", "2026-12-03")


@pytest.fixture(scope="module")
def entregas():
    if not all((DADOS / f"{d}_credito_por_nc.csv").exists() for d in REAIS):
        pytest.skip("entregas reais fora do Git: só na máquina do titular (tests/dados/etiqueta/)")
    return {d: celulas(d) for d in REAIS}


FIM = "\r\n"  # o CSV do TG chega com CRLF
CAB = ('"UG Executora",,"Natureza Despesa",,"PI",,"Item Informação",,"15","19","23"' + FIM +
       ' ,, ,, ,, ,,"PROVISAO RECEBIDA","CREDITO DISPONIVEL","DESPESAS EMPENHADAS"' + FIM +
       ' ,, ,, ,,"UG Responsável",,"Saldo - R$ (Item Informação)","Saldo - R$ (Item Informação)",'
       '"Saldo - R$ (Item Informação)"' + FIM)


def amostra(linhas_dados):
    """CSV fictício no leiaute do TG, com o título e a linha em branco do e-mail da assinatura."""
    corpo = "".join('"%s","UG FICTICIA","%s","APLICACOES DIRETAS","%s","PI FICTICIO","%s","UGR FICTICIA","%s","%s","%s"'
                    % r + FIM for r in linhas_dados)
    return "PAINEL-DF-CONF-Credito e empenho por UG PI ND e UGR (v1.0, 25nov2026)" + FIM + FIM + CAB + corpo


def test_amostra_ficticia_no_leiaute_do_tg():
    antes = amostra([("160285", "339000", "XXFICTADOM", "160073", "1.000,00", "400,00", "600,00"),
                     ("160285", "339000", "XXFICTSUPL", "160073", "500,00", "0,07", "499,93"),
                     ("160336", "449000", "XXFICTDIAR", "160336", "300,00", "300,00", ""),
                     ("999999", "339000", "XXOUTRAUG", "999999", "1,00", "", "")])
    agora = amostra([("160285", "339000", "XXFICTADOM", "160073", "900,00", "400,00", "600,00"),
                     ("160285", "339000", "XXFICTSUPL", "160073", "500,00", "0,00", "450,00"),
                     ("160336", "449000", "XXFICTDIAR", "160336", "300,00", "300,00", ""),
                     ("999999", "339000", "XXOUTRAUG", "999999", "9,00", "", "")])
    cel = []
    for t in (antes, agora):
        assert chamar("ponteTGSeparador_", t) == ","
        r = chamar("ponteTGEtiquetaCelulas_", list(csv.reader(io.StringIO(t))), UGS)
        assert r["erro"] is None and r["n"] == 3  # a UG fora da lista não entra
        cel.append(r["celulas"])
    mud = chamar("ponteTGEtiquetaComparar_", *cel)
    assert [(m["pi"], m["desvioAntes"], m["desvioAgora"]) for m in mud] == [("XXFICTADOM", 0, -10000),
                                                                             ("XXFICTSUPL", 0, 5000)]
    t = chamar("ponteTGEtiquetaMensagem_", {"OM": "DF"}, "2026-12-01", "2026-12-02", mud)["texto"]
    assert "item 15 provisão recebida: 1.000,00 → 900,00  (mudou)" in t
    assert "item 19 crédito disponível: 0,07 → 0,00  (mudou)" in t and "item 23 empenhado: 499,93 → 450,00  (mudou)" in t
    assert "item 19 crédito disponível: 400,00 → 400,00  (igual)" in t and "desvio: 0,00 → −100,00 (variação −100,00)" in t


def test_config_df_liga_e_baaplog_nao():
    assert chamar("ponteTGConferirConfig_", "$CONFIG") == []
    cfg_df = json.loads(subprocess.run(["node", str(RODAR), "config", str(CONFIG_DF)], capture_output=True, text=True,
                                       encoding="utf-8").stdout)
    cfg_ba = json.loads(subprocess.run(["node", str(RODAR), "config", str(CONFIG_BAAPLOG)], capture_output=True, text=True,
                                       encoding="utf-8").stdout)
    assert cfg_df["problemas"] == [] and cfg_df["config"]["ETIQUETA"]["CHAVE"] == "credito_por_nc"
    assert cfg_ba["problemas"] == [] and "ETIQUETA" not in cfg_ba["config"]  # na BaApLog a opção não existe: sem efeito


def test_29_11_sem_mudanca_contra_01_12_com_duas_celulas(entregas):
    mud = chamar("ponteTGEtiquetaComparar_", entregas["2026-11-29"], entregas["2026-12-01"])
    assert [(m["ug"], m["ugr"], m["pi"], m["gnd"], m["desvioAgora"] - m["desvioAntes"]) for m in mud] == [
        ("160336", "160336", "IDDSATSDESL", "3", -650000),
        ("160336", "160505", "IDDSATSDESL", "3", 650000),
    ]


def test_02_12_tres_celulas_da_agr_com_os_itens(entregas):
    mud = {m["pi"]: m for m in chamar("ponteTGEtiquetaComparar_", entregas["2026-12-01"], entregas["2026-12-02"])}
    assert set(mud) == {"I3DACSPTELM", "I3DAFUNSUPL", "I3DAFUNADOM"} or len(mud) == 3
    for m in mud.values():
        assert (m["ug"], m["ugr"], m["gnd"]) == ("160285", "160073", "3")
    adom = next(m for k, m in mud.items() if k.endswith("ADOM"))
    assert (adom["desvioAntes"], adom["desvioAgora"]) == (11400000, 10838172)
    assert (adom["antes"][0], adom["agora"][0]) == (18098242, 17536414) and adom["antes"][2] == adom["agora"][2] == 6698242
    supl = next(m for k, m in mud.items() if k.endswith("SUPL"))
    assert (supl["antes"][2], supl["agora"][2], supl["antes"][1], supl["agora"][1]) == (45369046, 44812354, 7, 0)
    assert supl["desvioAgora"] - supl["desvioAntes"] == 556699
    telm = mud["I3DACSPTELM"]
    assert (telm["antes"][1], telm["agora"][1]) == (5129, 0) and telm["desvioAgora"] - telm["desvioAntes"] == 5129


def test_03_12_sem_mudanca(entregas):
    assert chamar("ponteTGEtiquetaComparar_", entregas["2026-12-02"], entregas["2026-12-03"]) == []
    assert chamar("ponteTGEtiquetaComparar_", entregas["2026-11-29"], entregas["2026-11-29"]) == []


def test_mensagem_mostra_os_tres_itens(entregas):
    mud = chamar("ponteTGEtiquetaComparar_", entregas["2026-12-01"], entregas["2026-12-02"])
    msg = chamar("ponteTGEtiquetaMensagem_", {"OM": "DF"}, "2026-12-01", "2026-12-02", mud)
    assert msg["assunto"].startswith("[Painel GOF DF] ALERTA – troca de etiqueta: 3 célula(s)")
    assert "dados até 01/12" in msg["assunto"]
    t = msg["texto"]
    assert "item 15 provisão recebida: 180.982,42 → 175.364,14  (mudou)" in t
    assert "item 23 empenhado: 453.690,46 → 448.123,54  (mudou)" in t
    assert "item 19 crédito disponível: 51,29 → 0,00  (mudou)" in t
    # os três itens em CADA célula, mesmo os que não mudaram (achado 2 da auditoria): ADOM com 19 e 23 iguais
    assert t.count("  item 15 ") == t.count("  item 19 ") == t.count("  item 23 ") == 3
    assert "item 23 empenhado: 66.982,42 → 66.982,42  (igual)" in t
    assert "anulação de empenho e devolução de crédito" in t
    assert "@" not in t  # nenhum endereço no corpo


def test_mensagem_corta_em_40_e_marca_diarias():
    mud = [{"chave": f"160336|160336|PI{i:03d}DIAR|3", "ug": "160336", "ugr": "160336", "pi": f"PI{i:03d}DIAR", "gnd": "3",
            "antes": [100, 0, 0], "agora": [0, 0, 0], "desvioAntes": 100, "desvioAgora": 0} for i in range(45)]
    t = chamar("ponteTGEtiquetaMensagem_", {"OM": "DF"}, "2026-12-01", "2026-12-02", mud)["texto"]
    assert t.count("(diárias/passagens)") == 40 and "mais 5 célula(s)" in t


def test_arquivos_e_pares_sem_pular_entrega():
    nomes = ["2026-12-01_credito_por_nc.csv", "2026-12-03_credito_por_nc.csv", "2026-12-02_credito_por_nc.csv",
             "2026-12-04_emissao_sem_pessoa.tsv", "x_credito_por_nc.csv", "2026-12-05_credito_por_nc.zip"]
    a = chamar("ponteTGEtiquetaArquivos_", nomes, "credito_por_nc")
    assert a == {"dias": ["2026-12-01", "2026-12-02", "2026-12-03"], "semCsv": ["2026-12-05"]}
    dias = a["dias"]
    pares = lambda feito: chamar("ponteTGEtiquetaPares_", dias, feito)  # noqa: E731
    # 1ª vez: só as duas mais recentes; depois, cada entrega nova em ordem (achado 1 da auditoria)
    assert pares(None) == {"pares": [["2026-12-02", "2026-12-03"]], "base": None, "aviso": None}
    assert pares("2026-12-01") == {"pares": [["2026-12-01", "2026-12-02"], ["2026-12-02", "2026-12-03"]],
                                   "base": None, "aviso": None}
    assert pares("2026-12-03") == {"pares": [], "base": None, "aviso": None}
    assert chamar("ponteTGEtiquetaPares_", ["2026-12-01"], None) == {"pares": [], "base": "2026-12-01", "aviso": None}
    assert chamar("ponteTGEtiquetaPares_", [], None) == {"pares": [], "base": None, "aviso": None}
    # a conferida por último saiu da pasta (limpeza): parte da mais nova anterior a ela, com aviso
    r = chamar("ponteTGEtiquetaPares_", ["2026-11-20", "2026-12-02", "2026-12-03"], "2026-11-25")
    assert r["pares"] == [["2026-11-20", "2026-12-02"], ["2026-12-02", "2026-12-03"]] and "saiu da pasta" in r["aviso"]
    r = chamar("ponteTGEtiquetaPares_", ["2026-12-02", "2026-12-03"], "2026-11-25")
    assert r["base"] == "2026-12-02" and r["pares"] == [["2026-12-02", "2026-12-03"]] and "base sem comparação" in r["aviso"]


def test_pares_com_dados_reais_nao_perdem_o_02_12(entregas):
    """Cenário do achado 1: conferida até 01/12, chegam 02/12 e 03/12 juntas; o alerta de 02/12 não pode sumir."""
    p = chamar("ponteTGEtiquetaPares_", list(entregas), "2026-12-01")
    mud = [len(chamar("ponteTGEtiquetaComparar_", entregas[a], entregas[b])) for a, b in p["pares"]]
    assert mud == [3, 0]


@pytest.mark.parametrize("valor,centavos", [("1.234,56", 123456), ("0,00", 0), ("", 0), ("-", 0), ("-7,50", -750),
                                            ("(7,50)", -750), ("12", 1200), ("453.690,46", 45369046)])
def test_centavos(valor, centavos):
    assert chamar("ponteTGCentavos_", valor) == centavos


def test_centavos_ilegivel_falha():
    r = subprocess.run(["node", "-e", _JS, str(RODAR), str(CONFIG_DF), "ponteTGCentavos_"], input='["abc"]',
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode != 0 and "ilegível" in r.stderr


def test_cabecalho_fora_do_esperado_falha_fechado():
    ls = list(csv.reader(io.StringIO(amostra([("160336", "339000", "XXFICTADOM", "160336", "1,00", "", "")]))))
    sem_19 = [[("" if c == "19" else c) for c in r] for r in ls]
    r = chamar("ponteTGEtiquetaCelulas_", sem_19, UGS)
    assert r["n"] == 0 and "item 19" in r["erro"]
    trocado = [[("Unidade" if c == "UG Executora" else c) for c in r] for r in ls]
    assert "falta ug" in chamar("ponteTGEtiquetaCelulas_", trocado, UGS)["erro"]
    assert chamar("ponteTGEtiquetaCelulas_", ls, ["999999"])["erro"] == "nenhuma linha das UG configuradas"
    # título com «15» antes do cabeçalho não desvia a coluna (achado 5): a busca ancora em «UG Executora»
    titulo = [["15", "19", "23", "PI"]] + ls
    r = chamar("ponteTGEtiquetaCelulas_", titulo, UGS)
    assert r["erro"] is None and list(r["celulas"].values()) == [[100, 0, 0]]


def test_colunas_pelo_cabecalho_nao_pela_posicao():
    cab = [["PI", "Item Informação", "23", "19", "15", "UG Responsável", "Natureza Despesa", "UG Executora"],
           ["IDDSATSDESL", "", "1,00", "2,00", "10,00", "160505", "339039", "160336"],
           ["IDDSATSDESL", "", "1,00", "", "3,00", "160505", "449052", "160336"],
           ["Total", "", "99,00", "", "99,00", "", "", "160336"],
           ["IDDSATSDESL", "", "9,00", "", "9,00", "Total da UGR", "339039", "160336"],
           ["IDDSATSDESL", "", "5,00", "", "5,00", "160505", "339039", "160505"]]
    r = chamar("ponteTGEtiquetaCelulas_", cab, UGS)
    assert r["erro"] is None and r["celulas"] == {"160336|160505|IDDSATSDESL|3": [1000, 200, 100],
                                                 "160336|160505|IDDSATSDESL|4": [300, 0, 100]}


def test_celula_nova_ou_sumida_vale_zero():
    mud = chamar("ponteTGEtiquetaComparar_", {"a|b|c|3": [500, 0, 0]}, {"x|y|z|4": [0, 0, 300], "q|w|e|3": [100, 100, 0]})
    assert [(m["chave"], m["desvioAntes"], m["desvioAgora"]) for m in mud] == [("a|b|c|3", 500, 0), ("x|y|z|4", 0, -300)]


def test_separador():
    assert chamar("ponteTGSeparador_", "a\tb\tc\n1\t2\t3") == "\t"
    assert chamar("ponteTGSeparador_", '"a","b"\n"1,00","2"') == ","


def test_config_etiqueta_invalida_e_acusada(tmp_path):
    base = CONFIG_DF.read_text(encoding="utf-8")
    casos = [("CHAVE: 'credito_por_nc'", "CHAVE: 'nao_existe'", "ETIQUETA.CHAVE"),
             ("UGS: ['160285',", "UGS: ['16028',", "ETIQUETA.UGS"),
             # chave copiada, mas de outro relatório (como o credito_por_nc da BaApLog): achado 6
             ("CHAVE: 'credito_por_nc'", "CHAVE: 'credito_movimento'", "Credito e empenho por UG PI ND e UGR")]
    for troca, por, erro in casos:
        assert troca in base
        novo = base.replace(troca, por, 1)
        f = tmp_path / "df.gs"
        f.write_text(novo, encoding="utf-8")
        r = json.loads(subprocess.run(["node", str(RODAR), "config", str(f)], capture_output=True, text=True,
                                      encoding="utf-8").stdout)
        assert any(erro in p for p in r["problemas"]), r["problemas"]


# ---------- passada inteira com Gmail, Drive e propriedades simulados (rodadas 1 e 2 da auditoria) ----------
_SIM = r"""
const {carregar, parseCsv} = require(process.argv[1]); const ctx = carregar(process.argv[2]);
let t = ''; process.stdin.on('data', d => t += d).on('end', () => {
  const e = JSON.parse(t), props = Object.assign({}, e.props), enviados = [];
  ctx.PropertiesService = { getScriptProperties: () => ({ getProperty: k => (k in props ? props[k] : null),
                                                           setProperty: (k, v) => { props[k] = v; } }) };
  let falhar = e.falharEnvio || 0;
  ctx.GmailApp = { sendEmail: (para, assunto, texto) => {
    if (falhar > 0 && enviados.length + 1 === falhar) { falhar = 0; throw new Error('Gmail fora'); }
    enviados.push({ para, assunto, texto }); } };
  ctx.Utilities = { parseCsv: (s, sep) => parseCsv(s, sep) };
  const pasta = { getFilesByName: n => { let dado = e.arquivos[n]; return { next: () => {
    if (dado === undefined) throw new Error('arquivo ausente: ' + n);
    return { getBlob: () => ({ getDataAsString: () => dado }) }; } }; } };
  ctx.ponteTGPasta_ = () => pasta;
  ctx.ponteTGNomesPasta_ = () => Object.keys(e.arquivos).concat(e.extras || []);
  ctx.ponteTGDestinatario_ = () => 'dono';
  const out = [];
  for (let i = 0; i < (e.vezes || 1); i++) out.push(ctx.ponteTGEtiquetaPassada_([], e.agora || '2026-12-03 08:00'));
  process.stdout.write(JSON.stringify({ log: out, props, enviados: enviados.map(x => ({ assunto: x.assunto, texto: x.texto })) }));
});"""


def passada(arquivos, props=None, extras=None, vezes=1, falhar_envio=0):
    r = subprocess.run(["node", "-e", _SIM, str(RODAR), str(CONFIG_DF)],
                       input=json.dumps({"arquivos": {f"{d}_credito_por_nc.csv": t for d, t in arquivos.items()},
                                         "props": props or {}, "extras": extras or [], "vezes": vezes,
                                         "falharEnvio": falhar_envio}),
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


A1 = amostra([("160285", "339000", "XXFICTADOM", "160073", "1.000,00", "400,00", "600,00")])
A2 = amostra([("160285", "339000", "XXFICTADOM", "160073", "900,00", "400,00", "600,00")])   # muda: desvio −100
A3 = amostra([("160285", "339000", "XXFICTADOM", "160073", "900,00", "300,00", "600,00")])   # muda: desvio 0
RUIM = "titulo\r\nsem cabecalho\r\n"


def test_passada_base_alerta_e_ja_conferida():
    r = passada({"2026-12-01": A1})
    assert r["props"]["ETIQUETA_DIA"] == "2026-12-01" and r["enviados"] == [] and "é a base" in r["log"][0]
    r = passada({"2026-12-01": A1, "2026-12-02": A2}, props={"ETIQUETA_DIA": "2026-12-01"}, vezes=2)
    assert len(r["enviados"]) == 1 and "ALERTA" in r["enviados"][0]["assunto"]  # a 2ª passada não repete
    assert "já conferida" in r["log"][1] and r["props"]["ETIQUETA_DIA"] == "2026-12-02"


def test_passada_duas_entregas_entre_passadas_nao_perde_a_do_meio():
    r = passada({"2026-12-01": A1, "2026-12-02": A2, "2026-12-03": A3}, props={"ETIQUETA_DIA": "2026-12-01"})
    assert len(r["enviados"]) == 2 and r["props"]["ETIQUETA_DIA"] == "2026-12-03"


def test_passada_gmail_falha_no_segundo_par_refaz_so_ele():
    arq = {"2026-12-01": A1, "2026-12-02": A2, "2026-12-03": A3}
    r = passada(arq, props={"ETIQUETA_DIA": "2026-12-01"}, falhar_envio=2)
    assert r["props"]["ETIQUETA_DIA"] == "2026-12-02" and "ERRO" in r["log"][0]
    assert sum("ALERTA" in m["assunto"] for m in r["enviados"]) == 1  # e o e-mail de falha
    r2 = passada(arq, props=r["props"])
    assert [m["assunto"].count("ALERTA") for m in r2["enviados"]] == [1] and r2["props"]["ETIQUETA_DIA"] == "2026-12-03"


def test_passada_dia_ilegivel_ou_sem_csv_nao_trava_as_seguintes():
    """Achado 1 da rodada 2: um dia ruim no meio é pulado (com aviso); o seguinte é comparado com o último bom."""
    r = passada({"2026-12-01": A1, "2026-12-02": RUIM, "2026-12-03": A2}, props={"ETIQUETA_DIA": "2026-12-01"})
    assert r["props"]["ETIQUETA_DIA"] == "2026-12-03" and len(r["enviados"]) == 1
    assert "ATENÇÃO: entrega ilegível pulada (2026-12-02" in r["enviados"][0]["texto"]
    r = passada({"2026-12-01": A1, "2026-12-03": A1}, props={"ETIQUETA_DIA": "2026-12-01"},
                extras=["2026-12-02_credito_por_nc.zip"], vezes=2)
    assert r["props"]["ETIQUETA_DIA"] == "2026-12-03"
    assert [m["assunto"] for m in r["enviados"]] == ["[Painel GOF DF] AVISO – alerta da troca de etiqueta"]  # uma vez só
    # o último dia ilegível segura a conferência (tenta de novo) e avisa a falha
    r = passada({"2026-12-01": A1, "2026-12-02": RUIM}, props={"ETIQUETA_DIA": "2026-12-01"})
    assert r["props"]["ETIQUETA_DIA"] == "2026-12-01" and "FALHA" in r["enviados"][0]["assunto"]


def test_passada_base_perdida_avisa_por_email():
    """Achado 2 da rodada 2: a conferida por último saiu da pasta e só há uma entrega nova: aviso também por e-mail."""
    r = passada({"2026-12-03": A1}, props={"ETIQUETA_DIA": "2026-11-15"})
    assert r["props"]["ETIQUETA_DIA"] == "2026-12-03"
    assert len(r["enviados"]) == 1 and "saiu da pasta" in r["enviados"][0]["texto"]


def test_passada_sem_opcao_nao_faz_nada():
    r = subprocess.run(["node", "-e", "const {carregar}=require(process.argv[1]);const c=carregar(process.argv[2]);"
                        "process.stdout.write(JSON.stringify(c.ponteTGEtiquetaPassada_([], '2026-12-03 08:00')))",
                        str(RODAR), str(CONFIG_BAAPLOG)], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0 and json.loads(r.stdout) == ""
