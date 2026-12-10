# Decisões da camada marts

Este documento regista o desenho da camada marts do EcoGerês Analytics: que KPIs são calculados no Power BI (medidas DAX sobre a estrela do core) e quais precisam de uma tabela pré-agregada no dbt.

## Critério

Por omissão, um KPI é uma medida DAX sobre o core. Só passa para um mart quando se verifica pelo menos uma destas condições:

- junta factos com grains diferentes ao nível de uma entidade;
- exige agregação em dois níveis (agregar por entidade e calcular sobre o resultado);
- aplica uma regra de negócio que tem de ser única e testada;
- atravessa a relação muitos-para-muitos entre ofertas e práticas.

Regra complementar: se a resposta depende do filtro do utilizador (período, tipo de oferta, concelho), não se pré-agrega.

## KPIs e destino

| KPI | Nome | Destino | Fonte |
|---|---|---|---|
| K01 | Reservas efetuadas | DAX | fct_reservas, todos os estados |
| K02 | GMV mensal | DAX | fct_reservas.valor_reserva, só concluídas |
| K03 | Taxa de cancelamento | DAX | canceladas / (concluídas + canceladas) |
| K04 | Avaliação média geral | DAX | fct_avaliacoes.nota |
| K05 | Novos clientes | mart_clientes + DAX | data da primeira reserva concluída |
| K06 | Taxa de recorrência | DAX | clientes com 2+ concluídas no período / clientes com 1+ |
| K07 | Avaliação média por operador | DAX | fct_avaliacoes + dim_operadores |
| K08 | Média de práticas por oferta | DAX | dim_ofertas.n_praticas |
| K09 | Correlação práticas-satisfação | mart_ofertas | n_praticas vs nota_media, por tipo de oferta |
| K10 | Taxa de avaliação pós-experiência | DAX | fct_reservas.tem_avaliacao |
| K11 | Top 5 práticas mais aplicadas | mart_praticas | bridge_oferta_pratica |
| K12 | Top 5 práticas mais bem avaliadas | mart_praticas | média ponderada das avaliações |
| K13 | Receita da plataforma | DAX | fct_reservas.receita_estimada |
| K14 | Valor médio por reserva | DAX | K02 / K15 |
| K15 | Reservas concluídas | DAX | fct_reservas.estado |
| K16 | Reservas por tipo de oferta | DAX | dim_ofertas.tipo_oferta |
| K17 | Percentagem de ofertas com práticas | DAX | dim_ofertas.tem_praticas |
| K18 | Reservas por concelho do operador | DAX | dim_operadores.localidade |

## Marts

| Mart | Grain | Serve |
|---|---|---|
| mart_ofertas | 1 linha por oferta (400) | K09, rankings de ofertas |
| mart_praticas | 1 linha por prática × tipo de oferta | K11, K12 |
| mart_clientes | 1 linha por cliente (4500) | K05 |

O mart_praticas inclui o tipo de oferta no grain porque o tipo é uma variável de confusão: os alojamentos têm sempre 3 a 5 práticas e as atividades 0 a 3.

## Correspondência entre avaliações e reservas (K10)

O esquema de origem não liga avaliações a reservas. O gerador (generate_avaliacoes.py) cria cada avaliação a partir de uma reserva concluída distinta, mas não exporta essa ligação.

A ligação é reconstruída no modelo int_avaliacoes_reservas: mesmo cliente, mesma oferta, reserva concluída e data_experiencia anterior à data_avaliacao. Quando há várias candidatas, escolhe-se a experiência mais recente.

Validação: 2390 avaliações têm uma só candidata e 10 são ambíguas (0,4%). A regra produz 2400 reservas distintas para 2400 avaliações, sem colisões. Valor esperado do K10: 2400 / 6800 = 35,29%.

Consequência no core: novas colunas fct_avaliacoes.id_reserva e fct_reservas.tem_avaliacao.

## Decisões de definição

- K01 passou de "reservas confirmadas" para "reservas efetuadas": no modelo, "confirmada" significa uma reserva ainda por realizar.
- K03 exclui as reservas confirmadas do denominador, porque ainda não têm desfecho.
- K12 usa a média ponderada por avaliação, e não a média das médias das ofertas.
- Período de análise: 2023-01-01 a 2025-12-31, com data de corte em 2025-11-30.
- Reembolsos ficam fora de âmbito: o modelo não tem dados sobre reembolsos.
- K18 usa o concelho do operador como aproximação da localização da experiência. Mostra-se também o número de reservas por operador, porque Terras de Bouro concentra 20 dos 60 operadores.

## Limitação: notas sem sinal

As notas são atribuídas a partir de uma distribuição fixa baralhada, independente da oferta, do operador e das práticas. Por isso, K07, K09 e K12 não podem mostrar relações reais: qualquer diferença é ruído de amostragem. Decisão: aceitar e documentar. Os rankings mostram sempre o número de avaliações e os resultados são apresentados como uma simulação.

Mínimo de avaliações para os rankings de ofertas: 5 (var min_avaliacoes_ranking). Com este valor entram 172 das 400 ofertas (43%), em proporções semelhantes nos dois tipos (47% dos alojamentos e 40% das atividades).

## Evidência no mart_praticas

- 11 das 50 combinações prática × tipo estão vazias: há práticas que só se aplicam a um dos tipos de oferta (regras fixas no gerador). O grain denso mantém essas linhas, com taxa de adoção 0.
- A nota média por prática e tipo varia apenas entre 4,07 e 4,30. Com cerca de 150 avaliações por linha, a incerteza de cada média é de ±0,1, por isso esta amplitude é compatível com ruído puro. O top 5 do K12 deve ser apresentado com essa ressalva.
- n_avaliacoes soma 5839 entre práticas (contra 2400 avaliações), porque uma avaliação conta para todas as práticas da oferta. Não é aditivo entre práticas.

## mart_clientes

- Decisão H: a data que define a "primeira reserva concluída" (K05) é a data em que o cliente reservou, e não a data da experiência. O K05 mede aquisição, e o cliente é adquirido quando decide comprar. A sazonalidade usa a data da experiência porque mede outra coisa.
- Dos 4500 clientes, 399 nunca reservaram, 101 reservaram sem nunca concluir, 4000 têm pelo menos uma reserva concluída e 1200 têm duas ou mais. A recorrência histórica é de 30% (1200 / 4000), o valor de referência para validar a medida DAX do K06 sem filtro de período.
- Os valores 4000 e 1200 são redondos demais para serem acaso: devem corresponder a parâmetros do gerador (a confirmar no YAML de configuração). A taxa de recorrência é, portanto, uma característica da simulação e não um resultado.
- is_recorrente_historico é um atributo do cliente sobre todo o histórico. Não substitui o K06, que é calculado em DAX por período.
