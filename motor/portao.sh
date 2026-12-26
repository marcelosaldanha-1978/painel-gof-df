#!/usr/bin/env bash
# portao.sh <pasta_saida> [hoje] — monta o painel da DF com os dados versionados e roda os portoes 0, 3, 4 e 5.
# Usado pelo CI (prova) e pela montagem diaria (antes de publicar). Sai com erro em qualquer portao reprovado.
# Se existir dados/portal/extrato_portal.json, passa-o ao motor como reserva do B1; o recalculo confere contra a
# fonte que o motor declarou em meta.fonte_b1.
# O extrato do TG vem de PORTAO_EXTRATO (padrao dados/execucao/ultimo.json); sem ele o portao reprova
# com mensagem clara e nada e publicado.
set -euo pipefail
SAIDA="${1:?pasta de saida}"
HOJE="${2:-$(TZ=America/Sao_Paulo date +%Y-%m-%d)}"
cd "$(dirname "$0")/.."
mkdir -p "$SAIDA"
# portao 0: configuracao da OM (config/om.json ou GOF_CONFIG) completa e coerente; calendario vencido so avisa
python motor/verificar_config.py --hoje "$HOJE"
EXTRATO_TG="${PORTAO_EXTRATO:-dados/execucao/ultimo.json}"
if [ ! -f "$EXTRATO_TG" ]; then
  echo "PORTAO: sem extrato do TG ($EXTRATO_TG); a ponte ainda nao gravou o primeiro par. Nada a montar nem publicar." >&2
  exit 1
fi
PORTAL=()
if [ -f dados/portal/extrato_portal.json ]; then PORTAL=(--extrato-portal dados/portal/extrato_portal.json); fi
python motor/gof_painel.py \
  --extrato "$EXTRATO_TG" \
  --saida "$SAIDA" --hoje "$HOJE" "${PORTAL[@]}"
FONTE="$(python -c "import json;print(json.load(open('$SAIDA/dados.json'))['meta']['fonte_b1'])")"
EXTRATO="$EXTRATO_TG"
if [ "$FONTE" = "portal" ]; then EXTRATO=dados/portal/extrato_portal.json; fi
echo "fonte do B1: $FONTE ($EXTRATO)"
args_rp=()
bloco_rp="$(python motor/gof_config.py --bloco rp_por_ano)"
if [[ "$bloco_rp" == 1 ]]; then
  args_rp=(--extrato-rp dados/encerramento/rp_por_ano.json --regua-tg dados/encerramento/regua.json --b1-tg "$EXTRATO_TG")
fi
python motor/recalculo_independente.py --dados "$SAIDA/dados.json" --extrato "$EXTRATO" "${args_rp[@]}"
python motor/verificar_saida.py --saida "$SAIDA"
# rodapé «Fontes e método» gerado dos dados: bloco, data e sha256 de cada fonte, versão do código, nomes do config (P-021)
python motor/verificar_rodape.py --saida "$SAIDA"
