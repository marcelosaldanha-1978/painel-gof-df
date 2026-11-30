# 🔐 Segurança do painel GOF-DF

<p align="center">
  <img alt="Segredos" src="https://img.shields.io/badge/segredos-2%20de%20leitura%20%2B%201%20token%20de%20disparo-ff9f0a">
  <img alt="Actions" src="https://img.shields.io/badge/actions-23%2F23%20fixadas%20por%20SHA-0a84ff">
  <img alt="Permissões" src="https://img.shields.io/badge/permiss%C3%B5es-contents%3A%20read%20no%20topo%20(7%2F7)-6e6e73">
  <img alt="CPF" src="https://img.shields.io/badge/CPF-sempre%20mascarado-30d158">
</p>

> Este repositório e a página são **públicos por desenho**. A proteção não depende de esconder o código. Depende de três coisas: **o CPF nunca chegar inteiro aqui**, **cada dado pessoal ficar só onde o config autoriza** e **nada ser publicado sem passar pelos portões**.

---

## 🧭 Diferença em relação ao painel-mãe (BaApLog)

O motor é o mesmo do [painel GOF-BaApLog](https://github.com/marcelosaldanha-1978/painel-gof-baaplog), mas a política de dado pessoal da DF é outra, por decisão do responsável pelo painel:

| | BaApLog | DF |
|---|---|---|
| Favorecido (nome e CNPJ) | cortado na origem; zero dado pessoal | **mostrado** nos detalhes por NE e nos contratos, como no Portal da Transparência |
| CPF de pessoa física | cortado | **sempre mascarado** (`***.ddd.ddd-**`); o modo «completo» é recusado pelo código |
| Gestor e fiscais de contrato | não coletados | **nome e BI**, sem CPF |
| Cadeia | conta de serviço, pasta, assuntos e token próprios | idem, **isolada**: a ponte recusa rodar se a pasta, a conta de serviço, o repositório ou o prefixo dos assuntos forem os do painel-mãe. As duas pontes rodam na mesma conta Google do responsável |

---

## 🛡️ Defesa em camadas

<p align="center"><img src="docs/img/seguranca.svg" alt="As cinco camadas: ponte, Drive privado, runner, verificador antes de publicar e guardas depois" width="100%"></p>

| Camada | Onde | O que faz |
|---|---|---|
| **1 · Origem** | Apps Script «Ponte TG DF» | mascara o CPF nos arquivos com favorecido, tira as colunas de favorecido da emissão usada no B1, grava o favorecido por NE em arquivo à parte |
| **2 · Passagem** | Drive privado `PONTE_TG_SEM_PESSOA_DF` | compartilhado com a conta de serviço `painel-df-leitura`, papel Leitor |
| **3 · Runner** | GitHub Actions | lê o Drive só com leitura; o motor mascara o CPF de novo e só publica o favorecido nos detalhes autorizados |
| **4 · Antes de publicar** | portões | recálculo ao centavo, `verificar_saida.py` (CPF inteiro, CPF só em dígitos, favorecido fora do lugar) e navegador headless |
| **5 · Depois** | guardas | `main` sem force push e sem exclusão; vigia da cadeia |

**Onde o CPF é mascarado:** duas vezes. Primeiro na ponte, dentro da conta Google do responsável, antes de gravar no Drive privado (`v2PonteTGDFMascararCpf_`). Depois no motor (`gof_config.mascarar_cpf`), com a mesma regra. O CNPJ não é tocado.

**O que vai sem pessoa:** a emissão usada no B1 perde as colunas de favorecido. O arquivo do aviso 8 (a liquidar por natureza) é gravado sem o favorecido, e o motor o recusa se a coluna aparecer (trava P-VD-2). O texto livre de NE e de NC fica só no Drive privado.

> **Pontos de atenção**
> - O corte da emissão do B1 é por posição de coluna e só vale para linhas com 13 colunas ou mais; linhas mais curtas passam inteiras para o Drive. Se o Tesouro Gerencial mudar o layout da assinatura, revisar a ponte. O verificador de saída continua barrando CPF inteiro no GitHub.
> - O Drive privado guarda mais do que a página mostra. A informação complementar da NE (com o texto livre) e os arquivos de crédito vão sem máscara e não saem do Drive. O arquivo inteiro de favorecidos também fica lá; para o repositório vai só o favorecido das NE com saldo a liquidar e dos RPNP, com o CPF mascarado.
> - Todos os arquivos datados da pasta vão para a lixeira depois de 15 dias, a cada gravação de um par novo de empenho.
> - **O favorecido publicado fica no histórico público do git** (`dados/liquidacao/`, `dados/encerramento/rp_por_ano.json` e cada `dados/painel/<data>/dados.json`), por decisão do responsável.

---

## 🔑 Credenciais

<p align="center"><img src="docs/img/credenciais.svg" alt="Duas chaves de leitura no GitHub e o token de disparo fora dele" width="100%"></p>

| Segredo (GitHub) | O que é | Alcance | Usado em |
|---|---|---|---|
| `GOOGLE_SA_JSON` | chave da conta de serviço `painel-df-leitura` (projeto Google Cloud `painel-df`) | **Leitor** da pasta `PONTE_TG_SEM_PESSOA_DF`; sem papel no projeto | `montagem.yml` e `conferencia.yml` (esta pula o job na DF) |
| `PORTAL_TRANSPARENCIA_API_KEY` | chave da API do Portal da Transparência | consulta pública (reserva do B1) | `montagem.yml` |

**Nunca aqui:** token pessoal do GitHub, conta de serviço com escrita ou a chave de qualquer recurso da BaApLog. A API do Contratos.gov.br é pública e não usa credencial.

### ⚠️ Token de disparo (26/11/2026, decisão do responsável)

| | |
|---|---|
| **O quê** | token *fine-grained* do GitHub, próprio da DF (`painel-gof-df-disparo`) |
| **Onde fica** | **fora do GitHub**: na propriedade `GITHUB_DISPATCH_TOKEN` do Apps Script «Ponte TG DF»; nunca no código nem no git |
| **Alcance** | só este repositório; *Contents: read and write* |
| **Para quê** | a ponte aciona a montagem (`repository_dispatch`, tipo `csv-chegou`) assim que grava arquivo novo, em vez de esperar a agenda do GitHub, que atrasa horas |
| **Validade** | **sem data de expiração**, por decisão do responsável; revogar à mão ao deixar a função |
| **Risco aceito** | quem obtiver o token pode alterar o código deste repositório e, por ele, a página. Mitigação: fica só na conta Google do responsável e alcança só este repositório |
| **Sem o token** | nada quebra: a montagem sai pela agenda |

---

## ⚙️ Workflows endurecidos

| Regra | Estado conferido em 30/11/2026 |
|---|---|
| Actions fixadas por SHA de 40 caracteres | **23 de 23** |
| `permissions: contents: read` no topo | **7 de 7** workflows |
| Escrita só no job que grava | `contents: write` só nos jobs que gravam (montagem, capacidade, conferência e fichas); `pages: write` e `id-token: write` (OIDC do deploy) só na publicação; `issues: write` só no vigia |
| `persist-credentials: false` no checkout | **11 de 11** checkouts |
| `zizmor` na CI (push na `main` e pull request) e de novo na montagem, com severidade e confiança mínimas «low» | portão 7: zizmor reprovado **impede a publicação**. Em 30/11 reprovou o novo `diag-contratos.yml`, que foi corrigido no mesmo dia (`persist-credentials: false`) |
| Regra da `main` (ruleset 28172897) | **bloqueia force push e exclusão** da branch; não exige status check, para não travar os commits do bot da montagem |

A CI roda, em ordem, zizmor, ruff, pytest e a montagem de prova (recálculo, verificador e navegador). Um achado deixa a CI vermelha. A montagem não depende da CI: ela roda os portões de novo antes de publicar.

---

## 🌐 Conexões de saída

| Destino | Para quê | Observação |
|---|---|---|
| Google Drive (API) | ler a pasta privada da ponte | só leitura, pela conta de serviço |
| `contratos.comprasnet.gov.br` | contratos vigentes e responsáveis | API pública; TLS limitado a X25519, P-256 e P-384 (`contexto_tls()`), porque o servidor derruba a troca pós-quântica do OpenSSL 3.5 |
| Portal da Transparência | reserva do B1 | chave de API de consulta |
| `api.github.com` | zizmor e vigia; e o disparo da montagem | no runner, com o `GITHUB_TOKEN` do próprio workflow; o disparo sai do Apps Script, com o token de disparo |
| PyPI e download do Playwright | instalar as dependências e o navegador dos portões | em todo job, no runner |

A página publicada **não faz nenhum pedido externo**: o portão 6 reprova se o navegador registrar qualquer um.

---

## 🚫 Dado pessoal: o que barra o quê

| Trava | Onde | O que impede |
|---|---|---|
| Máscara de CPF | ponte (`PonteTG_DF`) e motor (`gof_config.mascarar_cpf`) | CPF inteiro nos arquivos com favorecido e na página |
| Modo «completo» bloqueado | `verificar_config.py`, `gof_config.py` e ponte | ligar o CPF inteiro |
| Arquivo sem pessoa | `gof_vedados_rpnp.py` (P-VD-2) | o arquivo do aviso 8 ser lido com coluna de favorecido |
| Responsáveis sem CPF | `gof_contratos.nome_sem_cpf()` | o CPF que a API do Contratos.gov.br traz junto do nome ser gravado |
| Verificador | `motor/verificar_saida.py` | CPF inteiro, CPF só em dígitos e a chave `favorecido` fora dos detalhes autorizados |
| Escopo do favorecido | `config/om.json` (`dados_pessoais`) | o favorecido aparecer em painel de outra OM: na BaApLog ele continua desligado |

> **O que for publicado fica no histórico do git.** Por isso a máscara é feita na origem e o verificador roda antes de cada publicação, não depois.

---

## 📅 Ciclo de vida das credenciais

| Quando | O quê |
|---|---|
| **26/11/2026** | repositório, conta de serviço `painel-df-leitura` e pasta privada da ponte; token de disparo próprio da DF no Apps Script (sem validade); `main` protegida por ruleset |
| **30/11/2026** | TLS da coleta de contratos ajustado, sem credencial nova |
| **Todo ano, em outubro** | o vigia (1º/10 e a cada segunda e quinta do mês) alerta para recadastrar as assinaturas `PAINEL-DF-CONF-` no TG, que a STN cancela em 31/10 |
| **Ao deixar a função** | revogar o token de disparo e a chave da conta de serviço; cancelar as assinaturas `PAINEL-DF-CONF-` no TG; arquivar o repositório. A cadeia da BaApLog não é tocada |

---

## 📣 Reportar um problema

1. Abra uma **issue** descrevendo **onde** está o problema (arquivo, linha, URL).
2. **Não** cole o dado sensível na issue, nem em print.
3. Se for CPF inteiro ou dado pessoal fora do lugar na página, a correção é tirar da saída **e** avaliar a reescrita do histórico com o responsável, porque o histórico é público.

<sub>Normas de referência: Lei nº 13.709/2018 (LGPD) para o tratamento de dado pessoal; Lei nº 12.527/2011 (LAI) para a publicidade dos dados de gestão; Decreto nº 11.246/2022 para a designação de gestor e fiscais.</sub>
