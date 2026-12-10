-- O mart tem de ter todas as ofertas e reconciliar com os factos do core; nota_media so e NULL sem avaliacoes.
with mart as (
    select
        count(*) as n_ofertas,
        sum(n_reservas) as n_reservas,
        sum(receita) as receita,
        sum(n_avaliacoes) as n_avaliacoes,
        countif((nota_media is null) <> (n_avaliacoes = 0)) as n_nota_incoerente
    from {{ ref('mart_ofertas') }}
),

core as (
    select
        (select count(*) from {{ ref('dim_ofertas') }}) as core_n_ofertas,
        (select count(*) from {{ ref('fct_reservas') }}) as core_n_reservas,
        (select sum(receita_estimada) from {{ ref('fct_reservas') }}) as core_receita,
        (select count(*) from {{ ref('fct_avaliacoes') }}) as core_n_avaliacoes
)

select *
from mart cross join core
where n_ofertas <> core_n_ofertas
    or n_reservas <> core_n_reservas
    or receita <> core_receita
    or n_avaliacoes <> core_n_avaliacoes
    or n_nota_incoerente > 0
