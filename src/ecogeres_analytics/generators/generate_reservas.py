# ==================================================
# Project: EcoGeres Analytics Platform
# Module: generate_reservas
# Description: Generate synthetic booking transactions
# Grain: One row per booking
# ==================================================

import calendar
from datetime import date, timedelta

import numpy as np
import pandas as pd

from ecogeres_analytics.utils.config_loader import (
    load_config,
    PROJECT_ROOT,
)


def generate_reservas() -> None:
    """Generate synthetic booking transactions."""

    config = load_config()

    seed = config["project"]["seed"]
    encoding = config["project"]["encoding"]

    rng = np.random.default_rng(seed)

    rules = config["reservas"]

    total_reservas = config["volumes"]["reservas"]

    start_date = date.fromisoformat(
        config["period"]["start_date"]
    )

    end_date = date.fromisoformat(
        config["period"]["end_date"]
    )

    snapshot_date = date.fromisoformat(
        config["period"]["snapshot_date"]
    )

    output_directory = (
        PROJECT_ROOT
        / config["project"]["output_directory"]
    )

    # --------------------------------------------------
    # Read source datasets
    # --------------------------------------------------

    df_clientes = pd.read_csv(
        output_directory / "clientes.csv",
        encoding=encoding,
        parse_dates=["data_nascimento"],
    )

    df_ofertas = pd.read_csv(
        output_directory / "ofertas.csv",
        encoding=encoding,
    )

    df_atividades = pd.read_csv(
        output_directory / "atividades.csv",
        encoding=encoding,
    )

    df_alojamentos = pd.read_csv(
        output_directory / "alojamentos.csv",
        encoding=encoding,
    )

    # --------------------------------------------------
    # Consolidate offer capacities
    # --------------------------------------------------

    activity_capacity = df_atividades[
        ["id_oferta", "grupo_maximo"]
    ].rename(
        columns={"grupo_maximo": "capacity"}
    )

    accommodation_capacity = df_alojamentos[
        ["id_oferta", "capacidade"]
    ].rename(
        columns={"capacidade": "capacity"}
    )

    df_capacity = pd.concat(
        [
            activity_capacity,
            accommodation_capacity,
        ],
        ignore_index=True,
    )

    df_offers = df_ofertas.merge(
        df_capacity,
        on="id_oferta",
        how="left",
        validate="one_to_one",
    )

    if df_offers["capacity"].isna().any():
        raise ValueError(
            "Offers without capacity detected"
        )

    # --------------------------------------------------
    # Configure annual and status volumes
    # --------------------------------------------------

    annual_distribution = {
        int(year): int(count)
        for year, count
        in rules["annual_distribution"].items()
    }

    status_distribution = (
        rules["status_distribution"]
    )

    if sum(annual_distribution.values()) != total_reservas:
        raise ValueError("Invalid annual distribution")

    if sum(status_distribution.values()) != total_reservas:
        raise ValueError("Invalid status distribution")

    confirmed_count = status_distribution["confirmada"]

    # --------------------------------------------------
    # Generate booking dates
    # --------------------------------------------------

    monthly_weights = rules["monthly_weights"]

    lead_time_rules = rules["booking_lead_time"]

    lead_days = []
    lead_weights = []

    for item in lead_time_rules:

        days = list(range(
            item["min_days"],
            item["max_days"] + 1,
        ))

        lead_days.extend(days)

        lead_weights.extend(
            [item["weight"] / len(days)] * len(days)
        )

    lead_days = np.array(lead_days)
    lead_weights = np.array(lead_weights)

    def generate_dates(
        year: int,
        confirmed: bool = False,
    ) -> tuple[date, date]:

        if confirmed:

            month = 12

        else:

            available_months = [
                month
                for month in range(1, 13)
                if date(year, month, 1) <= snapshot_date
            ]

            weights = np.array([
                monthly_weights[month]
                for month in available_months
            ])

            weights = weights / weights.sum()

            month = int(rng.choice(
                available_months,
                p=weights,
            ))

        month_end = calendar.monthrange(
            year,
            month,
        )[1]

        day = int(rng.integers(
            1,
            month_end + 1,
        ))

        experience_date = date(
            year,
            month,
            day,
        )

        if not start_date <= experience_date <= end_date:
            raise ValueError(
                "Experience outside configured period"
            )

        # Restrict lead time to valid booking dates

        minimum_lead = max(
            0,
            (experience_date - snapshot_date).days,
        )

        maximum_lead = (
            experience_date - start_date
        ).days

        valid_mask = (
            (lead_days >= minimum_lead)
            & (lead_days <= maximum_lead)
        )

        valid_days = lead_days[valid_mask]
        valid_weights = lead_weights[valid_mask]

        if len(valid_days) == 0:
            raise ValueError(
                "No valid booking lead time"
            )

        valid_weights = (
            valid_weights / valid_weights.sum()
        )

        selected_lead = int(rng.choice(
            valid_days,
            p=valid_weights,
        ))

        booking_date = (
            experience_date
            - timedelta(days=selected_lead)
        )

        return booking_date, experience_date

    # --------------------------------------------------
    # Generate historical booking records
    # --------------------------------------------------

    historical_records = []

    for year, count in annual_distribution.items():

        if year == snapshot_date.year:
            count -= confirmed_count

        if count < 0:
            raise ValueError(
                "Invalid confirmed booking volume"
            )

        for _ in range(count):

            booking_date, experience_date = (
                generate_dates(year)
            )

            historical_records.append({
                "data_reserva": booking_date,
                "data_experiencia": experience_date,
            })

    historical_statuses = (
        ["concluida"]
        * status_distribution["concluida"]
        +
        ["cancelada"]
        * status_distribution["cancelada"]
    )

    if len(historical_statuses) != len(historical_records):
        raise ValueError(
            "Invalid historical booking volume"
        )

    rng.shuffle(historical_statuses)

    for record, status in zip(
        historical_records,
        historical_statuses,
    ):
        record["estado"] = status

    # --------------------------------------------------
    # Generate future confirmed bookings
    # --------------------------------------------------

    confirmed_records = []

    for _ in range(confirmed_count):

        booking_date, experience_date = generate_dates(
            snapshot_date.year,
            confirmed=True,
        )

        confirmed_records.append({
            "data_reserva": booking_date,
            "data_experiencia": experience_date,
            "estado": "confirmada",
        })

    records = (
        historical_records
        + confirmed_records
    )

    df_reservas = pd.DataFrame(records)

    # --------------------------------------------------
    # Configure customer age eligibility
    # --------------------------------------------------

    minimum_age = rules["minimum_customer_age"]

    birth_dates = (
        df_clientes
        .set_index("id_cliente")["data_nascimento"]
    )

    eligibility_dates = (
        birth_dates
        + pd.DateOffset(years=minimum_age)
    ).dt.date.to_dict()

        # --------------------------------------------------
    # Configure customer recurrence
    # --------------------------------------------------

    recurrence_distribution = (
        rules["completed_bookings_per_customer"]
    )

    customer_frequencies = []

    for frequency, count in recurrence_distribution.items():

        customer_frequencies.extend(
            [int(frequency)] * int(count)
        )

    if len(customer_frequencies) != len(df_clientes):
        raise ValueError(
            "Recurrence distribution does not match customers"
        )

    if sum(customer_frequencies) != status_distribution["concluida"]:
        raise ValueError(
            "Invalid completed booking distribution"
        )

    customer_ids = (
        df_clientes["id_cliente"]
        .astype(int)
        .to_numpy()
    )

    # --------------------------------------------------
    # Prepare completed bookings
    # --------------------------------------------------

    df_reservas["id_cliente"] = 0

    completed_indices = (
        df_reservas.loc[
            df_reservas["estado"] == "concluida"
        ]
        .sort_values("data_reserva")
        .index
        .to_numpy()
    )

    completed_dates = df_reservas.loc[
        completed_indices,
        "data_reserva",
    ].to_numpy()

    # --------------------------------------------------
    # Select active customers and assign frequencies
    # --------------------------------------------------

    # Active customers are drawn at random among those old enough
    # to book for a minimum number of days. Activity and recurrence
    # must not depend on age.

    min_days_active = rules.get("min_days_eligible_for_activity", 90)
    min_days_recurrent = rules.get("min_days_eligible_for_recurrence", 365)

    days_eligible = {
        int(customer_id): (
            snapshot_date - eligibility_dates[int(customer_id)]
        ).days
        for customer_id in customer_ids
    }

    positive_frequencies = [
        frequency
        for frequency in customer_frequencies
        if frequency > 0
    ]

    active_customer_count = len(positive_frequencies)

    active_pool = [
        customer_id
        for customer_id, days in days_eligible.items()
        if days >= min_days_active
    ]

    if len(active_pool) < active_customer_count:
        raise ValueError(
            "Not enough customers eligible to be active"
        )

    active_customers = [
        int(customer_id)
        for customer_id in rng.choice(
            active_pool,
            size=active_customer_count,
            replace=False,
        )
    ]

    # Every active customer starts with one booking; recurrent
    # frequencies (2+) go to randomly chosen, long-eligible customers.

    remaining_bookings = {
        customer_id: 1 for customer_id in active_customers
    }

    recurrent_frequencies = [
        frequency
        for frequency in positive_frequencies
        if frequency >= 2
    ]

    recurrent_pool = [
        customer_id
        for customer_id in active_customers
        if days_eligible[customer_id] >= min_days_recurrent
    ]

    if len(recurrent_pool) < len(recurrent_frequencies):
        raise ValueError(
            "Not enough customers eligible to be recurrent"
        )

    recurrent_customers = rng.choice(
        recurrent_pool,
        size=len(recurrent_frequencies),
        replace=False,
    )

    for customer_id, frequency in zip(
        recurrent_customers,
        rng.permutation(recurrent_frequencies),
    ):
        remaining_bookings[int(customer_id)] = int(frequency)

    if (
        sum(remaining_bookings.values())
        != status_distribution["concluida"]
    ):
        raise ValueError(
            "Customer frequencies do not match completed bookings"
        )

    # --------------------------------------------------
    # Assign completed bookings to customers
    # --------------------------------------------------

    available_indices = completed_indices.copy()

    available_dates = completed_dates.copy()

    # Customers with more restrictive eligibility
    # windows receive their bookings first

    prioritized_customers = sorted(
        remaining_bookings.keys(),
        key=lambda customer_id: (
            eligibility_dates[customer_id]
        ),
        reverse=True,
    )

    for customer_id in prioritized_customers:

        required_bookings = (
            remaining_bookings[customer_id]
        )

        eligibility_date = (
            eligibility_dates[customer_id]
        )

        eligible_mask = (
            available_dates >= eligibility_date
        )

        eligible_indices = (
            available_indices[eligible_mask]
        )

        if len(eligible_indices) < required_bookings:

            raise ValueError(
                f"Customer {customer_id}: "
                f"requires {required_bookings} bookings, "
                f"but only {len(eligible_indices)} "
                f"eligible bookings are available"
            )

        selected_indices = rng.choice(
            eligible_indices,
            size=required_bookings,
            replace=False,
        )

        df_reservas.loc[
            selected_indices,
            "id_cliente",
        ] = customer_id

        # Remove allocated bookings

        keep_mask = ~np.isin(
            available_indices,
            selected_indices,
        )

        available_indices = (
            available_indices[keep_mask]
        )

        available_dates = (
            available_dates[keep_mask]
        )

        remaining_bookings[customer_id] = 0

    # --------------------------------------------------
    # Confirm complete allocation
    # --------------------------------------------------

    if len(available_indices) != 0:
        raise ValueError(
            "Unassigned completed bookings detected"
        )

    if sum(remaining_bookings.values()) != 0:
        raise ValueError(
            "Customer recurrence allocation incomplete"
        )
    
    # --------------------------------------------------
    # Assign cancelled and confirmed bookings
    # --------------------------------------------------

    other_indices = df_reservas.loc[
        df_reservas["estado"] != "concluida"
    ].index

    for index in other_indices:

        booking_date = df_reservas.at[
            index,
            "data_reserva",
        ]

        eligible_ids = [
            customer_id
            for customer_id in customer_ids
            if eligibility_dates[customer_id] <= booking_date
        ]

        df_reservas.at[
            index,
            "id_cliente",
        ] = int(rng.choice(eligible_ids))

    # --------------------------------------------------
    # Configure offer selection
    # --------------------------------------------------

    offer_type_weights = rules["offer_type_weights"]

    offer_types = list(
        offer_type_weights.keys()
    )

    offer_weights = list(
        offer_type_weights.values()
    )

    offers_by_type = {
        offer_type: df_offers.loc[
            df_offers["tipo_oferta"] == offer_type,
            "id_oferta",
        ].to_numpy()
        for offer_type in offer_types
    }

    capacity_by_offer = (
        df_offers
        .set_index("id_oferta")["capacity"]
        .astype(int)
        .to_dict()
    )

    # --------------------------------------------------
    # Configure participant distribution
    # --------------------------------------------------

    participant_weights = rules["participant_weights"]

    participant_values = np.array([
        int(value)
        for value in participant_weights.keys()
    ])

    participant_probabilities = np.array([
        float(value)
        for value in participant_weights.values()
    ])

    # Unequal offer popularity (log-normal), separate RNG stream
    popularity_rng = np.random.default_rng(seed + 1)
    offer_popularity = {}
    for offer_type, offer_ids in offers_by_type.items():
        raw = popularity_rng.lognormal(
            mean=0.0, sigma=1.0, size=len(offer_ids)
        )
        offer_popularity[offer_type] = raw / raw.sum()

    selected_offers = []
    selected_participants = []

    # --------------------------------------------------
    # Assign offers and participants
    # --------------------------------------------------

    for _ in range(len(df_reservas)):

        offer_type = rng.choice(
            offer_types,
            p=offer_weights,
        )

        id_oferta = int(rng.choice(
            offers_by_type[offer_type],
            p=offer_popularity[offer_type],
        ))

        capacity = capacity_by_offer[id_oferta]

        valid_mask = (
            participant_values <= capacity
        )

        valid_participants = (
            participant_values[valid_mask]
        )

        valid_probabilities = (
            participant_probabilities[valid_mask]
        )

        valid_probabilities = (
            valid_probabilities
            / valid_probabilities.sum()
        )

        qtd_pessoas = int(rng.choice(
            valid_participants,
            p=valid_probabilities,
        ))

        selected_offers.append(id_oferta)

        selected_participants.append(qtd_pessoas)

    df_reservas["id_oferta"] = selected_offers

    df_reservas["qtd_pessoas"] = (
        selected_participants
    )

    # --------------------------------------------------
    # Sort transactions and generate primary keys
    # --------------------------------------------------

    df_reservas = (
        df_reservas
        .sort_values(
            ["data_reserva", "data_experiencia"],
            kind="stable",
        )
        .reset_index(drop=True)
    )

    df_reservas.insert(
        0,
        "id_reserva",
        np.arange(1, len(df_reservas) + 1),
    )

    # --------------------------------------------------
    # Preserve original relational schema
    # --------------------------------------------------

    df_reservas = df_reservas[
        [
            "id_reserva",
            "id_cliente",
            "id_oferta",
            "data_reserva",
            "data_experiencia",
            "qtd_pessoas",
            "estado",
        ]
    ]

    # --------------------------------------------------
    # Export CSV
    # --------------------------------------------------

    output_path = (
        output_directory / "reservas.csv"
    )

    df_reservas.to_csv(
        output_path,
        index=False,
        encoding=encoding,
    )

    # --------------------------------------------------
    # Execution summary
    # --------------------------------------------------

    print("CSV generated successfully")
    print(f"File: {output_path}")
    print(f"Total records: {len(df_reservas)}")
    print(f"Total columns: {len(df_reservas.columns)}")

    print("\nBooking status distribution:")

    print(
        df_reservas["estado"]
        .value_counts()
        .to_string()
    )

    print("\nAnnual experience distribution:")

    print(
        pd.to_datetime(
            df_reservas["data_experiencia"]
        )
        .dt.year
        .value_counts()
        .sort_index()
        .to_string()
    )

    completed = df_reservas.loc[
        df_reservas["estado"] == "concluida"
    ]

    customer_counts = (
        completed.groupby("id_cliente").size()
    )

    print("\nCustomer recurrence:")

    print(
        f"Customers with completed bookings: "
        f"{len(customer_counts)}"
    )

    print(
        f"Recurring customers: "
        f"{(customer_counts >= 2).sum()}"
    )

    print(
        f"Repeat purchase rate: "
        f"{(customer_counts >= 2).mean():.2%}"
    )

    print("\nParticipants statistics:")

    print(
        df_reservas["qtd_pessoas"]
        .describe()
        .to_string()
    )


if __name__ == "__main__":
    generate_reservas()