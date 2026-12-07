# Dicionário de dados — EcoGerês Experiences

Dados 100% sintéticos (seed 42). Período 2023-2025, data de corte 30/11/2025, moeda EUR.
Nove tabelas, 43 colunas. Cidades e nomes são gerados pelo Faker; não são validados contra a CAOP.

## Regras de negócio
- **Reserva elegível** = estado `concluida`. Só estas geram receita.
- **Preço**: `ofertas.preco` é o preço **por pessoa** (atividades e alojamentos).
- **Valor da reserva** = `preco × qtd_pessoas`. **Receita estimada** = valor × 15% (parâmetro dbt).
- Estados: `concluida`, `cancelada` (ambas com experiência até 30/11/2025), `confirmada` (experiência em dezembro de 2025).
- Cada reserva tem uma única oferta.

## Tabelas
| Tabela | Coluna | Notas |
|---|---|---|
| clientes | id_cliente | PK |
| clientes | nome, email | email fictício `@example.com` |
| clientes | data_nascimento | todos maiores de 18 anos na reserva |
| clientes | genero | **nulo em 3%** (imperfeição controlada) |
| clientes | localidade | cidade de residência, nunca nula; **2% em maiúsculas**; país via seed `cidade_pais` |
| operadores | id_operador | PK |
| operadores | nome_comercial, nipc, email | NIPC fictício |
| operadores | telefone | **3 operadores com formato fora do padrão** |
| operadores | localidade | município (5 municípios) |
| ofertas | id_oferta | PK |
| ofertas | tipo_oferta | `atividade` ou `alojamento` |
| ofertas | titulo, descricao, preco | preço por pessoa |
| ofertas | id_operador | FK operadores |
| atividades | id_oferta | PK/FK ofertas |
| atividades | nivel_dificuldade, duracao, grupo_maximo | duração em minutos, em passos de 15 |
| alojamentos | id_oferta | PK/FK ofertas |
| alojamentos | tipo_acomodacao, capacidade, inclui_pequeno_almoco | |
| praticas_sustentaveis | id_pratica, nome | 25 práticas |
| oferta_pratica | id_oferta, id_pratica | ligação N:N; 1 000 linhas |
| reservas | id_reserva | PK |
| reservas | id_cliente, id_oferta | FK |
| reservas | data_reserva, data_experiencia | experiência >= reserva |
| reservas | qtd_pessoas | <= capacidade da oferta |
| reservas | estado | ver regras |
| avaliacoes | id_avaliacao | PK |
| avaliacoes | id_cliente, id_oferta | exige reserva concluída |
| avaliacoes | nota | 1 a 5 |
| avaliacoes | comentario | **nulo em 35%** |
| avaliacoes | data_avaliacao | depois da experiência |

Registo das imperfeições medidas: `docs/controlo_imperfeicoes.csv`.
