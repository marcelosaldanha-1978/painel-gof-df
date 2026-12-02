"""CPF inteiro em JSON publicado fora da página (P-096 do GCALC, 02/12/2026): a máscara só troca 11 dígitos com DV de
CPF válido, em qualquer texto; o portão --json reprova qualquer CPF inteiro. CPF de EXEMPLO (fictícios, DV válido)."""
import json

import gof_config as cfg
import pytest
import verificar_saida as vs

MEI = {"itens": [{"fornecedor": "52.998.224 52998224725", "cnpj": "52998224000125", "codigo": "12345678901"}],
       "dados": {"PE 1/2026": {"resultados": {"5": [{"nomeRazaoSocialFornecedor": "FULANO FICTICIO 111.444.777-35"}]}}},
       "valor": 52998224725.0}  # valor em reais (float): número, não é texto nem CPF


def test_cpf_valido():
    assert cfg.cpf_valido("529.982.247-25") and cfg.cpf_valido("11144477735")
    assert not cfg.cpf_valido("12345678901") and not cfg.cpf_valido("11111111111") and not cfg.cpf_valido("123")


def test_mascara_json_so_troca_cpf_com_dv_valido():
    m = cfg.mascarar_cpf_json(MEI)
    assert m["itens"][0]["fornecedor"] == "52.998.224 ***.982.247-**"
    assert m["itens"][0]["cnpj"] == "52998224000125"          # CNPJ intacto
    assert m["itens"][0]["codigo"] == "12345678901"           # 11 dígitos sem DV de CPF: código, intacto
    assert m["dados"]["PE 1/2026"]["resultados"]["5"][0]["nomeRazaoSocialFornecedor"] == "FULANO FICTICIO ***.444.777-**"
    assert m["valor"] == 52998224725.0                        # número não é texto


def test_portao_json(tmp_path, capsys):
    ruim, bom = tmp_path / "ruim.json", tmp_path / "bom.json"
    ruim.write_text(json.dumps(MEI), encoding="utf-8")
    bom.write_text(json.dumps(cfg.mascarar_cpf_json(MEI)), encoding="utf-8")
    assert sorted(vs.cpf_inteiro_em_json(MEI)) == ["/dados/PE 1/2026/resultados/5[]/nomeRazaoSocialFornecedor",
                                                   "/itens[]/fornecedor"]
    assert vs.main(["--json", str(ruim)]) == 1
    assert vs.main(["--json", str(bom)]) == 0


def test_hash_nunca_e_tocado_e_hifen_entre_grupos_conta():
    """Auditoria às cegas (02/12): um sha256 pode conter 11 dígitos com DV válido por acaso; não é CPF e não muda.
    CPF com hífen entre os grupos (ddd-ddd-ddd-dd) também é mascarado e reprovado."""
    h = "a" * 20 + "52998224725" + "b" * 33                        # hex de 64 com um «CPF» dentro
    assert cfg.mascarar_cpf_dv(h) == h and not cfg.tem_cpf_inteiro(h)
    frase = "sha256 %s e CPF 529-982-247-25" % h
    assert cfg.mascarar_cpf_dv(frase) == "sha256 %s e CPF ***.982.247-**" % h
    assert vs.cpf_inteiro_em_json({"meta": {"sha256": h}}) == []
    assert vs.cpf_inteiro_em_json({"x": "529-982-247-25"}) == ["/x"]


def test_recalcular_so_com_a_variavel(monkeypatch):
    """Disparo manual «recalcular»: só com GOF_RECALCULAR=1."""
    monkeypatch.delenv("GOF_RECALCULAR", raising=False)
    assert not cfg.recalcular()
    monkeypatch.setenv("GOF_RECALCULAR", "1")
    assert cfg.recalcular()


def test_portao_da_pagina_conta_so_cpf_com_dv():
    """Favorecido liberado: código de 11 dígitos do texto da NE (DV inválido) passa; CPF com DV válido reprova."""
    import verificar_saida as vs
    assert not vs.cpf_na_pagina("<p>ITEM 123.456.789-00 DO CATALOGO</p>")
    assert vs.cpf_na_pagina("<p>PAGTO A 529.982.247-25</p>")
    assert vs.cpf_na_pagina("<p>MEI 52998224725</p>")  # fora do JSON embutido, também só dígitos
    assert not vs.cpf_na_pagina('<script type="application/json" id="dados">{"o": "52998224725"}</script>')
    assert vs.cpf_inteiro_em_json({"rp_por_ano": {"por_ne": [{"objeto": "COD 12345678900"}]}}) == []
    assert vs.cpf_inteiro_em_json({"rp_por_ano": {"por_ne": [{"objeto": "MEI 52998224725"}]}}) == ["/rp_por_ano/por_ne[]/objeto"]


@pytest.mark.parametrize("forma", ["529  982  247 25", "529/982/247/25", "529_982_247_25",
                                   "529−982−247−25", "529.982.247.-25", "529‑982‑247-25",
                                   "529.982.247 -25"])
def test_separadores_raros_sao_cpf(forma):
    """Lacunas (a) da auditoria de 02/12/2026: separadores raros entre os grupos também contam e são mascarados."""
    assert cfg.tem_cpf_inteiro("X " + forma + " Y")
    assert not cfg.tem_cpf_inteiro(cfg.mascarar_cpf_dv("X " + forma + " Y"))


def test_valor_em_reais_nao_e_cpf():
    """Vírgula antes dos 2 últimos dígitos é centavo: «R$ 529.982.247,25» fica como está."""
    assert not cfg.tem_cpf_inteiro("R$ 529.982.247,25")
    assert not cfg.tem_cpf_inteiro("US$ 529,982,247.25") and not cfg.tem_cpf_inteiro("529,982,247-25")
    assert cfg.mascarar_cpf_dv("R$ 529.982.247,25") == "R$ 529.982.247,25"


def test_cpf_colado_em_letras_hex_nao_se_esconde():
    """Lacuna (c): só a corrida hexadecimal de tamanho de hash fica protegida; CPF colado em letras a-f é examinado."""
    cola = "abcdef" + "52998224725" + "abcdefabcdefabcdefab"  # 37 caracteres hexadecimais: não é hash
    assert cfg.tem_cpf_inteiro(cola)
    h = "a" * 20 + "52998224725" + "b" * 33  # 64: tamanho de sha256, fica protegido e intacto
    assert not cfg.tem_cpf_inteiro(h) and cfg.mascarar_cpf_dv(h) == h


def test_imagem_embutida_fica_intacta():
    """Base64 de imagem (data:…;base64) nunca é examinado nem alterado."""
    img = "data:image/png;base64,AAAA529/982/247/25BBBB=="
    assert not cfg.tem_cpf_inteiro(img) and cfg.mascarar_cpf_dv(img) == img


def test_numero_e_chave_com_cpf():
    """Lacuna (b): número inteiro de 11 dígitos e chave de dicionário com CPF de DV válido também reprovam."""
    import verificar_saida as vs
    assert vs.cpf_inteiro_em_json({"x": 52998224725}) == ["/x"]
    assert vs.cpf_inteiro_em_json({"52998224725": 1}) == ["/(chave)"]
    assert vs.cpf_inteiro_em_json({"x": 12345678900, "v": 1234.5, "b": True}) == []
