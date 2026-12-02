<p align="center">
  <a href="https://marcelosaldanha-1978.github.io/painel-gof-df/"><picture>
    <source media="(prefers-color-scheme: light)" srcset="docs/img/hero-claro.svg">
    <img src="docs/img/hero.svg" alt="Painel GOF-DF: figura animada em que o CSV do Tesouro Gerencial chega com CPF inteiro, sai mascarado da ponte, passa pelos portões e vira a página pública" width="100%">
  </picture></a>
</p>

<p align="center">
  <a href="https://github.com/marcelosaldanha-1978/painel-gof-df/actions/workflows/montagem.yml"><img alt="Montagem e publicação" src="https://github.com/marcelosaldanha-1978/painel-gof-df/actions/workflows/montagem.yml/badge.svg"></a>
  <a href="https://github.com/marcelosaldanha-1978/painel-gof-df/actions/workflows/ci.yml"><img alt="CI (portões)" src="https://github.com/marcelosaldanha-1978/painel-gof-df/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://github.com/marcelosaldanha-1978/painel-gof-df/actions/workflows/vigia.yml"><img alt="Vigia" src="https://github.com/marcelosaldanha-1978/painel-gof-df/actions/workflows/vigia.yml/badge.svg"></a>
  <img alt="CPF: sempre mascarado" src="https://img.shields.io/badge/CPF-sempre%20mascarado-30d158">
  <img alt="3 OMDS, 6 UG" src="https://img.shields.io/badge/3%20OMDS-6%20UG-6e6e73">
</p>

<h3 align="center">
  <a href="https://marcelosaldanha-1978.github.io/painel-gof-df/">▶ Abrir o painel</a> ·
  <a href="https://marcelosaldanha-1978.github.io/painel-gof-df/dados.json">dados.json</a> ·
  <a href="https://github.com/marcelosaldanha-1978/painel-gof-df/tree/main/dados/painel">histórico das montagens</a> ·
  <a href="SECURITY.md">segurança</a>
</h3>

> [!NOTE]
> **No ar desde 26/11/2026.** Painel de gestão orçamentária e financeira da **Diretoria de Fabricação** (Exército Brasileiro). Acompanha o encerramento do exercício de 2026 da **DF**, do **AGR** e do **AGSP**, nas suas **6 UG**, pelo Calendário e pela Diretriz da Portaria SEF/C Ex nº 399/2026. Roda inteiro na nuvem, sem computador ligado. Na rotina diária ninguém precisa agir; por semana, alguém confirma a natureza dos contratos novos, e por ano, recadastra as assinaturas do Tesouro Gerencial.

<p align="center"><sub>
<a href="#o-que-o-painel-responde">Perguntas</a> ·
<a href="#como-funciona">Como funciona</a> ·
<a href="#as-regras-que-o-painel-aplica">Regras</a> ·
<a href="#o-caminho-do-dinheiro">Dinheiro</a> ·
<a href="#as-três-omds-cada-uma-com-duas-ug">OMDS</a> ·
<a href="#um-dia-de-carga">Dia de carga</a> ·
<a href="#o-que-a-df-tem-e-o-painel-da-baaplog-não-tem">DF × BaApLog</a> ·
<a href="#os-avisos-do-encerramento">Avisos</a> ·
<a href="#contratos-lei-prazo-e-fiscais">Contratos</a> ·
<a href="#como-saber-todo-dia-que-está-funcionando">Saúde</a> ·
<a href="#portões-antes-de-publicar">Portões</a> ·
<a href="#calendário-que-baliza-a-página-portaria-sefc-ex-nº-3992026">Calendário</a> ·
<a href="#automação">Automação</a> ·
<a href="SECURITY.md">Segurança</a>
</sub></p>

---

## O que o painel responde

<table>
<tr>
<td width="25%" align="center"><h3>⏳</h3><b>Quanto falta?</b><br><sub>Dias úteis, descontados os feriados, até cada marco do Calendário da Portaria 399</sub></td>
<td width="25%" align="center"><h3>💰</h3><b>O que está em tela?</b><br><sub>Crédito disponível por UG, na cor do estado: vermelho fora da Portaria, laranja com recolhimento a fazer, verde com a tela zerada</sub></td>
<td width="25%" align="center"><h3>🧾</h3><b>O que falta liquidar, e de quem?</b><br><sub>A liquidar por UG, por NE e por favorecido, e o que está há mais de 60 dias</sub></td>
<td width="25%" align="center"><h3>📦</h3><b>E os restos a pagar?</b><br><sub>RPNP por ano de inscrição nas duas UG de cada OMDS; no celular, o total da OMDS, e um toque abre o detalhe</sub></td>
</tr>
<tr>
<td width="25%" align="center"><h3>🚦</h3><b>O que pede ação agora?</b><br><sub>Avisos do encerramento por OMDS e UG; os avisos por NE abrem a lista das NE</sub></td>
<td width="25%" align="center"><h3>📑</h3><b>Quais contratos vencem?</b><br><sub>Contratos vigentes em 90, 180 e 365 dias, com a lei, o termo vigente e o limite legal do prazo</sub></td>
<td width="25%" align="center"><h3>👤</h3><b>Quem fiscaliza?</b><br><sub>Gestor, fiscal técnico e fiscal administrativo de cada contrato, com o BI, e a lacuna em vermelho</sub></td>
<td width="25%" align="center"><h3>🛡️</h3><b>Posso confiar no número?</b><br><sub>A página só sai se o recálculo independente fechar ao centavo e os oito portões passarem</sub></td>
</tr>
</table>

<details>
<summary><b>📖 Siglas e termos do Tesouro Gerencial usados aqui</b></summary>

| Sigla ou termo | Significado |
|---|---|
| **DF / AGR / AGSP** | Diretoria de Fabricação, Arsenal de Guerra do Rio e Arsenal de Guerra de São Paulo |
| **OMDS** | organização militar diretamente subordinada (aqui, as três acima) |
| **UG 160xxx / 167xxx** | as duas unidades gestoras de cada OMDS no SIAFI |
| **UGR / UGE / UASG** | UG responsável (que descentraliza o crédito), UG executora e unidade de compras |
| **NC / NE / OB** | nota de crédito, nota de empenho e ordem bancária |
| **ND / PI** | natureza de despesa e plano interno |
| **RPNP** | restos a pagar não processados |
| **TG / SIAFI / SIASG** | Tesouro Gerencial (o *data warehouse* com os dados do SIAFI), o sistema financeiro e o sistema de compras |
| **SEF / CGCFEx** | Secretaria de Economia e Finanças e Centro de Gestão, Contabilidade e Finanças do Exército |
| **BI** | boletim interno (publica a designação do gestor e dos fiscais) |
| **Dtz / ev.** | item da Diretriz e evento do Calendário da Portaria 399/2026 |
| **PCA / EME** | Plano de Contratações Anual e Estado-Maior do Exército |
| **B1** | o bloco de empenho e liquidação da página: o extrato por NE, conferido com o item 23 do TG |
| **Régua** | a leitura diária do TG por UG: crédito em tela, % do crédito recebido e RPNP |
| **Item 19 / 23 / 24 / 25** | itens do TG: crédito disponível (em tela), empenhado, a liquidar e liquidado |
| **Item 43 / 48** | RPNP a liquidar e RPNP bloqueado |
| **Contas 6229201xx** | 101 a liquidar, 102 em liquidação, 103 liquidado a pagar, 104 pago |

</details>

---

## Como funciona

A cadeia atravessa **três ambientes**, cada um com um dono e um limite: a conta Google do responsável (privada), a máquina do GitHub Actions (nova a cada montagem, apagada no fim) e a parte pública (a página e o repositório). Na figura, o ponto vermelho é o CSV como chega do TG, com CPF inteiro; ele fica verde quando a ponte mascara o CPF. O Contratos.gov.br e o Portal da Transparência entram por um passo próprio da montagem, sem a conta Google.

<p align="center"><picture>
  <source media="(prefers-color-scheme: light)" srcset="docs/img/cadeia-claro.svg">
  <img src="docs/img/cadeia.svg" alt="Figura animada: o CSV sai do Tesouro Gerencial, passa pelo Gmail e pela ponte, que mascara o CPF, vai ao Drive privado e é lido pela montagem no GitHub Actions; o Contratos.gov.br e o Portal entram por passo próprio, sem a conta de serviço; os portões 7, 2 e 1 rodam antes da coleta e os 0, 3, 4, 5 e 6 depois; numa segunda volta, só o bloco de contratos falha e fica com o arquivo anterior" width="100%">
</picture></p>

O mesmo caminho, com o que acontece quando algo falha (as setas cheias se movem; as tracejadas são a reserva do Portal e os desvios quando algo falha):

```mermaid
flowchart LR
  accTitle: Caminho do dado e decisão de publicar
  accDescr: O CSV do Tesouro Gerencial passa pela ponte e pelo Drive privado e é coletado no runner junto com o Contratos.gov.br e o Portal. As travas ao centavo decidem se o bloco é atualizado ou mantém o arquivo anterior. Os portões decidem se a página nova é publicada ou se a anterior continua no ar.
  tg([Tesouro Gerencial<br>e-mail com CSV]) e1@==> ponte[Ponte TG DF<br>mascara o CPF]
  ponte e2@==> drive[(Drive privado)]
  drive e3@==> coleta[Coleta no runner]
  ct([Contratos.gov.br]) e4@==> coleta
  portal([Portal da Transparência]) -.->|reserva do B1| coleta
  coleta e5@==> travas{Travas<br>ao centavo}
  travas e6@==>|fecham| monta[Monta a página]
  travas -.->|não fecham| velho[Bloco mantém<br>o arquivo anterior]
  velho -.-> monta
  monta e7@==> portoes{Portões<br>0, 3, 4, 5 e 6}
  portoes e8@==>|todos verdes| pub([Publica e grava<br>o histórico])
  portoes -.->|algum reprova| fica([A página anterior<br>continua no ar])
  e1@{ animation: slow }
  e2@{ animation: slow }
  e3@{ animation: slow }
  e4@{ animation: slow }
  e5@{ animation: slow }
  e6@{ animation: slow }
  e7@{ animation: slow }
  e8@{ animation: slow }
```

| Etapa | O que acontece |
|---|---|
| **1. Tesouro Gerencial** | Assinaturas `PAINEL-DF-CONF-` mandam por e-mail os CSV de empenho e liquidação (emissão × execução por NE), da informação complementar da NE (traz o item 23 e a chave SIASG), da régua por UG (crédito em tela e RPNP), das NC recebidas, do crédito por UG, PI, ND e UGR, do RPNP por NE e do a liquidar por natureza. A carga chega de madrugada, com os dados até o dia útil anterior: em 26, 27 e 28/11 chegaram os dados de 25, 26 e 27/11; a de domingo, 29/11, ainda trazia dado de 27/11; na segunda, 30/11, não chegou carga até o fim da tarde. |
| **2. Ponte TG DF** | Um Apps Script lê o Gmail nas rodadas das 06h e das 11h. Mascara o CPF, tira o favorecido da emissão usada no B1 e grava tudo no Drive privado `PONTE_TG_SEM_PESSOA_DF`. O favorecido por NE vai num arquivo à parte, e o motor só o publica onde o config libera. |
| **3. Disparo** | Quando grava arquivo novo, a ponte aciona a montagem (`repository_dispatch` do tipo `csv-chegou`). Nos dias medidos, o disparo chegou por volta de 06h13. |
| **4. Montagem** | O GitHub Actions lê o Drive com uma conta de serviço só de leitura e roda `gof_ponte_tg.py`, `gof_regua_tg.py`, `gof_rp_por_ano.py` e `gof_vedados_rpnp.py`. Coleta os contratos na API pública do Contratos.gov.br e o extrato do Portal da Transparência, reserva do B1. `gof_painel.py` monta a página e calcula os avisos (`gof_avisos.py`). |
| **5. Portões** | Rodam os portões 7, 2 e 1; depois da coleta, o 0 (config), a montagem, o 3, o 4 e o 5; por fim, o 6 (abaixo). Se um reprova, nada é publicado. |
| **6. Página** | GitHub Pages: a página, o `dados.json` e o histórico. No repositório, cada dia fica em `dados/painel/<data>/` (a última montagem do dia, com `SHA256SUMS`) e a vigente em `dados/painel/ultimo/`; na página, em `historico/<data>/`. |

<details>
<summary><b>🗂️ Cada arquivo da ponte, quem o lê e o que sai</b></summary>

| Arquivo no Drive (`<entrega>_…`: `.tsv` da ponte do B1; `.csv` ou `.zip` nos demais) | Lido por | Sai em |
|---|---|---|
| `emissao_sem_pessoa`, `info_complementar`, `favorecido_por_ne` | `motor/gof_ponte_tg.py` | `dados/execucao/` (extrato do B1) e `dados/liquidacao/ultimo.json` |
| `regua_por_ug`, `credito_por_nc`, `credito_movimento` | `motor/gof_regua_tg.py` | `dados/encerramento/regua.json` |
| `rpnp_por_ne` | `motor/gof_rp_por_ano.py` | `dados/encerramento/rp_por_ano.json` |
| `a_liquidar_natureza` | `motor/gof_vedados_rpnp.py` | `dados/encerramento/vedados_rpnp.json` |
| API do Contratos.gov.br (sem arquivo) | `motor/gof_contratos.py` e `motor/gof_vigencia.py` | `dados/contratos/contratos.json` |
| API do Portal da Transparência (sem arquivo) | `motor/gof_portal.py` | `dados/portal/` |

**Data do dado e data de entrega.** O nome do arquivo traz o dia em que o e-mail chegou; o dado vai até o dia útil anterior. Cada bloco só é regravado se o dado novo for mais recente que o vigente: por isso a carga de sábado e a de domingo não mudam a data.

</details>

> [!TIP]
> **Se uma fonte falhar** durante a montagem (TG, régua, RPNP, aviso 8, Portal), aquele bloco mantém o arquivo anterior e a página sai com o resto atualizado. No Contratos.gov.br, a OMDS que falhar sai com ressalva, e o arquivo anterior só fica se falharem as três. **Se o B1 do TG não fechar** com o item 23, fica o extrato anterior e a faixa de status mostra a data dele.

## As regras que o painel aplica

<p align="center"><picture>
  <source media="(prefers-color-scheme: light)" srcset="docs/img/regras-claro.svg">
  <img src="docs/img/regras.svg" alt="Figura animada com oito regras: B1 ao centavo, idade do dado, crédito em tela, saldo a liquidar há mais de 60 dias, saldo residual, avisos que entram e saem, fonte fora do ar e contrato no limite legal ou sem gestor ou fiscal" width="100%">
</picture></p>

| Regra | Quando muda | O que a página mostra |
|---|---|---|
| **B1 ao centavo** | o líquido do extrato não fecha com o item 23 (empenhado) do TG | fica o extrato anterior, ou o do Portal se o TG estiver parado há mais de 2 dias úteis e o Portal tiver dado mais novo; a faixa de status mostra a data |
| **Idade do dado** | a cada dia útil sem carga nova | em cada uma das duas pílulas da faixa de status, verde até 2 dias úteis, laranja de 3 a 5, vermelha acima de 5 (dias de segunda a sexta, contados da data do dado, sem descontar feriados) |
| **Crédito em tela** | o estado da UG muda pela Portaria 399 (tabela abaixo) | o número principal da UG na cor do estado |
| **Saldo parado** | NE com saldo a liquidar mais de 60 dias depois da emissão, mesmo com liquidação parcial | o aviso 5 e o valor «há +60 dias» da UG |
| **Saldo residual** | menos de R$ 100 a liquidar numa NE | o aviso 6: cancelar o saldo |
| **Avisos vivos** | a situação aparece ou se resolve | o aviso entra ou sai sozinho, na montagem seguinte |
| **Fonte fora do ar** | TG, régua, RPNP, aviso 8 ou Portal falham, ou o Contratos.gov.br falha numa OMDS | o bloco que falhou fica com o arquivo anterior; no Contratos.gov.br, a OMDS que falhou sai com «Fonte indisponível na coleta» e ressalva, e o arquivo anterior só fica se falharem as três |
| **Contrato: limite, gestor e fiscal** | ao fim do termo vigente o contrato só tem a prorrogação excepcional ou a contratação nova; ou falta gestor ou fiscal titular | a linha «Limite» em laranja, ou em vermelho a 90 dias ou menos do fim do termo ou além do limite legal; os contadores «No limite legal de vigência» e «Sem gestor ou fiscal titular»; a linha do gestor ou do fiscal técnico em vermelho |

**Crédito em tela** (`motor/gof_estado_tela.py`). A Portaria manda a UGR recolher todo o crédito que restar em tela no evento 8 (26/11/2026). O número de cada UG leva a cor do estado dela, e a etiqueta da OMDS segue o estado mais grave das duas UG:

| Estado | Quando | Cor do número |
|---|---|---|
| **Fora da Portaria há N dias** | saldo em tela depois da data de recolhimento, sem prazo futuro | 🔴 vermelho |
| **Prazo hoje: recolher** / **Recolher até dd/mm** | é o dia do recolhimento, ou há vencido e o dia ainda não chegou | 🟠 laranja |
| **Verificar** | o vencido certo é zero, mas o possível passa de zero (o TG não dá saldo por NC) | 🟡 âmbar |
| **No prazo até dd/mm** | há saldo, todo dentro do prazo escrito na NC ou prorrogado pela UGR | cor do texto |
| **Resíduo a recolher** | menos de R$ 10 em tela | cor do texto |
| **Tela zerada** | cumpre a Portaria | 🟢 verde |

---

## O caminho do dinheiro

<p align="center"><picture>
  <source media="(prefers-color-scheme: light)" srcset="docs/img/dinheiro-claro.svg">
  <img src="docs/img/dinheiro.svg" alt="Figura animada: por OMDS, o crédito recebido flui para empenhado, liquidado e pago (liquidado menos o liquidado a pagar); o que ficou em tela e o que falta liquidar ficam à vista, e os restos a pagar de anos anteriores correm à parte" width="100%">
</picture></p>

A figura mostra, somado por OMDS, o caminho que a página mede em cada UG: o crédito que chega por NC, o que foi empenhado (item 23), liquidado (item 25) e o que falta liquidar (item 24); o pago é o liquidado menos o liquidado a pagar (item 26). Os restos a pagar de anos anteriores correm em paralelo. Só entram agregados públicos por OMDS, sem NE e sem favorecido.

---

## As três OMDS, cada uma com duas UG

<p align="center"><picture>
  <source media="(prefers-color-scheme: light)" srcset="docs/img/omds-claro.svg">
  <img src="docs/img/omds.svg" alt="Figura animada: DF, AGR e AGSP com os brasões e as duas UG de cada uma, com os valores do cartão de cada UG e a contagem de avisos urgentes e informativos" width="100%">
</picture></p>

| OMDS | UG 160 | UG 167 |
|---|---|---|
| **DF** · Diretoria de Fabricação | 160336 (também a UASG) | 167336 |
| **AGR** · Arsenal de Guerra do Rio | 160285 (também a UASG) | 167285 |
| **AGSP** · Arsenal de Guerra de São Paulo | 160529 (também a UASG) | 167529 |

Cada OMDS aparece com o seu brasão e as duas UG lado a lado. Em cada UG, o número principal é o **crédito em tela**, na cor do estado. Abaixo vêm o empenhado e o % do recebido, o liquidado (em barra), o a liquidar (com o que está há mais de 60 dias) e os restos a pagar. Logo depois fica a caixa **Avisos do encerramento**, recolhida, com o resumo «N urgentes · M informativos».

**Restos a pagar.** No computador, uma tabela por ano de inscrição e por UG. No celular (até 700 px de largura), só o total da OMDS; um toque abre cada ano e as UG 160 e 167. A UG sem saldo aparece como «sem restos a pagar», e o total por UG só aparece quando o saldo está nas duas.

<p align="center">
  <img src="docs/img/painel_omds_claro.png" alt="Cartão de uma OMDS no modo claro" width="49%">
  <img src="docs/img/painel_omds_escuro.png" alt="Cartão de uma OMDS no modo escuro" width="49%">
</p>

<p align="center">
  <img src="docs/img/painel_celular.png" alt="O topo do painel no iPhone, com a faixa de status e o próximo prazo" width="30%">
  <img src="docs/img/painel_celular_rp.png" alt="Restos a pagar no iPhone: o total da OMDS e um ano aberto por toque, com as duas UG" width="30%">
  <img src="docs/img/painel_celular_contratos.png" alt="Contratos no iPhone: a lista compacta, com um contrato aberto mostrando lei, termo vigente, vigência, limite e responsáveis" width="30%">
</p>

---

## Um dia de carga

<p align="center"><picture>
  <source media="(prefers-color-scheme: light)" srcset="docs/img/dia-claro.svg">
  <img src="docs/img/dia.svg" alt="Figura animada: um cursor percorre o dia; acendem a carga do TG de madrugada, o disparo da ponte por volta de 06h13 e a página entre 06h16 e 06h17; a agenda das 07:33 e das 12:33 fica de reserva e o vigia roda às 08:41 de segunda e quinta" width="100%">
</picture></p>

Medido em 27, 28 e 29/11/2026, em horário de Brasília:

| Origem da montagem | Hora em que a página ficou pronta |
|---|---|
| **Evento da ponte** (rodada das 06h; disparo por volta de 06h13) | 06h16 a 06h17, de 3 a 5 minutos depois do disparo |
| Agenda das 07:33 | 15h25 a 16h40 |
| Agenda das 12:33 | 19h17 a 20h45 |

> [!WARNING]
> **A agenda do GitHub não é garantida.** Nos dias medidos (27 a 29/11) ela começou de 6h40 a 9h depois da hora marcada, e em 30/11 só rodou à noite: a montagem às 20h35 e o vigia às 21h19, 12h38 depois das 08:41 marcadas. Por isso o evento da ponte é o caminho principal, e a agenda (07:33 e 12:33, todos os dias) é só reserva. A segunda rodada da ponte, às 11h, pega a carga que chegar atrasada; ela só dispara a montagem se gravar arquivo novo. Quem detecta a parada é o vigia, abaixo.

---

## O que a DF tem e o painel da BaApLog não tem

Desde 01/12/2026 este repositório é o **código padrão dos painéis GOF** (motor em `motor/`, ponte do TG em `ponte/`). Todo painel de outra OM é **espelho** deste: hoje o [painel GOF-BaApLog](https://github.com/marcelosaldanha-1978/painel-gof-baaplog); amanhã, toda OM nova. Desde 02/12/2026, toda mudança no código comum (motor, página, ponte, testes e CI) desce a **todos** os espelhos no mesmo trabalho, sem nova ordem: um PR em cada espelho, com a CI verde e um teste de ouro que prova que a página dele só mudou onde a mudança pretende. O espelho nunca fica à frente do padrão: correção achada lá entra primeiro aqui. Cada OM usa o mesmo código e troca só a configuração (`config/om.json` e `ponte/config/<om>.gs`). A DF liga blocos que lá estão desligados ou não existem (`rp_por_ano`, `contratos` e `vedados_rpnp`) e tem recursos que ainda não foram espelhados lá (sincronização inicial em curso desde 02/12/2026).

| Recurso | DF | Onde no código |
|---|---|---|
| **Avisos do encerramento** por OMDS e UG, recalculados a cada montagem | ✅ 8 grupos, 12 regras | `motor/gof_avisos.py` e `motor/gof_vedados_rpnp.py` (só na DF) |
| Lista das NE por trás dos avisos por NE, aberta por toque (as 60 de maior saldo e «e mais N») | ✅ | `motor/gof_avisos.py` (`MAX_ITENS`) e `motor/gof_painel_modelo.html` |
| **Restos a pagar por ano** nas duas UG de cada OMDS, inclusive a UG zerada; no celular, o total e o detalhe por toque | ✅ | `motor/gof_rp_por_ano.py` e `motor/gof_painel_v24.js` |
| **A liquidar por favorecido**, agrupado por OMDS e UG | ✅ nome e CNPJ; CPF mascarado | `motor/gof_painel_v24.js` (`listaNE`) |
| **Contratos vigentes** da UASG de cada OMDS, com fornecedor, prazo e valor global como teto, em lista compacta | ✅ | `motor/gof_contratos.py` |
| **Lei, termo vigente, vigência e limite legal** de cada contrato | ✅ natureza conferida na tabela; contrato novo com natureza presumida até a confirmação | `motor/gof_vigencia.py`, `config/contratos_natureza.json` e `motor/contratos_a_classificar.py` |
| **Gestor e fiscais** de cada contrato, sem CPF, com o BI | ✅ | `gof_contratos.responsaveis()` |
| Carteira GCALC, atas do PNCP, capacidade em atas, dispensa e vínculo NE → pregão | ⛔ retirados em 30/11/2026 | blocos só do painel da BaApLog; o código e os workflows saíram deste repositório e ficam no histórico do git |

---

## Os avisos do encerramento

<p align="center"><picture>
  <source media="(prefers-color-scheme: light)" srcset="docs/img/avisos-claro.svg">
  <img src="docs/img/avisos.svg" alt="Figura animada: um cursor percorre os dias de 26/11 a 31/12 e a luz de cada um dos oito grupos de avisos mostra a cor dele naquele dia; parado, o cursor fica na montagem de 30/11" width="100%">
</picture></p>

Cada aviso entra quando a situação aparece e **some sozinho** quando se resolve. Vários mudam de cor quando o prazo se aproxima; têm cor fixa o RPNP até 2023 a liquidar, o crédito em tela, os mais de 60 dias, o residual e o RPNP de 2024 e de 2025 a liquidar. Vermelho e laranja são urgentes; azul e cinza, informativos. A caixa da página abre recolhida, com o número de urgentes e de informativos. A numeração abaixo é a do README e das figuras; a página não mostra número.

| # | Aviso | O que fazer e até quando | Fundamento no código | Lista das NE |
|---|---|---|---|---|
| 1 | RPNP inscrito até 2023 a liquidar | liquidar até 29/12 para pagar ainda no ano (prazo final 30/12); o que restar é cancelado em 31/12 | Portaria 399, ev. 26 e 27; Dtz 6.b.1; Dec. 93.872/1986, art. 68, § 7º | ✅ |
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

## Contratos: lei, prazo e fiscais

<p align="center"><picture>
  <source media="(prefers-color-scheme: light)" srcset="docs/img/ciclo-contrato-claro.svg">
  <img src="docs/img/ciclo-contrato.svg" alt="Figura animada: o ciclo de um contrato no painel, da coleta à natureza da tabela ou presumida, à régua de vigência em que o cursor hoje vira laranja e depois vermelho aos 90 dias do fim, aos contadores do cartão e à confirmação semanal" width="100%">
</picture></p>

A fonte é a API pública do Contratos.gov.br, consultada pela UASG (a UG 160) de cada OMDS: o contrato, o histórico de termos (`/contrato/{id}/historico`) e os responsáveis (`/contrato/{id}/responsaveis`).

<p align="center"><picture>
  <source media="(prefers-color-scheme: light)" srcset="docs/img/contratos-claro.svg">
  <img src="docs/img/contratos.svg" alt="Figura animada: no cartão do AGSP, a linha fechada de um contrato se abre com um toque e mostra Lei, Termo vigente, Vigência, Limite em vermelho e os responsáveis; ao lado, os contadores das três OMDS; embaixo, a régua de exemplo de um serviço contínuo da Lei 8.666 em que cada aditivo empurra o fim até os 60 meses e a excepcional" width="100%">
</picture></p>

**A lista.** Cada OMDS tem «Ver os N contratos», em ordem de vencimento. A linha fechada mostra o tipo e o número, o valor, o fornecedor, «vence em dd/mm/aaaa · faltam N dias» e as marcas de alerta; um toque abre o documento, o objeto, as quatro linhas do prazo e as linhas de quem fiscaliza (estas, com o favorecido liberado no config, como na DF). O rótulo vem em cinza e o dado na cor do texto; o número e o valor ficam sempre em negrito, e **cor e negrito só nos alertas**.

| O que aparece | Cor |
|---|---|
| «vence em … · faltam N dias» | 🔴 até 90 dias · 🟠 de 91 a 180 · cor do texto depois |
| Marca e linha «Limite» (limite legal de vigência) | 🔴 a 90 dias ou menos do fim do termo, ou além do teto legal · 🟠 nos demais casos, a qualquer distância |
| Marca «amparo a conferir» | 🔴 sempre |
| Marca «natureza presumida» | 🟠 sempre |
| Gestor ou fiscal técnico sem titular | 🔴 sempre |

### Lei, termo vigente, vigência e limite

| Linha | O que mostra | Como se apura |
|---|---|---|
| **Lei** | 8.666/93 ou 14.133/21, a natureza do objeto e, embaixo, de onde veio a lei (o artigo do amparo) | pelo amparo legal cadastrado; pregão (Lei 10.520 ou Decreto 10.024) segue a 8.666; sem amparo, o contrato assinado antes de 01/04/2021 segue a 8.666 (Lei 14.133, art. 190); sem amparo e assinado a partir de 01/04/2021 (ou sem data), «lei não informada no Contratos.gov.br», com alerta vermelho e o limite «natureza a classificar» |
| **Termo vigente** | «Contrato original», ou o último termo aditivo ou apostila que estendeu o fim, com a data | pelo histórico do contrato; a marca «vigência» do cadastro não é usada, porque erra nos dois sentidos |
| **Vigência** | desde dd/mm/aaaa · meses corridos de meses no total | pelo início e pelo fim cadastrados |
| **Limite** | até onde o prazo pode ir, a situação e a base legal | pela lei e pela natureza, na tabela abaixo |

| Natureza | Limite | Base legal | Quando o cartão avisa |
|---|---|---|---|
| **Serviço contínuo, Lei 8.666** | 60 meses, mais a prorrogação excepcional de até 12 | art. 57, II e §4º; IN SEGES 5/2017, Anexo IX, itens 3 e 6 | o fim do termo chega aos 60 meses, ou fica a 31 dias ou menos deles: depois, só a excepcional ou contratação nova; o contrato já está na excepcional; ou a vigência cadastrada passa de 72 meses |
| **Serviço contínuo, Lei 14.133** | 10 anos, sem excepcional | arts. 106 e 107; IN SEGES/ME 98/2022, art. 1º, que aplica a IN 5/2017 no que couber | o fim do termo chega aos 10 anos, ou fica a 31 dias ou menos deles: depois, só contratação nova; ou a vigência cadastrada passa de 10 anos. Sem aviso, a situação termina em «conferir» se o contrato inicial passou de 5 anos (art. 106) |
| **Escopo** | sem teto fixo: vale o prazo para concluir o objeto | Lei 8.666, art. 57, §1º (IN 5/2017, Anexo IX, item 2); Lei 14.133, art. 111 | não avisa |
| **Escopo do art. 108** | 10 anos | Lei 14.133, arts. 108 e 111 | não avisa; a situação diz «conferir» se passar de 10 anos |
| **Monopólio** | prazo indeterminado | Lei 14.133, art. 109 (com créditos comprovados a cada exercício); na 8.666, só se justificado no processo (art. 57, §3º; IN 5/2017, Anexo IX, item 1.1) | não avisa |

O aviso pinta a linha «Limite» de **laranja**, ou de **vermelho** quando faltam 90 dias ou menos para o fim do termo ou quando a vigência cadastrada já passa de 72 meses (8.666) ou de 10 anos (14.133), e entra no contador «No limite legal de vigência» do cartão da OMDS. O contador tem a cor do pior caso e, quando há os dois, mostra a divisão «N em até 90 dias · M depois», em que N conta todos os vermelhos, inclusive os que já passaram do teto (no AGSP, em 30/11: «7 em até 90 dias · 10 depois»).

**A natureza de cada contrato.** O Contratos.gov.br não informa se o objeto é contínuo ou de escopo, e a categoria e a marca «prorrogável» do cadastro erram nos dois sentidos. Por isso a natureza fica em `config/contratos_natureza.json`, lida no objeto, no amparo e nos aditivos, e conferida por auditor independente. Os casos de dúvida trazem uma nota «Conferir» no próprio cartão (21 em 30/11/2026; por exemplo, vigência cadastrada meses depois da assinatura).

```mermaid
stateDiagram-v2
  accTitle: Natureza de um contrato no painel
  accDescr: O contrato coletado usa a natureza da tabela; se não estiver nela, recebe uma natureza presumida pelo objeto e pelo amparo, com o limite já calculado e a marca natureza presumida, até a rotina semanal propor a inclusão na tabela e o responsável aprovar.
  [*] --> Coletado
  Coletado --> NaTabela: está em contratos_natureza.json
  Coletado --> Presumida: fora da tabela
  Presumida --> Proposta: rotina semanal (segunda)
  Proposta --> NaTabela: responsável aprova o pull request
  NaTabela --> [*]
  NaTabela: Natureza da tabela
  Presumida: Natureza presumida (marca laranja, limite já calculado)
  Proposta: Pull request em rascunho
```

O contrato fora da tabela sai com a natureza **presumida** pelo objeto e pelo amparo (`gof_vigencia.presumir`), marcada «(presumida)», com a marca «natureza presumida» e a nota «Conferir»; o limite já sai calculado. `motor/contratos_a_classificar.py` lista esses contratos para a rotina semanal, que propõe a inclusão na tabela por pull request em rascunho; a aprovação é do responsável. Em 30/11/2026, nenhum dos 128 estava presumido.

Duas linhas em vermelho, à parte, pedem conferência: amparo da Lei 8.666 ou da 10.520 (pregão) num contrato assinado depois de 30/12/2023, quando elas já estavam revogadas (Lei 14.133, art. 193, II, na redação da LC 198/2023), o que pode ser erro de cadastro ou a opção do art. 191 (sem data de assinatura, vale o início da vigência); e amparo legal não cadastrado num contrato assinado a partir de 01/04/2021.

### Gestor e fiscais

Entram só as designações **ativas**, na ordem de gestor, fiscal técnico, fiscal administrativo e fiscal setorial (Decreto nº 11.246/2022, arts. 21 a 24) e fiscal requisitante (papel do cadastro do Contratos.gov.br). Três linhas são fixas, para a lacuna ficar à vista:

| Linha | Quando não há titular |
|---|---|
| **Gestor** · nome (subst. nome) · BI | 🔴 «não cadastrado», ou «sem titular» quando só há substituto |
| **Fiscal técnico** · nome (subst. nome) · BI | 🔴 idem; o «Fiscal» sem tipo ocupa esta linha como «Fiscal (tipo não informado)» |
| **Fiscal administrativo** · nome · BI | «não cadastrado» na cor do texto, sem alerta: a figura pesa nos serviços com mão de obra dedicada |

O fiscal setorial e o requisitante aparecem só quando existem. A API já entrega o CPF do responsável mascarado, antes do « - »; o painel descarta essa parte e grava só o nome.

**Os contadores do cartão da OMDS.** «Vigentes» e os três quadros «Vencem em até 90, 180 e 365 dias» (cumulativos) aparecem sempre. Os dois contadores de alerta somem quando zerados: «No limite legal de vigência», acima, e «Sem gestor ou fiscal titular», que conta todo contrato sem gestor ativo, com gestor só substituto, sem fiscal ativo de nenhum tipo, com fiscal só substituto ou sem nenhuma designação.

> [!NOTE]
> O contador aceita fiscal titular de qualquer tipo, enquanto o detalhe pinta de vermelho a linha do fiscal técnico vazia. Por isso um contrato com gestor e fiscal administrativo titulares, mas sem fiscal técnico, não entra no contador e mostra a linha vermelha no detalhe (em 30/11, um caso no AGSP).

### Os números de 30/11/2026

| | DF | AGR | AGSP | Total |
|---|---:|---:|---:|---:|
| Contratos vigentes | 17 | 59 | 52 | **128** |
| Vencem em até 90 · 180 · 365 dias | 1 · 5 · 8 | 36 · 46 · 53 | 22 · 34 · 48 | 59 · 85 · 109 |
| Lei 14.133 · Lei 8.666 | 10 · 7 | 47 · 12 | 34 · 18 | 91 · 37 |
| Contínuo · escopo · monopólio | 9 · 8 · 0 | 13 · 44 · 2 | 30 · 21 · 1 | 52 · 73 · 3 |
| **No limite legal de vigência** (🔴 · 🟠) | 0 | 1 (1 · 0) | 17 (7 · 10) | **18** (8 · 10) |
| Amparo da 8.666 ou da 10.520 depois da revogação | 0 | 6 | 1 | 7 |
| Gestor titular e fiscal titular (linha do técnico) | 4 | 1 | 0 | 5 |
| Nenhuma designação ativa | 3 | 40 | 37 | 80 |
| **Sem gestor ou fiscal titular** | 13 | 58 | 51 | **122** |

Na DF, o escopo inclui o contrato do art. 108. Dos 18 no limite, 16, todos do AGSP, chegam aos 60 meses ao fim do termo vigente (6 a 90 dias ou menos do fim, em vermelho; 10 a mais de 90, em laranja), 1 já está em prorrogação excepcional (AGSP, em vermelho) e 1 passa de 72 meses e pede conferência (AGR, gás canalizado, em vermelho). Em 52 contratos o amparo foi cadastrado sem o artigo. Na linha do técnico, o «Fiscal» sem tipo conta como fiscal; com o tipo «Fiscal técnico» explícito e nome, só 2 contratos, 1 da DF e 1 do AGR. Nenhum dos 128 tem os três agentes titulares ao mesmo tempo.

---

## Como saber, todo dia, que está funcionando

<table>
<tr>
<td width="33%" valign="top"><h3>📋 Resumo da execução</h3>Cada montagem deixa na página da execução do Actions a <b>origem</b> (evento da ponte, agenda ou manual), se a montagem <b>passou para publicação</b>, a data do B1 e da régua e o resultado da régua, do recálculo, do verificador e do navegador. Sem abrir log. A linha «Ponte» mostra hoje a última leitura da pasta do Drive, não o resultado do B1. Contratos, RPNP por ano e aviso 8 não entram no resumo: a falha deles fica no log e no aviso da execução.</td>
<td width="33%" valign="top"><h3>👁️ Vigia</h3>Segunda e quinta, às 08:41, abre ou comenta a issue <b>VIGIA</b> se a montagem, o B1 ou a régua pararem mais de 2 dias úteis, ou se chegou dado novo e nenhuma montagem por evento deu certo em 5 dias úteis. Em outubro (1º/10 e a cada segunda e quinta) lembra de recadastrar as assinaturas do TG, que a STN cancela em 31/10. Provado à mão em 30/11/2026: com uma data simulada, o alerta abriu a issue (fechada em seguida); na execução real, «VIGIA ok». A agenda dele rodou pela primeira vez em 30/11, às 21h19 (12h38 de atraso), com «VIGIA ok». Desde 03/12, um segundo relógio fora do GitHub também o dispara às 09:27.</td>
<td width="33%" valign="top"><h3>🏷️ Faixa de status</h3>No topo da página, a data do <b>empenho e liquidação</b> e a do <b>crédito em tela e RPNP</b>, com a cor da idade: verde até 2 dias úteis, laranja de 3 a 5 e vermelho acima de 5. Dado velho nunca se passa por novo. Os contratos mostram a data da própria coleta na seção deles.</td>
</tr>
</table>

---

## Portões antes de publicar

<p align="center"><picture>
  <source media="(prefers-color-scheme: light)" srcset="docs/img/portoes-claro.svg">
  <img src="docs/img/portoes.svg" alt="Figura animada em duas rodadas: na primeira o config e os sete portões acendem em verde e a página sai; na segunda o portão 5 reprova e a página anterior fica" width="100%">
</picture></p>

| Portão | O que confere | Arquivo |
|---|---|---|
| 0 · config | o `config/om.json` está completo e coerente; o modo de CPF inteiro é recusado | `motor/verificar_config.py` |
| 7 · zizmor | segurança dos workflows e do `dependabot.yml` (severidade e confiança mínimas «low») | `.github/` |
| 2 · lint | `ruff` no motor e nos testes | `motor/`, `tests/` |
| 1 · suíte | `pytest` | `tests/` |
| 3 · recálculo | refaz, sem o código de cálculo do motor (só o leitor do config), o B1, os restos a pagar por ano, a liquidação e a contagem dos contratos; o B1, os restos a pagar e os contratos conferem **ao centavo**, e a soma por NE, com folga de meio centavo por NE para o arredondamento | `motor/recalculo_independente.py` |
| 4 · JSON e hash | o JSON embutido na página é o `dados.json`, com o hash certo | `motor/verificar_saida.py` |
| 5 · dado pessoal | nenhum CPF inteiro e nenhum favorecido fora do lugar autorizado, na página e no `dados.json` | `motor/verificar_saida.py` |
| 5b · rodapé | «Fontes e método» gerado dos dados: cada fonte com bloco, caminho, data e sha256; versão com o commit do código; nomes de assinatura e de ponte só os do config; frase de dado pessoal coerente com o config; sem palavra repetida | `motor/verificar_rodape.py` |
| 6 · navegador | a 390 px (iPhone) e a 1280 px, com os detalhes fechados: nenhuma rolagem lateral, nenhum erro de JavaScript, nenhum pedido externo, página com menos de 2 MB, os blocos e as 6 UG renderizados | `motor/prova_navegador.py` |

Na montagem a ordem é 7, 2 e 1; depois a coleta das fontes; então 0, a montagem da página, 3, 4 e 5 (`motor/portao.sh`); por fim, 6. Todos passam: publica. Um reprova: nada é publicado e fica a página anterior.

**Travas de conteúdo**, aplicadas antes de o dado entrar:

- **B1 (empenho e liquidação):** o líquido tem de conferir **ao centavo** com o item 23 (empenhado) do TG; senão, fica o extrato anterior.
- **RPNP por ano:** a soma por UG tem de bater **ao centavo** com o item 43 da régua do mesmo dia, e a soma das contas 531 tem de igualar a das contas 631 em cada NE.
- **Aviso 8:** soma por UG igual ao item 24 da régua, ao centavo; senão, fica o arquivo anterior.
- **Contratos:** se a API falhar numa OMDS, ela sai com ressalva; se falhar em todas, fica o arquivo anterior. Se o histórico de um contrato não vier, o termo vigente sai como «contrato original» e a ressalva avisa.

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

| | Onde | Quando (Brasília) | O que faz |
|---|---|---|---|
| 🟢 | `montagem.yml` | por evento da ponte, quando grava arquivo novo (rodadas das 06h e das 11h); agenda 07:33 e 12:33, todos os dias, só de reserva; manual | ponte do TG, régua, RPNP, aviso 8, contratos, Portal, portões e publicação; resumo da execução |
| 🔵 | `ci.yml` | push na `main`, pull request e manual | portões 7, 2 e 1; montagem de prova com os portões 0, 3, 4 e 5; portão 6 |
| 🟡 | `vigia.yml` | segunda e quinta 08:41; 1º de outubro | abre issue se a cadeia parar ou se a ponte não acionar a montagem; lembra das assinaturas do TG |
| 🟣 | `dependabot.yml` | uma vez por mês | um pedido só para atualizar as actions, com versões publicadas há pelo menos 7 dias; a CI roda nele antes do merge |
| ⚪ | `diag-contratos.yml` | só manual | diagnóstico, só de leitura, da conexão com o Contratos.gov.br a partir do GitHub |
| 🟠 | tarefa agendada fora do GitHub | segunda e quinta 09:27 | segundo relógio do vigia: dispara o `vigia.yml` à mão (`workflow_dispatch`), mesmo que a agenda do GitHub já tenha rodado, porque ela atrasa horas ou pode pular a rodada; só avisa o responsável se houver alerta ou falha |
| 🟤 | rotina fora do GitHub | segunda-feira | roda `motor/contratos_a_classificar.py`, que lê `dados/contratos/contratos.json`, e propõe a natureza dos contratos novos num pull request em rascunho; nunca faz o merge |

<details>
<summary><b>🔧 30/11/2026: por que a coleta de contratos falhava na nuvem</b></summary>

O runner do GitHub usa o Python 3.14, com o OpenSSL 3.5. Essa versão oferece por padrão a troca de chaves pós-quântica X25519MLKEM768, e o servidor `contratos.comprasnet.gov.br` derruba essa conexão («Connection reset by peer»). No computador local, com o OpenSSL 3.0, a chave nova não é oferecida e a coleta funcionava. O `diag-contratos.yml` testa as três UG 160 com e sem a chave nova. A correção (`contexto_tls()` em `motor/gof_http.py`) tira a troca pós-quântica: onde o Python tem `set_groups`, limita os grupos a X25519, P-256 e P-384; no runner, que não tem, fica só P-256. A verificação do certificado continua ligada. A montagem de 30/11 coletou os 128 contratos na nuvem, sem ressalva.

</details>

---

<details>
<summary><b>📂 Fontes e dados (<code>dados/</code>)</b></summary>

- `execucao/`: extrato da execução (B1) gerado pela ponte do TG, com NE, UG, data, valor e modalidade. O líquido confere com o item 23.
- `liquidacao/ultimo.json`: empenhado, liquidado, a liquidar e mais de 60 dias por UG e OMDS; com o favorecido liberado no config, também por NE.
- `encerramento/regua.json`: crédito em tela e RPNP por UG (régua do TG).
- `encerramento/rp_por_ano.json`: RPNP por UG e ano de inscrição.
- `encerramento/vedados_rpnp.json`: o que não pode ir a RPNP (diárias, ajuda de custo, indenização de transporte, ressarcimento de passagens e suprimento de fundos), por NE, sem pessoa.
- `contratos/contratos.json`: contratos vigentes, com lei, termo vigente, vigência e limite, e responsáveis (nome sem CPF e BI).
- `portal/`: extrato do Portal da Transparência, reserva do B1.
- `painel/<data>/`: a última montagem de cada dia (dados.json, index.html e SHA256SUMS); `painel/ultimo/` é a vigente.

O CSV original do Tesouro Gerencial nunca entra neste repositório. Ele fica no Gmail e no Drive privado da ponte.

</details>

<details>
<summary><b>👤 Dados pessoais: o que aparece e o que não aparece</b></summary>

**Regra do painel** (decisão do responsável, 01/12/2026): os dados seguem como vêm do TG, só com o CPF mascarado, porque o painel é ferramenta de gestão de quem o opera. O config da DF declara a regra (`dados_pessoais.favorecido: true`), e ela vale também sem o campo; `false` é exceção declarada. Nome e CNPJ aparecem nos detalhes por NE e nos contratos, como no Portal da Transparência. Por isso o favorecido das NE com saldo e dos RPNP, e o fornecedor dos contratos, ficam também nos JSON deste repositório e no histórico público do git, com o CPF mascarado.

- **CPF de pessoa física sempre mascarado** (`***.ddd.ddd-**`), na ponte e de novo no motor. O modo «completo» é recusado pelo `verificar_config.py`.
- **Gestor e fiscais:** só o nome e o BI. A parte com o CPF (que a API já entrega mascarado) é descartada antes de gravar.
- O verificador de saída reprova a publicação se achar CPF inteiro ou a chave `favorecido` fora dos detalhes autorizados na página ou no `dados.json`. Os demais JSON de `dados/` são protegidos pela máscara feita na hora de gravar.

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
python -m playwright install chromium                # navegador do portão 6
zizmor --min-severity low --min-confidence low .github   # portão 7
python -m ruff check motor tests                     # portão 2: lint
python -m pytest -q                                  # portão 1: suíte
bash motor/portao.sh saida                           # portões 0, 3, 4 e 5, como na nuvem (usa o Portal se houver)
python motor/prova_navegador.py --saida saida        # portão 6
```

</details>

---

<sub>As figuras são SVG animados só por CSS, sem script, com variante clara e escura; quem pede menos movimento no sistema operacional vê cada uma parada no estado final. Os diagramas em Mermaid são desenhados pelo próprio GitHub. As figuras saem de <code>docs/figuras/gerar.py</code>, que lê os dados e o config deste repositório; valores marcados como exemplo nas figuras são ilustrativos.</sub>

<sub>Cadeia isolada da BaApLog: repositório, conta de serviço, pasta do Drive, assuntos de e-mail e token de disparo próprios. Este repositório é a fonte do <b>código padrão dos painéis GOF</b> e do painel da DF; a governança e as decisões ficam na pasta do projeto. Segurança: <a href="SECURITY.md">SECURITY.md</a>. Normas: Lei nº 4.320/1964, Lei nº 8.666/1993, Lei nº 10.520/2002, Lei nº 14.133/2021, Lei Complementar nº 198/2023, Decreto nº 93.872/1986, Decreto nº 11.246/2022, IN SEGES/MPDG nº 5/2017, IN SEGES/ME nº 98/2022 e Portaria SEF/C Ex nº 399/2026.</sub>
