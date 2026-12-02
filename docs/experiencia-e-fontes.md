# Experiência e configuração inicial

A pergunta “Simular abertura da empresa?” inicia desativada. Somente quando ativada e antes do primeiro ciclo os custos de abertura e contratação do financiamento ficam configuráveis. Ao simular uma empresa existente, não se desconta investimento inicial nem se contrata dívida. Reserva e estoque iniciais representam o saldo operacional existente do cenário.

Ao abrir uma empresa, o investimento inicial é descontado da rentabilidade no primeiro ciclo, uma única vez. O caixa operacional já parte da reserva; o empréstimo é recebido no primeiro ciclo uma única vez. Os ativos e estoque iniciais são financiados pelo aporte de abertura contabilizado no investimento inicial. Parcelas são obrigações mensais e permanecem até o prazo contratado. Não se cobra novamente o principal integral. Reiniciar cria uma nova execução. Configurações iniciais não podem ser alteradas no meio da execução.

A tela reúne preço médio de reparo, faixas atendidas, técnicos, estoque-alvo e orçamentos mensais. Os campos principais ficam em linhas compactas. O resumo do orçamento e os ajustes operacionais avançados ficam recolhidos. O painel **Inflação, fontes e calibração** agrupa IPCA, cadastro de premissas e calculadoras de amostras.

## Dados observados e hipóteses

O IPCA oficial é consultado na série SGS 433 do Banco Central, que divulga a variação mensal do IBGE. A consulta exibe a taxa mensal, o mês de referência, a data da consulta e a fonte. Se a consulta falhar, o painel avisa e identifica o último resultado disponível. Use o botão **Usar IPCA no próximo ciclo** para aplicar a referência ou digite sua própria taxa em porcentagem. O campo aceita deflação. A alteração vale para o próximo ciclo, e o histórico registra a taxa usada em cada mês simulado. A fonte da consulta é https://api.bcb.gov.br/dados/serie/bcdata.sgs.433/dados/ultimos/1?formato=json.

Referência oficial da série: https://www3.bcb.gov.br/sgspub/consultarValoresSeries.do?method=consultarSeries&series=433

Os preços de compra por faixa e os coeficientes comportamentais começam como premissas didáticas. Em **Premissas e fontes**, edite os valores e associe documento ou URL, recorte, data e método. Em **Calcular com dados**, use cotações comparáveis para calcular o preço médio da faixa. O simulador usa a nova configuração nos ciclos seguintes.

A contagem de concorrentes pode ser configurada manualmente ou calculada de um recorte dos [dados públicos do CNPJ](https://www.gov.br/receitafederal/pt-br/assuntos/orientacao-tributaria/cadastros/cnpj), com município, CNAE e situação ativa.
