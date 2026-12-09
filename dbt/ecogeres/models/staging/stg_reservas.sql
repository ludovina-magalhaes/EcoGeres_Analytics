with source as (
    select * from {{ source('raw', 'reservas') }}
),

renamed as (
    select
        safe_cast(id_reserva as int64)          as id_reserva,
        safe_cast(id_cliente as int64)          as id_cliente,
        safe_cast(id_oferta as int64)           as id_oferta,
        safe_cast(data_reserva as date)         as data_reserva,
        safe_cast(data_experiencia as date)     as data_experiencia,
        safe_cast(qtd_pessoas as int64)         as qtd_pessoas,
        lower(trim(estado))                     as estado
    from source
)

select * from renamed
