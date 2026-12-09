select id_avaliacao, data_avaliacao
from {{ ref('fct_avaliacoes') }}
where data_avaliacao > date('{{ var('data_corte') }}')
