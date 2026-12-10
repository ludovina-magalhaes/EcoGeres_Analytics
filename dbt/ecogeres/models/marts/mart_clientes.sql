with clientes as (
    select id_cliente, genero, pais
    from {{ ref('dim_clientes') }}
),

reservas as (
    select
        id_cliente,
        count(*) as n_reservas,
        countif(is_elegivel) as n_concluidas,
        countif(estado = 'cancelada') as n_canceladas,
        sum(if(is_elegivel, valor_reserva, 0)) as gmv,
        min(data_reserva) as data_primeira_reserva,
        min(if(is_elegivel, data_reserva, null)) as data_primeira_reserva_concluida,
        max(if(is_elegivel, data_reserva, null)) as data_ultima_reserva_concluida,
        array_agg(if(is_elegivel, faixa_etaria, null) ignore nulls order by data_reserva, id_reserva limit 1)[safe_offset(0)] as faixa_etaria_primeira_concluida
    from {{ ref('fct_reservas') }}
    group by id_cliente
)

select
    c.id_cliente,
    c.genero,
    c.pais,
    coalesce(r.n_reservas, 0) as n_reservas,
    coalesce(r.n_concluidas, 0) as n_concluidas,
    coalesce(r.n_canceladas, 0) as n_canceladas,
    coalesce(r.gmv, 0) as gmv,
    r.data_primeira_reserva,
    r.data_primeira_reserva_concluida,
    r.data_ultima_reserva_concluida,
    r.faixa_etaria_primeira_concluida,
    coalesce(r.n_concluidas, 0) >= 2 as is_recorrente_historico
from clientes as c
left join reservas as r on c.id_cliente = r.id_cliente
