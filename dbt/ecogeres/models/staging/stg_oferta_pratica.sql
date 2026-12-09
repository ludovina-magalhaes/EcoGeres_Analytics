with source as (
    select * from {{ source('raw', 'oferta_pratica') }}
),

renamed as (
    select
        safe_cast(id_oferta as int64)     as id_oferta,
        safe_cast(id_pratica as int64)    as id_pratica
    from source
)

select * from renamed
