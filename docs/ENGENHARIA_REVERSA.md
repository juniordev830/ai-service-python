# Engenharia reversa e estudo — AI Service Python

## Objetivo e fluxo

Análise de texto por regras e relatórios em lote. src/main.py calcula o resultado por texto e o aplica em lote. src/report.py agrega, compara e exporta os resultados.

**Tecnologias identificadas** · Python.

**Revisão de referência** · `ff7c170c5da9`.

## Mapa do código

| Caminho | Papel de leitura | Símbolos selecionados |
| --- | --- | --- |
| [src/main.py](../src/main.py) | Ponto de leitura para entrada ou composição | `analyze_text`, `batch_analyze` |
| [src/report.py](../src/report.py) | Implementação | `summarize_texts`, `load_texts`, `compare_texts`, `report_to_csv`, `cli_main` |

## Configuração e referências

Ambiente e dependências: [requirements.txt](../requirements.txt).

Referências existentes: [docs/GUIA_DE_VALIDACAO.md](GUIA_DE_VALIDACAO.md).

## Roteiro de estudo e desenvolvimento

1. Comece pelo fluxo descrito acima e localize seus pontos de entrada no mapa. Acompanhe uma entrada válida até a transformação ou a resposta.
2. Abra um teste relacionado ao fluxo e descreva qual regra ele protege. Compare o tratamento esperado para entradas válidas, inválidas e nos limites.
3. Ao adicionar uma regra, determine qual módulo controla o dado e cubra o caso nesse nível. Em seguida, confira o efeito no comando, na API ou na interface de entrada.

**Pergunta de entrevista**

Como avaliaria o erro de um classificador por palavras em frases com negação?

## Testes versionados

Arquivos para começar a leitura dos cenários de teste: [tests/test_comparison.py](../tests/test_comparison.py), [tests/test_csv_report.py](../tests/test_csv_report.py), [tests/test_main.py](../tests/test_main.py), [tests/test_report.py](../tests/test_report.py), [tests/test_sentiment_boundaries.py](../tests/test_sentiment_boundaries.py), [tests/test_sentiment_regression.py](../tests/test_sentiment_regression.py).

Os comandos e versões de runtime usados no CI ficam em [.github/workflows/ci.yml](../.github/workflows/ci.yml), [.github/workflows/portfolio-checks.yml](../.github/workflows/portfolio-checks.yml).

[Voltar ao README](../README.md).
