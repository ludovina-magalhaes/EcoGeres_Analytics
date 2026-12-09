-- Cada avaliação tem de ter uma reserva concluída do mesmo cliente para a mesma oferta, com a experiência antes da avaliação.
select a.id_avaliacao, a.id_cliente, a.id_oferta, a.data_avaliacao
from {{ ref('stg_avaliacoes') }} a
where not exists (
    select 1
    from {{ ref('stg_reservas') }} r
    where r.id_cliente = a.id_cliente
      and r.id_oferta = a.id_oferta
      and r.estado = 'concluida'
      and r.data_experiencia <= a.data_avaliacao
)
