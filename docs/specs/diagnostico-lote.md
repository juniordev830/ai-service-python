# Origem dos erros de relatório

Ao comparar dois lotes com `python -m src.report`, o erro deve indicar
`input` ou `baseline`, inclusive quando um lote vem do stdin. O diagnóstico
cobre leitura, formato e limites da análise.

- Uma entrada inválida mantém o código 2 e não produz saída parcial em stdout.
- O erro não inclui o conteúdo nem o caminho do lote. Se ambos forem
  inválidos, o lote atual é validado primeiro.
- A saída de sucesso em JSON/CSV e as funções públicas permanecem iguais.
- A validação usa apenas o analisador local do projeto e dados fictícios.
