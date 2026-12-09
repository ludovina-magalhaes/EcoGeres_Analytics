with source as (
    select * from {{ source('raw', 'avaliacoes') }}
),

renamed as (
    select
        safe_cast(id_avaliacao as int64)      as id_avaliacao,
        safe_cast(id_cliente as int64)        as id_cliente,
        safe_cast(id_oferta as int64)         as id_oferta,
        safe_cast(nota as int64)              as nota,
        nullif(trim(comentario), '')          as comentario,
        safe_cast(data_avaliacao as date)     as data_avaliacao
    from source
)

select * from renamed
