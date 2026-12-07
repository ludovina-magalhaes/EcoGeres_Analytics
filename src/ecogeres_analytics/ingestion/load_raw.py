"""Carrega os CSV de data/raw para o dataset raw do BigQuery.

Decisões:
- Tudo STRING: o raw guarda o que chegou; a tipagem é feita no staging (dbt).
- WRITE_TRUNCATE: cada carga substitui a tabela (idempotente).
- Esquema explícito, lido do cabeçalho do CSV (sem autodetect).
- Validação final: linhas no BigQuery == linhas no CSV.
"""
import csv
from pathlib import Path

from google.cloud import bigquery

PROJECT = "ecogeres-analytics"
LOCATION = "EU"
DATASET = "raw"
ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / "data" / "raw"

TABELAS = [
    "praticas_sustentaveis", "operadores", "clientes", "ofertas",
    "atividades", "alojamentos", "oferta_pratica", "reservas", "avaliacoes",
]


def main() -> None:
    client = bigquery.Client(project=PROJECT, location=LOCATION)
    dataset = bigquery.Dataset(f"{PROJECT}.{DATASET}")
    dataset.location = LOCATION
    client.create_dataset(dataset, exists_ok=True)

    for nome in TABELAS:
        caminho = RAW / f"{nome}.csv"
        with caminho.open(encoding="utf-8", newline="") as f:
            leitor = csv.reader(f)
            colunas = next(leitor)
            linhas_csv = sum(1 for _ in leitor)

        config = bigquery.LoadJobConfig(
            source_format=bigquery.SourceFormat.CSV,
            skip_leading_rows=1,
            schema=[bigquery.SchemaField(c, "STRING") for c in colunas],
            write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
            allow_quoted_newlines=True,
        )
        destino = f"{PROJECT}.{DATASET}.{nome}"
        with caminho.open("rb") as f:
            client.load_table_from_file(f, destino, job_config=config).result()

        linhas_bq = client.get_table(destino).num_rows
        estado = "OK" if linhas_bq == linhas_csv else "DIFERENTE"
        print(f"{nome}: csv={linhas_csv} bq={linhas_bq} {estado}")
        if estado != "OK":
            raise SystemExit(f"Contagem diferente em {nome}")

    print("Carga raw concluída.")


if __name__ == "__main__":
    main()
