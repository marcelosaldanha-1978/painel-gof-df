"""Prova isolada de exportação pública: nunca grava contratos nem publica."""
import csv
import io
import json
import re
import sys
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = "https://contratos.comprasnet.gov.br/transparencia/contratos"
EXPECTED = ("160336", "167336", "160285", "167285", "160529", "167529")
COLUMNS = {"Unidade da Prestação do Serviço", "Número Contrato", "Fornecedor",
           "Vig. Início", "Vig. Fim", "Valor Global"}
BASE = Path(__file__).resolve().parent.parent / "dados/contratos/contratos.json"
MAX_ROWS = 2000


def num(text):
    return re.sub(r"^0+(?=\d)", "", re.sub(r"\s+", "", text)).upper()


def parse_export(payload, ug, total):
    reader = csv.DictReader(io.StringIO(payload, newline=""), strict=True)
    if not COLUMNS.issubset(reader.fieldnames or ()):
        raise ValueError("colunas obrigatórias ausentes")
    rows = list(reader)
    if len(rows) != total:
        raise ValueError(f"CSV incompleto: {len(rows)} de {total}")
    keys = set()
    ambiguos = 0
    sem_fim = 0
    for row in rows:
        if not row[COLUMNS_UNIT].strip().startswith(ug + " -"):
            raise ValueError("CSV contém UG diferente do filtro")
        key = num(row["Número Contrato"])
        if not key or not row["Fornecedor"].strip() or not row["Vig. Início"].strip():
            raise ValueError("campo básico obrigatório vazio")
        datetime.strptime(row["Vig. Início"].strip(), "%d/%m/%Y")
        if row["Vig. Fim"].strip().casefold() in {"", "indeterminado"}:
            sem_fim += 1
        else:
            datetime.strptime(row["Vig. Fim"].strip(), "%d/%m/%Y")
        if not re.fullmatch(r"(?:R\$\s*)?\d[\d.]*,\d{2}", row["Valor Global"].strip()):
            raise ValueError("valor global em formato inesperado")
        ambiguos += key in keys
        keys.add(key)
    return keys, ambiguos, sem_fim


COLUMNS_UNIT = "Unidade da Prestação do Serviço"

JS_STATE = """(arg) => {
  const info = document.querySelector('#crudTable_info');
  if (!info) return false;
  const m = (info.textContent || '').match(/de\\s+([\\d.,]+)\\s+registros/);
  if (!m) return false;
  const total = Number(m[1].replace(/[.,]/g, ''));
  const rs = Array.from(document.querySelectorAll('#crudTable tbody tr'));
  const rows = rs.filter(r => r.cells.length > 1);
  if (total === 0 && rs.some(r => /nenhum registro/i.test(r.innerText))) return {total};
  if (total > 0 && rows.length && rows.every(r => (r.cells[1].innerText || '').trim().startsWith(arg.ug + ' -'))
      && (!arg.all || rows.length === total)) return {total};
  return false;
}"""


CAMPOS_IDENTIDADE = ("Unidade Gestora Origem do Contrato", "Processo", "Objeto", "Tipo", "Situação", "Receita / Despesa")


def ampliar_colunas(page):
    page.get_by_role("button", name="Visibilidade da coluna").click(timeout=8000)
    for nome in CAMPOS_IDENTIDADE:
        link = page.get_by_role("menu").get_by_role("link", name=nome, exact=True)
        if not link.is_visible():
            page.get_by_role("button", name="Visibilidade da coluna").click(timeout=8000)
        link.click(timeout=8000)
    page.locator("#crudTable thead").get_by_text("Unidade Gestora Origem do Contrato", exact=True).first.wait_for(timeout=8000)
    if page.get_by_role("menu").is_visible():
        page.get_by_role("button", name="Visibilidade da coluna").click(timeout=8000)


def exportar(page, ug, base_keys, captura=None, identidade_ampliada=False):
    # Página nova por UG: uma resposta vazia jamais reaproveita o filtro anterior.
    page.goto(URL, wait_until="domcontentloaded", timeout=25000)
    page.locator("#crudTable_info").wait_for(timeout=20000)
    page.wait_for_function("""() => [...document.querySelectorAll('#crudTable tbody tr')]
       .some(r => r.cells.length > 1)""", timeout=25000)
    page.get_by_role("button", name=COLUMNS_UNIT, exact=True).click(timeout=10000)
    field = page.locator("#text-filter-unidade")
    field.fill(ug)
    if field.input_value() != ug:
        raise ValueError("filtro incorreto")
    field.press("Enter")
    state = page.wait_for_function(JS_STATE, arg={"ug": ug, "all": False}, timeout=22000).json_value()
    total = state["total"]
    if not total:
        return {"ug": ug, "situacao": "sem_registros_na_consulta_por_prestadora",
                "linhas": 0, "referencia": len(base_keys), "homologado": False}
    if total > MAX_ROWS:
        raise ValueError(f"total acima do limite de segurança: {total}")
    if total > 25:
        page.get_by_role("combobox", name="registros por página").select_option(label="100" if total <= 100 else "Todos")
    final = page.wait_for_function(JS_STATE, arg={"ug": ug, "all": True}, timeout=22000).json_value()
    if final["total"] != total:
        raise ValueError("total mudou antes da exportação")
    if identidade_ampliada:
        ampliar_colunas(page)
        final = page.wait_for_function(JS_STATE, arg={"ug": ug, "all": True}, timeout=18000).json_value()
        if final["total"] != total:
            raise ValueError("total mudou ao habilitar identificação")
    with page.expect_download(timeout=12000) as d:
        page.get_by_role("button", name="CSV", exact=True).click(timeout=8000)
    payload = Path(d.value.path()).read_text(encoding="utf-8-sig")
    keys, ambiguos, sem_fim = parse_export(payload, ug, total)
    if captura is not None:
        captura[ug] = list(csv.DictReader(io.StringIO(payload, newline=""), strict=True))
    ausentes = len(base_keys - keys)
    return {"ug": ug, "situacao": "csv_integro_no_recorte", "linhas": total,
            "referencia": len(base_keys), "da_referencia_encontrados": len(base_keys & keys),
            "ausentes_nao_baixar": ausentes, "chaves_repetidas_revisar": ambiguos,
            "fim_indeterminado_revisar": sem_fim, "homologado": False}


def main():
    snap = json.loads(BASE.read_text(encoding="utf-8"))
    base = {str(o["ug"]): {num(x["numero"] or "") for x in o["contratos"]} for o in snap["por_omds"]}
    res = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for ug in EXPECTED:
            ctx = browser.new_context(accept_downloads=True, locale="pt-BR")
            try:
                one = exportar(ctx.new_page(), ug, base.get(ug, set()))
            except Exception as e:
                # Não despejar HTML, registros, fornecedor ou identificadores no log.
                one = {"ug": ug, "situacao": "falha_de_coleta_ou_validacao",
                       "tipo_erro": type(e).__name__, "homologado": False}
                if isinstance(e, ValueError):
                    one["motivo"] = str(e)
            finally:
                ctx.close()
            res.append(one)
            print(json.dumps(one, ensure_ascii=False), flush=True)
        browser.close()
    ok = sum(x["situacao"] == "csv_integro_no_recorte" for x in res)
    print(f"Resultado: {ok}/{len(EXPECTED)} UGs com CSV íntegro no recorte. Nenhuma gravação ou publicação.")
    return 0 if all(any(x["ug"] == ug and x["situacao"] == "csv_integro_no_recorte" for x in res)
                    for ug in EXPECTED if ug.startswith("160")) else 2


if __name__ == "__main__":
    sys.exit(main())
