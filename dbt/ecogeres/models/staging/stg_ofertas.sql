with source as (
    select * from {{ source('raw', 'ofertas') }}
),

renamed as (
    select
        safe_cast(id_oferta as int64)      as id_oferta,
        lower(trim(tipo_oferta))           as tipo_oferta,
        trim(titulo)                       as titulo,
        trim(descricao)                    as descricao,
        safe_cast(preco as numeric)        as preco,
        safe_cast(id_operador as int64)    as id_operador
    from source
)

select * from renamed