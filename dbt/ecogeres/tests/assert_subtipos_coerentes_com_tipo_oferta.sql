-- Supertipo/subtipo: cada subtipo aponta para uma oferta do tipo certo e cada oferta tem a sua linha no subtipo.
select 'atividade sem oferta do tipo atividade' as problema, a.id_oferta
from {{ ref('stg_atividades') }} a
left join {{ ref('stg_ofertas') }} o on a.id_oferta = o.id_oferta and o.tipo_oferta = 'atividade'
where o.id_oferta is null
union all
select 'alojamento sem oferta do tipo alojamento', a.id_oferta
from {{ ref('stg_alojamentos') }} a
left join {{ ref('stg_ofertas') }} o on a.id_oferta = o.id_oferta and o.tipo_oferta = 'alojamento'
where o.id_oferta is null
union all
select 'oferta de atividade sem linha em atividades', o.id_oferta
from {{ ref('stg_ofertas') }} o
left join {{ ref('stg_atividades') }} a on o.id_oferta = a.id_oferta
where o.tipo_oferta = 'atividade' and a.id_oferta is null
union all
select 'oferta de alojamento sem linha em alojamentos', o.id_oferta
from {{ ref('stg_ofertas') }} o
left join {{ ref('stg_alojamentos') }} a on o.id_oferta = a.id_oferta
where o.tipo_oferta = 'alojamento' and a.id_oferta is null
