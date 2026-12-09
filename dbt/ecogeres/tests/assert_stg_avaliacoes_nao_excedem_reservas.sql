-- Um cliente não pode avaliar uma oferta mais vezes do que as reservas concluídas que tem dessa oferta.
with avaliacoes as (
    select id_cliente, id_oferta, count(*) as n_avaliacoes
    from {{ ref('stg_avaliacoes') }}
    group by id_cliente, id_oferta
),

reservas as (
    select id_cliente, id_oferta, count(*) as n_concluidas
    from {{ ref('stg_reservas') }}
    where estado = 'concluida'
    group by id_cliente, id_oferta
)

select a.id_cliente, a.id_oferta, a.n_avaliacoes, coalesce(r.n_concluidas, 0) as n_concluidas
from avaliacoes a
left join reservas r using (id_cliente, id_oferta)
where a.n_avaliacoes > coalesce(r.n_concluidas, 0)
