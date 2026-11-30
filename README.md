<p align="center">
  <a href="https://marcelosaldanha-1978.github.io/painel-gof-df/"><img src="docs/img/painel_topo.png" alt="Painel GOF-DF: encerramento do exercício de 2026 da DF, do AGR e do AGSP" width="100%"></a>
</p>

<p align="center">
  <a href="https://github.com/marcelosaldanha-1978/painel-gof-df/actions/workflows/montagem.yml"><img alt="Montagem e publicação" src="https://github.com/marcelosaldanha-1978/painel-gof-df/actions/workflows/montagem.yml/badge.svg"></a>
  <a href="https://github.com/marcelosaldanha-1978/painel-gof-df/actions/workflows/ci.yml"><img alt="CI (portão)" src="https://github.com/marcelosaldanha-1978/painel-gof-df/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://github.com/marcelosaldanha-1978/painel-gof-df/actions/workflows/vigia.yml"><img alt="Vigia" src="https://github.com/marcelosaldanha-1978/painel-gof-df/actions/workflows/vigia.yml/badge.svg"></a>
  <img alt="CPF: sempre mascarado" src="https://img.shields.io/badge/CPF-sempre%20mascarado-30d158">
  <img alt="Dado novo: todo dia útil" src="https://img.shields.io/badge/dado%20novo-todo%20dia%20%C3%BAtil-0a84ff">
  <img alt="3 OMDS, 6 UG" src="https://img.shields.io/badge/3%20OMDS-6%20UG-6e6e73">
</p>

<h3 align="center">
  <a href="https://marcelosaldanha-1978.github.io/painel-gof-df/">▶ Abrir o painel</a> ·
  <a href="https://marcelosaldanha-1978.github.io/painel-gof-df/dados.json">dados.json</a> ·
  <a href="https://github.com/marcelosaldanha-1978/painel-gof-df/tree/main/dados/painel">histórico das montagens</a>
</h3>

> **No ar desde 26/11/2026.** Painel de gestão orçamentária e financeira da **Diretoria de Fabricação** (Exército Brasileiro), que acompanha o encerramento do exercício de 2026 da **DF**, do **AGR** e do **AGSP** nas suas **6 UG**, na ordem da Portaria SEF/C Ex nº 399/2026. Atualiza-se sozinho, todo dia útil, na nuvem, sem computador ligado e sem pessoa na rotina.

---

## O que o painel responde

<table>
<tr>
<td width="25%" align="center"><h3>⏳</h3><b>Quanto falta?</b><br><sub>Dias úteis até cada marco do Calendário da Portaria 399</sub></td>
<td width="25%" align="center"><h3>💰</h3><b>O que está em tela?</b><br><sub>Crédito disponível por UG e o que está fora do prazo da Portaria</sub></td>
<td width="25%" align="center"><h3>🧾</h3><b>O que falta liquidar, e de quem?</b><br><sub>A liquidar por UG, por NE e por favorecido; o que está há mais de 60 dias</sub></td>
<td width="25%" align="center"><h3>📦</h3><b>E os restos a pagar?</b><br><sub>RPNP por ano de inscrição, nas duas UG de cada OMDS</sub></td>
</tr>
<tr>
<td width="25%" align="center"><h3>🚦</h3><b>O que pede ação agora?</b><br><sub>Avisos do encerramento por OMDS e UG, com a lista das NE em cada um</sub></td>
<td width="25%" align="center"><h3>📑</h3><b>Quais contratos vencem?</b><br><sub>Contratos vigentes, prazo até o fim e valor global como teto</sub></td>
<td width="25%" align="center"><h3>👤</h3><b>Quem fiscaliza?</b><br><sub>Gestor, fiscal técnico e fiscal administrativo de cada contrato, com o BI</sub></td>
<td width="25%" align="center"><h3>🛡️</h3><b>Posso confiar no número?</b><br><sub>Só publica se fechar ao centavo com o TG; senão, fica a página anterior</sub></td>
</tr>
</table>

<details>
<summary><b>📖 Siglas usadas aqui</b></summary>

| Sigla | Significado |
|---|---|
| **DF / AGR / AGSP** | Diretoria de Fabricação, Arsenal de Guerra do Rio e Arsenal de Guerra de São Paulo |
| **OMDS** | Organização Militar Diretamente Subordinada (aqui, as três acima) |
| **UG 160xxx / 167xxx** | as duas Unidades Gestoras de cada OMDS no SIAFI |
| **UGR / UASG** | UG responsável (que descentraliza o crédito) e unidade de compras |
| **NC / NE / OB** | nota de crédito, nota de empenho, ordem bancária |
| **ND** | natureza de despesa |
| **RPNP / RPP** | restos a pagar não processados e processados |
| **TG / SIAFI** | Tesouro Gerencial, o *data warehouse* com os dados do SIAFI |
| **BI** | boletim interno (publica a designação do gestor e dos fiscais) |
| **Dtz / ev.** | item da Diretriz e evento do Calendário da Portaria 399/2026 |
| **PCA / EME / D Cont** | Plano de Contratações Anual, Estado-Maior do Exército, Diretoria de Contabilidade |

</details>

---

## As três OMDS, uma a uma — UG 160 e UG 167

```mermaid
flowchart TB
    D["🏭 <b>Diretoria de Fabricação</b><br/>DF"]
    D --> O1["<b>DF</b><br/>UG 160336 · 167336"]
    D --> O2["<b>AGR</b><br/>UG 160285 · 167285"]
    D --> O3["<b>AGSP</b><br/>UG 160529 · 167529"]
    classDef raiz fill:#0a84ff,stroke:#0a84ff,color:#fff
    classDef om fill:#f5f5f7,stroke:#c7c7cc,color:#1d1d1f
    class D raiz
    class O1,O2,O3 om
```

Cada OMDS aparece com o seu brasão e as **duas UG** lado a lado. Em cada UG, o número principal é o **crédito em tela** (vermelho quando há crédito fora do prazo da Portaria); abaixo, empenhado e % do recebido, liquidado (barra), a liquidar (com o que está há mais de 60 dias) e restos a pagar. Logo abaixo, a caixa **Avisos do encerramento**, recolhida, com o resumo «N urgentes · M informativos».

<p align="center">
  <img src="docs/img/painel_omds_claro.png" alt="Cartão de uma OMDS no modo claro" width="49%">
  <img src="docs/img/painel_omds_escuro.png" alt="Cartão de uma OMDS no modo escuro" width="49%">
</p>

<p align="center"><img src="docs/img/painel_celular.png" alt="O painel no iPhone" width="30%"></p>

---

## Do Tesouro Gerencial à tela, sem pessoa

```mermaid
flowchart TB
    subgraph TG["🏦 Tesouro Gerencial · assinaturas PAINEL-DF-CONF-, seg a sex, de madrugada"]
      direction LR
      A1["<b>Empenho e liquidação</b><br/>emissão 5229 × execução 6229 por NE"]
      A2["<b>Crédito em tela e RPNP</b><br/>régua por UG · NC recebidas"]
      A3["<b>RPNP por NE</b> · <b>a liquidar por natureza</b>"]
    end
    TG --> G["📧 Gmail"] --> P["⚙️ <b>Ponte TG DF</b> · Apps Script 06h e 11h<br/>CPF mascarado · favorecido só onde o config libera"] --> DR[("🔒 Drive privado<br/>PONTE_TG_SEM_PESSOA_DF")]
    DR --> GA
    subgraph GA["☁️ GitHub Actions · acionado pela ponte, em segundos"]
      direction LR
      M1["gof_ponte_tg.py<br/>empenho · liquidação"] --> M9["gof_painel.py<br/>monta a página"]
      M2["gof_regua_tg.py<br/>tela · RPNP"] --> M9
      M3["gof_rp_por_ano.py<br/>gof_vedados_rpnp.py<br/>gof_avisos.py"] --> M9
    end
    C["📑 API pública do Contratos.gov.br<br/>contratos e responsáveis"] -.-> GA
    PT["🔎 Portal da Transparência<br/>reserva do B1"] -.-> GA
    GA --> X["🌐 <b>Página pública</b> + dados.json<br/>GitHub Pages"]
    V["👁️ vigia"] -.->|confere a cadeia| GA
    style P fill:#0a84ff,color:#fff,stroke:#0a84ff
    style DR fill:#1d1d1f,color:#fff,stroke:#1d1d1f
    style X fill:#30d158,color:#fff,stroke:#30d158
    style V fill:#ff9f0a,color:#fff,stroke:#ff9f0a
```

```mermaid
sequenceDiagram
    autonumber
    participant TG as Tesouro Gerencial
    participant GM as Gmail
    participant AS as Ponte TG DF
    participant GH as GitHub Actions
    participant PG as Página
    Note over TG: seg a sex, após a carga do DW
    TG->>GM: madrugada · assinaturas PAINEL-DF-CONF- (CSV)
    GM->>AS: 06h · copia para o Drive privado (CPF mascarado)
    AS->>GH: gravou arquivo novo → aciona a montagem (repository_dispatch)
    GH->>GH: portões (testes, recálculo ao centavo, dado pessoal, navegador)
    GH->>PG: publica só se todos passarem
    Note over AS,PG: 11h · segunda rodada, se o TG atrasar · agenda 07:33 e 12:33 como reserva
```

> **Se o TG não enviar** uma assinatura, nada quebra: o painel mantém o último dado bom e mostra a data dele na faixa de status. **Se uma fonte falhar** durante a montagem (TG, régua, RPNP, Contratos.gov.br), aquele bloco mantém o arquivo anterior e a página sai com o resto atualizado.
>
> **Horário:** a ponte aciona a montagem por evento assim que grava arquivo novo (06h e 11h); a montagem começa em segundos. A agenda do GitHub Actions (07:33 e 12:33) fica só como reserva, porque costuma atrasar horas.

---

## O que a DF tem a mais que a BaApLog

O motor é o mesmo do [painel GOF-BaApLog](https://github.com/marcelosaldanha-1978/painel-gof-baaplog), configurado por `config/om.json`. A DF liga blocos que lá estão desligados e já recebeu recursos que ainda não foram portados para lá.

| Recurso | DF | Onde no código |
|---|---|---|
| **Avisos do encerramento** por OMDS e UG, recalculados a cada montagem | ✅ 8 avisos | `motor/gof_avisos.py`, `motor/gof_vedados_rpnp.py` |
| Lista das NE por trás de cada aviso, aberta por toque | ✅ | `motor/gof_painel_modelo.html` |
| **Restos a pagar por ano** nas duas UG de cada OMDS (UG zerada aparece) | ✅ | `motor/gof_rp_por_ano.py` |
| **A liquidar por favorecido**, agrupado por OMDS e UG | ✅ nome e CNPJ; CPF mascarado | `motor/gof_painel_v24.js` (`listaNE`) |
| **Contratos vigentes** com fornecedor, prazo e valor global como teto | ✅ | `motor/gof_contratos.py` |
| **Gestor e fiscais** de cada contrato, sem CPF, com o BI | ✅ | `gof_contratos.responsaveis()` |
| Lista empilhada no celular, toque de 44 px, modo escuro | ✅ | `motor/gof_painel_modelo.html` |
| Carteira GCALC, atas do PNCP, capacidade, dispensa | ⛔ desligados no config | os workflows desses blocos pulam o job |

### 🚦 Os oito avisos do encerramento

Cada aviso entra quando a situação aparece, muda de cor conforme o prazo se aproxima e **some sozinho** quando se resolve. Vermelho e laranja são urgentes; azul e cinza, informativos.

| # | Aviso | O que fazer e até quando | Fundamento |
|---|---|---|---|
| 1 | RPNP de exercícios anteriores bloqueado ou a liquidar | desbloquear até 23/12; liquidar antes do cancelamento | Dec. 93.872/1986, art. 68; Dtz 6.b.2; ev. 19 |
| 2 | NE de 2026 a liquidar | indicar no SIAFI as que vão a RPNP, de 01 a 23/12; a não indicada é anulada | Dec. 93.872/1986, art. 68, § 1º; ev. 9, 20 e 32 |
| 3 | Liquidado e não pago | liquidar até 29/12 e emitir OB até 14h de 30/12 | Dtz 4.c.1; ev. 27 e 28 |
| 4 | Crédito em tela com prazo da NC | empenhar até 03/12 (04/12 nos casos autorizados) | ev. 10, 11 e 12 |
| 5 | NE sem liquidação há mais de 60 dias | avaliar novo fornecedor, devolução do crédito ou anulação | Dtz 6.d.1 e 6.e.1 |
| 6 | NE com saldo residual (menos de R$ 100) | cancelar o saldo | Dtz 6.d.2 |
| 7 | RPNP de 2025 a liquidar (informativo) | reinscrito em 31/12/2026; bloqueado em 30/06/2027 se não liquidado | Dtz 6.b.3; Dec. 93.872/1986, art. 68, § 2º |
| 8 | Diárias, ajuda de custo e suprimento a liquidar | não vão a RPNP: liquidar até 29/12 ou anular | Dtz 6.d.3 |

O aviso 8 só entra se a soma das contas 622920101 + 622920102 por UG fechar **ao centavo** com o item 24 (a liquidar) da régua do mesmo dia.

### 👤 Gestor e fiscais de cada contrato

Fonte: API pública do Contratos.gov.br (`/contrato/{id}/responsaveis`), só as designações **ativas**. Ordem decrescente pelo Decreto nº 11.246/2022 (arts. 8º e 19 a 25). Três linhas fixas em todo contrato, para a lacuna ficar à vista:

| Linha | Sem cadastro |
|---|---|
| **Gestor** · nome (subst. nome) · BI | 🔴 «não cadastrado», ou «sem titular» quando só há substituto |
| **Fiscal técnico** · nome (subst. nome) · BI | 🔴 idem; «Fiscal» sem tipo ocupa esta linha como «Fiscal (tipo não informado)» |
| **Fiscal administrativo** · nome · BI | ⚪ em cinza: a figura pesa nos serviços com mão de obra dedicada |

Fiscal setorial e requisitante aparecem só quando existem. O nome vem sem CPF (cortado antes do « - » que a API usa) e o cartão de cada OMDS conta os contratos **sem fiscal titular ativo**.

---

## Como saber, todo dia, que está funcionando

<table>
<tr>
<td width="33%" valign="top"><h3>📋 Resumo da execução</h3>Cada montagem deixa, na página da execução do Actions, a <b>origem</b> (evento da ponte, agenda ou manual), se <b>publicou</b>, a <b>data dos dados</b> e o resultado de cada fonte e de cada portão. Sem abrir log.</td>
<td width="33%" valign="top"><h3>👁️ Vigia</h3>Segunda e quinta, 08:41, abre ou comenta a issue <b>VIGIA</b> se a montagem ou os dados pararem mais de 2 dias úteis, ou se chegou dado novo e a ponte não acionou a montagem por evento.</td>
<td width="33%" valign="top"><h3>🏷️ Faixa de status</h3>No topo da página, a data de cada fonte com a cor da idade: verde até 2 dias úteis, laranja de 3 a 5, vermelho acima de 5. Dado velho nunca se passa por novo.</td>
</tr>
</table>

---

## Portões antes de publicar

```mermaid
flowchart TB
    S(["evento da ponte, agenda ou manual"]) --> C
    subgraph C["🧪 Código"]
      direction LR
      P7["7 · zizmor<br/>(workflows)"] --> P2["2 · lint<br/>(ruff)"] --> P1["1 · suíte<br/>(pytest)"]
    end
    C --> Dd
    subgraph Dd["📊 Dados e página"]
      direction LR
      M["montagem"] --> P3["3 · recálculo<br/>independente"] --> P4["4 · JSON embutido<br/>e hash"] --> P5["5 · dado pessoal<br/>no lugar certo"] --> P6["6 · navegador<br/>390 e 1280 px"]
    end
    Dd -->|todos passam| OK(["✅ publica"])
    Dd -.->|um reprova| NO(["⛔ mantém a versão anterior"])
    style OK fill:#30d158,color:#fff,stroke:#30d158
    style NO fill:#ff453a,color:#fff,stroke:#ff453a
```

Travas de conteúdo além dos portões:

- **B1 (empenho e liquidação):** o líquido tem de conferir **ao centavo** com o item 23 (empenhado) do TG.
- **RPNP por ano:** a soma das NE por UG tem de bater **ao centavo** com o item 43 da régua do mesmo dia, e a soma das contas 531 tem de igualar a das contas 631 em cada NE.
- **Aviso 8:** soma por UG igual ao item 24 da régua, ao centavo.
- **Contratos:** se a API falhar numa OMDS, ela sai com ressalva; se falhar em todas, fica o arquivo anterior.
- **Navegador:** nada pode passar da borda a 390 px (iPhone) nem a 1280 px, e nenhum erro de JavaScript.

---

## Calendário que baliza a página — Portaria SEF/C Ex nº 399/2026

```mermaid
timeline
    title Encerramento do exercício de 2026
    03 dez : NE dos créditos remanejados (ev. 10)
    04 dez : última NC do EME ou da UGR (ev. 11)
    15 dez : fase interna das demandas do PCA 2027 (ev. 16)
    01 a 23 dez : indicação de RPNP no SIAFI (ev. 19 e 20)
    29 dez : liquidar diárias, ajuda de custo e suprimento (Dtz 6.d.3)
    30 dez : OB até 14h · anular NE não indicadas (ev. 26, 28 e 32)
```

Datas marcadas como «estimadas» no Calendário podem mudar por mensagem da D Cont; ficam no calendário do exercício em `config/calendario/` e as datas dos avisos em `datas_avisos`.

---

## Automação

| | Workflow | Quando (Brasília) | O que faz |
|---|---|---|---|
| 🟢 | `montagem.yml` | acionada pela ponte (06h e 11h, por evento); agenda 07:33 e 12:33 como reserva; manual | ponte do TG, régua, RPNP, aviso 8, contratos, Portal, portões e publicação; resumo da execução |
| 🔵 | `ci.yml` | a cada push | portões de código |
| 🟡 | `vigia.yml` | segunda e quinta 08:41 | abre issue se a cadeia parar ou se a ponte não acionar a montagem |
| ⚪ | `diag-contratos.yml` | só manual | diagnóstico só de leitura da conexão com o Contratos.gov.br a partir do GitHub |
| ⚫ | `capacidade.yml`, `conferencia.yml`, `fichas-pncp.yml` | agenda semanal | herdados do motor; **pulam o job** porque os blocos estão desligados no config da DF |

<details>
<summary><b>🔧 30/11/2026: por que a coleta de contratos falhava na nuvem</b></summary>

No GitHub, o Python 3.14 traz o OpenSSL 3.5, que oferece por padrão a troca de chaves pós-quântica X25519MLKEM768. O servidor `contratos.comprasnet.gov.br` derruba essa conexão («Connection reset by peer» em cerca de 11 s); no computador local, com OpenSSL 3.0, a chave não é oferecida e a coleta funcionava. O teste `diag-contratos.yml` provou a causa: com a chave nova, as 3 UG falham; sem ela, as 3 respondem. A correção (`motor/gof_capacidade.py`, `contexto_tls()`) limita os grupos a X25519, P-256 e P-384, a mesma segurança da conexão do computador local. Desde então a montagem coleta os contratos sozinha.

</details>

---

<details>
<summary><b>📂 Fontes e dados (<code>dados/</code>)</b></summary>

- `execucao/` — extrato da execução (B1) gerado pela ponte do TG: NE, UG, data, valor e modalidade; o líquido confere com o item 23.
- `liquidacao/ultimo.json` — empenhado, liquidado, a liquidar e +60 dias por UG e OMDS; com o favorecido liberado no config, também por NE.
- `encerramento/regua.json` — crédito em tela e RPNP por UG (régua do TG).
- `encerramento/rp_por_ano.json` — RPNP por UG e ano de inscrição.
- `encerramento/vedados_rpnp.json` — diárias, ajuda de custo e suprimento a liquidar, por NE (aviso 8), sem pessoa.
- `contratos/contratos.json` — contratos vigentes e responsáveis (nome sem CPF e BI).
- `portal/` — extrato do Portal da Transparência, reserva do B1.
- `painel/<data>/` — cada montagem (dados.json, index.html, SHA256SUMS); `painel/ultimo/` é a vigente.

O CSV original do Tesouro Gerencial nunca entra neste repositório: ele fica no Gmail e no Drive privado da ponte.

</details>

<details>
<summary><b>👤 Dados pessoais: o que aparece e o que não aparece</b></summary>

Por decisão do responsável pelo painel, registrada no projeto, o config da DF libera o **favorecido** (`dados_pessoais.favorecido: true`): nome e CNPJ aparecem nos detalhes por NE e nos contratos, como no Portal da Transparência.

- **CPF de pessoa física sempre mascarado** (`***.ddd.ddd-**`), na ponte e de novo no motor. O modo «completo» é recusado pelo `verificar_config.py` enquanto a página for pública.
- **Gestor e fiscais:** só o nome e o BI; o CPF que a API traz é cortado antes de gravar.
- O verificador de saída reprova a publicação se achar CPF inteiro ou a chave `favorecido` fora dos detalhes autorizados.

Detalhes em [SECURITY.md](SECURITY.md).

</details>

<details>
<summary><b>🤖 Para leitura por máquina</b></summary>

A página monta os números por JavaScript; quem lê sem executar script (agentes, busca, WebFetch) deve usar [`dados.json`](https://marcelosaldanha-1978.github.io/painel-gof-df/dados.json), o mesmo JSON embutido na página (hash no rodapé).

</details>

<details>
<summary><b>💻 Rodar localmente</b></summary>

```bash
pip install -r requirements.txt
python motor/verificar_config.py                     # config da DF
python -m pytest -q                                  # suíte
python -m ruff check motor tests                     # lint
python motor/gof_painel.py --extrato dados/execucao/ultimo.json --saida saida
python motor/verificar_saida.py --saida saida        # portão de dado pessoal e hash
python motor/prova_navegador.py --saida saida        # portão 6 (navegador)
```

</details>

---

<sub>Cadeia isolada da BaApLog: repositório, conta de serviço, pasta do Drive, assuntos de e-mail e token de disparo próprios. Governança e decisões vivem na pasta do projeto «PAINEL GOF DF» (OneDrive); este repositório é a fonte do <b>código</b> do painel da DF. Segurança: <a href="SECURITY.md">SECURITY.md</a>. Fundamento: Lei nº 4.320/1964, Lei nº 14.133/2021, Decreto nº 93.872/1986, Decreto nº 11.246/2022 e Portaria SEF/C Ex nº 399/2026.</sub>
