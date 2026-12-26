/**
 * PonteTG_config.gs da DF (v1.0, 01dez2026; bloco VIGIA na ponte v1.5 e opção ETIQUETA na v1.7, 03dez2026) — configuração da ponte padrão (ponte/PonteTG.gs) para o PAINEL GOF DF.
 * No projeto do Apps Script «Ponte TG DF», este arquivo se chama PonteTG_config.gs; o PonteTG.gs é copiado sem mudança.
 * Tem de bater com config/om.json (conferido em tests/test_ponte_padrao.py):
 *   PASTA = assinaturas_tg.pasta_drive; PREFIXO = assinaturas_tg.prefixo_assunto;
 *   FAVORECIDO = 'mascarar' (a regra) se dados_pessoais.favorecido for true; 'cortar' só como exceção, com MOTIVO_CORTAR.
 * Assuntos com a versão fixa «(vN.N»: casam só o relatório vigente na raiz do TG, nunca o de teste nem o superado.
 * Virada de 2027 (P-017): o RPNP por NE e o A liquidar têm o ano no nome; trocar o assunto aqui quando a versão 2027
 * for criada, no mesmo ato em que a assinatura antiga for cancelada.
 */
var PONTE_TG_CONFIG = {
  OM: 'DF',
  PASTA: 'PONTE_TG_SEM_PESSOA_DF',
  CONTA_SERVICO: 'painel-df-leitura@painel-df.iam.gserviceaccount.com', // projeto «painel-df» do Google Cloud (LOG-084)
  PREFIXO: 'PAINEL-DF-CONF-',
  REPO: 'marcelosaldanha-1978/painel-gof-df',
  FAVORECIDO: 'mascarar',                     // a regra: dados como vêm do TG, CPF ***.ddd.ddd-** (01/12/2026; LOG-033 e LOG-034)
  EXIGE_REPO: 'df',                           // o nome do repositório tem de conter «df»
  EXIGE_SA: '@painel-df[a-z0-9-]*\\.iam\\.gserviceaccount\\.com$', // conta de serviço de um projeto «painel-df…»
  MIN_NE: 1, // transporte. O motor exige o item 23 da régua por UG em cada lote.
  ZERO_COM_TOTAIS: true, // só transporta par sem NE com totais explícitos. O motor valida as seis UG.
  MANTER_DIAS: 15,
  // Vigia (v1.5; PAINEL GOF DF, LOG-186 e 189 a 191): página vigiada, blocos que cada assinatura alimenta e janela
  // das passadas (de hora em hora, 05h às 13h, todos os dias; D-2 = C). Horários do estudo de horários v0.3.
  SITE_DADOS: 'https://marcelosaldanha-1978.github.io/painel-gof-df/dados.json',
  VIGIA: {
    JANELA: [5, 13], HORA_COMPLETA: 7, HORA_LIMITE: 7, PRAZO_MONTAGEM_MIN: 25,
    BLOCOS: { emissao: ['execucao_tg', 'liquidacao'], regua_por_ug: ['regua'], rpnp_por_ne: ['rp_por_ano'],
              a_liquidar_natureza: ['vedados_rpnp'] },
    FONTES: { contratos: 2, portal: 10 }
  },
  // Alerta da troca de etiqueta (v1.7; LOG-073 e LOG-200): confere em ordem cada entrega ainda não conferida do «Crédito e
  // empenho por UG PI ND e UGR» contra a anterior (na primeira vez, só as duas mais recentes) e avisa o dono por e-mail
  // quando o desvio 15 − 19 − 23 de alguma célula UG × UGR × PI × GND muda.
  ETIQUETA: { CHAVE: 'credito_por_nc', UGS: ['160285', '160336', '160529', '167285', '167336', '167529'] },
  ASSINATURAS: [
    { chave: 'emissao', assunto: 'PAINEL-DF-CONF-Emissao 5229 x execucao 6229 por NE (v1.0' },              // LOG-055
    { chave: 'info', assunto: 'PAINEL-DF-CONF-NE Informacao Complementar (v1.0' },                           // N8, LOG-062
    { chave: 'regua_por_ug', assunto: 'PAINEL-DF-CONF-Execucao Credito e RPNP por UG (v1.0' },               // R1
    { chave: 'credito_por_nc', assunto: 'PAINEL-DF-CONF-Credito e empenho por UG PI ND e UGR (v1.0' },       // P-016
    { chave: 'credito_movimento', assunto: 'PAINEL-DF-CONF-NC recebidas documento (v1.0' },                  // P-016
    { chave: 'rpnp_por_ne', assunto: 'PAINEL-DF-CONF-RPNP por NE 2026 (v1.0' },                              // LOG-080
    { chave: 'a_liquidar_natureza', assunto: 'PAINEL-DF-CONF-A liquidar por NE e natureza detalhada 2026 (v1.0' }, // LOG-088
    { chave: 'rpnp_info', assunto: 'PAINEL-DF-CONF-NE Informacao Complementar 2023 a 2025 (v1.0' }    // objeto das NE de RPNP, LOG-146
  ],
  // Outras OM na mesma conta Google: a ponte recusa rodar se pasta, prefixo, repositório ou conta de serviço colidirem.
  OUTRAS_OM: [
    { OM: 'BaApLog', PASTA: 'PONTE_TG_SEM_PESSOA', PREFIXO: 'GOF-BaApLog-CONF-', REPO: 'painel-gof-baaplog',
      SA: 'gof-painel-leitura@', PROJETO_CLOUD: 'claude-workspace-mcp-486219' }
  ]
};
