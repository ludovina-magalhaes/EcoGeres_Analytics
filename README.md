# EcoGerês Analytics

Projeto de portefólio de Analytics Engineering: marketplace fictício de turismo
sustentável na Peneda-Gerês (Terras de Bouro, Montalegre, Ponte da Barca,
Arcos de Valdevez, Melgaço).

**Dados:** 100% sintéticos, gerados por código (Python, Faker, numpy, seed 42).
O modelo conceptual (9 tabelas, 43 colunas) é inspirado num case de formação;
os dados são gerados de raiz e não derivam dele.

## Reproduzir
```bash
uv sync
uv run python -m ecogeres_analytics.generators.run_all
uv run pytest
```

## Estrutura
- `config/generation_config.yaml` — parâmetros de geração
- `config/reference/cidade_pais.csv` — seed cidade-país (para o dbt)
- `src/ecogeres_analytics/generators/` — um gerador por tabela
- `src/ecogeres_analytics/validation/` — registo das imperfeições
- `tests/` — testes de integridade e qualidade dos dados
- `docs/` — dicionário de dados e registo de imperfeições

## Pipeline previsto
CSV → BigQuery (raw, staging, core, marts) → dbt Core → Power BI.
Estado atual: geração e validação dos dados concluídas.
