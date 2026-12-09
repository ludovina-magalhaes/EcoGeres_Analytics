with clientes as (
    select * from {{ ref('stg_clientes') }}
),

cidades as (
    select cidade, pais from {{ ref('cidade_pais') }}
)

select
    c.id_cliente,
    c.data_nascimento,
    c.genero,
    coalesce(ci.cidade, c.localidade) as localidade,
    ci.pais
from clientes as c
left join cidades as ci
    on lower(trim(ci.cidade)) = lower(trim(c.localidade))