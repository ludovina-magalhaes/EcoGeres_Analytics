# ==================================================
# Project: EcoGeres Analytics Platform
# Module: generate_alojamentos
# Description: Generate synthetic accommodation details
# Grain: One row per accommodation offer
# ==================================================

import numpy as np
import pandas as pd

from ecogeres_analytics.utils.config_loader import (
    load_config,
    PROJECT_ROOT,
)


def generate_alojamentos() -> None:
    """Generate synthetic accommodation data."""

    config = load_config()

    seed = config["project"]["seed"]

    total_alojamentos = config["volumes"]["alojamentos"]

    accommodation_config = config["alojamentos"]

    rng = np.random.default_rng(seed)

    # --------------------------------------------------
    # Output directory
    # --------------------------------------------------

    output_directory = (
        PROJECT_ROOT
        / config["project"]["output_directory"]
    )

    # --------------------------------------------------
    # Read offers dataset
    # --------------------------------------------------

    ofertas_path = output_directory / "ofertas.csv"

    if not ofertas_path.is_file():
        raise FileNotFoundError(
            f"Offers dataset not found: {ofertas_path}"
        )

    df_ofertas = pd.read_csv(
        ofertas_path,
        encoding=config["project"]["encoding"],
    )

    # --------------------------------------------------
    # Filter accommodation offers
    # --------------------------------------------------

    df_alojamentos = df_ofertas.loc[
        df_ofertas["tipo_oferta"] == "alojamento"
    ].copy()

    if len(df_alojamentos) != total_alojamentos:
        raise ValueError("Invalid accommodation volume")

    # --------------------------------------------------
    # Extract accommodation categories
    # --------------------------------------------------

    df_alojamentos["category"] = (
        df_alojamentos["titulo"]
        .str.split(" - ", n=1)
        .str[0]
    )

    categories = accommodation_config["categories"]

    # --------------------------------------------------
    # Generate accommodation details
    # --------------------------------------------------

    alojamentos = []

    for row in df_alojamentos.itertuples(index=False):

        id_oferta = int(row.id_oferta)

        category = row.category

        rules = categories[category]

        # Generate maximum accommodation capacity

        capacidade = int(
            rng.integers(
                rules["min_capacity"],
                rules["max_capacity"] + 1,
            )
        )

        # Generate breakfast availability

        inclui_pequeno_almoco = bool(
            rng.random()
            < rules["breakfast_probability"]
        )

        alojamentos.append({
            "id_oferta": id_oferta,
            "tipo_acomodacao": category,
            "capacidade": capacidade,
            "inclui_pequeno_almoco": inclui_pequeno_almoco,
        })

    # --------------------------------------------------
    # Create DataFrame
    # --------------------------------------------------

    df = pd.DataFrame(alojamentos)

    df = df.sort_values("id_oferta")

    # --------------------------------------------------
    # Export CSV
    # --------------------------------------------------

    output_path = (
        output_directory / "alojamentos.csv"
    )

    df.to_csv(
        output_path,
        index=False,
        encoding=config["project"]["encoding"],
    )

    # --------------------------------------------------
    # Execution summary
    # --------------------------------------------------

    print("CSV generated successfully")
    print(f"File: {output_path}")
    print(f"Total records: {len(df)}")
    print(f"Total columns: {len(df.columns)}")

    print("\nAccommodation type distribution:")
    print(
        df["tipo_acomodacao"]
        .value_counts()
        .to_string()
    )

    print("\nCapacity statistics:")
    print(
        df["capacidade"]
        .describe()
        .to_string()
    )

    print("\nBreakfast availability:")
    print(
        df["inclui_pequeno_almoco"]
        .value_counts()
        .to_string()
    )

    print("\nBreakfast availability by category (%):")
    print(
        df.groupby("tipo_acomodacao")[
            "inclui_pequeno_almoco"
        ]
        .mean()
        .mul(100)
        .round(2)
        .to_string()
    )


if __name__ == "__main__":
    generate_alojamentos()