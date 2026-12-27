# Histórico

## Não publicado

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
