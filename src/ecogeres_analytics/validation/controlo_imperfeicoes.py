"""Mede as imperfeições realmente presentes nos CSV e regista-as em docs/."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "docs" / "controlo_imperfeicoes.csv"
PHONE_OK = r"^\+351 \d{3} \d{3} \d{3}$"


def _linha(tabela, coluna, tipo, ids, total):
    ids = sorted(int(i) for i in ids)
    return {
        "tabela": tabela,
        "coluna": coluna,
        "tipo_imperfeicao": tipo,
        "n_registos": len(ids),
        "percentagem": round(100 * len(ids) / total, 2),
        "ids_afetados": ";".join(map(str, ids)),
    }


def main() -> None:
    cli = pd.read_csv(RAW / "clientes.csv", encoding="utf-8")
    ope = pd.read_csv(RAW / "operadores.csv", encoding="utf-8")
    ava = pd.read_csv(RAW / "avaliacoes.csv", encoding="utf-8")

    linhas = [
        _linha("clientes", "genero", "valor nulo",
               cli.loc[cli.genero.isna(), "id_cliente"], len(cli)),
        _linha("clientes", "localidade", "texto em maiúsculas",
               cli.loc[cli.localidade.str.isupper().fillna(False), "id_cliente"], len(cli)),
        _linha("operadores", "telefone", "formato diferente do padrão",
               ope.loc[~ope.telefone.astype(str).str.match(PHONE_OK), "id_operador"], len(ope)),
        _linha("avaliacoes", "comentario", "valor nulo",
               ava.loc[ava.comentario.isna(), "id_avaliacao"], len(ava)),
    ]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(linhas)
    df.to_csv(OUT, index=False, encoding="utf-8")
    print(df.drop(columns="ids_afetados").to_string(index=False))
    print(f"Ficheiro de controlo: {OUT}")


if __name__ == "__main__":
    main()
