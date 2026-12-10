with reservas as (
    select * from {{ ref('stg_reservas') }}
),

ofertas as (
    select id_oferta, id_operador, preco from {{ ref('dim_ofertas') }}
),

clientes as (
    select id_cliente, data_nascimento from {{ ref('dim_clientes') }}
),

avaliadas as (
    select id_reserva from {{ ref('int_avaliacoes_reservas') }}
),

base as (
    select
        r.id_reserva,
        r.id_cliente,
        r.id_oferta,
        o.id_operador,
        r.data_reserva,
        r.data_experiencia,
        r.estado,
        r.estado = 'concluida' as is_elegivel,
        av.id_reserva is not null as tem_avaliacao,
        date_diff(r.data_reserva, c.data_nascimento, year)
            - if(format_date('%m%d', r.data_reserva) < format_date('%m%d', c.data_nascimento), 1, 0) as idade_cliente_na_reserva,
        r.qtd_pessoas,
        o.preco * r.qtd_pessoas as valor_reserva
    from reservas as r
    left join ofertas as o on r.id_oferta = o.id_oferta
    left join clientes as c on r.id_cliente = c.id_cliente
    left join avaliadas as av on r.id_reserva = av.id_reserva
)

select
    id_reserva,
    id_cliente,
    id_oferta,
    id_operador,
    data_reserva,
    data_experiencia,
    estado,
    is_elegivel,
    tem_avaliacao,
    idade_cliente_na_reserva,
    case
        when idade_cliente_na_reserva < 18 then 'menos de 18'
        when idade_cliente_na_reserva < 25 then '18-24'
        when idade_cliente_na_reserva < 35 then '25-34'
        when idade_cliente_na_reserva < 45 then '35-44'
        when idade_cliente_na_reserva < 55 then '45-54'
        when idade_cliente_na_reserva < 65 then '55-64'
        else '65+'
    end as faixa_etaria,
    qtd_pessoas,
    valor_reserva,
    if(is_elegivel, valor_reserva * numeric '{{ var('comissao_plataforma') }}', 0) as receita_estimada
from base
