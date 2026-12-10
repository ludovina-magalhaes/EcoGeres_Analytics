# EcoGerês Analytics

Projeto de portefólio de Analytics Engineering: uma plataforma fictícia de turismo sustentável no Parque Nacional da Peneda-Gerês (Terras de Bouro, Montalegre, Ponte da Barca, Arcos de Valdevez e Melgaço).

O objetivo é construir um pipeline ELT completo e testado, da geração dos dados aos dashboards, com Python, BigQuery, dbt Core e Power BI.

**Dados:** 100% sintéticos, gerados por código (Python, Faker, numpy, seed 42). O modelo conceptual (9 tabelas, 43 colunas) inspira-se num caso de estudo de uma formação, mas os dados não derivam dele. Todas as conclusões analíticas são resultados de uma simulação, e não evidência sobre o turismo real no Gerês.

## Estado do projeto

| Fase | Estado |
| --- | --- |
| Geração de dados sintéticos | ✅ Concluída |
| Ingestão para BigQuery (raw) | ✅ Concluída |
| dbt: camada staging | ✅ Concluída (9 modelos, 69 testes) |
| dbt: camada intermediate | ✅ Concluída (1 modelo, 8 testes) |
| dbt: camada core | ✅ Concluída (8 modelos, 57 testes, 1 seed) |
| dbt: camada marts | ✅ Concluída (3 modelos, 24 testes) |
| Power BI | ⏳ Por fazer |

O projeto dbt tem **21 modelos e 158 testes**. Um `dbt build` completo termina com **180 de 180 nós com sucesso** (1 seed, 21 modelos e 158 testes).

## Arquitetura

![Arquitetura do pipeline](docs/img/arquitetura.svg)

| Camada | Materialização | Responsabilidade |
| --- | --- | --- |
| raw | tabelas (carga Python) | Dados tal como foram gerados, tudo em STRING, sem transformações |
| staging | views | Limpeza e tipagem, 1:1 com a fonte. Sem joins nem regras de negócio |
| intermediate | views | Lógica reutilizável que prepara o core sem ser uma entidade de negócio (reconstrução da ligação avaliação-reserva) |
| core | tabelas | Modelo em estrela (factos e dimensões) com as regras de negócio, joins e cálculos (valor da reserva, receita, idade) |
| marts | tabelas | Agregações ao grain de uma entidade, para os KPIs que não se calculam diretamente em DAX sobre o core |


### Lineage dbt

![Lineage do projeto dbt](docs/img/lineage.svg)

Gerado a partir do `manifest.json` do dbt (`dbt docs generate`). Cada seta corresponde a um `source()`, a um `ref()` ou ao seed. A `dim_datas` não tem entradas porque é gerada com `GENERATE_DATE_ARRAY`. Para explorar o projeto de forma interativa, com colunas, testes e SQL compilado, corre `uv run dbt docs serve --port 8081` dentro de `dbt/ecogeres`.

## Dados

| Tabela | Registos | Descrição |
| --- | ---: | --- |
| clientes | 4 500 | Clientes do marketplace |
| operadores | 60 | Operadores turísticos parceiros |
| ofertas | 400 | Ofertas (supertipo de atividades e alojamentos) |
| atividades | 240 | Detalhes das ofertas do tipo atividade |
| alojamentos | 160 | Detalhes das ofertas do tipo alojamento |
| praticas_sustentaveis | 25 | Catálogo de práticas sustentáveis |
| oferta_pratica | 1 000 | Ligação N:N entre ofertas e práticas |
| reservas | 8 000 | Reservas (base da `fct_reservas`) |
| avaliacoes | 2 400 | Avaliações de clientes |
| **Total** | **16 785** | |

Os dados incluem imperfeições controladas, documentadas em `docs/controlo_imperfeicoes.csv`, para que a camada staging tenha problemas reais a resolver:

| Imperfeição | Casos |
| --- | ---: |
| Género não preenchido | 135 |
| Localidade em maiúsculas | 90 |
| Telefone fora do padrão | 3 |
| Comentário de avaliação nulo | 840 |

O dicionário de dados das tabelas de origem (camada raw) está em `docs/dicionario_dados.md`. As colunas dos modelos dbt estão descritas nos ficheiros YAML de cada camada e na documentação gerada pelo `dbt docs`.

## Modelo relacional

![Modelo relacional](docs/img/modelo_relacional.svg)

**Sobre a cardinalidade 0..1:** as atividades e os alojamentos são subtipos das ofertas. Cada oferta tem no máximo uma linha num dos subtipos, conforme o `tipo_oferta`: uma oferta do tipo atividade tem uma linha em `atividades` e nenhuma em `alojamentos`, e o contrário acontece com um alojamento. O "0" indica que a ligação é opcional do lado de cada subtipo e o "1" que nunca existe mais do que uma linha por oferta. A regra é verificada pelo teste `unique` no `id_oferta` de cada subtipo e pelo teste singular `assert_subtipos_coerentes_com_tipo_oferta`.

## Camada staging

Todos os modelos seguem o mesmo padrão: uma CTE lê a fonte com `source()` e outra limpa e converte os tipos com `SAFE_CAST`. Uma conversão que falhe devolve NULL, e os testes `not_null` impedem que isso passe despercebido.

| Modelo | Principais decisões |
| --- | --- |
| stg_clientes | Género em falta passa a `nao_informado`. Localidade só com `TRIM`: o `INITCAP` corrigiria os 90 registos em maiúsculas, mas alteraria 815 registos corretos ("Alcácer do Sal" passaria a "Alcácer Do Sal"). O nome canónico vem do seed `cidade_pais`, aplicado no core |
| stg_operadores | Telefone uniformizado no formato E.164 com `REGEXP_REPLACE` (números fictícios). NIPC mantido em STRING para preservar os zeros à esquerda |
| stg_ofertas | Preço em `NUMERIC` (decimal exato) e não em `FLOAT64` |
| stg_atividades | Subtipo 1:1 de ofertas. `duracao` renomeada para `duracao_minutos` |
| stg_alojamentos | Subtipo 1:1 de ofertas. `inclui_pequeno_almoco` convertido para `BOOL` |
| stg_praticas_sustentaveis | `nome` renomeado para `nome_pratica`, para evitar colisões no modelo em estrela |
| stg_oferta_pratica | Tabela de ligação N:N com chave composta `(id_oferta, id_pratica)` |
| stg_reservas | Datas convertidas para `DATE`. Mantém os três estados (concluida, cancelada, confirmada) |
| stg_avaliacoes | Comentário ausente mantido como NULL, para não distorcer contagens nem análises de texto |

### Testes de qualidade do staging

**69 testes dbt**, todos a passar:

- **63 genéricos:** `not_null`, `unique`, `accepted_values` e `relationships` (integridade referencial, que o BigQuery não impõe).
- **6 singulares** (`dbt/ecogeres/tests/`), para regras que os genéricos não cobrem:

| Teste | Regra |
| --- | --- |
| `assert_stg_operadores_telefone_e164` | Todos os telefones cumprem `+351` seguido de 9 dígitos |
| `assert_subtipos_coerentes_com_tipo_oferta` | Cada atividade ou alojamento aponta para uma oferta do tipo certo, e cada oferta tem a sua linha no subtipo |
| `assert_stg_oferta_pratica_par_unico` | Cada par oferta-prática aparece uma só vez |
| `assert_stg_reservas_experiencia_apos_reserva` | Nenhuma experiência acontece antes de ter sido reservada |
| `assert_stg_avaliacoes_com_reserva_concluida_anterior` | Cada avaliação tem uma reserva concluída anterior do mesmo cliente para a mesma oferta |
| `assert_stg_avaliacoes_nao_excedem_reservas` | Um cliente não avalia uma oferta mais vezes do que as reservas concluídas que tem dela |

Resultado de `dbt build --select path:models/staging`: **78 de 78 com sucesso** (9 modelos e 69 testes).

## Camada intermediate

O esquema de origem não liga as avaliações às reservas, mas o KPI de taxa de avaliação pós-experiência precisa dessa ligação. A análise do gerador mostrou que cada avaliação nasce de uma reserva concluída distinta, e por isso a ligação pode ser reconstruída.

O modelo `int_avaliacoes_reservas` (view, uma linha por avaliação) associa cada avaliação a uma reserva do mesmo cliente e da mesma oferta, concluída e com a experiência anterior à data da avaliação. Quando há várias candidatas, escolhe a experiência mais recente.

- É construído a partir do **staging**, e não dos factos, porque os dois factos passam a depender dele. Ler os factos criaria uma dependência circular.
- Usa `LEFT JOIN`, para que uma avaliação sem correspondência fique com `id_reserva` a NULL e seja apanhada por um teste, em vez de desaparecer.
- Guarda `n_candidatas` como coluna de auditoria.

**Validação:** 2 390 avaliações têm uma só candidata e 10 (0,4%) foram resolvidas por desempate. A regra produz 2 400 reservas distintas para 2 400 avaliações, sem colisões.

**8 testes**, todos a passar: 7 genéricos (incluindo `unique` em `id_reserva`, que é o teste de colisões) e o singular `assert_int_avaliacoes_completo`, que garante que nenhuma avaliação do staging fica de fora.

## Camada core

Modelo dimensional em estrela, materializado em tabelas no dataset `core`. O desenho completo e a justificação de cada decisão estão em [`docs/decisoes_core.md`](docs/decisoes_core.md).

| Tabela | Grain (uma linha por...) | Linhas |
| --- | --- | ---: |
| fct_reservas | reserva, em todos os estados | 8 000 |
| fct_avaliacoes | avaliação | 2 400 |
| dim_clientes | cliente | 4 500 |
| dim_ofertas | oferta, com os subtipos achatados | 400 |
| dim_operadores | operador | 60 |
| dim_praticas | prática sustentável | 25 |
| bridge_oferta_pratica | par oferta-prática (N:N) | 1 000 |
| dim_datas | dia, de 2023 a 2025 | 1 096 |

Principais decisões:

- **Todas as reservas no facto**, com o flag `is_elegivel`. A receita estimada só conta nas reservas concluídas e é 0, e não NULL, nas restantes. Com NULL, a média por reserva seria calculada apenas sobre as concluídas, sem que isso fosse visível.
- **Dinheiro em `NUMERIC`**, sem arredondamentos linha a linha, para que os totais reconciliem ao cêntimo.
- **Agregar antes de juntar.** O `n_praticas` da `dim_ofertas` é calculado sobre a bridge já agrupada por oferta, para não multiplicar linhas (fan-out).
- **Localidade canónica** a partir do seed `cidade_pais`, com fonte única em `config/reference/`, partilhada com o gerador. O `LEFT JOIN` e o teste `not_null` no país garantem que nenhum cliente se perde: são corrigidas 90 localidades e a cobertura é de 100% dos clientes.
- **`id_operador` também nos factos**, para que o modelo no Power BI fique em estrela e não em floco de neve.
- **`dim_datas` gerada** com `GENERATE_DATE_ARRAY`, de `var('data_inicio')` a `var('data_fim')`. Cobre anos civis completos e serve as três datas dos factos (reserva, experiência e avaliação).
- **Minimização de dados.** O nome e o email dos clientes, o NIPC, o telefone e o email dos operadores e a descrição das ofertas ficam no staging e não passam para o core.
- **Ligação entre avaliações e reservas** (acrescentada na fase marts). A `fct_avaliacoes` ganhou o `id_reserva` e a `fct_reservas` o flag `tem_avaliacao`, ambos a partir do `int_avaliacoes_reservas`. No Power BI não se cria relação entre os dois factos: o `tem_avaliacao` permite calcular a taxa de avaliação a partir de um só facto, com qualquer filtro.

### Testes de qualidade do core

**57 testes**, todos a passar: 53 genéricos (incluindo `relationships` de cada facto para cada dimensão, `dim_datas` incluída) e 4 singulares:

| Teste | Regra |
| --- | --- |
| `assert_bridge_oferta_pratica_chave_unica` | Cada par oferta-prática aparece uma só vez |
| `assert_fct_reservas_receita_reconcilia` | Receita estimada total = valor das reservas concluídas × comissão |
| `assert_fct_avaliacoes_ate_data_corte` | Nenhuma avaliação depois da data de corte |
| `assert_fct_reservas_tem_avaliacao` | O `tem_avaliacao` só é verdadeiro em reservas concluídas, e o total é igual ao número de avaliações |

Resultado de `dbt build --select path:models/core`: **65 de 65 com sucesso** (8 modelos e 57 testes).

### Descobertas

- O número de práticas sustentáveis depende do tipo de oferta: os alojamentos têm 3 a 5 práticas e as atividades 0 a 3. O tipo de oferta é, por isso, uma variável de confusão, e a relação entre práticas e nota tem de ser analisada dentro de cada tipo.
- 43 das 400 ofertas não têm avaliações. Os rankings de ofertas exigem um mínimo de 5 avaliações (ver camada marts).
- O esquema de origem não liga avaliações a reservas, mas a ligação existia na geração e foi reconstruída na camada intermediate. A taxa de avaliação pós-experiência é de 35,29% (2 400 de 6 800 reservas concluídas).

## Camada marts

O desenho completo, KPI a KPI, está em [`docs/decisoes_marts.md`](docs/decisoes_marts.md).

**Critério:** por omissão, um KPI é uma medida DAX sobre a estrela do core. Só passa para um mart quando junta factos com grains diferentes, exige agregação em dois níveis, aplica uma regra de negócio que tem de ser única e testada, ou atravessa a relação N:N entre ofertas e práticas. Regra complementar: **se a resposta depende do filtro do utilizador, não se pré-agrega.**

Dos 18 KPIs definidos, 14 são medidas DAX sobre o core (incluindo a taxa de avaliação, que se tornou calculável com o `tem_avaliacao`) e 4 são servidos por marts. Num destes, novos clientes, o mart fornece a data da primeira reserva concluída e a contagem por período é feita em DAX:

| Mart | Grain (uma linha por...) | Linhas | KPIs |
| --- | --- | ---: | --- |
| mart_ofertas | oferta | 400 | Correlação práticas-satisfação, rankings de ofertas |
| mart_praticas | prática × tipo de oferta | 50 | Top 5 práticas mais aplicadas e mais bem avaliadas |
| mart_clientes | cliente | 4 500 | Novos clientes (data da primeira reserva concluída) |

Principais decisões:

- **Agregar cada facto no seu CTE antes de juntar.** Juntar reservas e avaliações ao nível da oferta antes de agregar multiplicaria as linhas (fan-out). Cada CTE fica com uma linha por entidade e os joins são 1:1.
- **A dimensão define o grain.** Os marts partem da dimensão com `LEFT JOIN` para os factos: entram as 43 ofertas sem avaliações e os 399 clientes que nunca reservaram.
- **Grain denso no `mart_praticas`.** O `CROSS JOIN` entre práticas e tipos cria as 50 combinações, incluindo as 11 em que a prática não existe no tipo (taxa de adoção 0).
- **Partes aditivas ao lado dos rácios.** O `mart_praticas` guarda `n_ofertas`, `total_ofertas_tipo`, `soma_notas` e `n_avaliacoes`, para que o DAX recalcule corretamente as taxas e a média ponderada com qualquer filtro. O `n_avaliacoes` não é aditivo entre práticas: uma avaliação conta para todas as práticas da oferta.
- **Zero nas contagens, NULL nas médias e datas.** Uma oferta sem avaliações tem `n_avaliacoes = 0`, mas a nota fica NULL: zero puxaria as médias para baixo.
- **Mínimo de avaliações como `var`** (`min_avaliacoes_ranking: 5`). Entram 172 das 400 ofertas, em proporções semelhantes nos dois tipos.
- **Sem arredondamentos no SQL.** As médias ficam com precisão total e o arredondamento faz-se só na apresentação.

### Testes de qualidade dos marts

**24 testes**, todos a passar: 21 genéricos e 3 singulares de reconciliação com o core.

| Teste | Regra |
| --- | --- |
| `assert_mart_ofertas_reconcilia` | 400 ofertas, 8 000 reservas, receita e 2 400 avaliações iguais às do core, e nota NULL só nas ofertas sem avaliações |
| `assert_mart_praticas_reconcilia` | Grain denso e único, associações iguais às da bridge e avaliações iguais às de um cálculo independente linha a linha |
| `assert_mart_clientes_reconcilia` | 4 500 clientes, reservas e GMV iguais aos do core, e datas coerentes com as contagens |

### Limitações conhecidas

- **As notas não têm sinal.** O gerador atribui as notas a partir de uma distribuição fixa baralhada, independente da oferta, do operador e das práticas. Nos dados, a nota média por prática e tipo varia só entre 4,07 e 4,30, uma amplitude compatível com ruído. Os rankings mostram sempre o número de avaliações e não se tiram conclusões causais.
- **A recorrência é um parâmetro da simulação.** Dos 4 000 clientes com reservas concluídas, 1 200 (30%) concluíram duas ou mais. Os valores redondos indicam parâmetros do gerador, e não um comportamento emergente.
- **A localização é a do operador.** As ofertas não têm localização própria, por isso a análise geográfica usa o concelho do operador.

## Regras de negócio

Implementadas no core e nos marts, com as constantes definidas como `vars` no `dbt_project.yml`:

- Uma reserva é elegível para receita quando o estado é `concluida`.
- O preço é por pessoa: `valor_reserva = preco × qtd_pessoas`.
- Receita estimada = `valor_reserva × 15%` (var `comissao_plataforma`).
- Data de corte: 30/11/2025 (var `data_corte`), aplicada à `data_experiencia`. As reservas `confirmada` correspondem a experiências de dezembro de 2025.
- A idade do cliente é calculada na data da reserva, com correção do aniversário, porque o `DATE_DIFF` em anos conta mudanças de ano e não anos completos.
- Uma avaliação pertence à reserva concluída mais recente do mesmo cliente e da mesma oferta com experiência anterior à avaliação.
- Os rankings de ofertas exigem pelo menos 5 avaliações (var `min_avaliacoes_ranking`).
- A taxa de cancelamento exclui as reservas confirmadas do denominador, porque ainda não têm desfecho.
- Um novo cliente é contado no mês da reserva da sua primeira reserva concluída.

## Como reproduzir

### Pré-requisitos

- Python 3.12 e [uv](https://docs.astral.sh/uv/)
- Um projeto Google Cloud com BigQuery (o modo sandbox é suficiente)
- [Google Cloud CLI](https://cloud.google.com/sdk/docs/install), para autenticação

### 1. Instalar e gerar os dados

```bash
uv sync
uv run python -m ecogeres_analytics.generators.run_all
uv run pytest
```

Os CSV são gerados em `data/raw/` e ficam fora do Git, porque são reproduzíveis a partir da seed. O `pytest` valida a integridade e o número exato de imperfeições.

### 2. Autenticar e carregar para o BigQuery

```bash
gcloud auth application-default login
uv run python -m ecogeres_analytics.ingestion.load_raw
```

A ingestão carrega as 9 tabelas no dataset `raw`, tudo em STRING, com `WRITE_TRUNCATE` (idempotente), e valida as contagens.

### 3. Correr o dbt

O dbt usa um `profiles.yml` próprio, fora do repositório, com autenticação `oauth` (sem chaves de serviço):

```bash
export DBT_PROFILES_DIR=~/.dbt-ecogeres
cd dbt/ecogeres
uv run dbt debug
uv run dbt build
```

O `dbt build` carrega o seed, constrói os 21 modelos pela ordem das dependências e corre os 158 testes: 180 nós no total. Se um teste falhar, os modelos que dependem dele não são construídos. O seed vem de `config/reference/cidade_pais.csv`, o mesmo ficheiro que o gerador Python usa, e é carregado no dataset `raw`. A macro `generate_schema_name` garante que os modelos são criados nos datasets `staging`, `intermediate`, `core` e `marts`, e não em `staging_staging`.

### Google Cloud
<img width="137" height="315" alt="image" src="https://github.com/user-attachments/assets/51a8cea4-339e-4c42-8ed6-7af994845d57" />


Todos os datasets ficam na localização EU do BigQuery, num projeto Google Cloud em modo sandbox (sem faturação).

## Estrutura do repositório

```
EcoGeres_Analytics/
├── config/
│   ├── generation_config.yaml       # parâmetros de geração
│   └── reference/cidade_pais.csv    # referência cidade-país (seed para o core)
├── data/raw/                        # CSV gerados (ignorados pelo Git)
├── dbt/ecogeres/
│   ├── README.md                    # como usar o projeto dbt
│   ├── dbt_project.yml              # camadas, datasets e vars de negócio
│   ├── macros/generate_schema_name.sql
│   ├── models/staging/              # 9 modelos, _sources.yml e _stg_models.yml
│   ├── models/intermediate/         # int_avaliacoes_reservas e _int_models.yml
│   ├── models/core/                 # 5 dimensões, 1 bridge, 2 factos e _core_models.yml
│   ├── models/marts/                # 3 marts e _marts_models.yml
│   └── tests/                       # 14 testes singulares (6 staging, 1 intermediate, 4 core, 3 marts)
├── docs/
│   ├── controlo_imperfeicoes.csv
│   ├── decisoes_core.md             # desenho e decisões da camada core
│   ├── decisoes_marts.md            # destino de cada KPI, marts e limitações
│   ├── dicionario_dados.md          # tabelas de origem (camada raw)
│   └── img/                         # diagramas de arquitetura, modelo relacional e lineage
├── src/ecogeres_analytics/
│   ├── generators/                  # um gerador por tabela e run_all.py
│   ├── ingestion/load_raw.py        # carga para o BigQuery
│   ├── utils/config_loader.py
│   └── validation/                  # registo das imperfeições
├── tests/                           # pytest: integridade e imperfeições
├── pyproject.toml
└── uv.lock
```

## Stack

Python · Faker · NumPy · Pandas · uv · Google BigQuery · dbt Core · SQL · Jinja · YAML · Power BI · Git · GitHub

## Próximos passos

- Modelo semântico em Power BI: relações da estrela, medidas DAX para os 14 KPIs calculados sobre o core e dashboards
- Atualizar o diagrama de arquitetura com a camada intermediate
- Atualizar o dicionário de dados com as camadas staging, intermediate, core e marts
