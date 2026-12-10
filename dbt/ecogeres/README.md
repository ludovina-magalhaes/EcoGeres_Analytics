# Projeto dbt: EcoGerês Analytics

Transformações do EcoGerês Analytics em dbt Core sobre BigQuery, da camada staging aos marts.

Este README explica **como usar** o projeto dbt. A visão geral está no [README principal](../../README.md), e as razões de cada decisão de modelação estão em [`docs/decisoes_core.md`](../../docs/decisoes_core.md) e [`docs/decisoes_marts.md`](../../docs/decisoes_marts.md).

## Configuração

O dbt Core 1.12 e o adaptador `dbt-bigquery` são instalados pelo `uv sync` na raiz do repositório. O `profiles.yml` fica fora do repositório, em `~/.dbt-ecogeres`, e usa autenticação `oauth`, sem chaves de serviço:

```yaml
ecogeres:
  target: dev
  outputs:
    dev:
      type: bigquery
      method: oauth
      project: <id-do-projeto-gcp>
      dataset: staging
      location: EU
      threads: 4
```

Antes de cada sessão:

```bash
gcloud auth application-default login   # só na primeira vez, ou quando a sessão expira
export DBT_PROFILES_DIR=~/.dbt-ecogeres
cd dbt/ecogeres
uv run dbt debug
```

## Camadas

| Pasta | Prefixo | Materialização | Dataset | Modelos | Lê de |
| --- | --- | --- | --- | ---: | --- |
| `models/staging` | `stg_` | view | `staging` | 9 | sources (`raw`) |
| `models/intermediate` | `int_` | view | `intermediate` | 1 | staging |
| `models/core` | `dim_`, `fct_`, `bridge_` | table | `core` | 8 | staging, intermediate e seed |
| `models/marts` | `mart_` | table | `marts` | 3 | core |

A materialização e o dataset de cada camada são definidos por pasta no `dbt_project.yml`. A macro `macros/generate_schema_name.sql` usa o `+schema` de cada pasta tal como está, para que os modelos fiquem em `core` e não em `staging_core`.

Cada camada só lê as camadas anteriores. O seed `cidade_pais` vem de `config/reference/` (definido em `seed-paths`) e é carregado no dataset `raw`.

## Variáveis de negócio

As constantes de negócio estão em `vars` no `dbt_project.yml`, e não espalhadas pelo SQL:

| Variável | Valor | Uso |
| --- | --- | --- |
| `comissao_plataforma` | `0.15` | Receita estimada = valor das reservas concluídas × comissão |
| `data_corte` | `2025-11-30` | Data de corte da análise, aplicada à data da experiência |
| `data_inicio` | `2023-01-01` | Início da `dim_datas` |
| `data_fim` | `2025-12-31` | Fim da `dim_datas` |
| `min_avaliacoes_ranking` | `5` | Mínimo de avaliações para uma oferta entrar nos rankings |

Para testar outro valor sem alterar o ficheiro:

```bash
uv run dbt build --select mart_ofertas --vars '{min_avaliacoes_ranking: 3}'
```

## Comandos úteis

```bash
uv run dbt build                                    # tudo: seed, 21 modelos e 158 testes (180 nós)
uv run dbt build --select path:models/marts         # só uma camada
uv run dbt build --select int_avaliacoes_reservas+  # um modelo e tudo o que depende dele
uv run dbt build --select +mart_ofertas             # um modelo e tudo aquilo de que depende
uv run dbt test --select mart_praticas              # só os testes de um modelo
uv run dbt show --select mart_ofertas --limit 10    # pré-visualizar o resultado de um modelo
uv run dbt docs generate && uv run dbt docs serve   # documentação e lineage no browser
```

O `+` depois do nome seleciona os modelos que dependem dele (a jusante), e antes do nome seleciona os modelos de que ele depende (a montante). O `dbt build` corre cada modelo e os respetivos testes pela ordem do grafo: se um teste falhar, os modelos que dependem dele ficam em `SKIP`.

## Testes

| Camada | Genéricos | Singulares | Total |
| --- | ---: | ---: | ---: |
| staging | 63 | 6 | 69 |
| intermediate | 7 | 1 | 8 |
| core | 53 | 4 | 57 |
| marts | 21 | 3 | 24 |
| **Total** | **144** | **14** | **158** |

- Os testes genéricos (`unique`, `not_null`, `accepted_values` e `relationships`) estão no ficheiro YAML de cada pasta (`_stg_models.yml`, `_int_models.yml`, `_core_models.yml` e `_marts_models.yml`).
- Os testes singulares estão em `tests/` e chamam-se `assert_<modelo>_<regra>.sql`. Cada um devolve as linhas que violam a regra: zero linhas significa sucesso.
- Cada mart tem um teste singular de reconciliação com o core (totais iguais, nenhuma linha perdida ou duplicada).

## Convenções

- **Um YAML por pasta**, com prefixo `_`, para aparecer no topo da pasta.
- **Estrutura dos modelos:** CTEs que importam as fontes, CTEs de transformação e um `select` final. Do intermediate em diante, as colunas de entrada e de saída são listadas explicitamente.
- **Agregar antes de juntar**, para evitar fan-out quando se cruzam tabelas com grains diferentes.
- **Dinheiro em `NUMERIC`**, sem arredondamentos no SQL. O arredondamento faz-se só na apresentação.
- **Zero nas contagens, NULL nas médias e nas datas** quando não há dados: uma oferta sem avaliações tem 0 avaliações, mas não tem nota 0.
- **Nomes em português**, em `snake_case` e sem acentos.
