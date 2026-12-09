-- Chave composta: cada par (id_oferta, id_pratica) aparece uma só vez.
select id_oferta, id_pratica, count(*) as n
from {{ ref('stg_oferta_pratica') }}
group by id_oferta, id_pratica
having count(*) > 1
