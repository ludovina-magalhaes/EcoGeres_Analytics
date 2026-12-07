# ==================================================
# Project: EcoGeres Analytics Platform
# Module: generate_oferta_pratica
# Description: Generate offer sustainability associations
# Grain: One row per offer-practice association
# ==================================================

import numpy as np
import pandas as pd

from ecogeres_analytics.utils.config_loader import (
    load_config,
    PROJECT_ROOT,
)


def generate_oferta_pratica() -> None:
    """Generate offer sustainability associations."""

    config = load_config()

    seed = config["project"]["seed"]

    total_associations = config["volumes"]["oferta_pratica"]

    association_config = config["oferta_pratica"]

    rng = np.random.default_rng(seed)

    # --------------------------------------------------
    # Output directory
    # --------------------------------------------------

    output_directory = (
        PROJECT_ROOT
        / config["project"]["output_directory"]
    )

    # --------------------------------------------------
    # Read source datasets
    # --------------------------------------------------

    df_ofertas = pd.read_csv(
        output_directory / "ofertas.csv",
        encoding=config["project"]["encoding"],
    )

    df_praticas = pd.read_csv(
        output_directory / "praticas_sustentaveis.csv",
        encoding=config["project"]["encoding"],
    )

    valid_practice_ids = set(
        df_praticas["id_pratica"].astype(int)
    )

    # --------------------------------------------------
    # Configure association distribution
    # --------------------------------------------------

    distribution = association_config["distribution"]

    practice_counts = []

    for number_practices, number_offers in distribution.items():

        practice_counts.extend(
            [int(number_practices)] * int(number_offers)
        )

    if len(practice_counts) != len(df_ofertas):
        raise ValueError(
            "Distribution does not match total offers"
        )

    if sum(practice_counts) != total_associations:
        raise ValueError(
            "Distribution does not match total associations"
        )

    # Randomize the number of practices per offer

    rng.shuffle(practice_counts)

    # --------------------------------------------------
    # Generate associations
    # --------------------------------------------------

    oferta_pratica = []

    eligible_practices = (
        association_config["eligible_practices"]
    )

    for row, number_practices in zip(
        df_ofertas.itertuples(index=False),
        practice_counts,
    ):

        id_oferta = int(row.id_oferta)

        tipo_oferta = row.tipo_oferta

        if number_practices == 0:
            continue

        # Get eligible practices for the offer type

        allowed_ids = sorted(
            set(eligible_practices[tipo_oferta])
        )

        if not set(allowed_ids).issubset(valid_practice_ids):
            raise ValueError(
                f"Invalid practice IDs for: {tipo_oferta}"
            )

        if number_practices > len(allowed_ids):
            raise ValueError(
                f"Not enough eligible practices "
                f"for offer: {id_oferta}"
            )

        # Select practices without replacement

        selected_practices = rng.choice(
            allowed_ids,
            size=number_practices,
            replace=False,
        )

        for id_pratica in selected_practices:

            oferta_pratica.append({
                "id_oferta": id_oferta,
                "id_pratica": int(id_pratica),
            })

    # --------------------------------------------------
    # Create DataFrame
    # --------------------------------------------------

    df = pd.DataFrame(oferta_pratica)

    df = df.sort_values([
        "id_oferta",
        "id_pratica",
    ])

    # --------------------------------------------------
    # Check configured adoption rate
    # --------------------------------------------------

    offers_with_practices = df["id_oferta"].nunique()

    adoption_rate = (
        offers_with_practices / len(df_ofertas)
    )

    expected_adoption_rate = (
        association_config["adoption_rate"]
    )

    if not np.isclose(
        adoption_rate,
        expected_adoption_rate,
    ):
        raise ValueError(
            "Adoption rate does not match configuration"
        )

    # --------------------------------------------------
    # Export CSV
    # --------------------------------------------------

    output_path = (
        output_directory / "oferta_pratica.csv"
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

    print("\nSustainability adoption:")

    print(
        f"Offers with practices: "
        f"{offers_with_practices}"
    )

    print(
        f"Offers without practices: "
        f"{len(df_ofertas) - offers_with_practices}"
    )

    print(f"Adoption rate: {adoption_rate:.2%}")

    print(
        f"Distinct practices represented: "
        f"{df['id_pratica'].nunique()}"
    )

    print("\nPractices per offer distribution:")

    practice_distribution = (
        df.groupby("id_oferta")
        .size()
        .reindex(
            df_ofertas["id_oferta"],
            fill_value=0,
        )
        .value_counts()
        .sort_index()
    )

    print(practice_distribution.to_string())


if __name__ == "__main__":
    generate_oferta_pratica()