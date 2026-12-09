with totais as (
    select
        sum(receita_estimada) as receita,
        sum(if(is_elegivel, valor_reserva, 0)) * numeric '{{ var('comissao_plataforma') }}' as receita_esperada
    from {{ ref('fct_reservas') }}
)

select *
from totais
where receita != receita_esperada
