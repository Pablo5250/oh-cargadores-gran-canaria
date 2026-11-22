"""Tests del recocido simulado: forma común, presupuesto, reproducibilidad y cotas."""

import numpy as np
import pytest

from src.metaheuristicas import recocido_simulado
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
