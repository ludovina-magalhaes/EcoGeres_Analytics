with source as (
    select * from {{ source('raw', 'alojamentos') }}
),

renamed as (
    select
        safe_cast(id_oferta as int64)               as id_oferta,
        trim(tipo_acomodacao)                       as tipo_acomodacao,
        safe_cast(capacidade as int64)              as capacidade,
        safe_cast(inclui_pequeno_almoco as bool)    as inclui_pequeno_almoco
    from source
)

select * from renamed
