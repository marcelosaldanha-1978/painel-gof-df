# 🔐 Segurança do painel GOF-DF

<p align="center">
  <img alt="Segredos" src="https://img.shields.io/badge/segredos-2%20de%20leitura%20%2B%201%20token%20de%20disparo-ff9f0a">
  <img alt="Actions" src="https://img.shields.io/badge/actions-12%20usos%20fixados%20por%20SHA-0a84ff">
  <img alt="Permissões" src="https://img.shields.io/badge/permiss%C3%B5es-contents%3A%20read%20no%20topo%20(4%2F4)-6e6e73">
  <img alt="Varredura de segredos" src="https://img.shields.io/badge/varredura%20de%20segredos-ligada%20com%20bloqueio%20no%20push-30d158">
  <img alt="Relato privado" src="https://img.shields.io/badge/relato%20privado%20e%20Dependabot-ligados-30d158">
  <img alt="CPF" src="https://img.shields.io/badge/CPF-sempre%20mascarado-30d158">
</p>

> [!IMPORTANT]
> Este repositório e a página são **públicos por desenho**. A proteção não depende de esconder o código. Depende de três coisas: **o CPF nunca chegar inteiro aqui**, **cada dado pessoal ficar só onde o config autoriza** e **nada ser publicado sem passar pelos portões**.

<p align="center"><sub>
<a href="#-o-que-se-protege">O que se protege</a> ·
<a href="#-modelo-de-ameaças">Modelo de ameaças</a> ·
<a href="#️-defesa-em-camadas">Camadas</a> ·
<a href="#-credenciais">Credenciais</a> ·
<a href="#️-workflows-e-cadeia-de-suprimentos">Workflows</a> ·
<a href="#-conexões-de-saída">Conexões</a> ·
<a href="#️-riscos-aceitos-e-fora-do-escopo">Riscos aceitos</a> ·
<a href="#-pontos-em-aberto">Em aberto</a> ·
<a href="#-se-algo-der-errado">Incidente</a> ·
<a href="#-reportar-um-problema">Reportar</a>
</sub></p>

---

## 🎯 O que se protege

| Ativo | Por que importa | Proteção principal |
|---|---|---|
| **CPF de pessoa física** | dado pessoal; o que for publicado fica no histórico público do git | mascarado duas vezes (ponte e motor) na hora de gravar; o verificador barra CPF inteiro na página e no `dados.json` antes de publicar |
| **Favorecido** (nome e CNPJ), gestor e fiscais | dado de gestão que a DF decidiu mostrar | só nos detalhes que o config autoriza; gestor e fiscais só com nome e BI |
| **Integridade dos números** | a página orienta decisões do encerramento e das contratações | recálculo independente e travas ao centavo contra o Tesouro Gerencial; limite de vigência dos contratos pela natureza da tabela, conferida contrato a contrato |
| **Credenciais** | dão acesso ao Drive privado e ao repositório | duas chaves só de leitura no GitHub; o token de disparo fora dele |
| **Disponibilidade** | a página é consultada no celular, antes do expediente | página anterior fica no ar se algo falhar; agenda de reserva; vigia |

### Diferença em relação ao painel da BaApLog

O código é o mesmo nos dois painéis (este repositório é o padrão; o [painel GOF-BaApLog](https://github.com/marcelosaldanha-1978/painel-gof-baaplog) é espelho), mas a política de dado pessoal é configurada por OM. Na DF vale a regra dos painéis (dados como vêm do TG, só com o CPF mascarado); a BaApLog mantém o corte do favorecido como exceção declarada:

| | BaApLog | DF |
|---|---|---|
| Favorecido (nome e CNPJ) | cortado na origem; zero dado pessoal | **mostrado** nos detalhes por NE e nos contratos, como no Portal da Transparência |
| CPF de pessoa física | cortado | **sempre mascarado** (`***.ddd.ddd-**`); o modo «completo» é recusado pelo código |
| Gestor e fiscais de contrato | não coletados | **nome e BI**, sem CPF |
| Cadeia | conta de serviço, pasta, assuntos e token próprios | idem, **isolada**. A ponte (Apps Script) recusa rodar com a pasta, a conta de serviço, o repositório ou o prefixo dos assuntos do painel da BaApLog. No repositório, o portão 0 reprova prefixo que se confunda com o da referência e a pasta padrão. As duas pontes rodam na mesma conta Google do responsável |

---

## 🧭 Modelo de ameaças

<p align="center"><picture>
  <source media="(prefers-color-scheme: light)" srcset="docs/img/fronteiras-claro.svg">
  <img src="docs/img/fronteiras.svg" alt="Figura animada: quatro zonas de confiança (fontes externas, conta Google, GitHub Actions e público), o dado atravessando cinco fronteiras numeradas e ataques simulados barrados" width="100%">
</picture></p>

### Zonas de confiança

| Zona | Quem controla | O que guarda |
|---|---|---|
| **Ⓐ Fontes externas** | STN (Tesouro Gerencial), Contratos.gov.br, Portal da Transparência | o dado de origem: CPF inteiro no CSV do TG; na API de contratos, o CPF do responsável já vem mascarado, antes do nome; o documento do fornecedor pessoa física o motor mascara de qualquer forma |
| **Ⓑ Conta Google do responsável** | o responsável pelo painel | o Gmail com os CSV, a ponte (Apps Script) com o token de disparo e o Drive privado |
| **Ⓒ GitHub Actions** | o GitHub, por workflow deste repositório | uma máquina nova a cada montagem, apagada no fim; os dois segredos de leitura ficam guardados no repositório e só são entregues ao job da montagem, durante a execução |
| **Ⓓ Público** | qualquer pessoa | a página, o `dados.json`, o código e o histórico do git |

**O que é vulnerabilidade aqui:** dado pessoal (CPF inteiro, favorecido fora do lugar autorizado) no repositório ou na página; segredo exposto; um caminho para alterar o código, a montagem ou a página sem a conta do responsável; um workflow que dê escrita ou segredo a quem não deveria ter. **O que não é:** valor errado que veio assim da fonte oficial (TG, Contratos.gov.br, Portal); dado velho com a data à vista; o favorecido autorizado, que é publicado por decisão do responsável.

### As cinco travessias

| # | De → para | Controle |
|---|---|---|
| **1** | TG → ponte | a ponte busca só e-mails do remetente do Tesouro Gerencial, com o assunto `PAINEL-DF-CONF-`, anexo e até 4 dias; mascara o CPF dos arquivos com favorecido antes de gravar no Drive privado |
| **2** | ponte → montagem | o token de disparo alcança só este repositório; sem ele, a agenda roda a montagem |
| **3** | Drive → montagem | a conta de serviço é só **Leitor** da pasta e não tem papel no projeto Google Cloud; o token pede só `drive.readonly` |
| **4** | Contratos.gov.br → montagem | do responsável, gravam-se só o nome e o BI; a parte do cadastro com o CPF é descartada (`gof_contratos.nome_sem_cpf()`); o documento do fornecedor pessoa física é mascarado pelo motor (`gof_contratos.fornecedor()`) |
| **5** | montagem → público | só publica com o config conferido e os sete portões verdes; a página não faz nenhum pedido externo |

### Ameaças por categoria (STRIDE)

| Categoria | Exemplo | Controle | Risco que sobra |
|---|---|---|---|
| **Falsificação** | e-mail forjado com o assunto das assinaturas; disparo da montagem por terceiro | filtro de remetente, assunto e anexo na ponte; travas ao centavo cruzam arquivos diferentes do TG (B1 com o item 23, RPNP com o item 43, aviso 8 com o item 24); disparo só com o token | um conjunto forjado e coerente entre si passaria pelas travas: depende da conta Google do responsável |
| **Adulteração** | action trocada num workflow; force push na `main`; número alterado | actions por SHA de 40 caracteres e zizmor (portão 7); ruleset 28172897; recálculo independente (portão 3) | quem tiver o token de disparo pode alterar o código e, com ele, a montagem (ver «Token de disparo») |
| **Repúdio** | não saber quem publicou o quê | cada montagem que muda dados grava um commit do bot com o id da execução; `SHA256SUMS` por dia em `dados/painel/<data>/`; resumo da execução no Actions | os commits não são assinados; o `SHA256SUMS` prova integridade, não autoria, porque fica no mesmo repositório; o resumo some com a retenção dos logs |
| **Vazamento** | CPF inteiro na página; segredo no código; chave lida por código malicioso | máscara na ponte e no motor; `verificar_saida.py` (portão 5); varredura de segredos do GitHub com bloqueio no push | o favorecido autorizado fica no histórico público, por decisão do responsável; dependência comprometida no job da montagem (ver «Riscos aceitos») |
| **Indisponibilidade** | TG, Drive, Contratos.gov.br ou GitHub fora do ar | fonte que falha mantém o arquivo anterior; portão reprovado mantém a página anterior; agenda de reserva; vigia dentro da ponte do Apps Script (de hora em hora, 05h às 13h), fora do GitHub, avisa por e-mail na mudança de estado, e a página mostra no rodapé a hora da última conferência do vigia | a agenda do GitHub atrasa horas (o vigia de segunda, 30/11/2026, marcado para 08:41, rodou às 21h19; o caminho do alerta foi provado à mão nesse dia); a página pode ficar com dado de dias atrás, sempre com a data à vista |
| **Elevação de privilégio** | workflow ganhando escrita que não precisa | `contents: read` no topo dos 3 workflows; escrita só nos jobs que gravam; `persist-credentials: false`; a CI não recebe os segredos do repositório | o job que grava também instala as dependências e roda os portões (ver «Pontos em aberto») |

---

## 🛡️ Defesa em camadas

<p align="center"><picture>
  <source media="(prefers-color-scheme: light)" srcset="docs/img/seguranca-claro.svg">
  <img src="docs/img/seguranca.svg" alt="Figura animada: uma ficha com favorecido, CPF e texto livre passa pelas cinco camadas e sai mascarada; uma segunda ficha, com CPF só em dígitos, é barrada na camada 4 e nada é publicado" width="100%">
</picture></p>

| Camada | Onde | O que faz |
|---|---|---|
| **1 · Origem** | Apps Script «Ponte TG DF» | mascara o CPF nos arquivos com favorecido, tira as colunas de favorecido da emissão usada no B1, grava o favorecido por NE em arquivo à parte |
| **2 · Passagem** | Drive privado `PONTE_TG_SEM_PESSOA_DF` | compartilhado com a conta de serviço `painel-df-leitura`, papel Leitor |
| **3 · Runner** | GitHub Actions | lê o Drive só com leitura; o motor mascara o CPF de novo e só publica o favorecido nos detalhes autorizados |
| **4 · Antes de publicar** | portões | recálculo ao centavo, `verificar_saida.py` na página e no `dados.json` (CPF inteiro; CPF só em dígitos nos campos de pessoa e de texto; favorecido fora do lugar) e navegador headless |
| **5 · Depois** | guardas | `main` sem force push e sem exclusão; vigia da cadeia |

**Onde o CPF é mascarado:** duas vezes. Primeiro na ponte, dentro da conta Google do responsável, antes de gravar no Drive privado (`ponteTGMascararCpf_`, em `ponte/PonteTG.gs`). Depois no motor (`gof_config.mascarar_cpf`), com a mesma regra, na hora de gravar cada JSON. O CNPJ não é tocado.

**O que vai sem pessoa:** a emissão usada no B1 perde as colunas de favorecido. O arquivo do aviso 8 (a liquidar por natureza) é gravado sem o favorecido, e o motor o recusa se a coluna aparecer (trava P-VD-2). O texto livre de NE e de NC fica no Drive privado: o motor o lê no runner, mas ele não vai ao repositório nem à página.

### Dado pessoal: o que barra o quê

| Trava | Onde | O que impede |
|---|---|---|
| Máscara de CPF | ponte (`ponte/PonteTG.gs` com `ponte/config/df.gs`) e motor (`gof_config.mascarar_cpf`) | CPF inteiro nos arquivos com favorecido, nos JSON de `dados/` e na página |
| Modo «completo» bloqueado | `verificar_config.py`, `gof_config.py` e ponte | ligar o CPF inteiro |
| Arquivo sem pessoa | `gof_vedados_rpnp.py` (P-VD-2) | o arquivo do aviso 8 ser lido com coluna de favorecido |
| Responsáveis sem CPF | `gof_contratos.nome_sem_cpf()` | a parte do cadastro com o CPF do gestor ou do fiscal ser gravada |
| Verificador | `motor/verificar_saida.py` | na página e no `dados.json`: CPF inteiro com separador, CPF só em dígitos nos campos de pessoa e de texto, e a chave `favorecido` fora dos detalhes autorizados |
| Escopo do favorecido | `config/om.json` (`dados_pessoais`) | a regra (dados como vêm do TG, CPF mascarado) vale para toda OM que copiar o padrão; só `"favorecido": false` no config da OM desliga |

> [!WARNING]
> **O que for publicado fica no histórico do git.** Por isso a máscara é feita na origem e de novo na gravação, e o verificador roda antes de cada publicação, não depois. O verificador lê a página e o `dados.json`; os demais JSON de `dados/` que o commit da montagem grava dependem da máscara feita na gravação.

<details>
<summary><b>Pontos de atenção da ponte e do Drive</b></summary>

- O corte do favorecido da emissão do B1 é pelo nome do cabeçalho («NE CCor - Favorecido» e a coluna companheira sem rótulo), nunca pela posição; linha com largura diferente da do cabeçalho faz a ponte recusar o arquivo. Se o Tesouro Gerencial mudar o rótulo da coluna, revisar a ponte. O verificador de saída continua barrando CPF inteiro na página.
- O Drive privado guarda mais do que a página mostra. A informação complementar da NE (com o texto livre) e os arquivos de crédito vão sem máscara e não saem do Drive. O arquivo inteiro de favorecidos também fica lá; para o repositório vai só o favorecido das NE com saldo a liquidar e dos RPNP, com o CPF mascarado.
- Todos os arquivos datados da pasta vão para a lixeira depois de 15 dias, a cada gravação de um par novo de empenho.
- **O favorecido publicado fica no histórico público do git** (`dados/liquidacao/`, `dados/encerramento/rp_por_ano.json`, `dados/contratos/contratos.json`, com fornecedor e documento, e cada `dados/painel/<data>/dados.json`), por decisão do responsável.
- O código da ponte (Apps Script) não está neste repositório: o que se diz dela aqui vem do projeto do Apps Script, não de arquivo versionado.

</details>

---

## 🔑 Credenciais

<p align="center"><picture>
  <source media="(prefers-color-scheme: light)" srcset="docs/img/credenciais-claro.svg">
  <img src="docs/img/credenciais.svg" alt="Figura animada: cada uma das três credenciais alcança um recurso só, e as tentativas fora do alcance são recusadas; abaixo, as guardas do repositório, com o Dependabot e o relato privado" width="100%">
</picture></p>

| Segredo (GitHub) | O que é | Alcance | Usado em |
|---|---|---|---|
| `GOOGLE_SA_JSON` | chave da conta de serviço `painel-df-leitura` (projeto Google Cloud `painel-df`) | **Leitor** da pasta `PONTE_TG_SEM_PESSOA_DF`; sem papel no projeto; o token pede só o escopo `drive.readonly` | `montagem.yml` (4 passos) |
| `PORTAL_TRANSPARENCIA_API_KEY` | chave da API do Portal da Transparência | consulta pública (reserva do B1) | `montagem.yml` (1 passo) |

**Nunca aqui:** token pessoal do GitHub, conta de serviço com escrita ou a chave de qualquer recurso da BaApLog. A API do Contratos.gov.br é pública e não usa credencial. A CI (`ci.yml`) e o diagnóstico não recebem os segredos do repositório; usam só o `GITHUB_TOKEN` do próprio workflow.

### ⚠️ Token de disparo (26/11/2026, decisão do responsável)

| | |
|---|---|
| **O quê** | token *fine-grained* do GitHub, próprio da DF (`painel-gof-df-disparo`) |
| **Onde fica** | **fora do GitHub**: na propriedade `GITHUB_DISPATCH_TOKEN` do Apps Script «Ponte TG DF»; nunca no código nem no git (o histórico foi varrido em 30/11/2026, sem ocorrência) |
| **Alcance** | só este repositório; *Contents: read and write* (o `repository_dispatch` exige essa permissão) |
| **Para quê** | a ponte aciona a montagem (`repository_dispatch`, tipo `csv-chegou`) assim que grava arquivo novo, em vez de esperar a agenda do GitHub, que atrasa horas |
| **Validade** | **sem data de expiração**, por decisão do responsável; revogar à mão ao deixar a função |
| **Risco aceito, com o alcance real** | quem obtiver o token pode alterar o código deste repositório (menos os workflows) e disparar a montagem. A montagem roda esse código com a chave da conta de serviço e a do Portal: o token vazado chega, por ela, a **todo o Drive privado da ponte**, inclusive o texto livre e os arquivos de crédito que não saem de lá, e à página. Também pode mover ou apagar a tag `v1.0`. Mitigação: o token fica só na conta Google do responsável |
| **Sem o token** | nada quebra: a montagem sai pela agenda |

### Ciclo de vida

| Quando | O quê |
|---|---|
| **26/11/2026** | repositório, conta de serviço `painel-df-leitura` e pasta privada da ponte; token de disparo próprio da DF no Apps Script (sem validade); `main` protegida por ruleset |
| **30/11/2026** | TLS da coleta de contratos ajustado, sem credencial nova; o token Google deixou de pedir o escopo de planilhas (fica só `drive.readonly`); Dependabot mensal das actions, alertas do Dependabot e relato privado de vulnerabilidade ligados |
| **Todo ano, em outubro** | o vigia da ponte (num e-mail de lembrete, uma vez por dia útil do mês) alerta para recadastrar as assinaturas `PAINEL-DF-CONF-` no TG, que a STN cancela em 31/10 |
| **Ao deixar a função** | revogar o token de disparo, a chave da conta de serviço e a chave do Portal da Transparência; cancelar as assinaturas `PAINEL-DF-CONF-` no TG; desligar o GitHub Pages, porque arquivar o repositório não tira a página do ar; arquivar o repositório. A cadeia da BaApLog não é tocada |

---

## ⚙️ Workflows e cadeia de suprimentos

| Regra | Estado conferido em 30/11/2026 |
|---|---|
| Actions fixadas por SHA de 40 caracteres | **10 usos de 6 actions**, todos fixados (ci 3, diag 2, montagem 5) |
| Atualização das actions | mensal, pelo Dependabot (`.github/dependabot.yml`): um pedido só, agrupado, com versões publicadas há pelo menos 7 dias; a CI e o zizmor rodam no pedido antes do merge. O primeiro (setup-python 7.0.0 → 7.1.0) entrou em 30/11/2026 |
| `permissions: contents: read` no topo | **3 de 3** workflows |
| Permissões além da leitura | `contents: write` no job da montagem, que grava o histórico; `pages: write` e `id-token: write` (OIDC do deploy) só na publicação. O job da montagem com `contents: write` também instala as dependências, roda os portões e chama as APIs externas |
| `persist-credentials: false` no checkout | **3 de 3** checkouts |
| `zizmor` na CI (push na `main` e pull request) e de novo na montagem, com severidade e confiança mínimas «low» | portão 7: zizmor reprovado **impede a publicação**. Em 30/11 reprovou o novo `diag-contratos.yml`, que foi corrigido no mesmo dia (`persist-credentials: false`) |
| Regra da `main` (ruleset 28172897) | **bloqueia force push e exclusão** da branch, sem exceção; não exige pull request nem status check, para não travar os commits do bot da montagem. As tags não têm regra |
| Varredura de segredos do GitHub | **ligada**, com bloqueio no push (*push protection*) |
| Publicação | GitHub Pages por workflow, só HTTPS, pelo ambiente `github-pages` |
| Tempo e concorrência | todo job tem `timeout-minutes`; a montagem não roda em paralelo consigo mesma (`concurrency`): a nova espera a anterior e, se já houver outra na fila, a mais nova a substitui; na CI, um push novo no mesmo ramo cancela a execução anterior |

A CI roda, em ordem, zizmor, ruff, pytest e a montagem de prova (portões 0, 3, 4 e 5, e o navegador). Um achado deixa a CI vermelha. A montagem não depende da CI: ela roda os portões de novo antes de publicar.

> [!NOTE]
> **Dependências Python:** o `requirements.txt` fixa uma faixa só para o `ruff` (regra nova não pode barrar a montagem sem revisão). As demais, inclusive o `zizmor`, têm só versão mínima, sem hash: o runner instala a versão mais nova a cada montagem. Os portões protegem a **página**, porque rodam com o que foi instalado; não protegem os **segredos** de um pacote comprometido (ver «Riscos aceitos»). Desde 30/11/2026, os **alertas do Dependabot** avisam o responsável quando uma dependência declarada tem falha conhecida (só o aviso, sem pull request automático).

---

## 🌐 Conexões de saída

| Destino | Para quê | Observação |
|---|---|---|
| `oauth2.googleapis.com` e `www.googleapis.com/drive/v3` | trocar a chave da conta de serviço por um token de 1 hora e ler a pasta privada da ponte | só leitura |
| `contratos.comprasnet.gov.br` | contratos vigentes, histórico de termos e responsáveis | API pública; sem a troca de chaves pós-quântica, que o servidor derruba (`contexto_tls()` em `motor/gof_http.py`): no runner, que não tem `set_groups`, só P-256; a verificação do certificado continua ligada |
| `api.portaldatransparencia.gov.br` | reserva do B1 | chave de API de consulta |
| `github.com` e `api.github.com` | checkout, `git pull` e `git push` do commit da montagem; zizmor; envio do artefato da página e da prova ao armazenamento do Actions; o disparo da montagem | no runner, com o `GITHUB_TOKEN` do próprio workflow; o disparo sai do Apps Script, com o token de disparo |
| PyPI, download do Python, do Playwright e repositórios `apt` do Ubuntu | instalar as dependências e o navegador dos portões (`playwright install --with-deps`) | nos jobs que rodam os portões: a CI e o job de montagem |

A página publicada **não faz nenhum pedido externo**: o portão 6 reprova se o navegador registrar qualquer um.

---

## ⚖️ Riscos aceitos e fora do escopo

| Risco aceito | Por quê | Onde está a decisão |
|---|---|---|
| Token de disparo sem validade e com *Contents: write* | a montagem por evento publica em minutos; a agenda atrasa horas | tabela do token, acima |
| Dependências sem hash no job que recebe os segredos | um pacote comprometido no PyPI, mesmo indireto, poderia ler a chave da conta de serviço e o `GITHUB_TOKEN`; hoje o risco é aceito pela simplicidade, e a correção está em «Pontos em aberto» | nota de dependências, acima |
| Favorecido no histórico público do git | transparência igual à do Portal da Transparência | «Pontos de atenção», acima |
| Natureza do contrato (contínuo ou escopo) classificada fora da API | o Contratos.gov.br não a informa, e um erro na tabela muda o limite mostrado; a tabela foi conferida por auditor independente, os casos de dúvida trazem «Conferir» no cartão, e o contrato novo sai com natureza presumida pelo objeto, marcada em laranja, até a rotina semanal propor a confirmação | `config/contratos_natureza.json`; README, «Contratos» |
| Corte do favorecido da emissão do B1 pelo nome do cabeçalho | segue o rótulo atual da coluna; se o TG o mudar, revisar a ponte; o verificador ainda barra CPF inteiro na página | «Pontos de atenção», acima |

**Fora do escopo deste modelo:** o comprometimento da conta Google ou da conta GitHub do responsável; a segurança do Tesouro Gerencial, do SIAFI e das APIs públicas; a indisponibilidade prolongada do GitHub. Nesses casos vale a resposta a incidente abaixo.

---

## 🧩 Pontos em aberto

Lacunas conhecidas, levantadas na auditoria independente de 30/11/2026 (a prova manual do vigia, também levantada ali, foi feita no mesmo dia). As demais ainda **não foram decididas** pelo responsável; ficam aqui para o leitor saber o que existe e o que não existe.

| Lacuna | O que mudaria | Custo | Benefício |
|---|---|---|---|
| Dependências sem hash e job único com escrita e segredos | `requirements.lock` com hash e `pip install --require-hashes`; separar «coletar e conferir» (com segredos, só leitura) de «gravar» (só git, com escrita) | médio | alto: fecha o caminho mais provável de vazamento da chave |
| Token de disparo com *Contents: write* | disparar por `workflow_dispatch` com um token só de *Actions*, com validade de 1 ano | baixo | alto: o token vazado deixa de alterar código e de chegar aos segredos |
| Chave JSON da conta de serviço | federação de identidade (OIDC) do GitHub com o Google Cloud, presa a este repositório e à `main` | médio | médio a alto: um vazamento rende um token de 1 hora, não uma chave permanente |
| Análise de código | CodeQL na configuração padrão (gratuito em repositório público) | quase nenhum | médio |
| Proveniência e marcos | atestação do que se publica (`actions/attest`), regra para as tags | baixo | médio, para o Repúdio |
| Política de conteúdo da página | `Content-Security-Policy` por `<meta>`, com o hash do script | baixo | médio: «sem pedido externo» vira regra do navegador |
| Verificador só na página e no `dados.json` | rodar a busca de CPF inteiro em tudo o que o commit da montagem grava | baixo | médio |

---

## 🚨 Se algo der errado

<p align="center"><picture>
  <source media="(prefers-color-scheme: light)" srcset="docs/img/incidente-claro.svg">
  <img src="docs/img/incidente.svg" alt="Figura animada: cinco passos de resposta a incidente, detectar, conter, corrigir, decidir e registrar, contados com o caso real de 30/11 em que o zizmor reprovou um workflow novo, com a volta da trava nova para o começo" width="100%">
</picture></p>

1. **Detectar.** Um portão reprova na CI ou na montagem, o vigia da ponte manda e-mail ou o rodapé mostra a conferência atrasada, ou alguém avisa pelo relato privado ou por issue.
2. **Conter.** A página anterior continua no ar enquanto a montagem não passa. Se uma credencial vazou, revogar na hora: o token de disparo no GitHub, a chave da conta de serviço no Google Cloud e a chave do Portal da Transparência.
3. **Corrigir.** Tirar o problema da saída e montar de novo, com todos os portões verdes.
4. **Decidir.** Se dado pessoal chegou a ser publicado, avaliar com o responsável a reescrita do histórico, porque o histórico é público.
5. **Registrar.** Anotar no LOG do projeto a causa, o efeito e a trava nova, que vira teste ou portão.

---

## 📣 Reportar um problema

1. **Falha de segurança** (credencial exposta, dado pessoal na página, brecha num workflow): use o **relato privado** do GitHub, em [Security › Report a vulnerability](https://github.com/marcelosaldanha-1978/painel-gof-df/security/advisories/new). Só o responsável pelo painel vê o relato. Ligado em 30/11/2026. O painel é mantido por uma pessoa: não há prazo formal de resposta.
2. **Outros problemas** (número errado, página fora do ar, texto confuso): abra uma **issue** dizendo **onde** está (arquivo, linha, URL), sem colar o dado sensível, nem em print.
3. Se for CPF inteiro ou dado pessoal fora do lugar na página, a correção é tirar da saída **e** avaliar a reescrita do histórico com o responsável, porque o histórico é público.

| Versão | Recebe correção |
|---|---|
| branch `main` e a página no ar | ✅ |
| tag `v1.0` e qualquer outro ponto do histórico | ⛔ é um marco, não uma versão mantida à parte |

<sub>As figuras são SVG animados só por CSS, sem script, com variante clara e escura; quem pede menos movimento no sistema operacional vê cada uma parada no estado final. Normas de referência: Lei nº 13.709/2018 (LGPD) para o tratamento de dado pessoal; Lei nº 12.527/2011 (LAI) para a publicidade dos dados de gestão; Decreto nº 11.246/2022 para a designação de gestor e fiscais.</sub>
