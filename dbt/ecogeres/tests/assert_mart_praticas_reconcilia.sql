-- Grain unico (pratica x tipo), denso (todas as combinacoes) e reconciliado com a bridge e as avaliacoes do core.
with mart as (
    select
        count(*) as n_linhas,
        count(distinct concat(cast(id_pratica as string), '|', tipo_oferta)) as n_combinacoes,
        sum(n_ofertas) as n_associacoes,
        sum(n_avaliacoes) as n_avaliacoes,
        countif(taxa_adocao < 0 or taxa_adocao > 1) as n_taxa_invalida,
        countif((nota_media is null) <> (n_avaliacoes = 0)) as n_nota_incoerente
    from {{ ref('mart_praticas') }}
),

core as (
    select
        (select count(*) from {{ ref('dim_praticas') }})
            * (select count(distinct tipo_oferta) from {{ ref('dim_ofertas') }}) as core_n_linhas,
        (select count(*) from {{ ref('bridge_oferta_pratica') }}) as core_n_associacoes,
        (select count(*) from {{ ref('bridge_oferta_pratica') }} as b
            inner join {{ ref('fct_avaliacoes') }} as a on b.id_oferta = a.id_oferta) as core_n_avaliacoes
)

select *
from mart cross join core
where n_linhas <> core_n_linhas
    or n_combinacoes <> n_linhas
    or n_associacoes <> core_n_associacoes
    or n_avaliacoes <> core_n_avaliacoes
    or n_taxa_invalida > 0
    or n_nota_incoerente > 0
