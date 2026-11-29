"""Tests del recocido simulado: forma común, presupuesto, reproducibilidad y cotas."""

import numpy as np
import pytest

from src.metaheuristicas import _cruce_union, algoritmo_genetico, recocido_simulado
from src.modelo import cargar_datos, coste_pmediana


@pytest.fixture
def pequeno():
    """Instancia sintética pequeña (60 secciones x 25 candidatos) para tests rápidos."""
    g = np.random.default_rng(0)
    return g.integers(10, 1000, 60).astype(float), g.uniform(1, 30, (60, 25))


def test_forma_comun(pequeno):
    w, t = pequeno
    r = recocido_simulado(w, t, 5, np.random.default_rng(1), max_evals=500)
    assert set(r) == {"abiertos", "coste", "evals", "historial"}
    assert len(r["abiertos"]) == 5 and len(set(r["abiertos"])) == 5
    assert all(0 <= j < t.shape[1] for j in r["abiertos"])
    assert r["coste"] == pytest.approx(coste_pmediana(w, t, r["abiertos"]))


def test_presupuesto_e_historial(pequeno):
    w, t = pequeno
    r = recocido_simulado(w, t, 5, np.random.default_rng(1), max_evals=500)
    assert r["evals"] <= 500
    assert len(r["historial"]) == r["evals"]
    assert all(a >= b for a, b in zip(r["historial"], r["historial"][1:]))
    assert r["historial"][-1] == pytest.approx(r["coste"])


@pytest.mark.parametrize("max_evals", [1, 2, 15])
def test_presupuesto_minimo(pequeno, max_evals):
    w, t = pequeno
    r = recocido_simulado(w, t, 5, np.random.default_rng(1), max_evals=max_evals)
    assert 1 <= r["evals"] <= max_evals and len(r["abiertos"]) == 5


def test_reproducible(pequeno):
    w, t = pequeno
    a = recocido_simulado(w, t, 5, np.random.default_rng(7), max_evals=300)
    b = recocido_simulado(w, t, 5, np.random.default_rng(7), max_evals=300)
    assert a == b


def test_datos_reales_p10_entre_optimo_y_azar():
    w, t, _, _ = cargar_datos()
    r = recocido_simulado(w, t, 10, np.random.default_rng(42))
    assert r["coste"] >= 5.712464 - 1e-9  # nunca por debajo del óptimo de Pablo
    assert r["coste"] < 6.72  # mejor que la mejor solución al azar


# --- Algoritmo genético ---------------------------------------------------------


def test_ag_forma_comun(pequeno):
    w, t = pequeno
    r = algoritmo_genetico(w, t, 5, np.random.default_rng(1), max_evals=500)
    assert set(r) == {"abiertos", "coste", "evals", "historial"}
    assert len(r["abiertos"]) == 5 and len(set(r["abiertos"])) == 5
    assert all(0 <= j < t.shape[1] for j in r["abiertos"])
    assert r["coste"] == pytest.approx(coste_pmediana(w, t, r["abiertos"]))


def test_ag_presupuesto_e_historial(pequeno):
    w, t = pequeno
    r = algoritmo_genetico(w, t, 5, np.random.default_rng(1), max_evals=500)
    assert r["evals"] <= 500
    assert len(r["historial"]) == r["evals"]
    assert all(a >= b for a, b in zip(r["historial"], r["historial"][1:]))
    assert r["historial"][-1] == pytest.approx(r["coste"])


@pytest.mark.parametrize("max_evals", [1, 2, 15, 60])
def test_ag_presupuesto_minimo(pequeno, max_evals):
    w, t = pequeno
    r = algoritmo_genetico(w, t, 5, np.random.default_rng(1), max_evals=max_evals)
    assert 1 <= r["evals"] <= max_evals and len(r["abiertos"]) == 5


def test_ag_reproducible(pequeno):
    w, t = pequeno
    a = algoritmo_genetico(w, t, 5, np.random.default_rng(7), max_evals=300)
    b = algoritmo_genetico(w, t, 5, np.random.default_rng(7), max_evals=300)
    assert a == b


def test_cruce_union_mantiene_p_distintos_y_hereda():
    rng = np.random.default_rng(3)
    for _ in range(200):
        a = rng.choice(40, 8, replace=False)
        b = rng.choice(40, 8, replace=False)
        hijo = _cruce_union(a, b, rng)
        assert len(hijo) == 8 and len(set(hijo)) == 8
        assert set(hijo) <= set(a) | set(b)  # todo gen viene de algún padre
        assert set(a) & set(b) <= set(hijo)  # los comunes se heredan siempre


def test_ag_datos_reales_p10_entre_optimo_y_azar():
    w, t, _, _ = cargar_datos()
    r = algoritmo_genetico(w, t, 10, np.random.default_rng(42))
    assert r["coste"] >= 5.712464 - 1e-9
    assert r["coste"] < 6.72


def test_ag_no_reevalua_soluciones_repetidas(monkeypatch):
    """Ninguna evaluación se gasta en una solución ya evaluada (salvo agotar intentos)."""
    import src.metaheuristicas as m

    w, t, _, _ = cargar_datos()
    vistas = []

    def espia(w_, t_, abiertos):
        vistas.append(frozenset(int(j) for j in abiertos))
        return coste_pmediana(w_, t_, abiertos)

    monkeypatch.setattr(m, "coste_pmediana", espia)
    m.algoritmo_genetico(w, t, 10, np.random.default_rng(0), max_evals=3000)
    assert len(set(vistas)) / len(vistas) > 0.99
