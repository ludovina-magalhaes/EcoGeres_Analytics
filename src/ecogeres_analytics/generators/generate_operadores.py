import numpy as np
import pandas as pd
from faker import Faker

from ecogeres_analytics.utils.config_loader import (
    load_config,
    PROJECT_ROOT,
)


def generate_operadores() -> None:
    """Generate synthetic tourism operator data."""

    config = load_config()

    seed = config["project"]["seed"]
    total_operadores = config["volumes"]["operadores"]

    operator_config = config["operadores"]

    # Reproducibility
    fake = Faker("pt_PT")
    fake.seed_instance(seed)

    rng = np.random.default_rng(seed)

    # Geographic distribution
    municipalities = operator_config["municipalities"]

    localidades = [
        item["name"]
        for item in municipalities
    ]

    counts = [
        item["count"]
        for item in municipalities
    ]

    if sum(counts) != total_operadores:
        raise ValueError(
            "Municipality counts do not match "
            "the configured operator volume"
        )

    operator_locations = np.repeat(
        localidades,
        counts,
    )

    rng.shuffle(operator_locations)

    # Commercial name components
    prefixes = [
        "Eco",
        "Natureza",
        "Montanha",
        "Trilhos",
        "Serra",
        "Vale",
        "Horizonte",
        "Refúgio",
        "Bosque",
        "Raízes",
        "Terras",
        "Aventura",
    ]

    suffixes = [
        "Experiências",
        "Turismo",
        "Aventuras",
        "Descobertas",
        "Roteiros",
        "Natureza",
        "Viagens",
        "Lazer",
        "Exploração",
        "Turismo Rural",
    ]

    variation_count = round(
        total_operadores * operator_config["phone_format_variation_rate"]
    )
    phone_variation_ids = {
        int(i)
        for i in rng.choice(
            np.arange(1, total_operadores + 1),
            size=variation_count,
            replace=False,
        )
    }

    operadores = []

    for id_operador in range(1, total_operadores + 1):

        localidade = operator_locations[id_operador - 1]

        # Synthetic commercial name
        prefix = fake.random_element(prefixes)
        suffix = fake.random_element(suffixes)

        nome_comercial = (
            f"{prefix} {suffix} "
            f"EG{id_operador:03d}"
        )

        # Synthetic fiscal identifier
        nipc = f"000{id_operador:06d}"

        # Synthetic non-dialable phone number
        phone_digits = f"000{id_operador:06d}"

        telefone = (
            f"+351 {phone_digits[:3]} "
            f"{phone_digits[3:6]} "
            f"{phone_digits[6:]}"
        )

        # Introduce phone format variations
        if id_operador in phone_variation_ids:
            telefone = f"+351{phone_digits}"

        # Unique fictional email
        email = (
            f"operador{id_operador:03d}@example.com"
        )

        operadores.append(
            {
                "id_operador": id_operador,
                "nome_comercial": nome_comercial,
                "nipc": nipc,
                "telefone": telefone,
                "email": email,
                "localidade": localidade,
            }
        )

    # Create DataFrame
    df = pd.DataFrame(operadores)

    # Output configuration
    output_directory = (
        PROJECT_ROOT
        / config["project"]["output_directory"]
    )

    output_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path = output_directory / "operadores.csv"

    # Export CSV
    df.to_csv(
        output_path,
        index=False,
        encoding=config["project"]["encoding"],
    )

    print("CSV generated successfully")
    print(f"File: {output_path}")
    print(f"Total records: {len(df)}")
    print(f"Total columns: {len(df.columns)}")

    print("\nGeographic distribution:")
    print(df["localidade"].value_counts().to_string())


if __name__ == "__main__":
    generate_operadores()
