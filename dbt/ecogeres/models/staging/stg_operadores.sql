with source as (
    select * from {{ source('raw', 'operadores') }}
),

renamed as (
    select
        safe_cast(id_operador as int64)            as id_operador,
        trim(nome_comercial)                       as nome_comercial,
        trim(nipc)                                 as nipc,
        regexp_replace(telefone, r'[^0-9+]', '')   as telefone,
        lower(trim(email))                         as email,
        trim(localidade)                           as localidade
    from source
)

select * from renamed