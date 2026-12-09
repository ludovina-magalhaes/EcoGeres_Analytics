# EcoGerês Analytics

Projeto de portefólio de Analytics Engineering: um marketplace fictício de turismo sustentável no Parque Nacional da Peneda-Gerês (Terras de Bouro, Montalegre, Ponte da Barca, Arcos de Valdevez e Melgaço).

O objetivo é construir um pipeline ELT completo e testado, desde a geração dos dados até aos dashboards: Python, BigQuery, dbt Core e Power BI.

**Dados:** 100% sintéticos, gerados por código (Python, Faker, numpy, seed 42). O modelo conceptual (9 tabelas, 43 colunas) é inspirado num case de formação. Os dados são gerados de raiz e não derivam dele.

## Estado do projeto

| Fase | Estado |
| --- | --- |
| Geração de dados sintéticos | ✅ Concluída |
| Ingestão para BigQuery (raw) | ✅ Concluída |
| dbt: camada staging | ✅ Concluída (9 modelos, 69 testes) |
| dbt: camada core | ⏳ Em curso |
| dbt: camada marts | ⏳ Por fazer |
| Power BI | ⏳ Por fazer |

## Arquitetura

![Arquitetura do pipeline](docs/img/arquitetura.svg)

| Camada | Materialização | Responsabilidade |
| --- | --- | --- |
| raw | tabelas (carga Python) | Dados tal como foram gerados, tudo em STRING, sem transformações |
| staging | views | Limpeza e tipagem, 1:1 com a fonte. Sem joins nem regras de negócio |
| core | tabelas | Regras de negócio, joins e cálculos (valor da reserva, receita, idade) |
| marts | tabelas | Modelo em estrela para consumo no Power BI |

Todos os datasets ficam na região EU, num projeto Google Cloud em modo sandbox (sem faturação).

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
| reservas | 8 000 | Reservas (base da futura tabela de factos) |
| avaliacoes | 2 400 | Avaliações de clientes |
| **Total** | **16 785** | |

Os dados incluem imperfeições controladas e documentadas em `docs/controlo_imperfeicoes.csv`, para que a camada staging tenha problemas reais para resolver:

| Imperfeição | Casos |
| --- | ---: |
| Género não preenchido | 135 |
| Localidade em maiúsculas | 90 |
| Telefone fora do padrão | 3 |
| Comentário de avaliação nulo | 840 |

O dicionário de dados está em `docs/dicionario_dados.md`.

## Modelo relacional

![Modelo relacional](docs/img/modelo_relacional.svg)

**Sobre a cardinalidade 0..1:** as atividades e os alojamentos são subtipos das ofertas. Cada oferta tem no máximo uma linha num dos subtipos, conforme o `tipo_oferta`: uma oferta do tipo atividade tem uma linha em `atividades` e nenhuma em `alojamentos`, e o contrário para um alojamento. O "0" indica que a ligação é opcional do lado de cada subtipo, e o "1" que nunca há mais do que uma linha por oferta. Esta regra é verificada pelo teste `unique` no `id_oferta` de cada subtipo e pelo teste singular `assert_subtipos_coerentes_com_tipo_oferta`.

## Camada staging

Cada modelo segue o mesmo padrão: uma CTE lê a fonte com `source()` e outra limpa e tipa com `SAFE_CAST`. Uma conversão que falhe dá NULL, e os testes `not_null` impedem que isso passe despercebido.

| Modelo | Principais decisões |
| --- | --- |
| stg_clientes | Género em falta passa a `nao_informado`. Localidade só com `TRIM`: o `INITCAP` corrigiria 90 registos em maiúsculas mas alteraria 815 registos corretos ("Alcácer do Sal" passaria a "Alcácer Do Sal"). O nome canónico virá do seed `cidade_pais` no core |
| stg_operadores | Telefone uniformizado no formato E.164 com `REGEXP_REPLACE` (números fictícios). NIPC mantido em STRING para preservar os zeros à esquerda |
| stg_ofertas | Preço em `NUMERIC` (decimal exato) e não em `FLOAT64` |
| stg_atividades | Subtipo 1:1 de ofertas. `duracao` renomeada para `duracao_minutos` |
| stg_alojamentos | Subtipo 1:1 de ofertas. `inclui_pequeno_almoco` convertido para `BOOL` |
| stg_praticas_sustentaveis | `nome` renomeado para `nome_pratica`, para evitar colisões no modelo em estrela |
| stg_oferta_pratica | Tabela de ligação N:N com chave composta `(id_oferta, id_pratica)` |
| stg_reservas | Datas convertidas para `DATE`. Mantém os três estados (concluida, cancelada, confirmada) |
| stg_avaliacoes | Comentário ausente mantido como NULL, para não distorcer contagens nem análises de texto |

### Testes de qualidade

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

## Regras de negócio

Definidas para o core e os marts:

- Uma reserva é elegível para receita quando o estado é `concluida`.
- O preço é por pessoa: `valor_reserva = preco × qtd_pessoas`.
- Receita estimada = `valor_reserva × 15%` (comissão, definida como variável dbt).
- Data de corte: 30/11/2025, aplicada à `data_experiencia`. As reservas `confirmada` correspondem a experiências de dezembro de 2025.
- A idade do cliente é calculada no core, na data da reserva.

## Como reproduzir

### Pré-requisitos

- Python 3.12 e [uv](https://docs.astral.sh/uv/)
- Um projeto Google Cloud com BigQuery (o modo sandbox chega)
- [Google Cloud CLI](https://cloud.google.com/sdk/docs/install), para autenticação

### 1. Instalar e gerar os dados

```bash
uv sync
uv run python -m ecogeres_analytics.generators.run_all
uv run pytest
```

Os CSV são gerados em `data/raw/` (fora do Git, porque são reproduzíveis a partir da seed). O `pytest` valida a integridade e as imperfeições exatas.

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
uv run dbt build --select path:models/staging
```

A macro `generate_schema_name` garante que os modelos são criados nos datasets `staging`, `core` e `marts`, e não em `staging_staging`.

## Estrutura do repositório

```
EcoGeres_Analytics/
├── config/
│   ├── generation_config.yaml       # parâmetros de geração
│   └── reference/cidade_pais.csv    # referência cidade-país (seed para o core)
├── data/raw/                        # CSV gerados (ignorados pelo Git)
├── dbt/ecogeres/
│   ├── dbt_project.yml
│   ├── macros/generate_schema_name.sql
│   ├── models/staging/              # 9 modelos, _sources.yml e _stg_models.yml
│   └── tests/                       # 6 testes singulares
├── docs/
│   ├── controlo_imperfeicoes.csv
│   └── dicionario_dados.md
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

- [ ] Core: integração das entidades, regras de negócio e localidade canónica a partir do seed `cidade_pais`
- [ ] Marts: modelo em estrela (factos de reservas e avaliações, dimensões de cliente, oferta, operador, prática e calendário)
- [ ] Documentação dbt (`dbt docs`) e lineage
- [ ] Modelo semântico e dashboards em Power BI
