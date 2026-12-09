with source as (
    select * from {{ source('raw', 'atividades') }}
),

renamed as (
    select
        safe_cast(id_oferta as int64)       as id_oferta,
        lower(trim(nivel_dificuldade))      as nivel_dificuldade,
        safe_cast(duracao as int64)         as duracao_minutos,
        safe_cast(grupo_maximo as int64)    as grupo_maximo
    from source
)

select * from renamed
