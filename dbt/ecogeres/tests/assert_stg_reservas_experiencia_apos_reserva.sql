-- Uma experiência não pode acontecer antes de ter sido reservada.
select id_reserva, data_reserva, data_experiencia
from {{ ref('stg_reservas') }}
where data_experiencia < data_reserva
