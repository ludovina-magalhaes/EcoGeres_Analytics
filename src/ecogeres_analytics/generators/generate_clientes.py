from datetime import date

import numpy as np
import pandas as pd
from faker import Faker

from ecogeres_analytics.utils.config_loader import (
    load_config,
    PROJECT_ROOT,
)


def generate_clientes() -> None:
    """Generate synthetic customer data."""

    config = load_config()

    seed = config["project"]["seed"]
    total_clientes = config["volumes"]["clientes"]

    customer_config = config["clientes"]

    snapshot_date = date.fromisoformat(
        config["period"]["snapshot_date"]
    )

    # Reproducibility
    Faker.seed(seed)
    rng = np.random.default_rng(seed)

    # Country configuration
    countries = customer_config["countries"]

    country_names = [
        item["country"] for item in countries
    ]

    country_weights = [
        item["weight"] for item in countries
    ]

    # Calculate exact customer counts per country
    expected_counts = (
        np.array(country_weights) * total_clientes
    )

    country_counts = np.floor(
        expected_counts
    ).astype(int)

    remaining = total_clientes - country_counts.sum()

    remainder_order = np.argsort(
        -(expected_counts - country_counts)
    )

    country_counts[remainder_order[:remaining]] += 1

    # Create country population
    customer_countries = np.repeat(
        country_names,
        country_counts,
    )

    rng.shuffle(customer_countries)

    # Create one Faker instance per country
    faker_instances = {
        item["country"]: Faker(item["locale"])
        for item in countries
    }

    # Age configuration
    age_groups = customer_config["age_groups"]

    age_weights = [
        item["weight"] for item in age_groups
    ]

    # Gender configuration
    gender_config = customer_config["gender"]

    gender_values = [
        "feminino",
        "masculino",
        None,
    ]

    gender_weights = [
        gender_config["feminino"],
        gender_config["masculino"],
        gender_config["null_rate"],
    ]

    # Exact counts (not probabilities) so the control log is exact
    n_fem = round(total_clientes * gender_config["feminino"])
    n_masc = round(total_clientes * gender_config["masculino"])
    n_null = total_clientes - n_fem - n_masc
    genero_list = (
        ["feminino"] * n_fem + ["masculino"] * n_masc + [None] * n_null
    )
    rng.shuffle(genero_list)

    # Exact number of customers whose city is written in UPPERCASE
    variation_rate = customer_config.get(
        "localidade_format_variation_rate", 0.02
    )
    localidade_variation_ids = {
        int(i)
        for i in rng.choice(
            np.arange(1, total_clientes + 1),
            size=round(total_clientes * variation_rate),
            replace=False,
        )
    }

    # city -> country mapping, exported as a dbt seed
    city_country = {}

    clientes = []

    for id_cliente in range(1, total_clientes + 1):

        country = customer_countries[id_cliente - 1]

        fake = faker_instances[country]

        # Gender (pre-assigned, exact counts)
        genero = genero_list[id_cliente - 1]

        # Generate customer name
        if genero == "feminino":
            nome = fake.name_female()

        elif genero == "masculino":
            nome = fake.name_male()

        else:
            nome = fake.name()

        # Select age group
        age_group_index = rng.choice(
            len(age_groups),
            p=age_weights,
        )

        age_group = age_groups[age_group_index]

        idade = int(
            rng.integers(
                age_group["min_age"],
                age_group["max_age"] + 1,
            )
        )

        # Generate birth date relative to snapshot
        birth_end = (
            pd.Timestamp(snapshot_date)
            - pd.DateOffset(years=idade)
        ).date()

        birth_start = (
            pd.Timestamp(snapshot_date)
            - pd.DateOffset(years=idade + 1)
            + pd.Timedelta(days=1)
        ).date()

        data_nascimento = fake.date_between_dates(
            date_start=birth_start,
            date_end=birth_end,
        )

        # Generate unique fictional email
        email = f"cliente{id_cliente:05d}@example.com"

        # Place of residence; a city belongs to one country only
        localidade = fake.city()
        for _ in range(50):
            if city_country.setdefault(localidade, country) == country:
                break
            localidade = fake.city()
        else:
            raise ValueError("Could not find a city unique to a country")

        if id_cliente in localidade_variation_ids:
            localidade = localidade.upper()

        clientes.append(
            {
                "id_cliente": id_cliente,
                "nome": nome,
                "email": email,
                "data_nascimento": data_nascimento,
                "genero": genero,
                "localidade": localidade,
            }
        )

    # Create DataFrame
    df = pd.DataFrame(clientes)

    # Output configuration
    output_directory = (
        PROJECT_ROOT
        / config["project"]["output_directory"]
    )

    output_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path = output_directory / "clientes.csv"

    # Export CSV
    df.to_csv(
        output_path,
        index=False,
        encoding=config["project"]["encoding"],
    )

    seed_dir = PROJECT_ROOT / "config" / "reference"
    seed_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        sorted(city_country.items()), columns=["cidade", "pais"]
    ).to_csv(
        seed_dir / "cidade_pais.csv",
        index=False,
        encoding=config["project"]["encoding"],
    )
    print(f"Seed written: {seed_dir / 'cidade_pais.csv'}")

    print("CSV generated successfully")
    print(f"File: {output_path}")
    print(f"Total records: {len(df)}")
    print(f"Total columns: {len(df.columns)}")

    print("\nCountry generation distribution:")

    for country, count in zip(
        country_names,
        country_counts,
    ):
        print(f"{country}: {count}")


if __name__ == "__main__":
    generate_clientes()