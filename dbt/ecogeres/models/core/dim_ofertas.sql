with ofertas as (
    select * from {{ ref('stg_ofertas') }}
),

atividades as (
    select * from {{ ref('stg_atividades') }}
),

alojamentos as (
    select * from {{ ref('stg_alojamentos') }}
),

praticas_por_oferta as (
    select
        id_oferta,
        count(*) as n_praticas
    from {{ ref('stg_oferta_pratica') }}
    group by id_oferta
)

select
    o.id_oferta,
    o.tipo_oferta,
    o.titulo,
    o.preco,
    o.id_operador,
    coalesce(p.n_praticas, 0) as n_praticas,
    coalesce(p.n_praticas, 0) > 0 as tem_praticas,
    atv.nivel_dificuldade,
    atv.duracao_minutos,
    atv.grupo_maximo,
    alj.tipo_acomodacao,
    alj.capacidade,
    alj.inclui_pequeno_almoco
from ofertas as o
left join atividades as atv
    on o.id_oferta = atv.id_oferta
left join alojamentos as alj
    on o.id_oferta = alj.id_oferta
left join praticas_por_oferta as p
    on o.id_oferta = p.id_oferta