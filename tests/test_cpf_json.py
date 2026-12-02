"""CPF inteiro em JSON publicado fora da página (P-096 do GCALC, 02/12/2026): a máscara só troca 11 dígitos com DV de
CPF válido, em qualquer texto; o portão --json reprova qualquer CPF inteiro. CPF de EXEMPLO (fictícios, DV válido)."""
import json

import gof_config as cfg
import verificar_saida as vs

MEI = {"itens": [{"fornecedor": "52.998.224 52998224725", "cnpj": "52998224000125", "codigo": "12345678901"}],
       "dados": {"PE 1/2026": {"resultados": {"5": [{"nomeRazaoSocialFornecedor": "FULANO FICTICIO 111.444.777-35"}]}}},
       "valor": 52998224725}


def test_cpf_valido():
    assert cfg.cpf_valido("529.982.247-25") and cfg.cpf_valido("11144477735")
    assert not cfg.cpf_valido("12345678901") and not cfg.cpf_valido("11111111111") and not cfg.cpf_valido("123")


def test_mascara_json_so_troca_cpf_com_dv_valido():
    m = cfg.mascarar_cpf_json(MEI)
    assert m["itens"][0]["fornecedor"] == "52.998.224 ***.982.247-**"
    assert m["itens"][0]["cnpj"] == "52998224000125"          # CNPJ intacto
    assert m["itens"][0]["codigo"] == "12345678901"           # 11 dígitos sem DV de CPF: código, intacto
    assert m["dados"]["PE 1/2026"]["resultados"]["5"][0]["nomeRazaoSocialFornecedor"] == "FULANO FICTICIO ***.444.777-**"
    assert m["valor"] == 52998224725                          # número não é texto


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
    assert not vs.cpf_pontuado_com_dv("ITEM 123.456.789-00 DO CATALOGO")
    assert vs.cpf_pontuado_com_dv("PAGTO A 529.982.247-25")
    assert vs.cpf_inteiro_em_json({"rp_por_ano": {"por_ne": [{"objeto": "COD 12345678900"}]}}) == []
    assert vs.cpf_inteiro_em_json({"rp_por_ano": {"por_ne": [{"objeto": "MEI 52998224725"}]}}) == ["/rp_por_ano/por_ne[]/objeto"]
