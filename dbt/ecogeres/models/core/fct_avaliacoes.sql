with avaliacoes as (
    select * from {{ ref('stg_avaliacoes') }}
),

ofertas as (
    select id_oferta, id_operador from {{ ref('dim_ofertas') }}
)

select
    a.id_avaliacao,
    a.id_cliente,
    a.id_oferta,
    o.id_operador,
    a.data_avaliacao,
    a.nota,
    a.comentario is not null as tem_comentario
from avaliacoes as a
left join ofertas as o on a.id_oferta = o.id_oferta
