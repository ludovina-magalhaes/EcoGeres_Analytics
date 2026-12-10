with praticas as (
    select id_pratica, nome_pratica from {{ ref('dim_praticas') }}
),

ofertas as (
    select id_oferta, tipo_oferta from {{ ref('dim_ofertas') }}
),

tipos as (
    select tipo_oferta, count(*) as total_ofertas_tipo
    from ofertas
    group by tipo_oferta
),

avaliacoes_oferta as (
    select id_oferta, count(*) as n_avaliacoes, sum(nota) as soma_notas
    from {{ ref('fct_avaliacoes') }}
    group by id_oferta
),

adocao as (
    select
        b.id_pratica,
        o.tipo_oferta,
        count(*) as n_ofertas,
        coalesce(sum(a.n_avaliacoes), 0) as n_avaliacoes,
        coalesce(sum(a.soma_notas), 0) as soma_notas
    from {{ ref('bridge_oferta_pratica') }} as b
    inner join ofertas as o on b.id_oferta = o.id_oferta
    left join avaliacoes_oferta as a on b.id_oferta = a.id_oferta
    group by b.id_pratica, o.tipo_oferta
)

select
    p.id_pratica,
    p.nome_pratica,
    t.tipo_oferta,
    t.total_ofertas_tipo,
    coalesce(ad.n_ofertas, 0) as n_ofertas,
    safe_divide(coalesce(ad.n_ofertas, 0), t.total_ofertas_tipo) as taxa_adocao,
    coalesce(ad.n_avaliacoes, 0) as n_avaliacoes,
    coalesce(ad.soma_notas, 0) as soma_notas,
    safe_divide(ad.soma_notas, ad.n_avaliacoes) as nota_media
from praticas as p
cross join tipos as t
left join adocao as ad
    on p.id_pratica = ad.id_pratica
    and t.tipo_oferta = ad.tipo_oferta
