"""P-019. Uma pasta do Drive simulada, nenhum anexo real ou acionador."""
import io
import json
import zipfile

import gof_google
import gof_ponte_tg as pt
import pytest

UGS = sorted(pt.UG_OMDS)


def lote(n, ano=2027):
    em = ["UG Executora\t\tNE CCor\tConta Contábil\t622920101\t522920101"]
    info = ["Ano Lançamento\tUG Executora\t\tModalidade\t\tNE\tChave\tDescrição\t23\tTotal"]
    regua = ["Item Informação,,15,19,23"]
    por_ug = dict.fromkeys(UGS, 0)
    for i in range(n):
        ug = UGS[i % len(UGS)]
        ne = f"{ug}00001{ano}NE{i + 1:06}"
        em.append(f"{ug}\tOM\t{ne}\t04/01/{ano}\t1,00\t1,00")
        info.append(f"{ano}\t{ug}\tOM\t06\t\t{ne}\t\t\t1,00\t1,00")
        por_ug[ug] += 1
    for ug, valor in por_ug.items():
        em.append(f"{ug}\tOM\tTotal\t\t{valor},00\t{valor},00")
        info.append(f"{ano}\t{ug}\tOM\t\t\t-9\t\t\t0,00\t0,00")
        regua.append(f'{ug},OM,0,0,"{valor},00"')
    info.append(f"Total\t\t\t\t\t\t\t\t{n},00\t{n},00")
    return {"emissao_sem_pessoa.tsv": em, "info_complementar.tsv": info, "regua_por_ug.csv": regua}


def rodar(monkeypatch, pasta, dados, ano=2027, entrega="2027-01-06"):
    monkeypatch.setattr(pt.cfg, "exercicio", lambda: ano)
    monkeypatch.setattr(pt.cfg, "dados_pessoais", lambda: {"favorecido": False})
    monkeypatch.setattr(gof_google, "token", lambda: "")
    arquivos = {entrega + "_" + k: k for k in dados}
    monkeypatch.setattr(pt, "listar_pasta", lambda t, **kwargs: arquivos)
    monkeypatch.setattr(pt, "_get", lambda u, t: "\n".join(dados[u.split("/")[-1].split("?")[0]]).encode())
    return pt.main(["--saida", str(pasta / "execucao")])


@pytest.mark.parametrize("n", [0, 1, 99, 100, 101])
def test_par_confirmado_e_controles_de_inicio_de_ano(n, tmp_path, monkeypatch):
    dados = lote(n)
    assert rodar(monkeypatch, tmp_path, dados) == 0
    doc = json.loads((tmp_path / "execucao/ultimo.json").read_text(encoding="utf-8"))
    assert doc["total_item23"] == n and len(doc["ne"]) == n
    assert len(doc["origem"]) == 3
    liq = json.loads((tmp_path / "liquidacao/ultimo.json").read_text(encoding="utf-8"))
    assert liq["total"]["a_liquidar"] == n


@pytest.mark.parametrize("caso", [
    "vazio", "dois vazios", "ano", "piso", "controle ausente", "uma UG a menos", "outra entrega",
    "regua inválida", "saldo na régua", "sem total", "total não nulo", "sem marcador", "regua repetida",
    "106", "outra", "centavo", "duas NE", "coluna inválida", "UG trocada", "5229", "futuro", "não finito",
])
def test_recusa_preserva_os_dois_arquivos(caso, tmp_path, monkeypatch):
    n = 2 if caso in {"duas NE", "106", "outra", "centavo", "coluna inválida", "UG trocada",
                      "5229", "futuro", "não finito", "piso"} else 0
    dados = lote(n)
    em, info, reg = dados.values()
    if caso == "vazio":
        em.clear()
    elif caso == "dois vazios":
        em.clear()
        info.clear()
    elif caso == "ano":
        dados = lote(0, 2026)
    elif caso == "piso":
        reg[-1] = reg[-1].replace("0,00", "1,00")
    elif caso == "controle ausente":
        del dados["regua_por_ug.csv"]
    elif caso == "uma UG a menos":
        reg.pop()
    elif caso == "outra entrega":
        dados["antiga_regua_por_ug.csv"] = dados.pop("regua_por_ug.csv")
    elif caso == "regua inválida":
        reg[1] = reg[1].replace("0,00", "")
    elif caso == "saldo na régua":
        reg[1] = reg[1].replace("0,00", "0,01")
    elif caso == "sem total":
        info.pop()
    elif caso == "total não nulo":
        em[-1] = em[-1].replace("0,00", "0,01")
    elif caso == "sem marcador":
        info.pop(1)
    elif caso == "regua repetida":
        reg.append(reg[1])
    elif caso in {"106", "outra", "coluna inválida"}:
        em[0] = em[0].replace("622920101", {"106": "622920106", "outra": "622920109", "coluna inválida": "X"}[caso])
    elif caso == "centavo":
        info[1] = info[1].replace("1,00", "1,01")
    elif caso == "duas NE":  # o total final se conserva
        info[1] = info[1].replace("1,00", "1,01")
        info[2] = info[2].replace("1,00", "0,99")
    elif caso == "UG trocada":
        em[1] = em[1].replace(UGS[0], UGS[1], 1)
    elif caso == "5229":
        em[1] = em[1][:-1] + "1"
    elif caso == "futuro":
        em[1] = em[1].replace("04/01", "07/01")
    elif caso == "não finito":
        em[1] = em[1].replace("1,00", "NaN")
    for nome in ("execucao", "liquidacao"):
        (tmp_path / nome).mkdir()
        (tmp_path / nome / "ultimo.json").write_bytes(b'{"data_execucao":"2026-12-31"}')
    assert rodar(monkeypatch, tmp_path, dados) == 2
    assert len(list(tmp_path.rglob("*.json"))) == 2
    for arquivo in tmp_path.rglob("*.json"):
        assert arquivo.read_bytes() == b'{"data_execucao":"2026-12-31"}'


def test_entrega_de_janeiro_nao_promove_dezembro_como_ano_novo(monkeypatch, tmp_path):
    dados = lote(1, 2026)
    assert rodar(monkeypatch, tmp_path, dados, entrega="2027-01-01") == 2
    assert rodar(monkeypatch, tmp_path, dados, ano=2026, entrega="2027-01-01") == 0
    assert (tmp_path / "execucao/2026-12-31/extrato.json").is_file()
    assert rodar(monkeypatch, tmp_path, dados) == 2
    assert json.loads((tmp_path / "execucao/ultimo.json").read_bytes())["data_execucao"] == "2026-12-31"


@pytest.mark.parametrize("caso", ["certo", "omitida", "duplicada", "documento", "negativo"])
def test_conferencia_por_conta_mesmo_quando_o_liquido_fecha(caso, tmp_path, monkeypatch):
    dados = lote(1)
    em = dados["emissao_sem_pessoa.tsv"]
    em[0] += "\t622920104"
    for i in range(1, len(em)):
        em[i] += "\t0,00"
    em[2] = f"{UGS[0]}\tOM\tTotal\t\t0,00\t1,00\t1,00"
    movimento = f"{UGS[0]}\tOM\t{UGS[0]}000012027NE000001\tNAO SE APLICA\t(1,00)\t\t1,00"
    if caso == "documento":
        movimento = movimento.replace("NE", "XX")
    if caso == "negativo":
        movimento = movimento.replace("1,00", "2,00")
        em[2] = f"{UGS[0]}\tOM\tTotal\t\t(1,00)\t1,00\t2,00"
    if caso != "omitida":
        em.insert(2, movimento)
    if caso == "duplicada":
        em.insert(2, movimento)
    assert rodar(monkeypatch, tmp_path, dados) == (0 if caso == "certo" else 2)


@pytest.mark.parametrize("caso", ["ano", "cabecalho", "valor", "regua", "ug", "coluna"])
def test_cem_notas_tambem_exigem_controles(caso, tmp_path, monkeypatch):
    dados = lote(100)
    em, info, reg = dados.values()
    if caso == "ano":
        info[1] = info[1].replace("2027", "20X7", 1)
    elif caso == "cabecalho":
        em.insert(1, em[0])
    elif caso == "valor":
        info[-1] = info[-1][:-1] + "1"
    elif caso == "regua":
        reg[1] = reg[1].replace("17,00", "0,00")
    elif caso == "ug":
        info[1] = info[1].replace(UGS[0], "999999", 1)
    elif caso == "coluna":
        info[0] = info[0].replace("23", "24")
    assert rodar(monkeypatch, tmp_path, dados) == 2


def test_regua_compactada_so_com_um_csv():
    arq = io.BytesIO()
    with zipfile.ZipFile(arq, "w") as z:
        z.writestr("r1.csv", b"r1")
    assert pt._csv_regua("r.zip", arq.getvalue()) == b"r1"
    with zipfile.ZipFile(arq, "a") as z:
        z.writestr("outro.csv", b"r2")
    with pytest.raises(ValueError, match="compactada"):
        pt._csv_regua("r.zip", arq.getvalue())


@pytest.mark.parametrize("caso", ["falso cabeçalho", "valor sem nota", "régua sem ordem", "total da régua"])
def test_linhas_ocultas_ou_fora_de_ordem(caso, tmp_path, monkeypatch):
    dados = lote(0)
    em, _, reg = dados.values()
    if caso == "falso cabeçalho":
        em.insert(0, "\t\t\t\t522920101\t622920101")
    elif caso == "valor sem nota":
        em.insert(1, "\t\t\t\t99,00\t99,00")
    elif caso == "régua sem ordem":
        reg.append(reg.pop(0))
    elif caso == "total da régua":
        reg.append('Total,,,,"0,01"')
    assert rodar(monkeypatch, tmp_path, dados) == 2


@pytest.mark.parametrize("dia,codigo", [("2026-12-15", 0), ("2027-01-06", 2)])
def test_duplicata_invalida_apenas_a_entrega_escolhida(monkeypatch, tmp_path, dia, codigo):
    dados = lote(1)
    arquivos = [{"id": k, "name": "2027-01-06_" + k} for k in dados]
    arquivos.extend([{"id": "x", "name": dia + "_emissao_sem_pessoa.tsv"}] * 2)

    def get(url, tok):
        if "alt=media" in url:
            return "\n".join(dados[url.split("/")[-1].split("?")[0]]).encode()
        if "name+%3D" in url:
            return b'{"files":[{"id":"pasta"}]}'
        return json.dumps({"files": arquivos}).encode()

    monkeypatch.setattr(pt.cfg, "exercicio", lambda: 2027)
    monkeypatch.setattr(pt.cfg, "dados_pessoais", lambda: {"favorecido": False})
    monkeypatch.setattr(gof_google, "token", lambda: "")
    monkeypatch.setattr(pt, "_get", get)
    assert len(pt.listar_pasta("")) >= 3
    assert pt.main(["--saida", str(tmp_path / "execucao")]) == codigo
    assert (tmp_path / "execucao/ultimo.json").exists() == (codigo == 0)


@pytest.mark.parametrize("cenario", ["sem movimento na conta", "conta com valor", "zerado sem prova"])
def test_conta_em_branco_no_fechamento(cenario, tmp_path, monkeypatch):
    dados = lote(0 if cenario == "zerado sem prova" else 1)
    em = dados["emissao_sem_pessoa.tsv"]
    em[0] += "\t622920107"
    for i in range(1, len(em)):
        em[i] += "\t0,00" if em[i].split("\t")[2] == "Total" else "\t"
    if cenario == "sem movimento na conta":
        em[2] = em[2].removesuffix("0,00")
    elif cenario == "conta com valor":
        em[2] = em[2].replace("1,00", "", 1)
    else:
        em[1] = em[1].removesuffix("0,00")
    assert rodar(monkeypatch, tmp_path, dados) == (0 if cenario == "sem movimento na conta" else 2)


def test_ne_sem_nenhum_valor_nao_comprova_zero(tmp_path, monkeypatch):
    dados = lote(0)
    em, info, _ = dados.values()
    ug = UGS[0]
    ne = ug + "000012027NE000001"
    em[1] = f"{ug}\tOM\tTotal\t\t\t"
    em.insert(1, f"{ug}\tOM\t{ne}\t04/01/2027\t\t")
    info.insert(1, f"2027\t{ug}\tOM\t06\t\t{ne}\t\t\t0,00\t0,00")
    assert rodar(monkeypatch, tmp_path, dados) == 2
    assert not (tmp_path / "execucao/ultimo.json").exists()


@pytest.mark.parametrize(("conta", "itens"), [
    ("101", [1, 0, 0, 0, 0]), ("102", [1, 0, 0, 0, 0]), ("103", [0, 1, 1, 0, 0]),
    ("104", [0, 1, 0, 0, 1]), ("105", [0, 0, 0, 1, 0]), ("107", [0, 1, 1, 0, 0]),
])
def test_regua_confronta_a_classificacao_mesmo_com_23_igual(conta, itens, tmp_path, monkeypatch):
    dados = lote(1)
    em, _, reg = dados.values()
    em[0] = em[0].replace("622920101", "622920" + conta)
    reg[0] += ",24,25,26,27,28"
    for i in range(1, len(reg)):
        reg[i] += "," + ",".join(map(str, itens if i == 1 else [0] * 5))
    assert rodar(monkeypatch, tmp_path, dados) == 0
    arquivo = tmp_path / "liquidacao/ultimo.json"
    original = arquivo.read_bytes()
    em[0] = em[0].replace("622920" + conta, "622920104" if conta != "104" else "622920101")
    monkeypatch.setattr(pt.cfg, "recalcular", lambda: True)
    assert rodar(monkeypatch, tmp_path, dados) == 2
    assert arquivo.read_bytes() == original


@pytest.mark.parametrize("codigo", ["24", "25", "26", "27", "28", "24,24"])
def test_regua_rejeita_um_centavo_ou_controle_duplicado(codigo, tmp_path, monkeypatch):
    dados = lote(1)
    reg = dados["regua_por_ug.csv"]
    reg[0] += "," + codigo
    for i in range(1, len(reg)):
        if codigo == "24,24":
            reg[i] += ",1,1" if i == 1 else ",0,0"
        else:
            reg[i] += ',"0,01"' if i == 2 else (",1" if i == 1 and codigo == "24" else ",0")
    assert rodar(monkeypatch, tmp_path, dados) == 2
    assert not list(tmp_path.rglob("*.json"))
