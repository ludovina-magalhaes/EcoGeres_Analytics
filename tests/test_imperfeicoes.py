"""Imperfeições controladas, seed cidade-país, popularidade e práticas."""
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"


def _csv(p, **kw):
    return pd.read_csv(p, encoding="utf-8", **kw)


@pytest.fixture(scope="module")
def d():
    return {
        "clientes": _csv(RAW / "clientes.csv"),
        "operadores": _csv(RAW / "operadores.csv"),
        "ofertas": _csv(RAW / "ofertas.csv"),
        "reservas": _csv(RAW / "reservas.csv"),
        "avaliacoes": _csv(RAW / "avaliacoes.csv"),
        "oferta_pratica": _csv(RAW / "oferta_pratica.csv"),
        "seed": _csv(ROOT / "config" / "reference" / "cidade_pais.csv"),
        "controlo": _csv(ROOT / "docs" / "controlo_imperfeicoes.csv"),
    }


def test_genero_nulo_exato(d):
    assert d["clientes"].genero.isna().sum() == 135          # 3% de 4 500


def test_localidade_nunca_nula(d):
    assert d["clientes"].localidade.notna().all()


def test_localidade_maiusculas_exato(d):
    assert d["clientes"].localidade.str.isupper().sum() == 90  # 2% de 4 500


def test_comentario_nulo_exato(d):
    assert d["avaliacoes"].comentario.isna().sum() == 840      # 35% de 2 400


def test_telefones_fora_do_padrao_exato(d):
    ok = d["operadores"].telefone.astype(str).str.match(r"^\+351 \d{3} \d{3} \d{3}$")
    assert (~ok).sum() == 3                                    # 5% de 60


def test_seed_cidade_pais_sem_ambiguidade(d):
    s = d["seed"]
    assert s.cidade.str.casefold().is_unique                   # uma cidade, um país


def test_toda_localidade_tem_pais(d):
    mapa = dict(zip(d["seed"].cidade.str.casefold(), d["seed"].pais))
    pais = d["clientes"].localidade.str.casefold().map(mapa)
    assert pais.notna().all()
    assert (pais == "Portugal").sum() == 2925                  # 65% de 4 500


def test_popularidade_desigual(d):
    cont = d["reservas"].id_oferta.value_counts()
    top10 = cont.head(int(len(d["ofertas"]) * 0.10)).sum() / len(d["reservas"])
    assert top10 > 0.20, top10                                 # uniforme daria ~0,11


def test_alojamentos_sem_praticas_so_de_atividade(d):
    aloj = d["ofertas"].query("tipo_oferta == 'alojamento'").id_oferta
    pr = d["oferta_pratica"][d["oferta_pratica"].id_oferta.isin(aloj)]
    assert not pr.id_pratica.isin([13, 22]).any()


def test_ficheiro_de_controlo(d):
    assert len(d["controlo"]) == 4
    assert d["controlo"].n_registos.tolist() == [135, 90, 3, 840]
