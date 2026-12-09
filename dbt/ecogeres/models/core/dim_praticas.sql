with praticas as (
    select * from {{ ref('stg_praticas_sustentaveis') }}
)

select
    id_pratica,
    nome_pratica
from praticas