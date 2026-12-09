# Decisões da camada core

Desenho fechado a 2026-12-09. Fonte: modelos `stg_*` e seed `cidade_pais`.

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
- Medidas (todas aditivas): `qtd_pessoas`, `valor_reserva` = preco × qtd_pessoas, `receita_estimada` = valor_reserva × `var('comissao_plataforma')` se elegível, senão 0.

### fct_avaliacoes

- Chaves: `id_avaliacao`, `id_cliente`, `id_oferta`, `id_operador`, `data_avaliacao`.
- Medidas: `nota` (não aditiva: a média calcula-se no Power BI), `tem_comentario`.

## Decisões

1. **Todas as reservas no facto.** As 8000 ficam, com o flag `is_elegivel`. Filtrar à entrada impediria calcular a taxa de cancelamento.
2. **Receita 0 e não NULL nas não elegíveis.** NULL significa "valor desconhecido"; aqui o valor é conhecido e é zero. Com NULL, `AVG` dividiria só pelas concluídas sem o dizer. A imputação (mediana) não se aplica: inventaria receita.
3. **Idade no facto.** A idade na data da reserva é uma propriedade do evento, não do cliente.
4. **`id_operador` nos factos.** Oferta → operador é muitos-para-um, por isso não há fan-out e o Power BI fica em estrela.
5. **Subtipos achatados em `dim_ofertas`.** A cardinalidade é 1:0..1 e há poucas colunas. Os campos do outro subtipo ficam NULL.
6. **Avaliações sem ligação às reservas.** Não há `id_reserva`, e o par cliente-oferta é ambíguo. As duas tabelas ligam-se pelas dimensões conformadas.
7. **SCD tipo 1 e chaves naturais INT64.** Há uma só fonte e nenhum histórico nos dados.
8. **Minimização de dados (RGPD).** Ficam no staging, fora do core: `clientes.nome`, `clientes.email`, `operadores.nipc`, `operadores.telefone`, `operadores.email`, `ofertas.descricao`.
9. **`dim_datas` com anos civis completos**, de `var('data_inicio')` a `var('data_fim')`. Cobre as três datas (reserva, experiência e avaliação) e vai além da data de corte por causa das experiências de dezembro de 2025. É uma role-playing dimension.
10. **KPI 12 (práticas vs nota)** usa `n_praticas` de `dim_ofertas`, não a bridge. A bridge duplicaria as avaliações e perderia as 60 ofertas sem práticas. O **KPI 14** usa a bridge: uma avaliação conta para várias práticas, por isso os totais por prática não somam o total geral.
11. **Seed `cidade_pais`** lido de `config/reference/`, uma só fonte de verdade partilhada com o gerador, e carregado em `raw`. Tem 1021 cidades, todas únicas após `LOWER(TRIM())`. Cobre 100% dos clientes e 0% dos operadores.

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
- Reconciliação de linhas com o staging, e da receita: soma de `receita_estimada` = soma de `valor_reserva` das concluídas × 0,15.
- Nenhuma avaliação depois de `var('data_corte')`.
- Cidades do seed únicas após normalização.

## Limitações conhecidas

- O preço vem da oferta atual. Não há histórico de preços, e um caso real exigiria guardar o preço na reserva.
- Os operadores não têm país: o seed só cobre as localidades dos clientes.
- As avaliações ligam-se às ofertas e aos clientes, não a uma reserva específica.

## Descobertas na construção

- **Práticas e tipo de oferta estão confundidos.** Alojamentos têm 3 a 5 práticas (40/80/40 ofertas); atividades têm 0 a 3 (60/50/80/50). Só o valor 3 existe nos dois tipos. No KPI 12, a correlação práticas-nota deve ser calculada dentro de cada tipo de oferta.
- **As 60 ofertas sem práticas são todas atividades.**
- **Localidades corrigidas pelo seed:** 90 clientes, o que confirma a opção B do staging.
- **43 das 400 ofertas não têm avaliações.** Os rankings dos marts vão precisar de um número mínimo de avaliações.
