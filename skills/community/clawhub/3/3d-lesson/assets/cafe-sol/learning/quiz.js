export const quiz = [
  [
    'Uma padaria recebe 5 pedidos por minuto. O caixa registra 7, o forno assa 3 e a entrega libera 8. Onde investir primeiro?',
    ['Em mais um caixa', 'No forno', 'Na entrega'],
    1,
    'O forno limita o conjunto a 3 por minuto. A fila cresce cerca de 2 por minuto enquanto a procura se mantiver.',
    7,
  ],
  [
    'Um cliente entra às 9h, espera na fila por 2 minutos e recebe a bebida às 9h04. Qual é o lead time?',
    ['2 minutos', '6 minutos', '4 minutos'],
    2,
    'A diferença entre chegada e entrega é de quatro minutos. Os dois minutos de fila já fazem parte desse intervalo.',
    3,
  ],
  [
    'De 30 pessoas que chegaram, 12 receberam o pedido e 5 ainda não pagaram. Qual é o WIP?',
    ['18', '13', '5'],
    0,
    'O limite do processo é a entrada na loja. As cinco pessoas ainda sem pagamento estão entre as 18 que continuam no processo.',
    5,
  ],
  [
    'Duas máquinas com um barista cada concluem um café a cada 30 s por máquina. Chegam 3 pedidos por minuto, sem fila inicial. Qual a vazão sustentável?',
    ['2 por minuto', '3 por minuto', '4 por minuto'],
    1,
    'A capacidade de preparo soma 4 por minuto. Sem estoque de pedidos, entram apenas 3 para concluir a cada minuto.',
    8,
  ],
  [
    'Uma máquina trabalhou por 270 s em uma janela de 6 minutos. Qual foi a utilização?',
    ['45%', '90%', '75%'],
    2,
    'Seis minutos equivalem a 360 segundos. Dividir 270 por 360 resulta em 0,75.',
    8,
  ],
  [
    'O caixa passou de 4 para 8 pedidos por minuto. Por que as entregas não aumentaram com uma máquina?',
    [
      'O preparo continua limitado a 2 por minuto',
      'O tempo de extração dobrou',
      'O caixa passou a controlar a demanda',
    ],
    0,
    'Melhorar uma etapa com folga é uma otimização local. A produtividade do conjunto depende da restrição ativa. Volte a medir após cada mudança.',
    7,
  ],
]
