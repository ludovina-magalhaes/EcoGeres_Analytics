-- O mart tem de ter todos os clientes, reconciliar com o fct_reservas e ter datas coerentes com as contagens.
with mart as (
    select
        count(*) as n_clientes,
        sum(n_reservas) as n_reservas,
        sum(n_concluidas) as n_concluidas,
        sum(gmv) as gmv,
        countif((data_primeira_reserva_concluida is null) <> (n_concluidas = 0)) as n_data_incoerente,
        countif((faixa_etaria_primeira_concluida is null) <> (n_concluidas = 0)) as n_faixa_incoerente,
        countif(data_primeira_reserva > data_primeira_reserva_concluida
            or data_primeira_reserva_concluida > data_ultima_reserva_concluida) as n_ordem_invalida
    from {{ ref('mart_clientes') }}
),

core as (
    select
        (select count(*) from {{ ref('dim_clientes') }}) as core_n_clientes,
        count(*) as core_n_reservas,
        countif(is_elegivel) as core_n_concluidas,
        sum(if(is_elegivel, valor_reserva, 0)) as core_gmv
    from {{ ref('fct_reservas') }}
)

select *
from mart cross join core
where n_clientes <> core_n_clientes
    or n_reservas <> core_n_reservas
    or n_concluidas <> core_n_concluidas
    or abs(gmv - core_gmv) > 0.01
    or n_data_incoerente > 0
    or n_faixa_incoerente > 0
    or n_ordem_invalida > 0
