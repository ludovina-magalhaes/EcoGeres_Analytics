# ==================================================
# Project: EcoGeres Analytics Platform
# Module: generate_ofertas
# Description: Generate synthetic tourism offers
# Grain: One row per tourism offer
# ==================================================

import numpy as np
import pandas as pd

from ecogeres_analytics.utils.config_loader import (
    load_config,
    PROJECT_ROOT,
)


def generate_ofertas() -> None:
    """Generate synthetic tourism offer data."""

    config = load_config()

    seed = config["project"]["seed"]

    total_ofertas = config["volumes"]["ofertas"]

    total_atividades = config["volumes"]["atividades"]

    total_alojamentos = config["volumes"]["alojamentos"]

    offer_config = config["ofertas"]

    rng = np.random.default_rng(seed)

    # --------------------------------------------------
    # Output directory
    # --------------------------------------------------

    output_directory = (
        PROJECT_ROOT
        / config["project"]["output_directory"]
    )

    output_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    # --------------------------------------------------
    # Read operators dataset
    # --------------------------------------------------

    operadores_path = (
        output_directory / "operadores.csv"
    )

    if not operadores_path.is_file():
        raise FileNotFoundError(
            f"Operators dataset not found: {operadores_path}"
        )

    df_operadores = pd.read_csv(
        operadores_path,
        encoding=config["project"]["encoding"],
    )

    operator_ids = (
        df_operadores["id_operador"].to_numpy()
    )

    operator_locations = (
        df_operadores
        .set_index("id_operador")["localidade"]
        .to_dict()
    )

    # --------------------------------------------------
    # Offer catalog
    # --------------------------------------------------

    catalog = []

    for item in offer_config["activities"]:

        for _ in range(item["count"]):

            catalog.append({
                "tipo_oferta": "atividade",
                "category": item["category"],
                "min_price": item["min_price"],
                "max_price": item["max_price"],
            })

    for item in offer_config["accommodations"]:

        for _ in range(item["count"]):

            catalog.append({
                "tipo_oferta": "alojamento",
                "category": item["category"],
                "min_price": item["min_price"],
                "max_price": item["max_price"],
            })

    # --------------------------------------------------
    # Check configured volumes
    # --------------------------------------------------

    if len(catalog) != total_ofertas:
        raise ValueError(
            "Offer catalog does not match configured volume"
        )

    activity_count = sum(
        item["tipo_oferta"] == "atividade"
        for item in catalog
    )

    accommodation_count = sum(
        item["tipo_oferta"] == "alojamento"
        for item in catalog
    )

    if activity_count != total_atividades:
        raise ValueError("Invalid activity volume")

    if accommodation_count != total_alojamentos:
        raise ValueError("Invalid accommodation volume")

    # Randomize offer order
    rng.shuffle(catalog)

    # --------------------------------------------------
    # Assign operators
    # --------------------------------------------------

    if len(operator_ids) == 0:
        raise ValueError("No operators available")

    if len(operator_ids) > total_ofertas:
        raise ValueError(
            "Not enough offers for all operators"
        )

    # Guarantee at least one offer per operator
    assigned_operators = np.concatenate([
        operator_ids,
        rng.choice(
            operator_ids,
            size=total_ofertas - len(operator_ids),
            replace=True,
        ),
    ])

    rng.shuffle(assigned_operators)

    # --------------------------------------------------
    # Generate offers
    # --------------------------------------------------

    ofertas = []

    for id_oferta, item in enumerate(
        catalog,
        start=1,
    ):

        id_operador = int(
            assigned_operators[id_oferta - 1]
        )

        localidade = operator_locations[id_operador]

        tipo_oferta = item["tipo_oferta"]

        category = item["category"]

        preco = round(
            float(
                rng.uniform(
                    item["min_price"],
                    item["max_price"],
                )
            ),
            2,
        )

        titulo = (
            f"{category} - {localidade} "
            f"EG{id_oferta:04d}"
        )

        if tipo_oferta == "atividade":

            descricao = (
                f"Experiência de {category.lower()} "
                f"disponibilizada por um operador "
                f"de {localidade}, na região do Gerês."
            )

        else:

            descricao = (
                f"Estadia em {category.lower()} "
                f"disponibilizada por um operador "
                f"de {localidade}, na região do Gerês."
            )

        ofertas.append({
            "id_oferta": id_oferta,
            "tipo_oferta": tipo_oferta,
            "titulo": titulo,
            "descricao": descricao,
            "preco": preco,
            "id_operador": id_operador,
        })

    # --------------------------------------------------
    # Create DataFrame
    # --------------------------------------------------

    df = pd.DataFrame(ofertas)

    # --------------------------------------------------
    # Export CSV
    # --------------------------------------------------

    output_path = (
        output_directory / "ofertas.csv"
    )

    df.to_csv(
        output_path,
        index=False,
        encoding=config["project"]["encoding"],
        float_format="%.2f",
    )

    # --------------------------------------------------
    # Execution summary
    # --------------------------------------------------

    print("CSV generated successfully")
    print(f"File: {output_path}")
    print(f"Total records: {len(df)}")
    print(f"Total columns: {len(df.columns)}")

    print("\nOffer type distribution:")
    print(
        df["tipo_oferta"]
        .value_counts()
        .to_string()
    )

    print(
        f"\nOperators represented: "
        f"{df['id_operador'].nunique()}"
    )


if __name__ == "__main__":
    generate_ofertas()