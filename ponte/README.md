# Ponte do TG padrão

Código único que leva as assinaturas do Tesouro Gerencial (e-mail do SERPRO) para a pasta privada do Drive que a montagem lê. É o mesmo arquivo em todas as OM; o que muda fica só na configuração da OM.

| Arquivo | O que é |
|---|---|
| `PonteTG.gs` | código único. Não se edita por OM. |
| `config/<om>.gs` | configuração da OM (`PONTE_TG_CONFIG`): pasta, conta de serviço, prefixo, repositório, favorecido e assuntos com versão fixa. No Apps Script, vira o arquivo `PonteTG_config.gs`. |
| `testes/rodar.js` | roda as funções puras no Node, para o CI (`tests/test_ponte_padrao.py`) e para a conferência local com os CSV reais. |
| `appsscript.json` | manifesto do projeto do Apps Script (fuso de Brasília, V8). |

## Regras

1. **Um projeto do Apps Script por OM**, nunca duas OM no mesmo projeto. A trava (`ponteTGConferirConfig_`) exige `OUTRAS_OM` declarada e recusa rodar se pasta, prefixo, repositório, conta de serviço ou projeto do Google Cloud colidirem com os de outra OM declarada em `OUTRAS_OM`.
2. **Favorecido: a regra é manter os dados como vêm do TG, só com o CPF mascarado** (`***.ddd.ddd-**`, padrão do Portal da Transparência). O painel é ferramenta de gestão de quem o opera (decisão do usuário, 01/12/2026). É o modo `mascarar`, que vale sem o campo `FAVORECIDO`. Nele, RPNP por NE e A liquidar seguem com a coluna do favorecido; na Emissão, o favorecido vai num arquivo à parte (`<dia>_favorecido_por_ne.tsv`), porque o motor lê o par no leiaute de 11 colunas. `cortar` tira nome e documento de tudo e é **exceção**: exige `MOTIVO_CORTAR` (hoje só a BaApLog, que não migra). O modo tem de bater com `dados_pessoais.favorecido` do `config/om.json` do painel: `true` para a regra (o teste confere).
3. **O corte é pelo nome do cabeçalho**, nunca pela posição. Sai a coluna com rótulo de pessoa e as companheiras sem rótulo à direita dela: no TG, «NE CCor - Favorecido» ocupa nome e CPF/CNPJ. Sem a coluna, nada é gravado (só o A liquidar pode ser dispensado pela OM, em `DISPENSA_CORTE`). Linha com largura diferente do cabeçalho também recusa o arquivo. Na Emissão, o leiaute que sobra é conferido contra o que o motor lê.
4. **Assunto com versão fixa** (`… (v1.0`): casa só o relatório vigente. Na troca de versão ou de ano (P-017), muda-se o assunto na configuração no mesmo ato em que a assinatura antiga é cancelada.
5. **Publicar** no Apps Script só com ok do titular e com o diff mostrado antes. Ao trocar de versão: colar `PonteTG.gs` e `PonteTG_config.gs`, apagar o arquivo antigo, executar `ponteTGTestarTrava()`, `ponteTGTestarCortes()` e `ponteTGInstalar()`. A instalação troca os acionadores das versões anteriores (`v2PonteTGDF`, `v2PonteTG` e, até a v1.4, `ponteTG` às 06h e 11h) por um só, de hora em hora, de `ponteTGPassada` (v1.5: a janela 05h–13h fica no código). A v1.5 pede uma autorização nova (envio de e-mail; desde o PR #30 o endereço vem dos e-mails do TG, sem ler a conta do script); depois, em Acionadores, deixar o aviso de falha «imediatamente».
6. **Vigia (v1.5; v1.6).** Cada passada roda a ponte (busca curta; passada completa às 07h ou quando há e-mail novo) e o vigia: estados da cadeia com e-mail só na mudança e um «OK» por dia útil; batimento `vigia_estado.json` e registro `chegadas.csv` na pasta. Conferência sem efeito: `vigiarSimulado('AAAA-MM-DD HH:mm')`. Desenho e decisões: PAINEL GOF DF, LOG-184 a 191. **v1.6:** um lote que faltou e não foi coberto por lote mais novo segue em alarme nos dias seguintes (TG não entregou ou incompleto, com a data do lote), sem o falso «voltou ao normal» na segunda depois de um sábado sem lote (LOG-194). O estado gravado leva o dia do lote (`VIGIA_ESTADO` = «ESTADO@dia»): falha nova em outro lote avisa de novo (montagem, bloco e disparo: um aviso por lote), e a mesma falha arrastada fica em silêncio (o erro persistente da passada da ponte avisa uma vez só). Em 23/12 e 30/12 o lembrete avisa que o vigia espera lote em 25/12 e 01/01 (em 20/11/2026, feriado, o TG entregou) (LOG-196).
7. **Alerta da troca de etiqueta (v1.7).** Opção da OM: `ETIQUETA: { CHAVE, UGS }` na configuração, com a chave de uma assinatura copiada do «Crédito e empenho por UG PI ND e UGR». Sem a opção, nada roda (hoje só a DF a tem; na BaApLog o `credito_por_nc` é outro relatório). A cada passada, se há entrega nova da chave, compara as duas entregas mais recentes da pasta, por célula UG × UGR × PI × GND (1º dígito da ND), e calcula o desvio = item 15 − item 19 − item 23. Colunas pelo código do cabeçalho; cabeçalho fora do esperado falha fechado. Se algum desvio mudou, manda um e-mail ao dono com o desvio de antes e de agora e os itens 15, 19 e 23 que mudaram (até 40 células). Anulação e devolução também mudam o desvio, por isso o e-mail traz os três itens. O e-mail é privado: nada vai para a pasta, o motor ou a página. Estado: `ETIQUETA_DIA` (última entrega conferida, gravada só depois do e-mail); falha vira texto no log da passada e um e-mail de falha por dia (`ETIQUETA_ERRO_DIA`), sem derrubar a ponte. A primeira entrega depois da publicação é só a base, sem e-mail, se for a única na pasta. Desenho: PAINEL GOF DF, LOG-073 e LOG-200; testes com as entregas reais de 29/11 a 03/12/2026 (`tests/test_etiqueta_ponte.py`).

## Testes

```
python -m pytest tests/test_ponte_padrao.py -q
```

As amostras em `tests/dados/ponte/` são CSV reais do TG com título, filtro e cabeçalho verbatim. O favorecido foi trocado por nome e documento fictícios, porque o repositório é público. Os CSV reais completos ficam fora do git, nas pastas de evidências dos projetos.
