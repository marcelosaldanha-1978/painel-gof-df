# Contratos

- `contratos.json`: gravado pela montagem (motor/gof_contratos.py).
- `leitura_09dez2026.json`: artigo do amparo, gestor e fiscais lidos em 09/12/2026, na última coleta pela API desativada do Contratos.gov.br. A página pública não traz o artigo nem diz quais designações estão ativas; por isso a leitura fica guardada, com a data.
- `responsaveis.json`: gestor e fiscais com a situação da designação, lidos com login em 24/12/2026 (DF e AGR), só nome e função, sem CPF. É opcional: sem ele, ou para o contrato que ele não traz, vale a leitura de 09/12/2026. O endereço está em `config/om.json`, campo `responsaveis_leitura`.
- `leituras.json`: gravado pela montagem. Uma linha por leitura da página pública: hora, unidade, resultado, motivo da falha (`rede`, `tempo`, `recusa` ou `formato`), contratos e segundos. Guarda 60 dias. `via` diz por onde a leitura foi feita: `direta` ou `segunda` (serviço de repasse na Cloudflare, endereço em `config/om.json`, campo `contratos_via`; vazio desliga), usada só quando a rede do servidor da montagem não chega ao site, nunca quando o site recusa. O registro acusa dois dias, em 30, terminados com unidade sem leitura por `rede` ou `tempo`.

Contrato em «possível sobreposição» volta às contagens quando a conferência é registrada em `config/contratos_natureza.json`, no campo `sobreposicao_conferida` (`{"UG": {"número": "prova"}}`). `fora_conferido`, no formato da sobreposição, cala o aviso de contrato em vigor só no Compras.gov.br quando a baixa já foi vista na ficha pública.

Conferência no contrato assinado, também em `config/contratos_natureza.json`, por UG e número:

- `valor_conferido`: `{"id", "em", "cadastro", "fim", "termo", "valor", "base", "texto"}`. `valor` é o provado e entra no total no lugar do valor do cadastro, que continua escrito no cartão. `valor` nulo: não há valor provado, e o contrato fica fora do total com a estimativa no texto. `base` («por ano», «por mês») aparece sob o valor.
- `situacao_conferida`: `{"id", "em", "fim", "termo", "em_vigor", "prazo", "ate", "texto"}`. `em_vigor` verdadeiro devolve o contrato às contagens; com `prazo` escrito, ele não entra nos vencimentos, porque não há data de fim que valha. Falso: continua em «a conferir», com o motivo do texto. `ate` é o último dia em que a prova vale.

`id`, `cadastro`, `fim` e `termo` guardam o que o cadastro trazia no dia da conferência (`em`): id da ficha, valor global, fim da vigência e assinatura do último termo. Se um deles mudar, o registro deixa de valer, o contrato volta à regra normal, e o cartão mostra o valor novo e o que mudou.
