-- Falha se algum telefone não estiver em E.164 português: +351 seguido de 9 dígitos.
select
    id_operador,
    telefone
from {{ ref('stg_operadores') }}
where not regexp_contains(telefone, r'^[+]351[0-9]{9}$')
