with oferta_pratica as (
    select * from {{ ref('stg_oferta_pratica') }}
)

select
    id_oferta,
    id_pratica
from oferta_pratica
