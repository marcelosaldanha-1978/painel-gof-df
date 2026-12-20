"""Descoberta de registros que não estavam em uma lista revisada."""
import unittest

from descoberta_csv_df import identificar

UG = "160285"
HOJE = "2026-12-20"


def csv():
    return {"Número Contrato": "00672/2026", "Fornecedor": "12.345.678/0001-99 - Teste",
            "Vig. Início": "19/12/2026", "Vig. Fim": "19/12/2027", "Valor Global": "R$ 50.000,00",
            "Unidade Gestora Origem do Contrato": "160285 - AGR", "Processo": "00000.000001/2026-99",
            "Objeto": "Serviços especiais de manutenção de ar condicionado",
            "Tipo": "Contrato", "Situação": "Ativo", "Receita / Despesa": "Despesa"}


def pncp():
    return {"numeroContratoEmpenho": "00672", "anoContrato": 2026, "unidadeOrgao": {"codigoUnidade": UG},
            "numeroControlePNCP": "00000000000000-2-000001/2026", "niFornecedor": "12345678000199",
            "processo": "00000.000001/2026-99", "dataVigenciaInicio": "2026-12-19",
            "dataVigenciaFim": "2027-12-19", "valorGlobal": 50000}


class Descoberta(unittest.TestCase):
    def test_novo_desconhecido_casa_em_duas_fontes(self):
        e, p = identificar(UG, [csv()], [pncp()], [], HOJE)
        self.assertEqual(e[(UG, "672/2026")]["centavos"], 5000000)
        self.assertFalse(p)

    def test_cnpj_ou_processo_divergente_preserva_pendencia(self):
        for campo, valor in [("niFornecedor", "00000000000000"), ("processo", "1")]:
            r = pncp()
            r[campo] = valor
            e, p = identificar(UG, [csv()], [r], [], HOJE)
            self.assertFalse(e)
            self.assertEqual(p["672/2026"], "csv_e_pncp_divergem")

    def test_mudanca_de_fornecedor_nao_elimina_sobreposicao_mesmo_servico(self):
        antigo = {"numero": "00001/2022", "objeto": "Manutenção de refrigeração",
                  "documento": "99888777000166", "vigencia_inicio": "2025-01-01", "vigencia_fim": "2027-01-03"}
        e, p = identificar(UG, [csv()], [pncp()], [antigo], HOJE)
        self.assertFalse(e)
        self.assertEqual(p["672/2026"], "possivel_sobreposicao_com_base")

    def test_origem_167_sem_homologacao_nao_entra_por_alias(self):
        r = csv()
        r["Unidade Gestora Origem do Contrato"] = "167285 - AGR"
        e, p = identificar(UG, [r], [pncp()], [], HOJE)
        self.assertFalse(e)
        self.assertEqual(p["672/2026"], "identidade_ou_origem_nao_homologada")

    def test_fonte_oficial_duplicada_nao_escolhe_registro(self):
        e, p = identificar(UG, [csv()], [pncp(), pncp()], [], HOJE)
        self.assertFalse(e)
        self.assertEqual(p["672/2026"], "sem_registro_pncp_unico_no_recorte")

    def test_mesmo_fornecedor_com_vigencia_anterior_encerrada_nao_e_sobreposicao(self):
        b = {"numero": "1/2020", "documento": "12345678000199", "vigencia_fim": "2026-12-18"}
        e, p = identificar(UG, [csv()], [pncp()], [b], HOJE)
        self.assertTrue(e)
        self.assertFalse(p)
