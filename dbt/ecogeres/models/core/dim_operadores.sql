with operadores as (
    select * from {{ ref('stg_operadores') }}
)

select
    id_operador,
    nome_comercial,
    localidade
from operadores