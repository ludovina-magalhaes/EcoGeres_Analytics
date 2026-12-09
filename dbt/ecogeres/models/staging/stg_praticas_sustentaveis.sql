with source as (
    select * from {{ source('raw', 'praticas_sustentaveis') }}
),

renamed as (
    select
        safe_cast(id_pratica as int64)    as id_pratica,
        trim(nome)                        as nome_pratica
    from source
)

select * from renamed
