# 🔐 Segurança do painel GOF-DF

<p align="center">
  <img alt="Segredos" src="https://img.shields.io/badge/segredos-2%20de%20leitura%20%2B%201%20token%20de%20disparo-ff9f0a">
  <img alt="Actions" src="https://img.shields.io/badge/actions-23%2F23%20fixadas%20por%20SHA-0a84ff">
  <img alt="Permissões" src="https://img.shields.io/badge/permiss%C3%B5es-contents%3A%20read%20no%20topo%20(7%2F7)-6e6e73">
  <img alt="CPF" src="https://img.shields.io/badge/CPF-sempre%20mascarado-30d158">
</p>

> Este repositório e a página são **públicos por desenho**. A proteção não depende de esconder o código: depende de **o CPF nunca chegar inteiro aqui**, de **cada dado pessoal ficar só onde o config autoriza** e de **nada ser publicado sem passar pelos portões**.

---

## 🧭 Diferença em relação ao painel da BaApLog

O motor é o mesmo do [painel GOF-BaApLog](https://github.com/marcelosaldanha-1978/painel-gof-baaplog), mas a política de dado pessoal da DF é outra, por decisão do responsável pelo painel:

| | BaApLog | DF |
|---|---|---|
| Favorecido (nome e CNPJ) | cortado na origem; zero dado pessoal | **mostrado** nos detalhes por NE e nos contratos, como no Portal da Transparência |
| CPF de pessoa física | cortado | **sempre mascarado** (`***.ddd.ddd-**`); o modo «completo» é recusado enquanto a página for pública |
| Gestor e fiscais de contrato | não coletados | **nome e BI**, sem CPF |
| Cadeia | conta de serviço, pasta, assuntos e token próprios | idem, **isolada** da BaApLog (a ponte recusa rodar se algum item for o da BaApLog) |

---

## 🛡️ Defesa em camadas

```mermaid
flowchart TB
    subgraph C1["1 · Na origem — Apps Script «Ponte TG DF»"]
      A["Assinaturas PAINEL-DF-CONF- do Tesouro Gerencial"] --> B["⚙️ máscara de CPF em todo arquivo com pessoa<br/>emissão do B1 sem as colunas de favorecido<br/>favorecido por NE em arquivo à parte"]
    end
    subgraph C2["2 · Na passagem — Drive privado"]
      D[("🔒 PONTE_TG_SEM_PESSOA_DF<br/>compartilhada só com a conta de serviço<br/>painel-df-leitura, papel Leitor")]
    end
    subgraph C3["3 · No runner — GitHub Actions"]
      E["conta de serviço só de leitura"] --> F["motor mascara o CPF de novo<br/>favorecido só nos detalhes autorizados"]
    end
    subgraph C4["4 · Antes de publicar — portões"]
      G["verificar_saida.py<br/>CPF inteiro, CPF só dígitos,<br/>favorecido fora do lugar"] --> H["recálculo ao centavo<br/>+ navegador headless"]
    end
    I["🌐 Página pública + histórico no git"]
    subgraph C5["5 · Depois de publicar — guardas"]
      K["🛡️ main: sem force push<br/>e sem exclusão (ruleset)"]
      L["👁️ vigia: montagem, dado<br/>e disparo por evento"]
    end
    B --> D --> E
    F --> G
    H -->|tudo passa| I
    H -.->|algo reprova| J["⛔ nada publicado;<br/>fica a versão anterior"]
    I --> C5
    style B fill:#0a84ff,color:#fff,stroke:#0a84ff
    style D fill:#1d1d1f,color:#fff,stroke:#1d1d1f
    style I fill:#30d158,color:#fff,stroke:#30d158
    style J fill:#ff453a,color:#fff,stroke:#ff453a
```

**Onde o CPF é mascarado:** duas vezes. Primeiro na ponte, dentro da conta Google do responsável, antes de gravar no Drive privado (`v2PonteTGDFMascararCpf_`). Depois no motor (`gof_config.mascarar_cpf`), com a mesma regra. O CNPJ não é tocado.

**O que vai sem pessoa:** a emissão usada no B1 perde as colunas de favorecido; o arquivo do aviso 8 (a liquidar por natureza) é gravado sem o favorecido e o motor o recusa se a coluna aparecer (portão P-VD-2). O texto livre de NE e de NC fica só no Drive privado.

> **Ponto de atenção:** o corte da emissão do B1 é por posição de coluna. Se o Tesouro Gerencial mudar o layout da assinatura, revisar a ponte. O verificador de saída continua barrando CPF inteiro no GitHub.

---

## 🔑 Segredos

| Segredo (GitHub) | O que é | Alcance | Usado em |
|---|---|---|---|
| `GOOGLE_SA_JSON` | chave da conta de serviço `painel-df-leitura` (projeto Google Cloud `painel-df`) | **Leitor** da pasta `PONTE_TG_SEM_PESSOA_DF`; sem papel no projeto | `montagem.yml` e workflows herdados (que pulam) |
| `PORTAL_TRANSPARENCIA_API_KEY` | chave da API do Portal da Transparência | consulta pública (reserva do B1) | `montagem.yml` |

**Nunca aqui:** token pessoal do GitHub, conta de serviço com escrita, a chave de qualquer recurso da BaApLog. A API do Contratos.gov.br é pública e não usa credencial.

### ⚠️ Token de disparo (26/11/2026, decisão do responsável)

| | |
|---|---|
| **O quê** | token *fine-grained* do GitHub próprio da DF (`painel-gof-df-disparo`) |
| **Onde fica** | **fora do GitHub**: na propriedade `GITHUB_DISPATCH_TOKEN` do Apps Script «Ponte TG DF»; nunca no código nem no git |
| **Alcance** | só este repositório; *Contents: read and write* |
| **Para quê** | a ponte aciona a montagem (`repository_dispatch`, tipo `csv-chegou`) assim que grava arquivo novo, em vez de esperar a agenda do GitHub, que atrasa horas |
| **Validade** | **sem data de expiração**, por decisão do responsável; revogar à mão ao deixar a função |
| **Risco aceito** | quem obtiver o token pode alterar o código deste repositório (e, por ele, a página); mitigado por ficar só na conta Google do responsável e por alcançar só este repositório |
| **Sem o token** | nada quebra: a montagem sai pela agenda |

---

## ⚙️ Workflows endurecidos

| Regra | Estado conferido em 30/11/2026 |
|---|---|
| Actions fixadas por SHA de 40 caracteres | **23 de 23** |
| `permissions: contents: read` no topo | **7 de 7** workflows |
| Escrita só no job que grava | `contents: write` só nos jobs que gravam histórico; `pages: write` e `id-token: write` (OIDC do deploy) só na publicação; `issues: write` só no vigia |
| `persist-credentials: false` no checkout | **todos** os checkouts |
| `zizmor` a cada push e de novo na montagem (severidade e confiança mínimas «low») | portão 7: zizmor reprovado **impede a publicação** (aconteceu em 30/11 com o `diag-contratos.yml`; corrigido no mesmo dia) |
| Regra da `main` (ruleset 28172897) | **bloqueia force push e exclusão** da branch; não exige status check, para não travar os commits do bot da montagem |

```mermaid
flowchart LR
    P["push"] --> Z["zizmor<br/>min. low"] --> R["ruff"] --> T["pytest"] --> M["montagem de prova<br/>recálculo · verificador · navegador"] --> OK(["✅ aprovado"])
    Z -.->|achado| X(["⛔ CI vermelho;<br/>montagem não publica"])
    style OK fill:#30d158,color:#fff,stroke:#30d158
    style X fill:#ff453a,color:#fff,stroke:#ff453a
```

---

## 🌐 Conexões de saída

| Destino | Para quê | Observação |
|---|---|---|
| Google Drive (API) | ler a pasta privada da ponte | só leitura, pela conta de serviço |
| `contratos.comprasnet.gov.br` | contratos vigentes e responsáveis | API pública; TLS limitado a X25519, P-256 e P-384 (`contexto_tls()`), porque o servidor derruba a troca pós-quântica do OpenSSL 3.5 |
| Portal da Transparência | reserva do B1 | chave de API de consulta |

A página publicada **não faz nenhum pedido externo**: o portão 6 reprova se o navegador registrar qualquer um.

---

## 🚫 Dado pessoal: o que barra o quê

| Trava | Onde | O que impede |
|---|---|---|
| Máscara de CPF | ponte (`PonteTG_DF`) e motor (`gof_config.mascarar_cpf`) | CPF inteiro sair do Gmail ou chegar à página |
| Modo «completo» bloqueado | `verificar_config.py` e ponte | ligar o CPF inteiro com a página pública |
| Arquivo sem pessoa | `gof_vedados_rpnp.py` (P-VD-2) | o arquivo do aviso 8 ser lido com coluna de favorecido |
| Responsáveis sem CPF | `gof_contratos.nome_sem_cpf()` | o CPF que a API do Contratos.gov.br traz junto do nome ser gravado |
| Verificador | `motor/verificar_saida.py` | CPF inteiro, CPF só em dígitos e a chave `favorecido` fora dos detalhes autorizados |
| Escopo do favorecido | `config/om.json` (`dados_pessoais`) | o favorecido aparecer em painel de outra OM: na BaApLog ele continua desligado |

> **O que for publicado fica no histórico do git.** Por isso a máscara é na origem e o verificador roda antes de cada publicação, não depois.

---

## 📅 Ciclo de vida das credenciais

```mermaid
timeline
    title Credenciais do painel da DF
    26 nov 2026 : repositório, conta de serviço painel-df-leitura e pasta privada da ponte
                : token de disparo próprio da DF no Apps Script (sem validade)
                : main protegida por ruleset
    30 nov 2026 : TLS da coleta de contratos ajustado (sem credencial nova)
    ao deixar a função : revogar o token de disparo e a chave da conta de serviço
                       : cancelar as assinaturas PAINEL-DF-CONF- no TG
                       : arquivar o repositório · a cadeia da BaApLog não é tocada
```

---

## 📣 Reportar um problema

1. Abra uma **issue** descrevendo **onde** está o problema (arquivo, linha, URL).
2. **Não** cole o dado sensível na issue, nem em print.
3. Se for CPF inteiro ou dado pessoal fora do lugar na página: a correção é tirar da saída **e** avaliar a reescrita do histórico com o responsável (o histórico é público).

<sub>Normas de referência: Lei nº 13.709/2018 (LGPD) para o tratamento de dado pessoal; Lei nº 12.527/2011 (LAI) para a publicidade dos dados de gestão; Decreto nº 11.246/2022 para a designação de gestor e fiscais.</sub>
