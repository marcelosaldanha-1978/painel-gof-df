# Como manter as figuras do Painel GOF-DF

O gerador institucional produz as 136 imagens referenciadas no README e no SECURITY. São 17 figuras, com dois formatos, dois temas e duas opções de movimento. Use Python 3.10 ou superior na raiz do projeto. A execução é local e usa a biblioteca padrão. O modo institucional dispensa conexão, credenciais e bases de execução.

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

## Editar a fonte correta

| Figuras | Fonte |
|---|---|
| Fontes, coleta, conferência, proteção, contratos, salvaguardas e consulta | `cenas.json` e as funções `make` e `illustration` de `institucional.py` |
| Monitoramento e atualidade | Função `signal_map` de `institucional.py`. O movimento ilustra a verificação e não representa telemetria ao vivo. |
| Escudo de segurança | Função `cover` de `institucional.py` |
| Capa, caminho do dinheiro, avisos, ciclo de contrato, fronteiras, controles de publicação e privacidade | 14 modelos editáveis em `modelos/*.svg.in`, um por formato |

Em `cenas.json`, cada linha de dados representa uma cena. O registro contém nome, título, subtítulo, descrição editorial e três operações. Cada operação contém título, subtítulo, legenda e nome do ícone. A ordem segue a lista `ids`. Revise também os textos alternativos e as legendas dos documentos ao alterar a mensagem.

Nos modelos SVG, a notação `«escuro|claro»` seleciona uma cor ou valor numérico conforme o tema. Os exemplos com datas e valores são registros históricos, sem atualização automática. Para trocar o recorte, confira a base de referência e atualize os dois formatos, legendas e textos alternativos em conjunto.

A variante padrão usa o tema escuro. Os sufixos `-cel`, `-claro` e `-fixo` identificam a composição vertical, o tema claro e a opção estática. O limite da composição vertical é 740 px. O CSS de movimento fica dentro de `prefers-reduced-motion: no-preference`. O gerador também remove esses blocos na variante fixa. Os SVGs não dependem de scripts, fontes externas ou requisições de rede.

## Compatibilidade

A chamada histórica `python docs/figuras/gerar.py <repo-df> <saida>` continua separada. Ela usa os dados do projeto completo e seus nomes de arquivo antigos. Para os dois documentos institucionais, use a opção `--institucional`. Não há agendamento, edição de workflows ou publicação automática.
