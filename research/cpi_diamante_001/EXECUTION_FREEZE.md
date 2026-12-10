# Simulação de execução declarada antes do CPI

Ensaio exploratório spot Binance BTCUSDT e ETHUSDT, sem alavancagem. Abre um long hipotético apenas quando o retorno a T+5 sobre a baseline for positivo, com o último livro válido recebido até cada ponto. Saída a T+60. Se não existir ação spot elegível, nenhum cenário é fabricado. Não simular derivados sem fundings realizados e termos da execução verificados.

Preço hipotético pelo consumo das quantidades mostradas no primeiro snapshot L2 completo recebido após cada hora de ação mais a maior de 500 ms e o p95 do atraso observado antes do evento. O atraso observado agrega relógio e transporte. A observação pode ficar até 2 s depois da hora de execução modelada e os preços de referência podem anteceder o ponto até 2 s. Não inferir preenchimento no mercado. 10 pb por lado de fee taker regular e margem adicional de 1 pb por lado. O spread e o impacto exibido já entram via sweep. O preço inclui apenas a liquidez exibida. Os centavos e unidades apresentados são estimativas contínuas, sem validação de filtros de quantidade da conta.

Não aplicar inferência estatística nem promoção de estratégia após um evento. H03 e H04 conservam gates e ficam sem classificação sem cobertura e limiares auditados. 
