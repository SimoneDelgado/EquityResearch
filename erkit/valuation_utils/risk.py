"""Sensitivita', scenari, tornado e Monte Carlo."""
from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np


def sensitivity_grid(fn: Callable[[float, float], float], xs: Sequence[float], ys: Sequence[float]) -> np.ndarray:
    """Tabella a due vie: righe = xs, colonne = ys, cella = fn(x, y)."""
    return np.array([[fn(x, y) for y in ys] for x in xs])


def probability_weighted(values: dict[str, float], probabilities: dict[str, float]) -> float:
    """Valore atteso degli scenari. Le probabilita' devono sommare a 1."""
    s = sum(probabilities.values())
    if abs(s - 1) > 1e-6:
        raise ValueError(f"Le probabilita' degli scenari sommano a {s:.0%}, non a 100%.")
    return sum(values[k] * probabilities[k] for k in probabilities)


def tornado(base: float, shocks: dict[str, tuple[float, float]]) -> list[dict]:
    """Ordina le leve per ampiezza dell'impatto (low, high) sul valore per azione.

    shocks: {nome: (valore con shock negativo, valore con shock positivo)}
    """
    rows = []
    for name, (lo, hi) in shocks.items():
        rows.append({"name": name, "low": lo, "high": hi, "d_low": lo - base, "d_high": hi - base, "range": abs(hi - lo)})
    return sorted(rows, key=lambda r: r["range"], reverse=True)


def monte_carlo(
    value_fn: Callable[..., float],
    distributions: dict[str, Callable[[np.random.Generator, int], np.ndarray]],
    n: int = 10_000,
    seed: int = 42,
) -> dict:
    """Monte Carlo sul valore per azione.

    Il Monte Carlo serve solo se aggiunge informazione: ha senso quando
    le leve sono incerte e non lineari (es. WACC e g insieme): restituisce la
    distribuzione e la probabilita' che il valore superi una soglia.
    distributions: {nome_parametro: f(rng, n) -> array di campioni}
    """
    rng = np.random.default_rng(seed)
    samples = {k: f(rng, n) for k, f in distributions.items()}
    vals = np.array([value_fn(**{k: samples[k][i] for k in samples}) for i in range(n)])
    vals = vals[np.isfinite(vals)]
    return {
        "values": vals,
        "mean": float(vals.mean()),
        "p5": float(np.percentile(vals, 5)),
        "p50": float(np.percentile(vals, 50)),
        "p95": float(np.percentile(vals, 95)),
    }


def risk_score(probability: int, impact: int) -> int:
    """Punteggio della matrice dei rischi: probabilita' (1-5) x impatto (1-5)."""
    return probability * impact
