"""Cenários da contingência antes de consultar o portal real."""
import unittest

from contingencia_df_previa import montar
from prova_csv_contratos_df import parse_export

HOJE = "2026-12-20"


def base():
    c = {"id_api": 7, "numero": "00002/2022", "documento": "43.776.517/0001-80",
         "vigencia_inicio": "2022-01-05", "vigencia_fim": "2027-01-04", "valor_global_teto": 328191.56}
    o = {"ug": "160529", "contratos": [c], "quantidade": 1, "teto_total": 328191.56,
         "vencem_90": 1, "vencem_180": 1, "vencem_365": 1}
    return {"data_coleta": "2026-12-09", "por_omds": [o]}


def row(n="00040/2026", fim="26/11/2027", valor="R$ 789.676,56"):
    return {"Unidade da Prestação do Serviço": "160529 - AGSP", "Número Contrato": n,
            "Fornecedor": "43.776.517/0001-80 - Fornecedor fictício",
            "Vig. Início": "26/11/2026", "Vig. Fim": fim, "Valor Global": valor}


def evidencia(dec="incluir"):
    return {("160529", "40/2026"): {"numero": "00040/2026", "cnpj": "43776517000180",
                                    "inicio": "2026-11-26",
                                    "fim": None if dec == "indeterminado" else "2027-11-26",
                                    "centavos": 100 if dec == "indeterminado" else 78967656,
                                    "id_pncp": "TESTE-1", "tratamento": dec, "rotulo_publico": "Fictício"}}


def roda(rows, evid=None, total=None):
    return montar(base(), {"160529": rows}, {"160529": {"situacao": "csv_integro_no_recorte",
                                                         "linhas": len(rows) if total is None else total}},
                  evid or {}, HOJE, "http_404_simulado")


class Prova(unittest.TestCase):
    def test_novo_validado_entra_e_ausente_permanece(self):
        s = roda([row()], evidencia())
        o = s["por_omds"][0]
        self.assertEqual(o["quantidade"], 2)
        self.assertEqual(o["teto_total"], 1117868.12)
        self.assertEqual(o["contratos"][0]["id_api"], 7)
        self.assertEqual(o["confirmacao_csv"]["pendencias"][0]["motivo"], "ausente")

    def test_csv_truncado_nao_substitui_base(self):
        s = roda([row()], evidencia(), total=2)
        o = s["por_omds"][0]
        self.assertEqual(o["contratos"], base()["por_omds"][0]["contratos"])
        self.assertEqual(o["confirmacao_csv"]["situacao"], "base_preservada")

    def test_sobreposicao_sabesp_nao_soma_nem_apaga(self):
        s = roda([row()], evidencia("sobreposicao"))
        o = s["por_omds"][0]
        self.assertEqual(o["teto_total"], 328191.56)
        self.assertEqual(len(o["contratos"]), 1)
        self.assertIn({"contrato": "00040/2026", "motivo": "sobreposicao_sabesp"}, o["confirmacao_csv"]["pendencias"])

    def test_duplicado_nao_entra(self):
        self.assertEqual(roda([row(), row()], evidencia())["contingencia_previa"]["adicoes"], 0)

    def test_indeterminado_sem_alerta_e_sem_somar_um_real(self):
        s = roda([row(fim="Indeterminado", valor="R$ 1,00")], evidencia("indeterminado"))
        o = s["por_omds"][0]
        self.assertEqual(o["quantidade"], 2)
        self.assertEqual(o["teto_total"], 328191.56)
        self.assertIsNone(o["contratos"][1]["dias_para_vencer"])
        self.assertEqual(o["contratos"][1]["valor_global_declarado"], 1)
        self.assertEqual(o["vencem_90"], 1)

    def test_divergencia_de_valor_nao_sobrescreve(self):
        r = row(n="00002/2022", fim="04/01/2027", valor="R$ 1,00")
        r["Vig. Início"] = "05/01/2022"
        o = roda([r])["por_omds"][0]
        self.assertEqual(o["contratos"][0]["valor_global_teto"], 328191.56)
        self.assertIn("valor_global", o["contratos"][0]["contingencia"]["campos_preservados"])

    def test_csv_de_outra_unidade_rejeitado(self):
        h = "Unidade da Prestação do Serviço,Número Contrato,Fornecedor,Vig. Início,Vig. Fim,Valor Global\n"
        l = '160336 - DF,01/2026,EMPRESA,01/01/2026,01/01/2027,"R$ 30,00"\n'
        with self.assertRaisesRegex(ValueError, "UG diferente"):
            parse_export(h + l, "160529", 1)


if __name__ == "__main__":
    unittest.main()
