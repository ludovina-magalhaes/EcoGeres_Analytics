select id_oferta, id_pratica, count(*) as ocorrencias
from {{ ref('bridge_oferta_pratica') }}
group by id_oferta, id_pratica
having count(*) > 1
