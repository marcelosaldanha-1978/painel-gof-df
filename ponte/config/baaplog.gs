/**
 * PonteTG_config.gs da BaApLog (v1.0, 02dez2026; bloco VIGIA na ponte v1.5, 03dez2026; sem ETIQUETA) — configuração da ponte padrão (ponte/PonteTG.gs) para o painel GOF-BaApLog.
 * No projeto do Apps Script da BaApLog («GCALC_BAAPLOG_-_VF»), este arquivo se chama PonteTG_config.gs e o PonteTG.gs é
 * copiado sem mudança (no lugar da ponte própria v1.5). Decisão do usuário, 02/12/2026 (LOG-321 do GCALC): a BaApLog segue
 * o padrão da DF — favorecido como vem do TG, só o CPF mascarado; deixa o «cortar».
 * Assuntos com a versão fixa «(vN.N»: casam só o relatório vigente na raiz GOF-BaApLog do TG (nomes conferidos no TG em
 * 02/12/2026), nunca o de teste nem o superado. Virada de 2027: os relatórios com «2026» no nome ganham versão nova e o
 * assunto muda aqui no mesmo ato em que a assinatura antiga é cancelada.
 */
var PONTE_TG_CONFIG = {
  OM: 'BaApLog',
  PASTA: 'PONTE_TG_SEM_PESSOA',
  CONTA_SERVICO: 'gof-painel-leitura@claude-workspace-mcp-486219.iam.gserviceaccount.com',
  PREFIXO: 'GOF-BaApLog-CONF-',
  REPO: 'marcelosaldanha-1978/painel-gof-baaplog',
  FAVORECIDO: 'mascarar',                     // a regra dos painéis (02/12/2026): dados como vêm do TG, CPF ***.ddd.ddd-**
  EXIGE_REPO: 'baaplog',                      // o nome do repositório tem de conter «baaplog»
  EXIGE_SA: '@claude-workspace-mcp-486219\\.iam\\.gserviceaccount\\.com$',
  MIN_NE: 100,
  MANTER_DIAS: 15,
  // Vigia (v1.5; PAINEL GOF DF, LOG-186 e 189 a 191): página vigiada, blocos que cada assinatura alimenta e janela
  // das passadas (de hora em hora, 05h às 13h, todos os dias; D-2 = C). Horários do estudo de horários v0.3.
  SITE_DADOS: 'https://marcelosaldanha-1978.github.io/painel-gof-baaplog/dados.json',
  VIGIA: {
    JANELA: [5, 13], HORA_COMPLETA: 7, HORA_LIMITE: 7, PRAZO_MONTAGEM_MIN: 25,
    BLOCOS: { emissao: ['execucao_tg', 'liquidacao'], regua_por_ug: ['regua'], rpnp_por_ne: ['rp_por_ano'],
              a_liquidar_natureza: ['vedados_rpnp'] },
    FONTES: { contratos: 2, portal: 10 }
  },
  ASSINATURAS: [
    { chave: 'emissao', assunto: 'GOF-BaApLog-CONF-Emissao 5229 x execucao 6229 por NE 2026 (v1.1' },
    { chave: 'info', assunto: 'GOF-BaApLog-CONF-NE Informacao Complementar (v1.0' },
    { chave: 'regua_por_ug', assunto: 'GOF-BaApLog-CONF-Execucao Credito e RPNP por UG (v1.1' },
    { chave: 'credito_por_nc', assunto: 'GOF-BaApLog-CONF-Credito por NC (v1.0' },               // chega em .zip
    { chave: 'credito_movimento', assunto: 'GOF-BaApLog-CONF-Credito por NC movimento 2026 (v1.1' },
    { chave: 'rpnp_por_ne', assunto: 'GOF-BaApLog-CONF-RPNP por NE 2026 (v1.1' },
    { chave: 'a_liquidar_natureza', assunto: 'GOF-BaApLog-CONF-A liquidar por NE e natureza detalhada 2026 (v1.0' },
    { chave: 'rpnp_info', assunto: 'GOF-BaApLog-CONF-NE Informacao Complementar 2023 a 2025 (v1.0' }   // LOG-322 do GCALC
  ],
  // Outras OM na mesma conta Google: a ponte recusa rodar se pasta, prefixo, repositório ou conta de serviço colidirem.
  OUTRAS_OM: [
    { OM: 'DF', PASTA: 'PONTE_TG_SEM_PESSOA_DF', PREFIXO: 'PAINEL-DF-CONF-', REPO: 'painel-gof-df',
      SA: 'painel-df-leitura@', PROJETO_CLOUD: 'painel-df' }
  ]
};
