<p align="center"><picture>
  <source media="(prefers-reduced-motion: reduce) and (max-width: 599px) and (prefers-color-scheme: light)" srcset="docs/img/gof-escudo-fixo-cel-claro.svg">
  <source media="(prefers-reduced-motion: reduce) and (max-width: 1199px) and (prefers-color-scheme: light)" srcset="docs/img/gof-escudo-fixo-tablet-claro.svg">
  <source media="(prefers-reduced-motion: reduce) and (max-width: 599px)" srcset="docs/img/gof-escudo-fixo-cel.svg">
  <source media="(prefers-reduced-motion: reduce) and (max-width: 1199px)" srcset="docs/img/gof-escudo-fixo-tablet.svg">
  <source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: light)" srcset="docs/img/gof-escudo-fixo-claro.svg">
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/img/gof-escudo-fixo.svg">
  <source media="(max-width: 599px) and (prefers-color-scheme: light)" srcset="docs/img/gof-escudo-cel-claro.svg">
  <source media="(max-width: 1199px) and (prefers-color-scheme: light)" srcset="docs/img/gof-escudo-tablet-claro.svg">
  <source media="(max-width: 599px)" srcset="docs/img/gof-escudo-cel.svg">
  <source media="(max-width: 1199px)" srcset="docs/img/gof-escudo-tablet.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/img/gof-escudo-claro.svg">
  <img src="docs/img/gof-escudo.svg" alt="Proteção dos dados do GOF-DF. Privacidade, integridade e continuidade da coleta à publicação." width="100%">
</picture></p>

# Política de segurança

**[Relatar uma vulnerabilidade em privado](https://github.com/marcelosaldanha-1978/painel-gof-df/security/advisories/new)　·　[Voltar ao Painel GOF-DF](README.md)**

O Painel GOF-DF publica dados de gestão orçamentária, financeira e contratual. Os controles acompanham o percurso dos dados desde o recebimento dos relatórios até a página disponível para consulta.

[Privacidade](#privacidade) · [Acessos](#acessos) · [Integridade](#integridade) · [Continuidade](#continuidade) · [Monitoramento](#monitoramento) · [Comunicação](#comunicação)

> **Para comunicar uma questão de segurança**, use o canal privado acima. Informe a página, a seção e o comportamento observado. Omita dados pessoais, credenciais e qualquer conteúdo que permita acesso a recursos privados.

<p align="center"><picture>
  <source media="(prefers-reduced-motion: reduce) and (max-width: 599px) and (prefers-color-scheme: light)" srcset="docs/img/gof-protecao-fixo-cel-claro.svg">
  <source media="(prefers-reduced-motion: reduce) and (max-width: 1199px) and (prefers-color-scheme: light)" srcset="docs/img/gof-protecao-fixo-tablet-claro.svg">
  <source media="(prefers-reduced-motion: reduce) and (max-width: 599px)" srcset="docs/img/gof-protecao-fixo-cel.svg">
  <source media="(prefers-reduced-motion: reduce) and (max-width: 1199px)" srcset="docs/img/gof-protecao-fixo-tablet.svg">
  <source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: light)" srcset="docs/img/gof-protecao-fixo-claro.svg">
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/img/gof-protecao-fixo.svg">
  <source media="(max-width: 599px) and (prefers-color-scheme: light)" srcset="docs/img/gof-protecao-cel-claro.svg">
  <source media="(max-width: 1199px) and (prefers-color-scheme: light)" srcset="docs/img/gof-protecao-tablet-claro.svg">
  <source media="(max-width: 599px)" srcset="docs/img/gof-protecao-cel.svg">
  <source media="(max-width: 1199px)" srcset="docs/img/gof-protecao-tablet.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/img/gof-protecao-claro.svg">
  <img src="docs/img/gof-protecao.svg" alt="Da validação à página. A rotina testa o código e verifica os fluxos de automação. O sistema verifica o CPF mascarado, o cálculo e a integridade. Depois dos testes no navegador, a nova versão vai ao ar." width="100%">
</picture></p>

## Privacidade

A ponte do Tesouro Gerencial aplica a máscara de CPF antes de gravar os arquivos de trabalho no Google Drive. Durante a montagem, o motor repete o tratamento. Antes da publicação, o verificador inspeciona a página e o arquivo de dados.

<p align="center"><picture>
  <source media="(prefers-reduced-motion: reduce) and (max-width: 599px) and (prefers-color-scheme: light)" srcset="docs/img/gof-seguranca-fixo-cel-claro.svg">
  <source media="(prefers-reduced-motion: reduce) and (max-width: 1199px) and (prefers-color-scheme: light)" srcset="docs/img/gof-seguranca-fixo-tablet-claro.svg">
  <source media="(prefers-reduced-motion: reduce) and (max-width: 599px)" srcset="docs/img/gof-seguranca-fixo-cel.svg">
  <source media="(prefers-reduced-motion: reduce) and (max-width: 1199px)" srcset="docs/img/gof-seguranca-fixo-tablet.svg">
  <source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: light)" srcset="docs/img/gof-seguranca-fixo-claro.svg">
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/img/gof-seguranca-fixo.svg">
  <source media="(max-width: 599px) and (prefers-color-scheme: light)" srcset="docs/img/gof-seguranca-cel-claro.svg">
  <source media="(max-width: 1199px) and (prefers-color-scheme: light)" srcset="docs/img/gof-seguranca-tablet-claro.svg">
  <source media="(max-width: 599px)" srcset="docs/img/gof-seguranca-cel.svg">
  <source media="(max-width: 1199px)" srcset="docs/img/gof-seguranca-tablet.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/img/gof-seguranca-claro.svg">
  <img src="docs/img/gof-seguranca.svg" alt="O CPF passa por mascaramento na ponte e no motor. O verificador examina a página e os dados antes da publicação." width="100%">
</picture></p>

*Exemplo ilustrativo das cinco camadas de proteção, do tratamento na origem à supervisão da página publicada.*

| Informação | Tratamento na página |
|---|---|
| Nome do favorecido e CNPJ | Aparecem nos detalhes de gestão previstos para as notas e os contratos. |
| CPF de pessoa física | Aparece mascarado, inclusive quando incorporado ao nome de um fornecedor individual. |
| Gestor e fiscais | A ficha apresenta nome e referência ao boletim interno (BI), quando disponíveis, sem CPF. |
| Arquivos de trabalho | Permanecem separados da página e do arquivo público de dados. |

A página reúne os dados necessários à consulta no próprio conteúdo publicado. O navegador do visitante não precisa de credenciais das fontes para exibir os indicadores.

## Acessos

O recebimento dos relatórios, a montagem e a publicação ocorrem em ambientes distintos. A integração entre eles usa permissões específicas para cada tarefa.

<p align="center"><picture>
  <source media="(prefers-reduced-motion: reduce) and (max-width: 599px) and (prefers-color-scheme: light)" srcset="docs/img/gof-fronteiras-fixo-cel-claro.svg">
  <source media="(prefers-reduced-motion: reduce) and (max-width: 1199px) and (prefers-color-scheme: light)" srcset="docs/img/gof-fronteiras-fixo-tablet-claro.svg">
  <source media="(prefers-reduced-motion: reduce) and (max-width: 599px)" srcset="docs/img/gof-fronteiras-fixo-cel.svg">
  <source media="(prefers-reduced-motion: reduce) and (max-width: 1199px)" srcset="docs/img/gof-fronteiras-fixo-tablet.svg">
  <source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: light)" srcset="docs/img/gof-fronteiras-fixo-claro.svg">
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/img/gof-fronteiras-fixo.svg">
  <source media="(max-width: 599px) and (prefers-color-scheme: light)" srcset="docs/img/gof-fronteiras-cel-claro.svg">
  <source media="(max-width: 1199px) and (prefers-color-scheme: light)" srcset="docs/img/gof-fronteiras-tablet-claro.svg">
  <source media="(max-width: 599px)" srcset="docs/img/gof-fronteiras-cel.svg">
  <source media="(max-width: 1199px)" srcset="docs/img/gof-fronteiras-tablet.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/img/gof-fronteiras-claro.svg">
  <img src="docs/img/gof-fronteiras.svg" alt="Das fontes ao ambiente privado, ao processamento temporário e à página pública. Cada passagem tem permissões próprias." width="100%">
</picture></p>

| Serviço | Função e limite de acesso |
|---|---|
| Gmail e Google Apps Script | Identificam as entregas do Tesouro Gerencial, tratam os arquivos e solicitam a montagem. |
| Google Drive | A conta usada pela montagem tem acesso de leitura à pasta de entrada. |
| Portal da Transparência | Consulta de reserva do extrato de empenhos durante a montagem. |
| Contratos.gov.br, Compras.gov.br e PNCP | Consultas sem login aos registros públicos conforme o fluxo descrito no [README](README.md#contratos). |
| GitHub Actions | Executa a montagem em ambiente temporário e grava o histórico pelo trabalho autorizado. |
| GitHub Pages | Distribui a página e os dados conferidos. |

### Credenciais e responsabilidades

Os segredos de integração ficam nas áreas próprias de configuração dos serviços, separados do código, das figuras e dos dados públicos. O acesso de leitura do Drive é independente da permissão de gravação do histórico.

O disparo da ponte usa uma credencial restrita ao repositório da DF. A permissão de conteúdo associada ao disparo inclui escrita nesse repositório. A publicação no GitHub Pages usa autorização própria no trabalho de implantação.

## Integridade

A configuração da organização é validada antes da publicação. Outros sete controles verificam o código, os dados e a página. A numeração identifica cada controle no processo de montagem.

<p align="center"><picture>
  <source media="(prefers-reduced-motion: reduce) and (max-width: 599px) and (prefers-color-scheme: light)" srcset="docs/img/gof-portoes-fixo-cel-claro.svg">
  <source media="(prefers-reduced-motion: reduce) and (max-width: 1199px) and (prefers-color-scheme: light)" srcset="docs/img/gof-portoes-fixo-tablet-claro.svg">
  <source media="(prefers-reduced-motion: reduce) and (max-width: 599px)" srcset="docs/img/gof-portoes-fixo-cel.svg">
  <source media="(prefers-reduced-motion: reduce) and (max-width: 1199px)" srcset="docs/img/gof-portoes-fixo-tablet.svg">
  <source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: light)" srcset="docs/img/gof-portoes-fixo-claro.svg">
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/img/gof-portoes-fixo.svg">
  <source media="(max-width: 599px) and (prefers-color-scheme: light)" srcset="docs/img/gof-portoes-cel-claro.svg">
  <source media="(max-width: 1199px) and (prefers-color-scheme: light)" srcset="docs/img/gof-portoes-tablet-claro.svg">
  <source media="(max-width: 599px)" srcset="docs/img/gof-portoes-cel.svg">
  <source media="(max-width: 1199px)" srcset="docs/img/gof-portoes-tablet.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/img/gof-portoes-claro.svg">
  <img src="docs/img/gof-portoes.svg" alt="A configuração e os sete controles de código, cálculo, privacidade e navegador antecedem a publicação." width="100%">
</picture></p>

| Controle | O que verifica |
|---|---|
| 0 · Configuração | Coerência das unidades, das opções de exibição e do tratamento de dados pessoais. |
| 1 · pytest | Comportamento esperado das regras do painel. |
| 2 · Ruff | Consistência do código Python. |
| 3 · Recálculo | Totais financeiros, liquidação, restos a pagar e contagem de contratos. |
| 4 · Dados | Correspondência entre o JSON da página, o arquivo publicado e o resumo de integridade. |
| 5 · Privacidade | Máscara de CPF e exibição do favorecido apenas nos campos autorizados. |
| 6 · Navegador | Renderização em celular e computador, erros de JavaScript e requisições externas durante a carga. |
| 7 · zizmor | Configuração de segurança dos fluxos do GitHub Actions. |

A nova versão segue para publicação quando os controles obrigatórios são aprovados. A versão publicada permanece disponível durante a preparação da próxima montagem.

### Código e dependências

Os fluxos definem leitura de conteúdo como permissão geral. O trabalho que mantém o histórico recebe escrita de conteúdo. O trabalho de publicação usa as permissões do Pages e a identidade temporária do GitHub via OpenID Connect (OIDC). A mesma identidade temporária abre a segunda via de leitura dos contratos: o serviço só atende a montagem deste repositório, só repassa consultas públicas previstas e não guarda conteúdo.

As Actions são referenciadas pelo identificador completo da revisão do código. O checkout dispensa a persistência das credenciais. O Dependabot agrupa propostas de atualização das Actions para revisão e testes.

[Ver fluxos de automação](https://github.com/marcelosaldanha-1978/painel-gof-df/tree/main/.github/workflows) · [Ver validação da saída](https://github.com/marcelosaldanha-1978/painel-gof-df/blob/main/motor/verificar_saida.py) · [Ver histórico diário](https://github.com/marcelosaldanha-1978/painel-gof-df/tree/main/dados/painel)

## Continuidade

**Painel público.** O sistema registra a data de cada fonte e preserva a referência anterior conforme as regras do bloco. Nos contratos, a preservação pode ocorrer por unidade. Sem a página pública do Contratos.gov.br, a rotina parte da última leitura, confere prazos e contratos novos no Compras.gov.br e no PNCP e avisa na página. Lista incompleta ou que encolha pela metade é recusada. O histórico diário e os manifestos permitem comparar versões.

**Conferência interna.** O Cloudflare Workers organiza as entradas da consulta de contratos. A rotina confere data, unidade, quantidade e integridade antes de cruzar os registros. O Google Apps Script coordena a análise e evita gravações simultâneas.

<p align="center"><picture>
  <source media="(prefers-reduced-motion: reduce) and (max-width: 599px) and (prefers-color-scheme: light)" srcset="docs/img/gof-salvaguardas-fixo-cel-claro.svg">
  <source media="(prefers-reduced-motion: reduce) and (max-width: 1199px) and (prefers-color-scheme: light)" srcset="docs/img/gof-salvaguardas-fixo-tablet-claro.svg">
  <source media="(prefers-reduced-motion: reduce) and (max-width: 599px)" srcset="docs/img/gof-salvaguardas-fixo-cel.svg">
  <source media="(prefers-reduced-motion: reduce) and (max-width: 1199px)" srcset="docs/img/gof-salvaguardas-fixo-tablet.svg">
  <source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: light)" srcset="docs/img/gof-salvaguardas-fixo-claro.svg">
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/img/gof-salvaguardas-fixo.svg">
  <source media="(max-width: 599px) and (prefers-color-scheme: light)" srcset="docs/img/gof-salvaguardas-cel-claro.svg">
  <source media="(max-width: 1199px) and (prefers-color-scheme: light)" srcset="docs/img/gof-salvaguardas-tablet-claro.svg">
  <source media="(max-width: 599px)" srcset="docs/img/gof-salvaguardas-cel.svg">
  <source media="(max-width: 1199px)" srcset="docs/img/gof-salvaguardas-tablet.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/img/gof-salvaguardas-claro.svg">
  <img src="docs/img/gof-salvaguardas.svg" alt="Versões protegidas. A gravação alterna entre duas posições para preservar a versão anterior. O sistema relê os dados e verifica a integridade do conteúdo. A rotina seleciona a versão conferida como referência interna." width="100%">
</picture></p>

O Cloudflare D1 guarda duas versões alternadas da prévia. A rotina recupera a versão de referência, grava na outra posição e confere a releitura antes da troca. O Google Apps Script também conserva uma cópia compactada do modelo e da proposta. Essa alternância protege a passagem entre versões. O histórico público diário segue um fluxo separado.

## Monitoramento

<p align="center"><picture>
  <source media="(prefers-reduced-motion: reduce) and (max-width: 599px) and (prefers-color-scheme: light)" srcset="docs/img/gof-monitoramento-fixo-cel-claro.svg">
  <source media="(prefers-reduced-motion: reduce) and (max-width: 1199px) and (prefers-color-scheme: light)" srcset="docs/img/gof-monitoramento-fixo-tablet-claro.svg">
  <source media="(prefers-reduced-motion: reduce) and (max-width: 599px)" srcset="docs/img/gof-monitoramento-fixo-cel.svg">
  <source media="(prefers-reduced-motion: reduce) and (max-width: 1199px)" srcset="docs/img/gof-monitoramento-fixo-tablet.svg">
  <source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: light)" srcset="docs/img/gof-monitoramento-fixo-claro.svg">
  <source media="(prefers-reduced-motion: reduce)" srcset="docs/img/gof-monitoramento-fixo.svg">
  <source media="(max-width: 599px) and (prefers-color-scheme: light)" srcset="docs/img/gof-monitoramento-cel-claro.svg">
  <source media="(max-width: 1199px) and (prefers-color-scheme: light)" srcset="docs/img/gof-monitoramento-tablet-claro.svg">
  <source media="(max-width: 599px)" srcset="docs/img/gof-monitoramento-cel.svg">
  <source media="(max-width: 1199px)" srcset="docs/img/gof-monitoramento-tablet.svg">
  <source media="(prefers-color-scheme: light)" srcset="docs/img/gof-monitoramento-claro.svg">
  <img src="docs/img/gof-monitoramento.svg" alt="O vigia da ponte informa a hora no rodapé. O HC02 confere o bloco público de contratos. O monitor da prévia privada verifica as entradas e a saída. Cada monitor envia seu próprio sinal ao Healthchecks." width="100%">
</picture></p>

O vigia da ponte acompanha as entregas no Gmail, a gravação no Drive e a página publicada. O rodapé mostra a hora da última conferência.

O monitor independente HC02 confere se a página no ar é a mesma do manifesto da montagem, se as contagens e os totais dos contratos fecham e se a montagem e a coleta são recentes. Para saber de quando são os contratos, consulte a data da coleta de cada unidade.

Na prévia privada, outro Worker confere os registros de entrada e a integridade da saída. O Healthchecks acompanha os sinais dos dois monitores separadamente e envia alertas por e-mail quando o sinal esperado não chega dentro da tolerância.

## Comunicação

**Segurança e privacidade.** Use o [relato privado do GitHub](https://github.com/marcelosaldanha-1978/painel-gof-df/security/advisories/new). Indique onde observou o comportamento, como reproduzi-lo com um exemplo fictício e qual informação pode ser afetada. Evite enviar relatórios brutos, documentos pessoais ou capturas sem ocultação.

**Correções de conteúdo e navegação.** Para comunicar um texto impreciso ou um problema de exibição, [abra uma issue](https://github.com/marcelosaldanha-1978/painel-gof-df/issues/new). Informe a seção, o navegador e a data de referência, sem incluir conteúdo sensível.

A análise de segurança abrange a identificação do alcance, a proteção dos acessos envolvidos, a correção e a verificação da nova saída. Quando necessário, o responsável avalia também o histórico publicado e incorpora o caso aos testes.

[Voltar ao guia do painel](README.md) · [Consultar o painel](https://marcelosaldanha-1978.github.io/painel-gof-df/)
