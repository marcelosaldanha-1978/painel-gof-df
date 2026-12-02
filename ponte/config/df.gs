/**
 * PonteTG_config.gs da DF (v1.0, 01dez2026) — configuração da ponte padrão (ponte/PonteTG.gs) para o PAINEL GOF DF.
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
  MIN_NE: 100,
  MANTER_DIAS: 15,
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
