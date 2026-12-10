-- tem_avaliacao so pode ser verdadeiro em reservas concluidas, e o total tem de igualar o numero de avaliacoes.
with reservas as (
    select
        countif(tem_avaliacao) as n_avaliadas,
        countif(tem_avaliacao and not is_elegivel) as n_invalidas
    from {{ ref('fct_reservas') }}
),

avaliacoes as (
    select count(*) as n_avaliacoes from {{ ref('fct_avaliacoes') }}
)

select *
from reservas cross join avaliacoes
where n_invalidas > 0 or n_avaliadas <> n_avaliacoes
