"""Testes de integridade e qualidade das tabelas geradas em data/raw."""
from pathlib import Path

import pandas as pd
import pytest

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
SNAPSHOT = pd.Timestamp("2025-11-30")


def _csv(name, **kw):
    return pd.read_csv(RAW / f"{name}.csv", encoding="utf-8", **kw)


@pytest.fixture(scope="module")
def t():
    return {
        "clientes": _csv("clientes", parse_dates=["data_nascimento"]),
        "operadores": _csv("operadores"),
        "ofertas": _csv("ofertas"),
        "atividades": _csv("atividades"),
        "alojamentos": _csv("alojamentos"),
        "praticas": _csv("praticas_sustentaveis"),
        "oferta_pratica": _csv("oferta_pratica"),
        "reservas": _csv("reservas", parse_dates=["data_reserva", "data_experiencia"]),
        "avaliacoes": _csv("avaliacoes", parse_dates=["data_avaliacao"]),
    }


# ---------- volumes e colunas ----------
def test_volumes(t):
    esperado = {"clientes": 4500, "operadores": 60, "ofertas": 400,
                "atividades": 240, "alojamentos": 160, "praticas": 25,
                "oferta_pratica": 1000, "reservas": 8000, "avaliacoes": 2400}
    assert {k: len(t[k]) for k in esperado} == esperado


def test_total_colunas(t):
    assert sum(df.shape[1] for df in t.values()) == 43


# ---------- chaves primárias ----------
@pytest.mark.parametrize("tabela,pk", [
    ("clientes", "id_cliente"), ("operadores", "id_operador"),
    ("ofertas", "id_oferta"), ("praticas", "id_pratica"),
    ("reservas", "id_reserva"), ("avaliacoes", "id_avaliacao"),
])
def test_pk_unica_sem_nulos(t, tabela, pk):
    assert t[tabela][pk].notna().all()
    assert t[tabela][pk].is_unique


# ---------- chaves estrangeiras ----------
@pytest.mark.parametrize("filho,fk,pai,pk", [
    ("reservas", "id_cliente", "clientes", "id_cliente"),
    ("reservas", "id_oferta", "ofertas", "id_oferta"),
    ("ofertas", "id_operador", "operadores", "id_operador"),
    ("atividades", "id_oferta", "ofertas", "id_oferta"),
    ("alojamentos", "id_oferta", "ofertas", "id_oferta"),
    ("oferta_pratica", "id_oferta", "ofertas", "id_oferta"),
    ("oferta_pratica", "id_pratica", "praticas", "id_pratica"),
    ("avaliacoes", "id_cliente", "clientes", "id_cliente"),
    ("avaliacoes", "id_oferta", "ofertas", "id_oferta"),
])
def test_fk_sem_orfaos(t, filho, fk, pai, pk):
    assert t[filho][fk].isin(t[pai][pk]).all()


def test_oferta_pratica_sem_duplicados(t):
    assert not t["oferta_pratica"].duplicated().any()


def test_ofertas_tipo_coerente_com_subtabelas(t):
    o = t["ofertas"]
    assert set(o.loc[o.tipo_oferta == "atividade", "id_oferta"]) == set(t["atividades"].id_oferta)
    assert set(o.loc[o.tipo_oferta == "alojamento", "id_oferta"]) == set(t["alojamentos"].id_oferta)


# ---------- reservas: estados e datas ----------
def test_estados(t):
    assert t["reservas"].estado.value_counts().to_dict() == {
        "concluida": 6800, "cancelada": 960, "confirmada": 240}


def test_reservas_por_ano(t):
    assert t["reservas"].groupby(t["reservas"].data_experiencia.dt.year).size().to_dict() == {
        2023: 1800, 2024: 2700, 2025: 3500}


def test_experiencia_nao_antes_da_reserva(t):
    r = t["reservas"]
    assert (r.data_experiencia >= r.data_reserva).all()


def test_nada_concluido_ou_cancelado_apos_corte(t):
    r = t["reservas"]
    passado = r[r.estado.isin(["concluida", "cancelada"])]
    assert (passado.data_experiencia <= SNAPSHOT).all()


def test_confirmadas_sao_futuras_e_reservadas_ate_corte(t):
    c = t["reservas"].query("estado == 'confirmada'")
    assert (c.data_experiencia > SNAPSHOT).all()
    assert (c.data_reserva <= SNAPSHOT).all()


def test_sem_reservas_duplicadas(t):
    r = t["reservas"]
    assert not r.duplicated(["id_cliente", "id_oferta", "data_experiencia"]).any()


# ---------- reservas: regras de negócio ----------
def test_cliente_maior_de_idade_na_reserva(t):
    j = t["reservas"].merge(t["clientes"][["id_cliente", "data_nascimento"]], on="id_cliente")
    idade = (j.data_reserva - j.data_nascimento).dt.days / 365.25
    assert (idade >= 18).all()


def test_qtd_pessoas_respeita_capacidade(t):
    cap = pd.concat([
        t["atividades"][["id_oferta", "grupo_maximo"]].rename(columns={"grupo_maximo": "cap"}),
        t["alojamentos"][["id_oferta", "capacidade"]].rename(columns={"capacidade": "cap"}),
    ])
    j = t["reservas"].merge(cap, on="id_oferta")
    assert (j.qtd_pessoas <= j.cap).all()
    assert (j.qtd_pessoas >= 1).all()


def test_recorrencia(t):
    n = t["reservas"].query("estado == 'concluida'").groupby("id_cliente").size()
    assert len(n) == 4000
    assert (n >= 2).sum() == 1200


# ---------- ausência de viés de idade ----------
def _faixas(t):
    c = t["clientes"].copy()
    c["idade"] = ((SNAPSHOT - c.data_nascimento).dt.days // 365.25).astype(int)
    c["faixa"] = pd.cut(c.idade, [17, 24, 34, 44, 54, 64, 80],
                        labels=["18-24", "25-34", "35-44", "45-54", "55-64", "65-80"])
    n = t["reservas"].query("estado == 'concluida'").groupby("id_cliente").size().rename("n")
    c = c.join(n, on="id_cliente")
    c["n"] = c.n.fillna(0)
    return c


def test_sem_vies_idade_na_atividade(t):
    taxa = (_faixas(t).assign(ativo=lambda d: d.n > 0)
            .groupby("faixa", observed=True).ativo.mean())
    assert taxa.min() >= 0.80, taxa.to_dict()      # esperado ~0,89 em todas
    assert taxa.max() - taxa.min() <= 0.10, taxa.to_dict()


def test_sem_vies_idade_na_recorrencia(t):
    taxa = (_faixas(t).assign(rec=lambda d: d.n >= 2)
            .groupby("faixa", observed=True).rec.mean())
    assert taxa.min() >= 0.15, taxa.to_dict()      # esperado ~0,27
    assert taxa.max() <= 0.40, taxa.to_dict()


# ---------- avaliações ----------
def test_nota_entre_1_e_5(t):
    assert t["avaliacoes"].nota.between(1, 5).all()


def test_avaliacao_tem_reserva_concluida(t):
    conc = t["reservas"].query("estado == 'concluida'")[["id_cliente", "id_oferta"]].drop_duplicates()
    m = t["avaliacoes"].merge(conc, on=["id_cliente", "id_oferta"], how="left", indicator=True)
    assert (m._merge == "both").all()


def test_avaliacao_nao_antes_da_experiencia(t):
    exp = (t["reservas"].query("estado == 'concluida'")
           .groupby(["id_cliente", "id_oferta"]).data_experiencia.min().rename("exp").reset_index())
    m = t["avaliacoes"].merge(exp, on=["id_cliente", "id_oferta"])
    assert (m.data_avaliacao >= m.exp).all()
    assert (m.data_avaliacao <= SNAPSHOT).all()
