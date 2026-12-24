# Contratos

- `contratos.json`: gravado pela montagem (motor/gof_contratos.py).
- `leitura_09dez2026.json`: artigo do amparo, gestor e fiscais lidos em 09/12/2026, na última coleta pela API desativada do Contratos.gov.br. A página pública não traz o artigo nem diz quais designações estão ativas; por isso a leitura fica guardada, com a data.
- `responsaveis.json`: gestor e fiscais com a situação da designação, lidos com login em 24/12/2026 (DF e AGR), só nome e função, sem CPF. É opcional: sem ele, ou para o contrato que ele não traz, vale a leitura de 09/12/2026. O endereço está em `config/om.json`, campo `responsaveis_leitura`.

Contrato em «possível sobreposição» volta às contagens quando a conferência é registrada em `config/contratos_natureza.json`, no campo `sobreposicao_conferida` (`{"UG": {"número": "prova"}}`). `valor_conferido` devolve às contagens um valor «a conferir» já provado no contrato assinado, e só enquanto o cadastro trouxer esse valor (`{"UG": {"número": {"valor": 1000.0, "prova": "..."}}}`). `fora_conferido`, no formato da sobreposição, cala o aviso de contrato em vigor só no Compras.gov.br quando a baixa já foi vista na ficha pública.
