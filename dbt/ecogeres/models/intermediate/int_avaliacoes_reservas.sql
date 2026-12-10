-- Reconstroi a ligacao avaliacao-reserva, que o esquema de origem nao tem.
-- Regra: mesmo cliente e oferta, reserva concluida, experiencia antes da avaliacao; desempate pela experiencia mais recente.

with avaliacoes as (
    select id_avaliacao, id_cliente, id_oferta, data_avaliacao
    from {{ ref('stg_avaliacoes') }}
),

reservas_concluidas as (
    select id_reserva, id_cliente, id_oferta, data_experiencia
    from {{ ref('stg_reservas') }}
    where estado = 'concluida'
),

candidatas as (
    select
        a.id_avaliacao,
        r.id_reserva,
        count(r.id_reserva) over (partition by a.id_avaliacao) as n_candidatas,
        row_number() over (partition by a.id_avaliacao order by r.data_experiencia desc, r.id_reserva desc) as ordem
    from avaliacoes as a
    left join reservas_concluidas as r
        on r.id_cliente = a.id_cliente
        and r.id_oferta = a.id_oferta
        and r.data_experiencia < a.data_avaliacao
)

select id_avaliacao, id_reserva, n_candidatas
from candidatas
where ordem = 1
