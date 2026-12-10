-- Todas as avaliacoes do staging tem de ter correspondencia no modelo intermedio.
select a.id_avaliacao
from {{ ref('stg_avaliacoes') }} as a
left join {{ ref('int_avaliacoes_reservas') }} as i
    on i.id_avaliacao = a.id_avaliacao
where i.id_avaliacao is null
