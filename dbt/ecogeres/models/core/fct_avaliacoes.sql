with avaliacoes as (
    select * from {{ ref('stg_avaliacoes') }}
),

ofertas as (
    select id_oferta, id_operador from {{ ref('dim_ofertas') }}
),

ligacao as (
    select id_avaliacao, id_reserva from {{ ref('int_avaliacoes_reservas') }}
)

select
    a.id_avaliacao,
    l.id_reserva,
    a.id_cliente,
    a.id_oferta,
    o.id_operador,
    a.data_avaliacao,
    a.nota,
    a.comentario is not null as tem_comentario
from avaliacoes as a
left join ofertas as o on a.id_oferta = o.id_oferta
left join ligacao as l on a.id_avaliacao = l.id_avaliacao
