with ofertas as (
    select id_oferta, titulo, tipo_oferta, id_operador, n_praticas
    from {{ ref('dim_ofertas') }}
),

operadores as (
    select id_operador, localidade as localidade_operador
    from {{ ref('dim_operadores') }}
),

reservas as (
    select
        id_oferta,
        count(*) as n_reservas,
        countif(estado = 'concluida') as n_concluidas,
        countif(estado = 'cancelada') as n_canceladas,
        sum(if(is_elegivel, valor_reserva, 0)) as gmv,
        sum(receita_estimada) as receita
    from {{ ref('fct_reservas') }}
    group by id_oferta
),

avaliacoes as (
    select
        id_oferta,
        count(*) as n_avaliacoes,
        avg(nota) as nota_media
    from {{ ref('fct_avaliacoes') }}
    group by id_oferta
)

select
    o.id_oferta,
    o.titulo,
    o.tipo_oferta,
    o.id_operador,
    op.localidade_operador,
    o.n_praticas,
    coalesce(r.n_reservas, 0) as n_reservas,
    coalesce(r.n_concluidas, 0) as n_concluidas,
    coalesce(r.n_canceladas, 0) as n_canceladas,
    coalesce(r.gmv, 0) as gmv,
    coalesce(r.receita, 0) as receita,
    coalesce(a.n_avaliacoes, 0) as n_avaliacoes,
    a.nota_media,
    coalesce(a.n_avaliacoes, 0) >= {{ var('min_avaliacoes_ranking') }} as cumpre_minimo_avaliacoes
from ofertas as o
left join operadores as op on o.id_operador = op.id_operador
left join reservas as r on o.id_oferta = r.id_oferta
left join avaliacoes as a on o.id_oferta = a.id_oferta
