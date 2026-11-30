<p align="center">
  <a href="https://marcelosaldanha-1978.github.io/painel-gof-df/"><img src="docs/img/hero.svg" alt="Painel GOF-DF: figura animada em que o CSV do Tesouro Gerencial chega com CPF inteiro, sai mascarado da ponte e segue até a página pública" width="100%"></a>
</p>

<p align="center">
  <a href="https://github.com/marcelosaldanha-1978/painel-gof-df/actions/workflows/montagem.yml"><img alt="Montagem e publicação" src="https://github.com/marcelosaldanha-1978/painel-gof-df/actions/workflows/montagem.yml/badge.svg"></a>
  <a href="https://github.com/marcelosaldanha-1978/painel-gof-df/actions/workflows/ci.yml"><img alt="CI (portões)" src="https://github.com/marcelosaldanha-1978/painel-gof-df/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://github.com/marcelosaldanha-1978/painel-gof-df/actions/workflows/vigia.yml"><img alt="Vigia" src="https://github.com/marcelosaldanha-1978/painel-gof-df/actions/workflows/vigia.yml/badge.svg"></a>
  <img alt="CPF: sempre mascarado" src="https://img.shields.io/badge/CPF-sempre%20mascarado-30d158">
  <img alt="Dado novo: a cada carga do TG" src="https://img.shields.io/badge/dado%20novo-a%20cada%20carga%20do%20TG-0a84ff">
  <img alt="3 OMDS, 6 UG" src="https://img.shields.io/badge/3%20OMDS-6%20UG-6e6e73">
</p>

<h3 align="center">
  <a href="https://marcelosaldanha-1978.github.io/painel-gof-df/">▶ Abrir o painel</a> ·
  <a href="https://marcelosaldanha-1978.github.io/painel-gof-df/dados.json">dados.json</a> ·
  <a href="https://github.com/marcelosaldanha-1978/painel-gof-df/tree/main/dados/painel">histórico das montagens</a> ·
  <a href="SECURITY.md">segurança</a>
</h3>

> [!NOTE]
> **No ar desde 26/11/2026.** Painel de gestão orçamentária e financeira da **Diretoria de Fabricação** (Exército Brasileiro). Acompanha o encerramento do exercício de 2026 da **DF**, do **AGR** e do **AGSP**, nas suas **6 UG**, pelo Calendário e pela Diretriz da Portaria SEF/C Ex nº 399/2026. Roda inteiro na nuvem, sem computador ligado e sem pessoa na rotina. A montagem roda todo dia e o dado novo chega a cada carga do Tesouro Gerencial.

<p align="center"><sub>
<a href="#como-funciona">Como funciona</a> ·
<a href="#as-regras-que-o-painel-aplica">Regras</a> ·
<a href="#as-três-omds-cada-uma-com-duas-ug">OMDS</a> ·
<a href="#um-dia-de-carga">Dia de carga</a> ·
<a href="#-os-avisos-do-encerramento">Avisos</a> ·
<a href="#-contratos-gestor-e-fiscais">Contratos</a> ·
<a href="#portões-antes-de-publicar">Portões</a> ·
<a href="#como-saber-todo-dia-que-está-funcionando">Saúde</a> ·
<a href="#automação">Automação</a> ·
<a href="SECURITY.md">Segurança</a>
</sub></p>

---

## O que o painel responde

<table>
<tr>
<td width="25%" align="center"><h3>⏳</h3><b>Quanto falta?</b><br><sub>Dias úteis, com feriados, até cada marco do Calendário da Portaria 399</sub></td>
<td width="25%" align="center"><h3>💰</h3><b>O que está em tela?</b><br><sub>Crédito disponível por UG, com o que está fora do prazo da Portaria em vermelho</sub></td>
<td width="25%" align="center"><h3>🧾</h3><b>O que falta liquidar, e de quem?</b><br><sub>A liquidar por UG, por NE e por favorecido, e o que está há mais de 60 dias</sub></td>
<td width="25%" align="center"><h3>📦</h3><b>E os restos a pagar?</b><br><sub>RPNP por ano de inscrição, nas duas UG de cada OMDS</sub></td>
</tr>
<tr>
<td width="25%" align="center"><h3>🚦</h3><b>O que pede ação agora?</b><br><sub>Avisos do encerramento por OMDS e UG; os avisos por NE abrem a lista das NE</sub></td>
<td width="25%" align="center"><h3>📑</h3><b>Quais contratos vencem?</b><br><sub>Contratos vigentes em 90, 180 e 365 dias, com o valor global como teto</sub></td>
<td width="25%" align="center"><h3>👤</h3><b>Quem fiscaliza?</b><br><sub>Gestor, fiscal técnico e fiscal administrativo de cada contrato, com o BI</sub></td>
<td width="25%" align="center"><h3>🛡️</h3><b>Posso confiar no número?</b><br><sub>A página só sai se o recálculo independente fechar ao centavo com o extrato</sub></td>
</tr>
</table>

<details>
<summary><b>📖 Siglas usadas aqui</b></summary>

| Sigla | Significado |
|---|---|
| **DF / AGR / AGSP** | Diretoria de Fabricação, Arsenal de Guerra do Rio e Arsenal de Guerra de São Paulo |
| **OMDS** | organização militar diretamente subordinada (aqui, as três acima) |
| **UG 160xxx / 167xxx** | as duas unidades gestoras de cada OMDS no SIAFI |
| **UGR / UGE / UASG** | UG responsável (que descentraliza o crédito), UG executora e unidade de compras |
| **NC / NE / OB** | nota de crédito, nota de empenho e ordem bancária |
| **ND** | natureza de despesa |
| **RPNP** | restos a pagar não processados |
| **TG / SIAFI** | Tesouro Gerencial, o *data warehouse* com os dados do SIAFI |
| **BI** | boletim interno (publica a designação do gestor e dos fiscais) |
| **Dtz / ev.** | item da Diretriz e evento do Calendário da Portaria 399/2026 |
| **PCA / EME** | Plano de Contratações Anual e Estado-Maior do Exército |

</details>

---

## Como funciona

A cadeia atravessa **três ambientes**, cada um com um dono e um limite: a conta Google do responsável (privada), a máquina do GitHub Actions (nova a cada montagem, apagada no fim) e a parte pública (a página e o repositório). Na figura, o ponto vermelho é o CSV como chega do TG, com CPF inteiro; ele fica verde quando a ponte mascara o CPF. O que vai sem máscara ao Drive privado (texto livre e crédito) não chega ao repositório nem à página.

<p align="center"><img src="docs/img/cadeia.svg" alt="Figura animada: o CSV sai do Tesouro Gerencial, passa pelo Gmail e pela ponte, que mascara o CPF, vai ao Drive privado, é lido pela montagem no GitHub Actions, passa pelos portões e vira a página" width="100%"></p>

| Etapa | O que acontece |
|---|---|
| **1. Tesouro Gerencial** | Assinaturas `PAINEL-DF-CONF-` mandam por e-mail os CSV de empenho e liquidação (emissão × execução por NE), da informação complementar da NE (traz o item 23 e a chave SIASG), da régua por UG (crédito em tela e RPNP), das NC recebidas, do crédito por UG, PI, ND e UGR, do RPNP por NE e do a liquidar por natureza. Cada carga chega na manhã seguinte ao dia útil do SIAFI, inclusive no sábado: em 26, 27 e 28/11 chegaram os dados de 25, 26 e 27/11. |
| **2. Ponte TG DF** | Um Apps Script lê o Gmail às 06h e às 11h. Mascara o CPF, tira o favorecido da emissão usada no B1 e grava tudo no Drive privado `PONTE_TG_SEM_PESSOA_DF`. O favorecido por NE vai num arquivo à parte, e o motor só o publica onde o config libera. |
| **3. Disparo** | Quando grava arquivo novo, a ponte aciona a montagem (`repository_dispatch` do tipo `csv-chegou`). |
| **4. Montagem** | O GitHub Actions lê o Drive com uma conta de serviço só de leitura e roda `gof_ponte_tg.py`, `gof_regua_tg.py`, `gof_rp_por_ano.py` e `gof_vedados_rpnp.py`. Coleta os contratos na API pública do Contratos.gov.br e usa o Portal da Transparência como reserva do B1. `gof_painel.py` monta a página e calcula os avisos (`gof_avisos.py`). |
| **5. Portões** | Rodam os portões 7, 2 e 1; depois da coleta, o 0 (config), o 3, o 4, o 5 e o 6 (abaixo). Se um reprova, nada é publicado. |
| **6. Página** | GitHub Pages: a página, o `dados.json` e o histórico em `dados/painel/<data>/` (a última montagem de cada dia), com `SHA256SUMS`. |

> [!TIP]
> **Se uma fonte falhar** durante a montagem (TG, régua, RPNP, aviso 8, Contratos.gov.br), aquele bloco mantém o arquivo anterior e a página sai com o resto atualizado. **Se o B1 do TG não fechar** com o item 23, fica o extrato anterior e a faixa de status mostra a data dele.

## As regras que o painel aplica

<p align="center"><img src="docs/img/regras.svg" alt="Figura animada com oito regras: B1 ao centavo, idade do dado, crédito em tela fora do prazo, saldo a liquidar há mais de 60 dias, saldo residual, avisos que entram e saem, fonte fora do ar e lacuna de fiscal" width="100%"></p>

| Regra | Quando muda | O que a página mostra |
|---|---|---|
| **B1 ao centavo** | o líquido do extrato não fecha com o item 23 (empenhado) do TG | fica o extrato anterior (ou o do Portal, se o TG estiver parado há mais de 2 dias úteis), e a faixa de status mostra a data |
| **Idade do dado** | a cada dia útil sem carga nova | faixa de status verde até 2 dias úteis, laranja de 3 a 5, vermelha acima de 5 |
| **Crédito em tela** | há crédito fora do prazo da Portaria 399 | o número principal da UG em vermelho |
| **Saldo parado** | NE com saldo a liquidar mais de 60 dias depois da emissão, mesmo com liquidação parcial | o aviso 5 e o valor «há +60 dias» da UG |
| **Saldo residual** | menos de R$ 100 a liquidar numa NE | o aviso 6: cancelar o saldo |
| **Avisos vivos** | a situação aparece ou se resolve | o aviso entra ou sai sozinho, na montagem seguinte |
| **Fonte fora do ar** | TG, régua, RPNP, aviso 8 ou Contratos.gov.br falham | só aquele bloco fica com o arquivo anterior |
| **Lacuna de fiscal** | contrato sem gestor ou sem fiscal técnico titular | a linha fixa em vermelho; sem administrativo, em cinza |

---

## As três OMDS, cada uma com duas UG

<p align="center"><img src="docs/img/omds.svg" alt="DF, AGR e AGSP com os brasões e as duas UG de cada uma" width="100%"></p>

| OMDS | UG 160 | UG 167 |
|---|---|---|
| **DF** · Diretoria de Fabricação | 160336 (também a UASG) | 167336 |
| **AGR** · Arsenal de Guerra do Rio | 160285 (também a UASG) | 167285 |
| **AGSP** · Arsenal de Guerra de São Paulo | 160529 (também a UASG) | 167529 |

Cada OMDS aparece com o seu brasão e as duas UG lado a lado. Em cada UG, o número principal é o **crédito em tela** (vermelho quando há crédito fora do prazo da Portaria). Abaixo vêm o empenhado e o % do recebido, o liquidado (em barra), o a liquidar (com o que está há mais de 60 dias) e os restos a pagar. Logo depois fica a caixa **Avisos do encerramento**, recolhida, com o resumo «N urgentes · M informativos».

<p align="center">
  <img src="docs/img/painel_omds_claro.png" alt="Cartão de uma OMDS no modo claro" width="49%">
  <img src="docs/img/painel_omds_escuro.png" alt="Cartão de uma OMDS no modo escuro" width="49%">
</p>

<p align="center"><img src="docs/img/painel_celular.png" alt="O painel no iPhone" width="30%"></p>

---

## Um dia de carga

<p align="center"><img src="docs/img/dia.svg" alt="Figura animada: um cursor percorre o dia; acendem a carga do TG antes das 06h, a ponte às 06h e a página por volta de 06h17; a agenda das 07:33 e das 12:33 fica de reserva" width="100%"></p>

Medido em 27, 28 e 29/11/2026, em horário de Brasília:

| Origem da montagem | Hora em que a página ficou pronta |
|---|---|
| **Evento da ponte** (06h) | 06h16 a 06h17, de 3 a 5 minutos depois da ponte |
| Agenda das 07:33 | 15h25 a 16h40: o GitHub atrasou a agenda em várias horas |
| Agenda das 12:33 | 19h17 a 20h45 |

A agenda (07:33 e 12:33, todos os dias) fica só como reserva. A segunda rodada da ponte, às 11h, pega a carga que chegar atrasada.

---

## O que a DF tem e o painel-mãe não tem

O motor é o mesmo do [painel GOF-BaApLog](https://github.com/marcelosaldanha-1978/painel-gof-baaplog), configurado por `config/om.json`. A DF liga blocos que lá estão desligados ou não existem (`rp_por_ano`, `contratos` e `vedados_rpnp`) e recebeu recursos que ainda não foram portados para lá.

| Recurso | DF | Onde no código |
|---|---|---|
| **Avisos do encerramento** por OMDS e UG, recalculados a cada montagem | ✅ 8 grupos, 12 regras | `motor/gof_avisos.py` e `motor/gof_vedados_rpnp.py` (só na DF) |
| Lista das NE por trás dos avisos por NE, aberta por toque (até 60 NE e «e mais N») | ✅ | `motor/gof_painel_modelo.html` |
| **Restos a pagar por ano** nas duas UG de cada OMDS, inclusive a UG zerada | ✅ | `motor/gof_rp_por_ano.py` e `motor/gof_painel_v24.js` |
| **A liquidar por favorecido**, agrupado por OMDS e UG | ✅ nome e CNPJ; CPF mascarado | `motor/gof_painel_v24.js` (`listaNE`) |
| **Contratos vigentes** com fornecedor, prazo e valor global como teto | ✅ | `motor/gof_contratos.py` |
| **Gestor e fiscais** de cada contrato, sem CPF, com o BI | ✅ | `gof_contratos.responsaveis()` |
| Carteira GCALC, atas do PNCP, capacidade em atas, dispensa e vínculo NE → pregão | ⛔ retirados em 30/11/2026 | blocos só do painel-mãe; o código e os workflows saíram deste repositório e ficam no histórico do git |

---

## 🚦 Os avisos do encerramento

<p align="center"><img src="docs/img/avisos.svg" alt="Figura animada: um cursor percorre os dias de 26/11 a 31/12 e a luz de cada aviso mostra a cor dele naquele dia" width="100%"></p>

Cada aviso entra quando a situação aparece e **some sozinho** quando se resolve. Vários mudam de cor quando o prazo se aproxima; têm cor fixa o RPNP até 2023 a liquidar, o crédito em tela, os mais de 60 dias, o residual e o RPNP de 2024 e de 2025 a liquidar. Vermelho e laranja são urgentes; azul e cinza, informativos. A caixa da página abre recolhida, com o número de urgentes e de informativos.

| # | Aviso | O que fazer e até quando | Fundamento no código | Lista das NE |
|---|---|---|---|---|
| 1 | RPNP inscrito até 2023 a liquidar | liquidar até 29/12; o que restar é cancelado em 31/12 | Portaria 399, ev. 26 e 27; Dtz 6.b.1; Dec. 93.872/1986, art. 68, § 7º | ✅ |
| 1 | RPNP de 2024 bloqueado | desbloquear até 23/12 o que teve execução iniciada | Portaria 399, ev. 19; Dtz 6.b.2; Dec. 93.872/1986, art. 68, §§ 4º e 5º | — |
| 1 | RPNP de 2024 a liquidar | priorizar a liquidação; cancelado em 31/12/2027 se não liquidado | Dtz 6.b.2; Dec. 93.872/1986, art. 68, § 7º | ✅ |
| 2 | Empenhos de 2026 a liquidar | indicar no SIAFI, de 01 a 23/12, as NE que vão a RPNP; a não indicada é anulada | Portaria 399, ev. 9, 20 e 32; Dec. 93.872/1986, art. 68, § 1º | ✅ |
| 3 | Liquidado e não pago | liquidar até 29/12 e emitir a OB até 14h de 30/12 | Portaria 399, ev. 27 e 28; Dtz 4.c.1 | — |
| 4 | Crédito em tela com prazo da NC | empenhar até 03/12 (04/12, se a UGR autorizou); sem empenho, recolher | Portaria 399, ev. 10 e 12 | — |
| 5 | NE sem liquidação há mais de 60 dias | avaliar novo fornecedor, devolução do crédito ou anulação | Dtz 6.d.1 e 6.e.1 | ✅ |
| 6 | NE com saldo residual (menos de R$ 100) | cancelar o saldo | Dtz 6.d.2 | ✅ |
| 7 | RPNP de 2025 a liquidar | reinscrito em 31/12/2026 e bloqueado em 30/06/2027 se não liquidado | Dtz 6.b.3; Dec. 93.872/1986, art. 68, § 2º | ✅ |
| 8 | Diárias, ajuda de custo, indenização de transporte, ressarcimento de passagens e suprimento de fundos a liquidar | não vão a RPNP: liquidar até 29/12 ou anular | Dtz 6.d.3; Portaria 399, ev. 27 | ✅ |

Há ainda duas regras de exceção no grupo 1: RPNP de 2023 ou anterior com saldo depois de 30/12 e RPNP antigo ainda bloqueado. A primeira pede conferir o cancelamento automático e a justificativa à UGR; a segunda, conferir a situação com o CGCFEx. As duas têm cor fixa.

O arquivo do aviso 8 só é regravado se a soma das contas 622920101 e 622920102 por UG fechar **ao centavo** com o item 24 (a liquidar) da régua do mesmo dia. Se não fechar, o aviso segue com o arquivo anterior.

---

## 👤 Contratos, gestor e fiscais

<p align="center"><img src="docs/img/contratos.svg" alt="Maquete das três linhas fixas e a situação das designações por OMDS em 30/11/2026" width="100%"></p>

A fonte é a API pública do Contratos.gov.br (`/contrato/{id}/responsaveis`), e só entram as designações **ativas**, na ordem de gestor, fiscal técnico, fiscal administrativo, fiscal setorial e fiscal requisitante (Decreto nº 11.246/2022, arts. 21 a 24). Cada contrato tem três linhas fixas, para a lacuna ficar à vista:

| Linha | Quando não há titular |
|---|---|
| **Gestor** · nome (subst. nome) · BI | 🔴 «não cadastrado», ou «sem titular» quando só há substituto |
| **Fiscal técnico** · nome (subst. nome) · BI | 🔴 idem; o «Fiscal» sem tipo ocupa esta linha como «Fiscal (tipo não informado)» |
| **Fiscal administrativo** · nome · BI | ⚪ em cinza: a figura pesa nos serviços com mão de obra dedicada |

O fiscal setorial e o requisitante aparecem só quando existem. O nome vem sem CPF: descarta-se o que a API põe antes do « - » (o CPF). O cartão de cada OMDS conta os contratos **sem fiscal titular ativo**.

**Em 30/11/2026** havia 128 contratos vigentes: 17 da DF, 59 do AGR e 52 do AGSP. Têm gestor titular e fiscal titular na linha do técnico (o «Fiscal» sem tipo entra nessa linha) 4 da DF, 1 do AGR e nenhum do AGSP; com o tipo «Fiscal técnico» explícito, só 1 da DF. Não têm designação nenhuma 3 da DF, 40 do AGR e 37 do AGSP. Nenhum dos 128 tem os três agentes titulares ao mesmo tempo.

---

## Como saber, todo dia, que está funcionando

<table>
<tr>
<td width="33%" valign="top"><h3>📋 Resumo da execução</h3>Cada montagem deixa na página da execução do Actions a <b>origem</b> (evento da ponte, agenda ou manual), se a montagem <b>passou para publicação</b>, a data do B1 e da régua e o resultado da ponte, da régua, do recálculo, do verificador e do navegador. Sem abrir log.</td>
<td width="33%" valign="top"><h3>👁️ Vigia</h3>Segunda e quinta, às 08:41, abre ou comenta a issue <b>VIGIA</b> se a montagem, o B1 ou a régua pararem mais de 2 dias úteis, ou se chegou dado novo e nenhuma montagem por evento deu certo em 5 dias úteis. Em outubro (1º/10 e a cada segunda e quinta) lembra de recadastrar as assinaturas do TG, que a STN cancela em 31/10.</td>
<td width="33%" valign="top"><h3>🏷️ Faixa de status</h3>No topo da página, a data do <b>empenho e liquidação</b> e a do <b>crédito em tela e RPNP</b>, com a cor da idade: verde até 2 dias úteis, laranja de 3 a 5 e vermelho acima de 5. Dado velho nunca se passa por novo.</td>
</tr>
</table>

---

## Portões antes de publicar

<p align="center"><img src="docs/img/portoes.svg" alt="Figura animada em duas rodadas: na primeira o config e os sete portões acendem em verde e a página sai; na segunda o portão 5 reprova e a página anterior fica" width="100%"></p>

| Portão | O que confere | Arquivo |
|---|---|---|
| 0 · config | o `config/om.json` está completo e coerente; o modo de CPF inteiro é recusado | `motor/verificar_config.py` |
| 7 · zizmor | segurança dos workflows (severidade e confiança mínimas «low») | `.github/workflows/` |
| 2 · lint | `ruff` no motor e nos testes | `motor/`, `tests/` |
| 1 · suíte | `pytest` | `tests/` |
| 3 · recálculo | refaz os números a partir do extrato e confere **ao centavo** | `motor/recalculo_independente.py` |
| 4 · JSON e hash | o JSON embutido na página é o `dados.json`, com o hash certo | `motor/verificar_saida.py` |
| 5 · dado pessoal | nenhum CPF inteiro e nenhum favorecido fora do lugar autorizado | `motor/verificar_saida.py` |
| 6 · navegador | a 390 px (iPhone) e a 1280 px: nada passa da borda, nenhum erro de JavaScript, nenhum pedido externo | `motor/prova_navegador.py` |

Na montagem a ordem é 7, 2 e 1; depois a coleta das fontes; então 0, a montagem da página, 3, 4 e 5; por fim, 6. Todos passam: publica. Um reprova: nada é publicado e fica a página anterior.

**Travas de conteúdo**, aplicadas antes de o dado entrar:

- **B1 (empenho e liquidação):** o líquido tem de conferir **ao centavo** com o item 23 (empenhado) do TG; senão, fica o extrato anterior.
- **RPNP por ano:** a soma por UG tem de bater **ao centavo** com o item 43 da régua do mesmo dia, e a soma das contas 531 tem de igualar a das contas 631 em cada NE.
- **Aviso 8:** soma por UG igual ao item 24 da régua, ao centavo; senão, fica o arquivo anterior.
- **Contratos:** se a API falhar numa OMDS, ela sai com ressalva; se falhar em todas, fica o arquivo anterior.

---

## Calendário que baliza a página (Portaria SEF/C Ex nº 399/2026)

| Data | Evento | Papel |
|---|---|---|
| 25/11 | data-limite para a UGE emitir NE e nomear em BI quem indica RPNP (ev. 6 e 7) | UGE |
| 26/11 | a UGR recolhe todo o crédito que restar em tela (ev. 8) | UGR |
| 03/12 | data-limite de NE dos créditos remanejados (ev. 10) | UGE |
| 04/12 | última NC do EME ou da UGR (ev. 11) | UGR |
| 15/12 | fase interna das demandas do PCA 2027 concluída (ev. 16) | UGE |
| 01 a 23/12 | indicação no SIAFI das NE a inscrever em RPNP; até 23/12, desbloqueio de RPNP de 2024 (ev. 19 e 20) | UGE |
| 30/12 | liquidar RPNP inscrito até 2023; OB até 14h; anular NE não indicadas (ev. 26, 28 e 32) | UGE |

O calendário fica em `config/calendario/encerramento_2026.json`. As datas dos avisos (como o 29/12 para liquidar o que ainda se paga no ano) ficam no `PADRAO` de `motor/gof_avisos.py` e podem ser trocadas pela chave opcional `datas_avisos` do calendário.

---

## Automação

| | Workflow | Quando (Brasília) | O que faz |
|---|---|---|---|
| 🟢 | `montagem.yml` | por evento da ponte (06h e 11h); agenda 07:33 e 12:33, todos os dias; manual | ponte do TG, régua, RPNP, aviso 8, contratos, Portal, portões e publicação; resumo da execução |
| 🔵 | `ci.yml` | push na `main`, pull request e manual | portões 1, 2 e 7, montagem de prova com recálculo, verificador e navegador |
| 🟡 | `vigia.yml` | segunda e quinta 08:41; 1º de outubro | abre issue se a cadeia parar ou se a ponte não acionar a montagem; lembra das assinaturas do TG |
| ⚪ | `diag-contratos.yml` | só manual | diagnóstico, só de leitura, da conexão com o Contratos.gov.br a partir do GitHub |

<details>
<summary><b>🔧 30/11/2026: por que a coleta de contratos falhava na nuvem</b></summary>

O runner do GitHub usa o Python 3.14, com o OpenSSL 3.5. Essa versão oferece por padrão a troca de chaves pós-quântica X25519MLKEM768. O servidor `contratos.comprasnet.gov.br` derruba essa conexão («Connection reset by peer»). No computador local, com o OpenSSL 3.0, a chave nova não é oferecida e a coleta funcionava. O `diag-contratos.yml` testa as três UG 160 com e sem a chave nova. A correção (`contexto_tls()` em `motor/gof_http.py`) limita os grupos a X25519, P-256 e P-384. A montagem de 30/11 coletou os 128 contratos na nuvem, sem ressalva.

</details>

---

<details>
<summary><b>📂 Fontes e dados (<code>dados/</code>)</b></summary>

- `execucao/`: extrato da execução (B1) gerado pela ponte do TG, com NE, UG, data, valor e modalidade. O líquido confere com o item 23.
- `liquidacao/ultimo.json`: empenhado, liquidado, a liquidar e mais de 60 dias por UG e OMDS; com o favorecido liberado no config, também por NE.
- `encerramento/regua.json`: crédito em tela e RPNP por UG (régua do TG).
- `encerramento/rp_por_ano.json`: RPNP por UG e ano de inscrição.
- `encerramento/vedados_rpnp.json`: o que não pode ir a RPNP (diárias, ajuda de custo, indenização de transporte, ressarcimento de passagens e suprimento de fundos), por NE, sem pessoa.
- `contratos/contratos.json`: contratos vigentes e responsáveis (nome sem CPF e BI).
- `portal/`: extrato do Portal da Transparência, reserva do B1.
- `painel/<data>/`: a última montagem de cada dia (dados.json, index.html e SHA256SUMS); `painel/ultimo/` é a vigente.

O CSV original do Tesouro Gerencial nunca entra neste repositório. Ele fica no Gmail e no Drive privado da ponte.

</details>

<details>
<summary><b>👤 Dados pessoais: o que aparece e o que não aparece</b></summary>

Por decisão do responsável pelo painel, o config da DF libera o **favorecido** (`dados_pessoais.favorecido: true`). Nome e CNPJ aparecem nos detalhes por NE e nos contratos, como no Portal da Transparência. Por isso o favorecido das NE com saldo e dos RPNP, e o fornecedor dos contratos, ficam também nos JSON deste repositório e no histórico público do git, com o CPF mascarado.

- **CPF de pessoa física sempre mascarado** (`***.ddd.ddd-**`), na ponte e de novo no motor. O modo «completo» é recusado pelo `verificar_config.py`.
- **Gestor e fiscais:** só o nome e o BI. O CPF que a API traz junto do nome é cortado antes de gravar.
- O verificador de saída reprova a publicação se achar CPF inteiro ou a chave `favorecido` fora dos detalhes autorizados.

Detalhes em [SECURITY.md](SECURITY.md).

</details>

<details>
<summary><b>🤖 Para leitura por máquina</b></summary>

A página monta os números por JavaScript. Quem lê sem executar script (agentes, busca, WebFetch) deve usar o [`dados.json`](https://marcelosaldanha-1978.github.io/painel-gof-df/dados.json), o mesmo JSON embutido na página (hash no rodapé).

</details>

<details>
<summary><b>💻 Rodar localmente</b></summary>

```bash
pip install -r requirements.txt
python motor/verificar_config.py                     # portão 0: config da DF
python -m pytest -q                                  # portão 1: suíte
python -m ruff check motor tests                     # portão 2: lint
python motor/gof_painel.py --extrato dados/execucao/ultimo.json --saida saida
python motor/recalculo_independente.py --dados saida/dados.json --extrato dados/execucao/ultimo.json   # portão 3
python motor/verificar_saida.py --saida saida        # portões 4 e 5
python motor/prova_navegador.py --saida saida        # portão 6
```

</details>

---

<sub>As figuras são SVG animados por CSS, sem script; quem pede menos movimento no sistema operacional as vê paradas. Geradas a partir dos dados e do código deste repositório.</sub>

<sub>Cadeia isolada da BaApLog: repositório, conta de serviço, pasta do Drive, assuntos de e-mail e token de disparo próprios. Este repositório é a fonte do <b>código</b> do painel da DF; a governança e as decisões ficam na pasta do projeto. Segurança: <a href="SECURITY.md">SECURITY.md</a>. Normas: Lei nº 4.320/1964, Lei nº 14.133/2021, Decreto nº 93.872/1986, Decreto nº 11.246/2022 e Portaria SEF/C Ex nº 399/2026.</sub>
