# ==================================================
# Project: EcoGeres Analytics Platform
# Module: generate_atividades
# Description: Generate synthetic activity details
# Grain: One row per activity offer
# ==================================================

import numpy as np
import pandas as pd

from ecogeres_analytics.utils.config_loader import (
    load_config,
    PROJECT_ROOT,
)


def generate_atividades() -> None:
    """Generate synthetic activity data."""

    config = load_config()

    seed = config["project"]["seed"]

    total_atividades = config["volumes"]["atividades"]

    activity_config = config["atividades"]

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
    # Filter activity offers
    # --------------------------------------------------

    df_atividades = df_ofertas.loc[
        df_ofertas["tipo_oferta"] == "atividade"
    ].copy()

    if len(df_atividades) != total_atividades:
        raise ValueError("Invalid activity volume")

    # --------------------------------------------------
    # Extract activity categories
    # --------------------------------------------------

    df_atividades["category"] = (
        df_atividades["titulo"]
        .str.split(" - ", n=1)
        .str[0]
    )

    categories = activity_config["categories"]

    # --------------------------------------------------
    # Assign difficulty by category
    # --------------------------------------------------

    difficulty_by_offer = {}

    for category, group in df_atividades.groupby(
        "category"
    ):

        rules = categories[category]

        distribution = rules["difficulty_distribution"]

        difficulty_values = []

        for level, count in distribution.items():

            difficulty_values.extend(
                [level] * count
            )

        if len(difficulty_values) != len(group):

            raise ValueError(
                f"Invalid difficulty distribution "
                f"for category: {category}"
            )

        rng.shuffle(difficulty_values)

        for id_oferta, level in zip(
            group["id_oferta"],
            difficulty_values,
        ):

            difficulty_by_offer[int(id_oferta)] = level

    # --------------------------------------------------
    # Generate activity details
    # --------------------------------------------------

    atividades = []

    duration_step = activity_config["duration_step"]

    for row in df_atividades.itertuples(index=False):

        id_oferta = int(row.id_oferta)

        category = row.category

        rules = categories[category]

        # Generate duration in minutes

        duration_options = np.arange(
            rules["min_duration"],
            rules["max_duration"] + 1,
            duration_step,
        )

        duracao = int(
            rng.choice(duration_options)
        )

        # Generate maximum group size

        grupo_maximo = int(
            rng.integers(
                rules["min_group"],
                rules["max_group"] + 1,
            )
        )

        nivel_dificuldade = (
            difficulty_by_offer[id_oferta]
        )

        atividades.append({
            "id_oferta": id_oferta,
            "nivel_dificuldade": nivel_dificuldade,
            "duracao": duracao,
            "grupo_maximo": grupo_maximo,
        })

    # --------------------------------------------------
    # Create DataFrame
    # --------------------------------------------------

    df = pd.DataFrame(atividades)

    df = df.sort_values("id_oferta")

    # --------------------------------------------------
    # Check configured difficulty distribution
    # --------------------------------------------------

    actual_distribution = (
        df["nivel_dificuldade"]
        .value_counts()
        .to_dict()
    )

    expected_distribution = (
        activity_config["difficulty"]
    )

    if actual_distribution != expected_distribution:

        raise ValueError(
            "Difficulty distribution does not "
            "match configuration"
        )

    # --------------------------------------------------
    # Export CSV
    # --------------------------------------------------

    output_path = (
        output_directory / "atividades.csv"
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

    print("\nDifficulty distribution:")
    print(
        df["nivel_dificuldade"]
        .value_counts()
        .to_string()
    )

    print("\nDuration statistics:")
    print(
        df["duracao"]
        .describe()
        .to_string()
    )

    print("\nMaximum group size statistics:")
    print(
        df["grupo_maximo"]
        .describe()
        .to_string()
    )


if __name__ == "__main__":
    generate_atividades()