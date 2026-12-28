"""Valutazione relativa: multipli dei peer, statistiche, regressione."""
from __future__ import annotations

from collections.abc import Sequence

import numpy as np


def multiple(numerator: float, denominator: float) -> float:
    """Multiplo con protezione: denominatore <= 0 -> NaN (un P/E su utili negativi non ha senso)."""
    return numerator / denominator if denominator and denominator > 0 else float("nan")


def enterprise_value(market_cap: float, net_debt: float, minorities: float = 0.0, investments: float = 0.0, pensions: float = 0.0) -> float:
    """EV = capitalizzazione + debito netto + minoranze + pensioni - partecipazioni.

    Le stesse voci del ponte usato nel DCF: numeratore del multiplo e ponte
    devono essere coerenti, altrimenti si confrontano grandezze diverse.
    """
    return market_cap + net_debt + minorities + pensions - investments


def summary_stats(values: Sequence[float], include: Sequence[bool] | None = None) -> dict:
    """Media, mediana e quartili dei multipli dei peer inclusi.

    Perche' la mediana come riferimento: un singolo peer con multiplo anomalo
    (tipicamente un errore di dato) sposta la media ma non la mediana.
    """
    v = np.asarray(values, dtype=float)
    if include is not None:
        v = v[np.asarray(include, dtype=bool)]
    v = v[~np.isnan(v)]
    if len(v) == 0:
        return {"n": 0, "mean": np.nan, "median": np.nan, "q1": np.nan, "q3": np.nan, "min": np.nan, "max": np.nan}
    # QUARTILE di Excel = metodo "inclusive" = percentile lineare di numpy
    return {
        "n": int(len(v)),
        "mean": float(v.mean()),
        "median": float(np.median(v)),
        "q1": float(np.percentile(v, 25)),
        "q3": float(np.percentile(v, 75)),
        "min": float(v.min()),
        "max": float(v.max()),
    }


def implied_value_per_share_ev_multiple(metric: float, multiple_: float, net_debt_bridge: float, shares: float) -> float:
    """Valore per azione da un multiplo di EV: (metrica x multiplo - ponte) / azioni."""
    return (metric * multiple_ - net_debt_bridge) / shares


def implied_value_per_share_pe(eps: float, pe: float) -> float:
    return eps * pe


def regression_implied_multiple(x_peers: Sequence[float], y_peers: Sequence[float], x_target: float) -> dict:
    """Regressione multiplo vs fondamentale (es. EV/EBITDA vs margine, P/BV vs ROE).

    Perche': un peer con margine piu' alto merita un multiplo piu' alto; la
    regressione corregge il confronto per questa differenza.
    """
    x = np.asarray(x_peers, dtype=float)
    y = np.asarray(y_peers, dtype=float)
    m = ~(np.isnan(x) | np.isnan(y))
    x, y = x[m], y[m]
    slope, intercept = np.polyfit(x, y, 1)
    yhat = intercept + slope * x
    r2 = 1 - ((y - yhat) ** 2).sum() / ((y - y.mean()) ** 2).sum()
    return {"slope": float(slope), "intercept": float(intercept), "r2": float(r2), "implied": float(intercept + slope * x_target)}


def historical_band(values: Sequence[float]) -> dict:
    """Media storica del multiplo +/- 1 deviazione standard campionaria (STDEV.S di Excel)."""
    v = np.asarray(values, dtype=float)
    mu, sd = float(v.mean()), float(v.std(ddof=1))
    return {"mean": mu, "sd": sd, "low": mu - sd, "high": mu + sd}
