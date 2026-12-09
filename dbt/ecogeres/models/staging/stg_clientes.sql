with source as (
    select * from {{ source('raw', 'clientes') }}
),

renamed as (
    select
        safe_cast(id_cliente as int64)                       as id_cliente,
        trim(nome)                                           as nome,
        lower(trim(email))                                   as email,
        safe_cast(data_nascimento as date)                   as data_nascimento,
        coalesce(nullif(trim(genero), ''), 'nao_informado')  as genero,
        trim(localidade)                                     as localidade
    from source
)

select * from renamed