# AI Service Python

**Navegação** · [Funcionalidades atuais](#funcionalidades-atuais) · [Requisitos](#requisitos) · [Instalação](#instalação) · [Código e estudo](docs/ENGENHARIA_REVERSA.md)

Versão **0.1.0** — módulo Python experimental para análise básica de texto e processamento em lote. O ponto de entrada `src/main.py` é uma biblioteca/exemplo executável por terminal. O analisador usa apenas a biblioteca padrão; `requirements.txt` contém a dependência de testes.

## Mapa da arquitetura

<!-- mapa-arquitetura: referencia-2026-12-17 -->

O [relatório de lotes](src/report.py) reaproveita o [analisador de texto](src/main.py). Os arquivos são processados localmente por regras; não há modelo treinado nem serviço web neste módulo.

```mermaid
flowchart TD
  subgraph MAPA["Fluxo do projeto"]
    A("Lote JSON ou stdin<br/>examples/textos.json")
    B("CLI e verificação de leitura/validação<br/>src/report.py")
    C("Análise em lote com limites de negação<br/>batch_analyze em src/main.py")
    D("Resumo, comparação, evidência, faixas e repetições opcionais<br/>src/report.py")
    E("Relatório no terminal<br/>JSON ou CSV")
    A -->|"alimenta"| B
    %% import-map:start
    B -->|"importa"| C
    %% import-map:end
    C -->|"fornece métricas ao"| D
    D -->|"formata"| E
  end
  classDef card fill:#f1f3ff,stroke:#8b80ad,color:#222440
  classDef output fill:#e6f4ea,stroke:#82a993,color:#20362b
  class A,B,C,D card
  class E output
  style MAPA fill:#e4e8fb,stroke:#9b8cba,color:#232642
```

As setas **importa** são geradas a partir de imports estáticos entre arquivos Python diretamente em `src/`. Os demais vínculos são documentados manualmente. Rode `python tools/update_architecture.py` para atualizar o bloco, ou acrescente `--check` para conferir sem gravar. Em mudanças relevantes na `main`, o GitHub Actions gera um patch quando necessário e tenta abrir um PR de atualização, conforme a política do repositório. Não há gravação direta na `main`.

## Funcionalidades atuais

- Rejeita texto vazio.
- Remove espaços externos.
- Conta palavras.
- Estima sentimento por um pequeno léxico positivo/negativo em inglês e português.
- Trata acentos Unicode compostos e decompostos de forma equivalente, preservando o texto original na resposta (exceto espaços externos).
- Considera negações simples (`not`, `never`, `não`, `nao`, `nunca`) e contrações comuns em inglês (`don't`, `isn't`, `can't`, `aren't`, `haven't`, `hasn't`, `hadn't`, `couldn't`, `wouldn't`, `shouldn't`, `mustn't`, `needn't`, `mightn't`, com apóstrofo reto ou curvo) em uma janela curta e reinicia o escopo em pontuação, incluindo dois-pontos, ponto final e variantes de largura completa, quebras de linha e separadores explícitos reconhecidos por `str.splitlines()` (LF, CR, CRLF, VT, FF, FS, GS, RS, NEL, LS e PS) ou conectores de contraste. Espaços e tabulações horizontais não encerram o escopo. Identificadores como `good_news` e `bom2` são tratados como tokens inteiros.
- Informa um escore heurístico (`confidence`) e o método usado; esse escore não é uma probabilidade calibrada.
- Processa uma lista de textos, ignorando itens vazios. Cada texto pode ter até **10.000 caracteres** e cada lote pode conter até **100 itens**, para limitar o trabalho por chamada.

Cada separador de linha é tratado como limite de campo nesta heurística, mesmo quando o texto é apenas uma frase quebrada visualmente. O resultado não equivale a uma análise sintática.

O limite de caracteres é conferido na entrada original, inclusive em itens
compostos apenas por espaços, antes de ignorá-los ou normalizar seus acentos.

> O rótulo de sentimento e a confiança são regras didáticas, não previsões de um modelo de Machine Learning validado. Não use os resultados para decisões reais.

## Requisitos

- Python 3.11+ recomendado
- Dependências em `requirements.txt`

## Instalação

```bash
python -m venv .venv
```

Ative o ambiente:

```bash
# Windows PowerShell
.\.venv\Scripts\Activate.ps1

# Linux/macOS
source .venv/bin/activate
```

Instale as dependências:

```bash
python -m pip install -r requirements.txt
```

## Executar o exemplo

```bash
python src/main.py
```

## Testes

```bash
pytest
```

## Estrutura

```text
.
├── src/main.py
├── tests/
├── requirements.txt
└── README.md
```

## Próximas melhorias

- Ampliar e versionar o léxico e melhorar o tratamento de expressões, ironia, negações compostas e conectores de contraste.
- Adicionar testes para entrada vazia, espaços, texto curto e lote misto.
- Se for necessário expor HTTP, criar uma aplicação FastAPI explícita com schemas Pydantic e documentação dos endpoints.
- Substituir as heurísticas por um método avaliado e documentar métricas antes de chamá-lo de modelo de IA.

Projeto de aprendizagem em evolução.


## Relatório agregado de textos (novo)

O comando `src.report` recebe uma **lista JSON de strings** em UTF-8 e produz um resumo com quantidades de rótulos positivo/negativo/neutro, textos vazios ignorados e total de palavras.

```bash
python -m src.report examples/textos.json
python -m pytest tests/test_report.py -q
```

A saída é um objeto JSON. Por padrão, **o relatório não reproduz os textos originais**, ajudando a reduzir exposição acidental ao compartilhar estatísticas. O arquivo de entrada deve ser regular, sem link simbólico final, em JSON UTF-8 (com ou sem BOM UTF-8; UTF-16 não é aceito), existir localmente, ter no máximo 2 MB, conter no máximo 100 entradas e cada texto precisa respeitar o limite do analisador (10.000 caracteres).

O método continua sendo uma **heurística de léxico**, não um modelo de linguagem treinado nem uma classificação confiável para decisões importantes. O programa não recebe dados pela rede e não persiste relatórios automaticamente. Ao usar exemplos próprios, evite dados pessoais ou confidenciais.

### Comparar dois lotes

```bash
python -m src.report examples/textos.json --baseline lote-anterior.json
```

`--baseline` compara o lote atual com outro arquivo JSON no mesmo formato.
A saída inclui os dois resumos e, para cada sentimento, a diferença de contagem,
os percentuais de cada lote e a variação em **pontos percentuais** (atual menos
anterior). Textos vazios não entram no denominador. Sem textos analisados em
um dos lotes, seu percentual é `null` tanto no resumo desse lote quanto em
`changes`, e a variação em pontos percentuais também é `null`. Não há taxa
a comparar.
Os percentuais são arredondados para duas casas e podem não somar exatamente 100.
Cada lote conserva os limites de tamanho e quantidade do relatório simples.
Em caso de erro, o diagnóstico identifica `input` (lote atual) ou `baseline`
(lote de referência), sem mostrar os textos nem o caminho local.
Nenhum texto original é incluído; as variações são descritivas, sem indicar
significância estatística ou melhora de qualidade. Sem `--baseline`, a saída
original do relatório permanece a mesma.

### Diagnóstico opcional de evidência lexical

```bash
python -m src.report examples/textos.json --evidence
python -m src.report examples/textos.json --baseline lote-anterior.json --evidence
```

O campo JSON `lexicon_evidence` apresenta três contagens agregadas dos textos
analisados: `unmatched` (nenhuma palavra reconhecida pelo léxico),
`balanced` (há termos reconhecidos, mas o saldo após negação é zero) e
`directional` (saldo positivo ou negativo). Assim, neutralidade sem
evidência não é confundida com um saldo equilibrado. Textos vazios ficam
fora das três contagens. Na comparação, cada lote recebe seu diagnóstico.
O formato padrão permanece inalterado; `--evidence` requer JSON e não
exporta palavras nem textos. Lotes pequenos ainda podem revelar
informação por inferência. Evidência lexical não mede precisão, confiança
calibrada ou qualidade real de classificação.

### Distribuição de tamanho dos textos

`python -m src.report examples/textos.json --length-bands` inclui
`word_count_bands`: contagens nas faixas inclusivas 1–10, 11–50 e 51+
palavras (separadas por espaços, segundo a mesma regra de `word_count`).
Textos vazios são excluídos. As faixas somam o total analisado e são zero
para um lote vazio. Em comparação, cada lote recebe suas próprias faixas.
Compatível com `--evidence`, somente JSON; não modifica a saída padrão
nem divulga textos ou tamanhos individuais. Agregados de lotes pequenos
ainda podem ser sensíveis; não constituem anonimização ou medida de precisão.

### Exportar distribuições para planilhas

```bash
python -m src.report examples/textos.json --format csv
python -m src.report examples/textos.json --baseline lote-anterior.json --format csv
```

CSV usa vírgulas como separador e ponto decimal. O relatório simples exporta
`sentiment,count,percent`; a comparação exporta as contagens de cada lote,
diferença de contagem, percentuais e variação em pontos percentuais.
Taxas indefinidas aparecem como células vazias. Há uma linha por rótulo de
sentimento, sem os textos originais, nomes de arquivos ou fórmulas fornecidas
na entrada. Os percentuais usam apenas os textos analisados.
O formato JSON, ainda padrão, conserva os metadados completos, como textos
vazios ignorados e total de palavras. CSV é apenas uma distribuição descritiva
dos rótulos heurísticos, não uma avaliação estatística do conteúdo.

## Validação e manutenção

Para revisar alterações neste projeto, consulte o [guia técnico de validação](docs/GUIA_DE_VALIDACAO.md), com comandos, cenários de regressão e próximos incrementos.

## Código e roteiro de estudo

Como avaliaria o erro de um classificador por palavras em frases com negação? O [guia de engenharia reversa](docs/ENGENHARIA_REVERSA.md) reúne o mapa dos módulos e uma pergunta técnica baseada no projeto.

Mantido por [João Junior](https://github.com/juniordev830).


### Entrada via pipe

Use `-` para ler um lote JSON UTF-8 da entrada padrão, sem exigir que o analisador grave uma cópia da entrada em disco:

```bash
cat examples/textos.json | python -m src.report - --format csv
cat examples/textos.json | python -m src.report examples/textos.json --baseline -
```

A entrada padrão pode fornecer o lote atual ou a referência, mas não ambos na mesma execução. O mesmo limite de 2.000.000 bytes e as mesmas regras de validação se aplicam a arquivos e pipes.


## Integridade e pacote fonte local

Entradas com Unicode incompleto (por exemplo, um substituto UTF-16 isolado
em um escape JSON) são recusadas sem revelar o texto. A API original
preserva conteúdo Unicode válido no resultado individual; use a saída
agregada ao compartilhar métricas. Arquivos regulares são verificados antes
e depois da abertura; em plataformas com suporte a abertura sem
seguir links e não bloqueante, a troca final por FIFO ou link simbólico é mitigada.
Para entradas em arquivo, a identidade, o tamanho e as datas de modificação
e mudança de metadados são comparados antes/depois da abertura e após a leitura.
Uma alteração detectada recusa o relatório inteiro sem imprimir o caminho
nem o texto. Isso não fornece uma captura atômica: use diretórios privados
confiáveis e evite gravações simultâneas, pois mudanças furtivas ou posteriores
à verificação e trocas hostis de diretórios ancestrais não são garantidamente
detectadas. Os dois lotes de uma comparação são verificados separadamente.
O relatório não transmite ou grava dados de entrada.

Com Python 3.11+ e pytest instalado:

```sh
python tools/package_source.py
python tools/verify_source.py
python tools/benchmark.py
```

O ZIP versionado contém somente código, documentação, exemplos e testes
explicitamente listados; não incorpora intérprete, bibliotecas de terceiros
ou textos pessoais. Verifique identidade de duas gerações, integridade e
testes completos na extração, incluindo JSON, CSV e equivalência do pipe.
Cada fonte tem limite de 2.000.000 bytes e a identidade do conjunto é
reconferida antes da publicação. O ZIP é preparado em arquivo temporário
privado, verificado por lista e CRC e publicado por link físico exclusivo.
O destino existente não é sobrescrito, mesmo quando a montagem falha.
Use checkout estável e confiável e destino com suporte a links físicos;
isso não fornece captura atômica nem autentica autoria. Para reverter, use o commit anterior
em outro checkout com os arquivos de entrada preservados.
Consulte o [histórico](CHANGELOG.md).

Medição local em Linux/Python 3.12.16: mediana de três execuções após
aquecimento para lotes sintéticos de 1/50/100 textos de 9.000 caracteres:
0,505/23,825/48,284 ms. Inclui análise e agregação em memória,
não inclui I/O ou inicialização. Não constitui medição de precisão
ou garantia de desempenho.

Não há licença autoral declarada; o pacote é para validação privada,
sem autorização documentada de redistribuição comercial. A dependência
pytest é exclusiva dos testes. Classificação heurística não validada;
não use para decisões sobre pessoas ou como serviço de IA de produção.


### Diagnóstico agregado de repetições

```bash
python -m src.report examples/textos.json --duplicates
```

A opção JSON `--duplicates` informa `unique_texts` (textos distintos),
`duplicate_groups` (grupos distintos com mais de uma ocorrência) e
`repeated_entries` (ocorrências além da primeira em cada grupo). Considera
somente textos analisados, após remover espaços externos, com igualdade
exata de caracteres: não ignora maiúsculas, nem normaliza Unicode ou espaços
internos. Entradas vazias ficam fora; os rótulos e denominadores existentes
não mudam. Compatível com `--baseline`, `--evidence` e `--length-bands`;
não funciona em CSV. Não revela os textos ou hashes, mas agregados de lotes
pequenos podem ser sensíveis; não garante anonimização nem avalia qualidade.
