# ==================================================
# Project: EcoGeres Analytics Platform
# Module: generate_avaliacoes
# Description: Generate synthetic customer reviews
# Grain: One row per customer review
# ==================================================

from datetime import date, timedelta

import numpy as np
import pandas as pd

from ecogeres_analytics.utils.config_loader import (
    load_config,
    PROJECT_ROOT,
)


# --------------------------------------------------
# Portuguese review comment catalogue
# --------------------------------------------------

COMMENTS = {

    5: [
        "Experiência fantástica. Recomendo vivamente.",
        "Excelente experiência do início ao fim.",
        "Uma experiência inesquecível no Gerês.",
        "Equipa muito profissional e simpática.",
        "Superou todas as nossas expectativas.",
        "Adorámos a experiência. Voltaremos certamente.",
        "Excelente organização e atenção ao cliente.",
        "Uma experiência que recomendamos a todos.",
    ],

    4: [
        "Gostámos muito da experiência.",
        "Muito boa relação qualidade-preço.",
        "Uma experiência bastante agradável.",
        "Equipa simpática e disponível.",
        "Tudo correu bastante bem.",
        "Boa organização e atendimento.",
        "Recomendamos esta experiência.",
        "Uma experiência positiva no Gerês.",
    ],

    3: [
        "A experiência foi razoável.",
        "Correspondeu parcialmente às expectativas.",
        "Alguns aspetos poderiam ser melhorados.",
        "Experiência satisfatória, mas sem destaque.",
        "A relação qualidade-preço poderia ser melhor.",
        "No geral, foi uma experiência aceitável.",
        "Esperávamos um pouco mais.",
        "O serviço cumpriu o essencial.",
    ],

    2: [
        "A organização poderia ter sido melhor.",
        "A experiência ficou aquém das expectativas.",
        "O atendimento poderia melhorar.",
        "Esperávamos uma experiência diferente.",
        "A relação qualidade-preço não foi satisfatória.",
        "Existem vários aspetos a melhorar.",
        "A comunicação poderia ter sido mais clara.",
        "Não correspondeu ao que esperávamos.",
    ],

    1: [
        "Experiência muito abaixo das expectativas.",
        "Não ficámos satisfeitos com o serviço.",
        "A experiência não correspondeu ao anunciado.",
        "Organização bastante insatisfatória.",
        "Não recomendamos esta experiência.",
        "O serviço ficou muito aquém do esperado.",
        "Uma experiência dececionante.",
        "Não voltaria a reservar esta oferta.",
    ],
}


def generate_avaliacoes() -> None:
    """Generate synthetic customer reviews."""

    config = load_config()

    seed = config["project"]["seed"]

    encoding = config["project"]["encoding"]

    rng = np.random.default_rng(seed)

    total_avaliacoes = config["volumes"]["avaliacoes"]

    rules = config["avaliacoes"]

    snapshot_date = date.fromisoformat(
        config["period"]["snapshot_date"]
    )

    output_directory = (
        PROJECT_ROOT
        / config["project"]["output_directory"]
    )

    # --------------------------------------------------
    # Read bookings dataset
    # --------------------------------------------------

    reservas_path = (
        output_directory / "reservas.csv"
    )

    if not reservas_path.is_file():
        raise FileNotFoundError(
            f"Bookings dataset not found: {reservas_path}"
        )

    df_reservas = pd.read_csv(
        reservas_path,
        encoding=encoding,
        parse_dates=["data_experiencia"],
    )

    # --------------------------------------------------
    # Configure review delay
    # --------------------------------------------------

    min_delay = rules["review_delay"]["min_days"]

    max_delay = rules["review_delay"]["max_days"]

    if not 1 <= min_delay <= max_delay:
        raise ValueError("Invalid review delay")

    latest_eligible_experience = (
        snapshot_date
        - timedelta(days=min_delay)
    )

    # --------------------------------------------------
    # Select eligible completed bookings
    # --------------------------------------------------

    df_eligible = df_reservas.loc[
        (df_reservas["estado"] == "concluida")
        &
        (
            df_reservas["data_experiencia"].dt.date
            <= latest_eligible_experience
        )
    ].copy()

    if len(df_eligible) < total_avaliacoes:
        raise ValueError(
            "Not enough eligible completed bookings"
        )

    # --------------------------------------------------
    # Select bookings without replacement
    # --------------------------------------------------

    selected_indices = rng.choice(
        df_eligible.index.to_numpy(),
        size=total_avaliacoes,
        replace=False,
    )

    df_selected = (
        df_eligible
        .loc[selected_indices]
        .reset_index(drop=True)
    )

    # --------------------------------------------------
    # Configure rating distribution
    # --------------------------------------------------

    rating_distribution = (
        rules["rating_distribution"]
    )

    ratings = []

    for rating, count in rating_distribution.items():

        rating = int(rating)

        if not 1 <= rating <= 5:
            raise ValueError("Invalid rating")

        ratings.extend(
            [rating] * int(count)
        )

    if len(ratings) != total_avaliacoes:
        raise ValueError(
            "Rating distribution does not match review volume"
        )

    rng.shuffle(ratings)

    # --------------------------------------------------
    # Configure missing comments
    # --------------------------------------------------

    comment_null_rate = (
        rules["comment_null_rate"]
    )

    if not 0 <= comment_null_rate <= 1:
        raise ValueError("Invalid comment null rate")

    null_comment_count = int(
        round(
            total_avaliacoes
            * comment_null_rate
        )
    )

    null_comment_indices = set(
        rng.choice(
            total_avaliacoes,
            size=null_comment_count,
            replace=False,
        ).tolist()
    )

    # --------------------------------------------------
    # Generate reviews
    # --------------------------------------------------

    avaliacoes = []

    for index, row in enumerate(
        df_selected.itertuples(index=False)
    ):

        id_cliente = int(row.id_cliente)

        id_oferta = int(row.id_oferta)

        nota = int(ratings[index])

        experience_date = (
            row.data_experiencia.date()
        )

        # Restrict review date to snapshot date

        available_days = (
            snapshot_date - experience_date
        ).days

        allowed_max_delay = min(
            max_delay,
            available_days,
        )

        delay = int(
            rng.integers(
                min_delay,
                allowed_max_delay + 1,
            )
        )

        data_avaliacao = (
            experience_date
            + timedelta(days=delay)
        )

        # Generate comment according to rating

        if index in null_comment_indices:

            comentario = None

        else:

            comentario = str(
                rng.choice(COMMENTS[nota])
            )

        avaliacoes.append({
            "id_cliente": id_cliente,
            "id_oferta": id_oferta,
            "nota": nota,
            "comentario": comentario,
            "data_avaliacao": data_avaliacao,
        })

    # --------------------------------------------------
    # Create DataFrame
    # --------------------------------------------------

    df = pd.DataFrame(avaliacoes)

    df = (
        df.sort_values(
            "data_avaliacao",
            kind="stable",
        )
        .reset_index(drop=True)
    )

    # --------------------------------------------------
    # Generate primary keys
    # --------------------------------------------------

    df.insert(
        0,
        "id_avaliacao",
        np.arange(1, len(df) + 1),
    )

    # --------------------------------------------------
    # Preserve original relational schema
    # --------------------------------------------------

    df = df[
        [
            "id_avaliacao",
            "id_cliente",
            "id_oferta",
            "nota",
            "comentario",
            "data_avaliacao",
        ]
    ]

    # --------------------------------------------------
    # Export CSV
    # --------------------------------------------------

    output_path = (
        output_directory / "avaliacoes.csv"
    )

    df.to_csv(
        output_path,
        index=False,
        encoding=encoding,
    )

    # --------------------------------------------------
    # Execution summary
    # --------------------------------------------------

    print("CSV generated successfully")
    print(f"File: {output_path}")
    print(f"Total records: {len(df)}")
    print(f"Total columns: {len(df.columns)}")

    print("\nRating distribution:")

    print(
        df["nota"]
        .value_counts()
        .sort_index()
        .to_string()
    )

    print(
        f"\nAverage rating: "
        f"{df['nota'].mean():.2f}"
    )

    print("\nComment availability:")

    print(
        f"Reviews with comments: "
        f"{df['comentario'].notna().sum()}"
    )

    print(
        f"Reviews without comments: "
        f"{df['comentario'].isna().sum()}"
    )

    print(
        f"Null comment rate: "
        f"{df['comentario'].isna().mean():.2%}"
    )

    completed_bookings = (
        df_reservas["estado"] == "concluida"
    ).sum()

    review_rate = (
        len(df) / completed_bookings
    )

    print(
        f"\nReview rate: {review_rate:.2%}"
    )

    print("\nReview date range:")

    print(
        f"First review: "
        f"{df['data_avaliacao'].min()}"
    )

    print(
        f"Last review: "
        f"{df['data_avaliacao'].max()}"
    )


if __name__ == "__main__":
    generate_avaliacoes()