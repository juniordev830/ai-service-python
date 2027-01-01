# Guia de manutenção — AI Service Python

## Escopo confirmado

Serviço experimental de análise textual e relatórios locais com léxico heurístico, não modelo treinado de produção.

## Arquivos principais

`src/main.py`, `src/report.py`, `tests/test_main.py`, `tests/test_comparison.py` e `tests/test_csv_report.py`.

## Validar uma alteração

No diretório raiz, usar os comandos adequados ao ambiente: `python -m pip install -r requirements.txt` e `python -m pytest tests -q`.

Registrar o resultado dos testes no PR e conferir se a execução do GitHub Actions corresponde ao commit revisado. Não presumir que a interface ou o serviço é de produção apenas porque o build passou.

## Revisão de casos críticos

Verificar textos vazios, negações, acentos decompostos, frases mistas, dois-pontos e quebras de linha explícitas versus espaços/tabulações e exportação CSV com caracteres de fórmula; registrar casos de falso positivo/negativo.

## Limites e próxima entrega

O escore não representa probabilidade calibrada. Próxima etapa: ampliar corpus sintético de regressão, separar decisões linguísticas de formatação e medir precisão.

### Checklist para PR

- [ ] A mudança está associada a um comportamento identificável.
- [ ] Foram documentados os casos novos e os limites encontrados.
- [ ] Há teste automatizado quando o módulo comporta execução reproduzível.
- [ ] Exemplos não contêm credenciais ou dados reais.
- [ ] A branch pode ser revisada antes de qualquer merge na principal.

## Regressões de integridade

Verifique Unicode incompleto, entrada de arquivo regular, FIFO/links finais,
limites de bytes e preservação do conteúdo original. Use
`python tools/verify_source.py` para executar o pacote independente no mesmo
ambiente de testes, sem instalar dependências de execução adicionais.

## Diagnóstico de evidência lexical

Teste `python -m src.report examples/textos.json --evidence` e a comparação
com `--baseline`. A soma de unmatched, balanced e directional deve ser
igual a analyzed; os dois primeiros somam o rótulo neutral. Preserve os
resultados originais sem a opção. CSV com --evidence falha antes da leitura.
Não interprete ausência de palavras reconhecidas como neutralidade real.

## Empacotamento seguro

Execute `python -m pytest tests/test_source_package.py -q`. Os testes
reproduzem arquivo acima de 2.000.000 bytes, falha de escrita, alteração
detectável de uma fonte durante a montagem, limite exato e destino existente.
O pacote temporário é verificado antes de publicação exclusiva por link físico.
O diretório de origem e destino deve ser confiável e estável; não é snapshot
atômico.
