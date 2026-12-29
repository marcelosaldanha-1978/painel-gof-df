# -*- coding: utf-8 -*-
"""
gof_ponte_tg.py (v1.0, 23nov2026) — PONTE DO TG: alimenta o B1 todo dia útil, sem PC, a partir das ASSINATURAS.

Cadeia: assinaturas do TG (e-mail do SERPRO, ~03h) -> Apps Script «Ponte TG DF» (de hora em hora, 05h–13h) grava, numa pasta
PRIVADA do Drive compartilhada só com a conta de serviço de leitura, dois CSV UTF-8 com tabulação, SEM favorecido:
    <pasta do config>/<AAAA-MM-DD>_emissao_sem_pessoa.tsv   (UG, nome da UG, NE, dia e as contas 5229201xx/6229201xx, pelo código)
    <pasta do config>/<AAAA-MM-DD>_info_complementar.tsv     (ano, UG, nome, mod. cód., mod. nome, NE, chave, descrição, item 23, total)
(<AAAA-MM-DD> = dia da ENTREGA do e-mail; os dados vão até o dia útil anterior.)
Este script (passo da montagem) lê o par mais recente, agrega por NE (a assinatura traz várias linhas por NE: a do dia de
emissão e as «NAO SE APLICA» de movimentos posteriores), confere líquido 6229201xx = item 23 ao centavo e gera o extrato
com `gof_extrato_tg.gerar` (mesma regra do extrato manual). Só escreve se o par for MAIS NOVO que o extrato vigente.
Falha (sem par, conferência divergente, Drive fora) -> código 2 e nenhuma escrita: a montagem segue com o extrato anterior.
"""
import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import math
import re
import sys
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gof_config as cfg  # noqa: E402
import gof_extrato_tg as ext  # noqa: E402

PASTA = cfg.PASTA_PONTE_PADRAO  # nome histórico; o vigente vem de cfg.pasta_ponte()
RE_NE = re.compile(r"^\d{6}\d{5}\d{4}NE\d{6}$")
RE_ARQ = re.compile(r"^(\d{4}-\d{2}-\d{2})_(emissao_sem_pessoa|info_complementar)\.tsv$")
ARQ_FAVORECIDO = "%s_favorecido_por_ne.tsv"  # só na OM que mostra favorecido (dados_pessoais do config; ponte da DF v0.4)
RE_DIA = re.compile(r"^\d{2}/\d{2}/\d{4}$")
num = ext.num


def _tsv(texto):
    return list(csv.reader(io.StringIO(texto.lstrip("﻿")), delimiter="\t"))


RE_CONTA = re.compile(r"^[56]229201\d{2}$")
# Contas 6229201xx por papel (P-019). As «inscritas em restos a pagar» (105, 106, 107) só aparecem nos lançamentos de
# encerramento do exercício; o TG só traz coluna de conta com valor, por isso a leitura é pelo CÓDIGO do cabeçalho.
CONTAS_A_LIQUIDAR = ("622920101", "622920102", "622920105", "622920106")
CONTAS_LIQUIDADO_A_PAGAR = ("622920103", "622920107")
CONTAS_PAGO = ("622920104",)
_CONTAS_6229 = CONTAS_A_LIQUIDAR + CONTAS_LIQUIDADO_A_PAGAR + CONTAS_PAGO
# Identidade medida NE a NE (GOF-BaApLog LOG-177; PAINEL GOF DF LOG-076, também depois do encerramento): emissão + reforço
# − anulação (522920101 + 102 + 104, a 104 já vem negativa) = soma das 6229201xx. Só se confere quando o cabeçalho traz
# apenas essas três contas 5229201xx; com outra conta 5229201xx no arquivo, a conferência não se aplica.
CONTAS_5229_DA_IDENTIDADE = ("522920101", "522920102", "522920104")


def _cabecalho_contas(linhas):
    """-> {código da conta: índice da coluna}, da primeira linha que traz códigos 5229201xx/6229201xx."""
    for r in linhas:
        if len(r) > 2 and RE_NE.match(r[2].strip()):
            return {}  # o cabeçalho vem antes da primeira linha de NE; célula de dado nunca vira cabeçalho
        col = {}
        for i, c in enumerate(r):
            c = c.strip()
            if i >= 4 and RE_CONTA.match(c):  # as 4 primeiras colunas são UG, nome, NE e dia
                if c in col:
                    raise ValueError("conta repetida no cabeçalho da Emissão: %s" % c)
                col[c] = i
        if col:
            if len(col) != len(r) - 4:
                raise ValueError("Emissão com coluna sem código contábil válido")
            return col
    return {}


def agregar_emissao(texto):
    """TSV sem pessoa (UG, nome UG, NE, dia e uma coluna por conta 5229201xx/6229201xx) -> {NE: linha}.
    As contas são lidas pelo CÓDIGO no cabeçalho, em qualquer ordem e quantidade (P-019): conta ausente vale zero.
    `liq` soma TODAS as 6229201xx (é o que fecha com o item 23); conta 6229201xx sem papel conhecido fica em `outras`."""
    linhas = _tsv(texto)
    col = _cabecalho_contas(linhas)
    if not col:
        if any(len(r) > 2 and RE_NE.match(r[2].strip()) for r in linhas):
            raise ValueError("Emissão sem cabeçalho de contas (5229201xx/6229201xx)")
        return {}
    if not any(c.startswith("6229201") for c in col):
        raise ValueError("Emissão sem nenhuma conta 6229201xx no cabeçalho")
    chaves_c = tuple("c" + c[-3:] for c in _CONTAS_6229)
    contas_5229 = {c for c in col if c.startswith("5229201")}
    largura = max(col.values()) + 1
    out = {}
    for r in linhas:
        if len(r) < 3 or not RE_NE.match(r[2].strip()):
            continue
        if len(r) < largura:
            raise ValueError("linha de NE mais curta que o cabeçalho das contas: %s" % r[2].strip())
        if len(r) != largura:
            raise ValueError("linha de NE mais longa que o cabeçalho das contas")
        ne, ug = r[2].strip(), r[0].strip()
        v = out.get(ne)
        if v is None:
            v = out[ne] = {"ne": ne, "ug": ug, "dia": "", "e101": 0.0, "e102": 0.0, "e104": 0.0, "liq": 0.0, "outras": {},
                           "confere_5229": None}
            v.update(dict.fromkeys(chaves_c, 0.0))
        if v["ug"] != ug:
            raise ValueError("NE com duas UG: %s" % ne)
        dia = r[3].strip()
        if RE_DIA.match(dia):
            if v["dia"] and v["dia"] != dia:
                raise ValueError("NE com dois dias de emissão: %s" % ne)
            v["dia"] = dia
        for conta, i in col.items():
            x = valor_tg(r[i]) if r[i].strip() else 0.0
            if conta.startswith("5229201"):
                if conta[-3:] in ("101", "102", "104"):
                    v["e" + conta[-3:]] += x
                continue
            v["liq"] += x
            if conta in _CONTAS_6229:
                v["c" + conta[-3:]] += x
            else:
                v["outras"][conta] = v["outras"].get(conta, 0.0) + x
    for ne, v in out.items():
        if not v["dia"]:
            raise ValueError("NE sem dia de emissão: %s" % ne)
        for k in ("e101", "e102", "e104", "liq") + chaves_c:
            v[k] = round(v[k], 2)
        v["outras"] = {c: round(x, 2) for c, x in sorted(v["outras"].items()) if abs(x) > 0.005}
        if contas_5229 and contas_5229 <= set(CONTAS_5229_DA_IDENTIDADE):
            v["confere_5229"] = abs(v["e101"] + v["e102"] + v["e104"] - v["liq"]) <= 0.005
    return out


def ler_favorecidos(texto, modo_cpf="mascarado"):
    """TSV da ponte (NE, favorecido, documento) -> {NE: {favorecido, documento}}; CPF mascarado de novo por segurança."""
    out = {}
    for r in _tsv(texto):
        if len(r) >= 3 and RE_NE.match(r[0].strip()):
            out[r[0].strip()] = {"favorecido": cfg.mascarar_cpf(r[1].strip(), modo_cpf),
                                 "documento": cfg.mascarar_cpf(r[2].strip(), modo_cpf)}
    return out


def carregar_favorecidos(arquivos, entrega, tok):
    """Arquivo de favorecido da mesma entrega -> ({NE: ...}, fonte). Falha ou ausência não derruba a ponte: vira ressalva."""
    nome = ARQ_FAVORECIDO % entrega
    if nome not in arquivos:
        print("PONTE: aviso — %s ausente; empenhos a liquidar sem favorecido nesta montagem" % nome)
        return {}, {"arquivo": nome, "ressalva": "favorecido indisponível na entrega %s" % entrega}
    try:
        b = _get("https://www.googleapis.com/drive/v3/files/%s?alt=media" % arquivos[nome], tok)
        try:
            texto = b.decode("utf-8")
        except UnicodeDecodeError:
            texto = b.decode("cp1252")
        favs = ler_favorecidos(texto)
    except (OSError, ValueError) as e:
        print("PONTE: aviso — %s ilegível (%s); empenhos a liquidar sem favorecido" % (nome, e))
        return {}, {"arquivo": nome, "ressalva": "favorecido ilegível na entrega %s" % entrega}
    return favs, {"arquivo": nome, "sha256": hashlib.sha256(b).hexdigest(), "ne": len(favs)}


REGRA_LIQUIDACAO = ("a liquidar = 622920101 + 622920102; liquidado = 622920103 + 622920104; "
                    "idade em dias corridos desde a emissão")
REGRA_ENCERRAMENTO = ("a liquidar inclui 622920105 e liquidado inclui 622920107 no encerramento. "
                      "Saldo em 622920106 requer validação contábil.")


OMDS_ROTULO = cfg.rotulo_por_chave()  # config/om.json
UG_OMDS = cfg.ug_para_chave_160_depois_167()  # UG 160 e 167 -> OMDS


def liquidacao(em, data_exec, favorecidos=None, info=None):
    """Liquidação por OMDS (Portaria 399-SEF, item 6.d; evento 27: liquidar até 29/12) a partir das contas 6229201xx.
    Com `favorecidos` (só na OM cujo config libera), publica também `por_ne`: cada NE com saldo a liquidar e o favorecido.
    a liquidar = 622920101 (a liquidar) + 622920102 (em liquidação) + 622920105/106 (inscritas em RPNP, no encerramento);
    liquidado = 622920103 + 622920104 (pago) + 622920107 (inscrita em RP processados);
    idade = dias corridos da emissão até a data dos dados. Sem pessoa: só totais por OMDS.
    Com `info` (ler_info, 02/12/2026), cada NE de `por_ne` traz também o objeto (texto da NE, CPF mascarado), a chave
    SIASG e a modalidade — o detalhe que abre no toque na página."""
    ref = dt.date.fromisoformat(data_exec)
    base = {"empenhado": 0.0, "liquidado": 0.0, "a_liquidar": 0.0, "ne_com_saldo": 0, "mais60_valor": 0.0, "mais60_ne": 0,
            "mais90_valor": 0.0, "mais90_ne": 0, "mais60_sem_nenhuma_liq_valor": 0.0, "mais60_sem_nenhuma_liq_ne": 0}
    por = {OMDS_ROTULO[o]: dict(base) for o in OMDS_ROTULO}
    por_ug = {}
    por_ne = []
    outras = {}  # conta 6229201xx sem papel conhecido, com valor: entra no empenhado e vira ressalva (P-019)
    sem_identidade = 0  # NE lidas de arquivo em que a conferência 5229 x 6229 não se aplica (outra conta 5229201xx, ou nenhuma)
    fora_identidade = []  # NE em que emissão + reforço − anulação (5229201xx) não fecha com a soma das 6229201xx
    for v in em.values():
        o = OMDS_ROTULO.get(UG_OMDS.get(v["ug"], ""))
        if not o:
            continue
        aliq = round(sum(v.get("c" + c[-3:], 0.0) for c in CONTAS_A_LIQUIDAR), 2)
        liqd = round(sum(v.get("c" + c[-3:], 0.0) for c in CONTAS_LIQUIDADO_A_PAGAR + CONTAS_PAGO), 2)
        for c, x in (v.get("outras") or {}).items():
            outras[c] = round(outras.get(c, 0.0) + x, 2)
        if v.get("confere_5229") is False:
            fora_identidade.append(v["ne"])
        elif v.get("confere_5229") is None:
            sem_identidade += 1
        dias = None
        if aliq > 0.005:
            d, m, a = v["dia"].split("/")
            dias = (ref - dt.date(int(a), int(m), int(d))).days
            if favorecidos is not None:
                f = favorecidos.get(v["ne"], {})
                por_ne.append({"ne": v["ne"], "omds": o, "ug": v["ug"], "dia": v["dia"], "dias": dias,
                               "favorecido": f.get("favorecido", ""), "documento": f.get("documento", ""),
                               "a_liquidar": round(aliq, 2), "liquidado": round(liqd, 2)})
                i = (info or {}).get(v["ne"])
                if i:
                    por_ne[-1].update({"objeto": cfg.mascarar_cpf_dv(i.get("desc") or ""), "chave": i.get("chave") or "",
                                       "modalidade": (i.get("mod") or "") + (" · " + i["mod_nome"] if i.get("mod_nome") else "")})
        for r in (por[o], por_ug.setdefault(o, {}).setdefault(v["ug"], dict(base))):  # OMDS e a UG (160xxx/167xxx)
            r["empenhado"] += v["liq"]
            r["liquidado"] += liqd
            if dias is None:
                continue
            r["a_liquidar"] += aliq
            r["ne_com_saldo"] += 1
            if dias > 60:
                r["mais60_valor"] += aliq
                r["mais60_ne"] += 1
                if liqd <= 0.005:
                    r["mais60_sem_nenhuma_liq_valor"] += aliq
                    r["mais60_sem_nenhuma_liq_ne"] += 1
            if dias > 90:
                r["mais90_valor"] += aliq
                r["mais90_ne"] += 1

    def fecha(r):
        for k in r:
            r[k] = round(r[k], 2) if isinstance(r[k], float) else r[k]
        r["pct_liquidado"] = round(100 * r["liquidado"] / r["empenhado"], 2) if r["empenhado"] else 0.0

    total = dict(base)
    for o, r in por.items():
        fecha(r)
        for k in base:
            total[k] += r[k]
        r["por_ug"] = {}
        for ug, ru in sorted(por_ug.get(o, {}).items()):
            fecha(ru)
            r["por_ug"][ug] = ru
    total = {k: round(v, 2) if isinstance(v, float) else v for k, v in total.items()}
    total["pct_liquidado"] = round(100 * total["liquidado"] / total["empenhado"], 2) if total["empenhado"] else 0.0
    nome, ponte = cfg.nome_assinatura("execucao_por_ne"), cfg.nome_ponte()  # do config da OM (P-021, 02/12/2026)
    r = {"data_dado": data_exec, "fonte": "TG, assinatura %s (contas 6229201xx), pela %s" % (
             "«%s»" % nome if nome else "de emissão × execução por NE", "«%s»" % ponte if ponte else "ponte do TG"),
         "regra": REGRA_LIQUIDACAO, "por_omds": por, "total": total}
    if any(v.get("c105") or v.get("c107") for v in em.values()):
        r["regra"] += ". " + REGRA_ENCERRAMENTO
    if outras:
        r["ressalva_contas"] = "conta sem classificação na liquidação, somada só ao empenhado: " + "; ".join(
            "%s (R$ %s)" % (c, ("%.2f" % x).replace(".", ",")) for c, x in sorted(outras.items()))
    if fora_identidade:
        r["ressalva_identidade"] = ("%d de %d NE em que emissão + reforço − anulação (5229201xx) difere da soma das contas "
                                    "6229201xx (as primeiras: %s)" % (len(fora_identidade), len(em),
                                                                     ", ".join(sorted(fora_identidade)[:5])))
    elif sem_identidade and any("confere_5229" in v for v in em.values()):
        r["ressalva_identidade"] = ("conferência emissão (5229201xx) x execução (6229201xx) por NE não aplicada: o arquivo "
                                    "não traz só as contas 522920101, 522920102 e 522920104")
    if favorecidos is not None:  # só com o favorecido liberado no config (na DF, liberado)
        r["por_ne"] = sorted(por_ne, key=lambda x: (-x["a_liquidar"], x["ne"]))
        sem = sum(1 for x in por_ne if not x["favorecido"])
        if sem:
            r["ressalva_favorecido"] = "%d de %d NE a liquidar sem favorecido no arquivo da ponte" % (sem, len(por_ne))
    return r


def valor_tg(campo):
    """Valor explícito em reais. Uma célula de controle ausente nunca comprova saldo zero."""
    t = campo.strip()
    if not re.fullmatch(r"(?:-?|\()(?:\d+|\d{1,3}(?:\.\d{3})+)(?:,\d{1,2})?\)?", t) or t.startswith("(") != t.endswith(")"):
        raise ValueError("valor monetário ausente ou inválido no TG")
    x = num(t)
    if not math.isfinite(x):
        raise ValueError("valor monetário fora da faixa")
    return x


def ler_info(texto):
    """TSV da informação complementar (mesmas posições do CSV manual) -> {NE: {mod, chave, desc, item23}}."""
    out = {}
    for r in _tsv(texto):
        if len(r) >= 9 and RE_NE.match(r[5].strip()):
            ne = r[5].strip()
            if ne in out:
                raise ValueError("NE repetida na informação complementar: %s" % ne)
            # «Item Informação» é texto livre com CPF de pessoa física: segunda barreira, além da ponte
            out[ne] = {"mod": r[3].strip(), "mod_nome": r[4].strip(), "chave": r[6].strip(),
                       "desc": cfg.mascarar_cpf_dv(r[7].strip()), "item23": num(r[8])}
    return out


def montar_entradas(texto_emissao, texto_info):
    """-> (liquido, chaves) no formato de gof_extrato_tg.gerar. Erro se não conferir."""
    return _entradas(agregar_emissao(texto_emissao), ler_info(texto_info))


def _entradas(em, info):
    if not em or not info:
        raise ValueError("arquivo vazio (emissão %d NE, informação %d NE)" % (len(em), len(info)))
    for ne in set(em) - set(info):
        if abs(em[ne]["liq"]) > 0.005:
            raise ValueError("NE com líquido e sem informação complementar: %s" % ne)
    def br(x):  # formato do CSV do TG: gof_extrato_tg.num() trata «.» como milhar e «,» como decimal
        return ("%.2f" % x).replace(".", ",")

    liquido, chaves = {}, {}
    for ne, v in em.items():
        i = info.get(ne, {"mod": "", "chave": "", "desc": "", "item23": 0.0})
        liquido[ne] = {"ug": v["ug"], "dia_emissao": v["dia"], "emissao_522920101": br(v["e101"]),
                       "empenhado_liquido_6229201": br(v["liq"]), "modalidade": i["mod"], "descricao": i["desc"]}
        chaves[ne] = {"chave": i["chave"], "item23": i["item23"]}
    for ne in set(info) - set(em):
        chaves[ne] = {"chave": info[ne]["chave"], "item23": info[ne]["item23"]}  # gerar() acusa se tiver valor
    return liquido, chaves


def _csv_regua(nome, bruto):
    if not nome.endswith(".zip"):
        return bruto
    with zipfile.ZipFile(io.BytesIO(bruto)) as z:
        itens = [i for i in z.infolist() if not i.is_dir()]
        if len(itens) != 1 or not itens[0].filename.lower().endswith(".csv") or itens[0].file_size > 4 * 1024 * 1024:
            raise ValueError("régua compactada inválida")
        return z.read(itens[0])


def _conferir_regua(bruto, saldos, em):
    """R1 da mesma entrega. O leitor tolerante de exibição aceita vazios. Aqui o controle precisa ser explícito."""
    import gof_regua_tg

    linhas = gof_regua_tg.linhas(bruto)
    cab = [r for r in linhas if "15" in r and "19" in r and "23" in r]
    if len(cab) != 1 or cab[0].count("23") != 1 or cab[0][0] != "Item Informação":
        raise ValueError("régua sem cabeçalho único do item 23")
    # A troca entre contas de execução pode manter o item 23 e alterar a liquidação.
    # Comparar os demais itens que a R1 efetivamente traz, sem exigir o 27 no ano corrente.
    contas = {"24": ("c101", "c102"), "25": ("c103", "c104", "c107"),
              "26": ("c103", "c107"), "27": ("c105",), "28": ("c104",)}
    if any(cab[0].count(k) > 1 for k in contas):
        raise ValueError("coluna de controle repetida na régua")
    indices = {k: cab[0].index(k) for k in contas if k in cab[0]}
    esperado = {ug: dict.fromkeys(indices, 0) for ug in saldos}
    for v in em.values():
        for k in indices:
            esperado[v["ug"]][k] += sum(round(100 * v[c]) for c in contas[k])
    j = cab[0].index("23")
    valores, totais = {}, []
    inicio = linhas.index(cab[0])
    if any(r and re.fullmatch(r"\d{6}|Total", r[0]) for r in linhas[:inicio]):
        raise ValueError("régua com dados antes do cabeçalho")
    for r in linhas[inicio + 1:]:
        if r and r[0] == "Total":
            if len(r) != len(cab[0]) or totais:
                raise ValueError("total da régua repetido ou inválido")
            totais.append(round(100 * valor_tg(r[j])))
            continue
        if not r or not re.fullmatch(r"\d{6}", r[0]):
            continue
        if totais or r[0] in valores or len(r) != len(cab[0]):
            raise ValueError("UG repetida ou linha incompleta na régua")
        if r[0] not in esperado:
            raise ValueError("UG não configurada na régua")
        valores[r[0]] = round(100 * valor_tg(r[j]))
        for k, i in indices.items():
            alvo = esperado[r[0]][k]
            # Um campo secundário vazio só é tolerado sem saldo comprovado na Emissão.
            if not r[i].strip() and alvo == 0:
                continue
            if round(100 * valor_tg(r[i])) != alvo:
                raise ValueError(f"item {k} divergente na régua da UG {r[0]}")
    if totais and totais[0] != sum(valores.values()):
        raise ValueError("total do item 23 da régua divergente")
    if valores != saldos:
        raise ValueError("item 23 divergente ou ausente por UG na régua")


def _detalhes(texto, rotulo, indice_ne):
    """Validação estrita das assinaturas antes de substituir a base. Títulos e nomes não são dados."""
    linhas = _tsv(texto)
    cab = [i for i, r in enumerate(linhas) if len(r) > indice_ne and r[indice_ne].strip() == rotulo]
    if len(cab) != 1 or any(len(r) > indice_ne and RE_NE.fullmatch(r[indice_ne].strip()) for r in linhas[:cab[0]]):
        raise ValueError("cabeçalho ausente, repetido ou após notas")
    titulo = [c.strip() for c in linhas[cab[0]]]
    dados = []
    for r in linhas[cab[0] + 1:]:
        if not any(c.strip() for c in r):
            continue
        if len(r) != len(titulo):
            raise ValueError("largura divergente na assinatura do TG")
        if not r[0].strip() and not r[indice_ne].strip() and not dados and not any(
                re.fullmatch(r"[()0-9,.-]+", x.strip()) for x in r[4:]):
            continue  # continuação dos rótulos do cabeçalho do TG
        dados.append([c.strip() for c in r])
    return titulo, dados


def _conferir_subtotais(emissao, em):
    """Uma transferência omitida pode preservar o líquido e mudar a liquidação. Conferir cada conta por UG."""
    cab, linhas = _detalhes(emissao, "NE CCor", 2)
    col = _cabecalho_contas([cab])
    if col != _cabecalho_contas(_tsv(emissao)):
        raise ValueError("códigos fora do cabeçalho da Emissão")
    if cab[:2] != ["UG Executora", ""] or not any(c.startswith("6229") for c in col):
        raise ValueError("cabeçalho da Emissão sem contas ou UG")
    somas, totais, vistas, preenchidas = {}, {}, set(), set()
    for r in linhas:
        ug, ne, dia = r[0], r[2], r[3]
        if ug not in UG_OMDS:
            raise ValueError("UG desconhecida na Emissão")
        if ne == "Total":
            if ug in totais:
                raise ValueError("subtotal repetido na Emissão")
            totais[ug] = [round(100 * valor_tg(c)) if c else None for c in r[4:]]
            continue
        if ne not in em or (dia != "NAO SE APLICA" and not RE_DIA.fullmatch(dia)) or (ne, dia) in vistas:
            raise ValueError("movimento inválido ou repetido na Emissão")
        if not any(r[4:]):
            raise ValueError("movimento de NE sem nenhum valor de conta")
        vistas.add((ne, dia))
        conta = somas.setdefault(ug, [0] * len(col))
        for j, c in enumerate(r[4:]):
            if c:
                preenchidas.add((ug, j))
                conta[j] += round(100 * valor_tg(c))
    # No fechamento, o TG deixa a conta inteira em branco só nas UG sem lançamento nela.
    # Um branco não certifica lote zero nem substitui o subtotal de uma coluna preenchida.
    for ug, valores in totais.items():
        for j, valor in enumerate(valores):
            if valor is None:
                if ug not in somas or (ug, j) in preenchidas:
                    raise ValueError("subtotal de conta ausente")
                valores[j] = 0
    esperadas = set(somas) if em else set(UG_OMDS)
    if not esperadas <= set(totais) or any(somas.get(ug, [0] * len(col)) != t for ug, t in totais.items()):
        raise ValueError("subtotais da Emissão por UG e conta ausentes ou divergentes")


def validar_lote(em, info, emissao, complementar, data_exec, regua):
    """Antes de gravar, verifique exercício, centavos por NE e por UG, inclusive no início do ano."""
    ano = str(cfg.exercicio())
    if data_exec[:4] != ano:
        raise ValueError("data de referência fora do exercício configurado")
    _conferir_subtotais(emissao, em)
    cab, linhas = _detalhes(complementar, "NE", 5)
    if cab[:2] != ["Ano Lançamento", "UG Executora"] or cab[8:] != ["23", "Total"]:
        raise ValueError("Informação Complementar sem cabeçalho do item 23")
    if not linhas or linhas[-1][0] != "Total":
        raise ValueError("total do item 23 ausente")
    marcadores = set()
    for r in linhas[:-1]:
        if r[0] != ano or r[1] not in UG_OMDS or valor_tg(r[8]) != valor_tg(r[9]):
            raise ValueError("ano, UG ou total inválido na Informação Complementar")
        ne = r[5]
        if ne == "-9" and valor_tg(r[8]) == 0 and r[1] not in marcadores:
            marcadores.add(r[1])  # linha sem documento na exportação
            continue
        if not RE_NE.fullmatch(ne) or ne[:6] != r[1] or ne[11:15] != ano:
            raise ValueError("NE incompatível com a Informação Complementar")
        if valor_tg(r[8]) != em.get(ne, {}).get("liq", 0):
            raise ValueError("item 23 divergente por NE")
    saldos = dict.fromkeys(UG_OMDS, 0)
    for ne, v in em.items():
        if ne[:6] != v["ug"] or v["ug"] not in saldos or ne[11:15] != ano or v["dia"][-4:] != ano:
            raise ValueError("UG ou exercício divergente na Emissão")
        if dt.datetime.strptime(v["dia"], "%d/%m/%Y").date().isoformat() > data_exec:
            raise ValueError("NE emitida depois da data de referência")
        if v["outras"] or v["c106"] or v["confere_5229"] is not True:
            raise ValueError("classificação a confirmar ou divergência 5229 x 6229 por NE")
        if min(v["c101"] + v["c102"] + v["c105"], v["c103"] + v["c104"] + v["c107"]) < -0.005:
            raise ValueError("saldo negativo de liquidação por NE")
        if v["liq"] != info.get(ne, {}).get("item23", 0):
            raise ValueError("item 23 divergente por NE")
        saldos[v["ug"]] += round(100 * v["liq"])
    if any(round(100 * valor_tg(c)) != sum(saldos.values()) for c in linhas[-1][8:]):
        raise ValueError("total do item 23 divergente")
    _conferir_regua(regua, saldos, em)
    if not em and (info or marcadores != set(saldos)):
        raise ValueError("sem comprovação de movimento zero por UG")


def dia_util_anterior(d):
    d -= dt.timedelta(days=1)
    while d.weekday() >= 5:
        d -= dt.timedelta(days=1)
    return d


class Pasta(dict):
    """Arquivos da pasta. `so_posterior`: havia entregas e TODAS são de exercício posterior (a ponte guarda 15 dias, então
    isso acontece da metade de janeiro em diante). Não é falha: vale a última posição do exercício."""
    so_posterior = False


def do_exercicio(arquivos, exercicio=None):
    """Arquivos da pasta sem as entregas cujo DADO já é de exercício posterior ao do painel (config `exercicio`).
    Depois de 31/12 as assinaturas continuam chegando com dado do ano novo. O painel de um exercício encerrado guarda a
    última posição dele: a entrega do ano seguinte não é dado novo nem falha, é de outro exercício. Nome sem data fica."""
    ano, fica, datados = exercicio or cfg.exercicio(), Pasta(), 0
    for n, v in arquivos.items():
        try:
            fora = dia_util_anterior(dt.date.fromisoformat(n[:10])).year > ano
        except ValueError:  # nome sem data (vigia_estado.json)
            fica[n] = v
            continue
        if not fora:
            fica[n] = v
            datados += 1
    fica.so_posterior = len(fica) < len(arquivos) and not datados
    if len(fica) < len(arquivos):
        print("PASTA: %d arquivo(s) com dado posterior a %d não usados; vale a última posição do exercício" % (len(arquivos) - len(fica), ano))
    return fica


def escolher_par(nomes):
    """Lista de nomes de arquivo -> data (AAAA-MM-DD) do par completo mais recente, ou None."""
    por_dia = {}
    for n in nomes:
        m = RE_ARQ.match(n)
        if m:
            por_dia.setdefault(m.group(1), set()).add(m.group(2))
    completos = sorted(d for d, k in por_dia.items() if k == {"emissao_sem_pessoa", "info_complementar"})
    return completos[-1] if completos else None


# --- Drive (conta de serviço só de leitura) -----------------------------------------------------------------------
def _get(url, tok):
    req = urllib.request.Request(url, headers={"Authorization": "Bearer " + tok})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def listar_pasta(tok, nome=None, *, duplicados=None):
    """Arquivos da pasta da ponte. `nome` vem do config (`assinaturas_tg.pasta_drive`); sem ele, o nome histórico."""
    nome = nome or cfg.pasta_ponte()
    q = "name = '%s' and mimeType = 'application/vnd.google-apps.folder' and trashed = false" % nome
    u = "https://www.googleapis.com/drive/v3/files?" + urllib.parse.urlencode({"q": q, "fields": "files(id,name)"})
    pastas = json.loads(_get(u, tok))["files"]
    if len(pastas) != 1:
        raise RuntimeError("pasta %s: %d encontradas (esperada 1, compartilhada com a conta de serviço)" % (nome, len(pastas)))
    print("PONTE: pasta do Drive «%s» (1 encontrada)" % nome)
    q = "'%s' in parents and trashed = false" % pastas[0]["id"]
    u = "https://www.googleapis.com/drive/v3/files?" + urllib.parse.urlencode(
        {"q": q, "fields": "files(id,name)", "pageSize": 1000, "orderBy": "name desc"})
    arquivos = {}
    for f in json.loads(_get(u, tok))["files"]:
        nome = f["name"]
        if duplicados is not None and nome in arquivos:
            duplicados.add(nome)
        arquivos[nome] = f["id"]
    return do_exercicio(arquivos)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--saida", required=True, help="dados/execucao")
    o = ap.parse_args(argv)
    import gof_google

    saida = Path(o.saida)
    vigente = saida / "ultimo.json"
    data_vigente = json.loads(vigente.read_text(encoding="utf-8"))["data_execucao"] if vigente.exists() else ""
    try:
        tok = gof_google.token()
        duplicados = set()
        arquivos = listar_pasta(tok, duplicados=duplicados)
        entrega = escolher_par(arquivos)
        if not entrega:
            print("PONTE: nenhum par completo na pasta %s; extrato vigente %s mantido" % (cfg.pasta_ponte(), data_vigente))
            return 0 if data_vigente and getattr(arquivos, "so_posterior", False) else 2
        data_exec = dia_util_anterior(dt.date.fromisoformat(entrega)).isoformat()
        if cfg.recalcular() and data_exec < data_vigente:
            raise ValueError("B1 anterior ao corte vigente")
        if data_exec < data_vigente or (data_exec == data_vigente and not cfg.recalcular()):
            print("PONTE: par de %s (dados até %s) não é mais novo que o vigente (%s); nada a fazer" % (entrega, data_exec, data_vigente))
            return 0
        usados = {entrega + "_" + f for f in ("emissao_sem_pessoa.tsv", "info_complementar.tsv", "regua_por_ug.csv",
                                              "regua_por_ug.zip", "favorecido_por_ne.tsv")}
        if usados & duplicados:
            raise ValueError("arquivos duplicados na entrega atual da ponte")
        brutos = {k: _get("https://www.googleapis.com/drive/v3/files/%s?alt=media" % arquivos["%s_%s.tsv" % (entrega, k)], tok)
                  for k in ("emissao_sem_pessoa", "info_complementar")}
        emissao = brutos["emissao_sem_pessoa"].decode("utf-8")
        complementar = brutos["info_complementar"].decode("utf-8")
        em, info = agregar_emissao(emissao), ler_info(complementar)
        opcoes = [n for n in arquivos if n in (entrega + "_regua_por_ug.csv", entrega + "_regua_por_ug.zip")]
        if len(opcoes) != 1:
            raise ValueError("régua ausente ou ambígua na entrega")
        nome = opcoes[0]
        regua = _get("https://www.googleapis.com/drive/v3/files/%s?alt=media" % arquivos[nome], tok)
        validar_lote(em, info, emissao, complementar, data_exec, _csv_regua(nome, regua))
        liquido, chaves = _entradas(em, info) if em else ({}, {})
        favs, fonte_fav = None, None
        if cfg.dados_pessoais()["favorecido"]:
            favs, fonte_fav = carregar_favorecidos(arquivos, entrega, tok)
        liq_omds = liquidacao(em, data_exec, favorecidos=favs, info=info)
        if fonte_fav is not None:
            liq_omds["fonte_favorecido"] = fonte_fav
        origem = [{"arquivo": "%s_%s.tsv (assinatura do TG via ponte)" % (entrega, k), "sha256": hashlib.sha256(b).hexdigest()}
                  for k, b in brutos.items()]
        origem.append({"arquivo": nome, "sha256": hashlib.sha256(regua).hexdigest()})
        extrato = ext.gerar(liquido, chaves, data_exec, origem)
        for k in ("ressalva_contas", "ressalva_identidade"):  # vai para o resumo das etapas da montagem (P-019)
            if liq_omds.get(k):
                print("PONTE: aviso — %s" % liq_omds[k])
    except (OSError, ValueError, RuntimeError, KeyError, csv.Error, OverflowError, zipfile.BadZipFile) as e:  # rede/Drive, conferência, pasta, par: segue o anterior
        print("PONTE: falhou (%s: %s); extrato vigente %s mantido" % (type(e).__name__, e, data_vigente))
        return 2
    pasta = saida / data_exec
    pasta.mkdir(parents=True, exist_ok=True)
    corpo = json.dumps(extrato, ensure_ascii=False, indent=0)
    (pasta / "extrato.json").write_text(corpo, encoding="utf-8")
    (pasta / "SHA256SUMS").write_text(hashlib.sha256(corpo.encode("utf-8")).hexdigest() + "  extrato.json\n", encoding="utf-8")
    vigente.write_text(corpo, encoding="utf-8")
    pl = saida.parent / "liquidacao"
    pl.mkdir(parents=True, exist_ok=True)
    (pl / "ultimo.json").write_text(json.dumps(liq_omds, ensure_ascii=False, indent=1), encoding="utf-8")
    print("PONTE: extrato de %s (entrega %s): %d NE, líquido R$ %.2f = item 23" % (data_exec, entrega, len(extrato["ne"]), extrato["total_item23"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
