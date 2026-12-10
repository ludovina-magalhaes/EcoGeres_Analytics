# Decisões da camada core

Desenho terminado a 2026-12-09. Fontes: modelos `stg_*` e seed `cidade_pais`.

## Tabelas e grain

| Tabela | Grain (uma linha representa...) | Linhas esperadas |
|---|---|---|
| `fct_reservas` | uma reserva | 8000 |
| `fct_avaliacoes` | uma avaliação | 2400 |
| `dim_clientes` | um cliente | = `stg_clientes` |
| `dim_ofertas` | uma oferta (alojamento ou atividade) | 400 |
| `dim_operadores` | um operador | 60 |
| `dim_praticas` | uma prática sustentável | 25 |
| `bridge_oferta_pratica` | um par oferta-prática | = `stg_oferta_pratica` |
| `dim_datas` | um dia | 1096 |

## Factos

### fct_reservas

- Chaves: `id_reserva` (degenerada), `id_cliente`, `id_oferta`, `id_operador`, `data_reserva`, `data_experiencia`.
- Atributos do evento: `estado`, `is_elegivel` (estado = concluida), `idade_cliente_na_reserva`, `faixa_etaria`.
- Medidas (todas aditivas): `qtd_pessoas`, `valor_reserva` = preco × qtd_pessoas e `receita_estimada` = valor_reserva × `var('comissao_plataforma')` se a reserva for elegível, ou 0 nos restantes casos.

### fct_avaliacoes

- Chaves: `id_avaliacao`, `id_cliente`, `id_oferta`, `id_operador`, `data_avaliacao`.
- Medidas: `nota` (não aditiva, a média é calculada no Power BI) e `tem_comentario`.

## Decisões

1. **Todas as reservas no facto.** As 8000 reservas ficam no facto, com o flag `is_elegivel`. Filtrá-las à entrada impediria o cálculo da taxa de cancelamento.
2. **Receita 0 e não NULL nas reservas não elegíveis.** NULL significa "valor desconhecido", e aqui o valor é conhecido: é zero. Com NULL, o `AVG` dividiria apenas pelas reservas concluídas, sem que isso fosse visível. A imputação (pela mediana) não se aplica, porque estaria a inventar receita.
3. **Idade no facto.** A idade na data da reserva é uma propriedade do evento e não do cliente.
4. **`id_operador` nos factos.** A relação oferta → operador é de muitos-para-um, por isso não há fan-out e o modelo no Power BI fica em estrela.
5. **Subtipos achatados em `dim_ofertas`.** A cardinalidade é 1:0..1 e há poucas colunas. Os campos do outro subtipo ficam a NULL.
6. **Avaliações sem ligação às reservas.** Não existe `id_reserva` nas avaliações, e o par cliente-oferta não identifica uma reserva de forma inequívoca. As duas tabelas ligam-se através das dimensões conformadas.
7. **SCD tipo 1 e chaves naturais INT64**, porque há uma só fonte e os dados não têm histórico.
8. **Minimização de dados (RGPD).** Estas colunas ficam no staging e não passam para o core: `clientes.nome`, `clientes.email`, `operadores.nipc`, `operadores.telefone`, `operadores.email` e `ofertas.descricao`.
9. **`dim_datas` com anos civis completos**, de `var('data_inicio')` a `var('data_fim')`. Cobre as três datas (reserva, experiência e avaliação) e ultrapassa a data de corte para incluir as experiências de dezembro de 2025. Funciona como dimensão com vários papéis (role-playing dimension).
10. **O KPI 12 (práticas vs nota)** usa o `n_praticas` da `dim_ofertas` e não a bridge, que duplicaria as avaliações e deixaria de fora as 60 ofertas sem práticas. O **KPI 14** usa a bridge: como uma avaliação conta para várias práticas, os totais por prática não somam o total geral.
11. **Seed `cidade_pais`** lido de `config/reference/`, fonte única partilhada com o gerador, e carregado em `raw`. Tem 1021 cidades, todas únicas após `LOWER(TRIM())`, e cobre 100% dos clientes e 0% dos operadores.

## Vars (`dbt_project.yml`)

| Var | Valor |
|---|---|
| `comissao_plataforma` | 0.15 |
| `data_corte` | 2025-11-30 |
| `data_inicio` | 2023-01-01 |
| `data_fim` | 2025-12-31 |

## Validação prevista

- `unique` e `not_null` na chave de cada tabela.
- `relationships` de cada chave estrangeira dos factos para a respetiva dimensão.
- Reconciliação do número de linhas com o staging.
- Reconciliação da receita: soma de `receita_estimada` = soma de `valor_reserva` das reservas concluídas × 0,15.
- Nenhuma avaliação depois de `var('data_corte')`.
- Cidades do seed únicas após normalização.

## Limitações conhecidas

- O preço vem da oferta atual. Não há histórico de preços, e num caso real seria preciso guardar o preço na própria reserva.
- Os operadores não têm país, porque o seed só cobre as localidades dos clientes.
- As avaliações ligam-se às ofertas e aos clientes, mas não a uma reserva específica.

## Descobertas na construção

- **O número de práticas depende do tipo de oferta.** Os alojamentos têm 3 a 5 práticas (40, 80 e 40 ofertas, respetivamente) e as atividades 0 a 3 (60, 50, 80 e 50). Só o valor 3 existe nos dois tipos, o que torna o tipo de oferta uma variável de confusão. No KPI 12, a correlação entre práticas e nota deve ser calculada dentro de cada tipo de oferta.
- **As 60 ofertas sem práticas são todas atividades.**
- **Localidades corrigidas pelo seed:** 90 clientes, o que confirma a opção B do staging.
- **43 das 400 ofertas não têm avaliações.** Os rankings dos marts vão exigir um número mínimo de avaliações.

## Descoberta posterior: ligação entre avaliações e reservas

Na fase marts, o KPI K10 (taxa de avaliação pós-experiência) exigiu saber que reservas foram avaliadas. O esquema de origem não tem essa ligação, mas o gerador cria cada avaliação a partir de uma reserva concluída distinta.

Alterações ao core:

- novo modelo int_avaliacoes_reservas (camada intermediate, view), construído a partir do staging para evitar dependências circulares;
- fct_avaliacoes.id_reserva: reserva que originou a avaliação;
- fct_reservas.tem_avaliacao: indica se a reserva foi avaliada.

Regra de correspondência: mesmo cliente, mesma oferta, reserva concluída e experiência anterior à avaliação. Quando há várias candidatas, escolhe-se a experiência mais recente. 2390 avaliações têm uma só candidata e 10 (0,4%) foram resolvidas por desempate, sem colisões.

Testes: 8 na camada intermediate e 5 novos no core (not_null, unique e relationships em id_reserva; not_null em tem_avaliacao; um teste singular de coerência entre os dois factos). O core passa de 60 para 65 nós (8 modelos e 57 testes) e o projeto de 121 para 134 testes.

As decisões sobre os KPIs estão em docs/decisoes_marts.md.
