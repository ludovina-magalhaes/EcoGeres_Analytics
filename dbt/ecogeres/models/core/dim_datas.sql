with dias as (
    select dia
    from unnest(generate_date_array(date('{{ var("data_inicio") }}'), date('{{ var("data_fim") }}'))) as dia
),

atributos as (
    select
        dia,
        mod(extract(dayofweek from dia) + 5, 7) + 1 as dia_semana_iso
    from dias
)

select
    dia as data,
    extract(year from dia) as ano,
    extract(quarter from dia) as trimestre,
    extract(month from dia) as mes,
    format_date('%Y-%m', dia) as ano_mes,
    ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro'][offset(extract(month from dia) - 1)] as nome_mes,
    dia_semana_iso,
    ['segunda-feira', 'terça-feira', 'quarta-feira', 'quinta-feira', 'sexta-feira', 'sábado', 'domingo'][offset(dia_semana_iso - 1)] as nome_dia_semana,
    dia_semana_iso in (6, 7) as is_fim_de_semana,
    dia > date('{{ var("data_corte") }}') as is_apos_corte
from atributos