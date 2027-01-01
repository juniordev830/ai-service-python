# Histórico

## Não publicado

- Acrescenta diagnóstico opcional de repetições exatas após retirar espaços externos, sem deduplicar os resultados.

- Adiciona faixas opcionais de comprimento de texto ao relatório JSON, inclusive em comparações.

- Protege montagem do ZIP contra fontes excessivas, alterações detectáveis e publicação incompleta.

- Adiciona diagnóstico JSON opcional de evidência lexical, distinguindo neutralidade equilibrada e ausência de termos sem expor os textos; preserva o formato padrão.

- Encerra o escopo da negação também em ponto final de largura completa e nos separadores de linha VT, FF, FS, GS e RS, mantendo as tabulações horizontais.

- Reconhece contrações negativas inglesas adicionais no léxico, preservando a janela de negação e seus limites.

- Recusa o relatório se houver alteração detectável de identidade, tamanho ou
  metadados do arquivo durante a leitura, sem revelar o caminho ou conteúdo.

- Encerra a janela de negação em quebras de linha explícitas e dois-pontos,
  inclusive variantes Unicode; preserva o texto original e os agregados sem
  exposição do conteúdo. Espaços e tabulações mantêm a regra anterior.

## 0.1.0

- Recusa Unicode incompleto, inclusive escapes JSON com substitutos isolados.
- Lê arquivos regulares, rejeita links simbólicos finais e evita bloqueio de
  FIFO substituído depois da verificação inicial em plataformas compatíveis.
- Verifica pacote fonte reproduzível e CLI após extração independente.
