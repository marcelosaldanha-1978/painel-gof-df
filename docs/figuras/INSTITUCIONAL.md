# Como manter as figuras do Painel GOF-DF

O gerador institucional produz as 204 imagens referenciadas no README e no SECURITY. São 17 figuras, com três formatos, dois temas e duas opções de movimento. Use Python 3.10 ou superior na raiz do projeto. A execução é local e usa a biblioteca padrão. O modo institucional dispensa conexão, credenciais e bases de execução.

## Conferir os arquivos já gerados

```sh
python -B docs/figuras/gerar.py --institucional docs/img --conferir --documentos .
```

O comando compara as saídas esperadas, identifica ausências, alterações e arquivos extras com prefixo `gof-`. Ele também verifica as referências nos dois documentos. O código de saída é diferente de zero se houver divergência. O modo de conferência não grava as imagens.

## Gerar e testar

```sh
python -B docs/figuras/gerar.py --institucional docs/img --documentos .
python -B docs/figuras/test_institucional.py -v
```

Para gerar em uma pasta vazia, substitua `docs/img` no primeiro comando pelo caminho desejado. A geração preserva os arquivos que já coincidem com o resultado e não remove arquivos extras. Os testes executam duas gerações isoladas, comparam o conteúdo com o pacote, conferem a repetição sem regravação e exercitam a detecção de divergências em cópias temporárias.

## Editar as figuras

| Figuras | Fonte editável |
|---|---|
| Fontes, coleta, conferência, proteção, contratos, salvaguardas e consulta | `cenas.json`, na ordem de `ids` em `institucional.py` |
| Execução, avisos, ciclo dos contratos, proteção do CPF, fronteiras e controles | `historicos.json` e a função `visual` |
| Capas | Função `visual`. Os três brasões vêm de `modelos/hero.svg.in`. Os demais modelos registram o desenho anterior. |
| Atualidade e monitoramento | Função `signal_map` |

As imagens ilustram o funcionamento do sistema. O movimento indica a operação em destaque. Os valores de novembro e as datas de dezembro são exemplos históricos. A figura de execução usa a mesma escala nas quatro barras, com o crédito recebido como referência. Ao atualizar os valores, revise também a escala, o corte e a legenda.

## Formatos e acessibilidade

Cada figura tem doze variantes. A versão de celular usa o sufixo `-cel` até 599 px. A versão intermediária usa `-tablet` entre 600 e 1.199 px. A partir de 1.200 px, o desenho é horizontal. O navegador considera a largura da janela, que pode incluir as barras laterais do GitHub. Confira o README especialmente em 768 px de largura.

O tema claro usa `-claro`. A opção `-fixo` remove as regras de animação. Mantenha a ordem dos elementos `source` nos dois documentos, começando pelas opções estáticas. Confira a descrição alternativa ao editar cada figura. Os SVGs não incluem scripts nem requisitam fontes ou imagens externas.

## Compatibilidade

A chamada histórica `python docs/figuras/gerar.py <repo-df> <saida>` continua separada. Ela usa os dados do projeto completo e seus nomes de arquivo antigos. Para os dois documentos institucionais, use a opção `--institucional`. Não há agendamento, edição de workflows ou publicação automática.
