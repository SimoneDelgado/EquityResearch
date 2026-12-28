"""Costo del capitale (foglio WACC del modello).

Ogni funzione replica una formula del foglio WACC del modello Excel, cosi' si
puo' verificare il modello in Python e usare le stesse formule nei notebook.
"""
from __future__ import annotations

from collections.abc import Sequence

import numpy as np

# Tabella del rating sintetico (Damodaran, grandi imprese non finanziarie).
# Colonne: interest coverage minimo, rating, spread sul risk-free.
# Perche' serve: molte mid cap non hanno un rating pubblico; il rating
# sintetico ricava lo spread dalla capacita' di pagare gli interessi
# (EBIT / oneri finanziari). I valori sono indicativi e vanno aggiornati alla
# data di valutazione dalla fonte (pages.stern.nyu.edu/~adamodar).
SYNTHETIC_RATING_TABLE: list[tuple[float, str, float]] = [
    (8.50, "AAA", 0.0059),
    (6.50, "AA", 0.0070),
    (5.50, "A+", 0.0092),
    (4.25, "A", 0.0107),
    (3.00, "A-", 0.0121),
    (2.50, "BBB", 0.0147),
    (2.25, "BB+", 0.0174),
    (2.00, "BB", 0.0221),
    (1.75, "B+", 0.0277),
    (1.50, "B", 0.0314),
    (1.25, "B-", 0.0367),
    (0.80, "CCC", 0.0594),
    (0.65, "CC", 0.0961),
    (0.20, "C", 0.1336),
    (-1e9, "D", 0.1800),
]


def capm_cost_of_equity(rf: float, beta: float, erp: float, crp: float = 0.0) -> float:
    """Ke = Rf + beta x ERP + premio paese.

    Il premio paese (CRP) si aggiunge per intero se l'esposizione e' quella del
    paese di riferimento; se l'esposizione e' diversa va ponderato per ricavi
    (non per sede legale) prima di passarlo qui.
    """
    return rf + beta * erp + crp


def regression_beta(stock_returns: Sequence[float], index_returns: Sequence[float]) -> dict:
    """Beta di regressione (OLS) dei rendimenti del titolo su quelli dell'indice.

    Restituisce beta, alfa, R^2, errore standard del beta e numero di osservazioni.
    Perche' l'errore standard: un beta di regressione con errore 0,3 non e'
    un'informazione precisa; e' la ragione per cui si confronta con il bottom-up.
    """
    y = np.asarray(stock_returns, dtype=float)
    x = np.asarray(index_returns, dtype=float)
    mask = ~(np.isnan(x) | np.isnan(y))
    x, y = x[mask], y[mask]
    n = len(x)
    if n < 3:
        raise ValueError("Servono almeno 3 osservazioni per la regressione.")
    xm, ym = x.mean(), y.mean()
    sxx = ((x - xm) ** 2).sum()
    beta = ((x - xm) * (y - ym)).sum() / sxx
    alpha = ym - beta * xm
    resid = y - (alpha + beta * x)
    ss_res = (resid**2).sum()
    ss_tot = ((y - ym) ** 2).sum()
    r2 = 1 - ss_res / ss_tot if ss_tot else float("nan")
    se_beta = np.sqrt(ss_res / (n - 2) / sxx) if n > 2 else float("nan")
    return {"beta": float(beta), "alpha": float(alpha), "r2": float(r2), "se_beta": float(se_beta), "n": n}


def blume_adjusted_beta(raw_beta: float) -> float:
    """Beta aggiustato di Blume: 2/3 x beta grezzo + 1/3 x 1.

    Perche': i beta stimati tendono a tornare verso 1 nel tempo; l'aggiustamento
    corregge in parte l'errore di stima (stessa convenzione di Bloomberg).
    """
    return 0.67 * raw_beta + 0.33


def unlever_beta(levered_beta: float, debt_to_equity: float, tax_rate: float) -> float:
    """Beta unlevered (Hamada): beta_u = beta_L / (1 + (1 - t) x D/E).

    Toglie l'effetto della leva finanziaria di ciascun peer per ottenere il
    rischio del solo business, confrontabile tra societa' con leve diverse.
    """
    return levered_beta / (1 + (1 - tax_rate) * debt_to_equity)


def relever_beta(unlevered_beta: float, debt_to_equity: float, tax_rate: float) -> float:
    """Beta rilevato alla struttura target: beta_L = beta_u x (1 + (1 - t) x D/E)."""
    return unlevered_beta * (1 + (1 - tax_rate) * debt_to_equity)


def bottom_up_beta(
    peer_betas: Sequence[float],
    peer_de: Sequence[float],
    peer_tax: Sequence[float],
    target_de: float,
    tax_rate: float,
) -> dict:
    """Beta bottom-up: mediana dei beta unlevered dei peer, rilevata alla struttura target.

    Perche' la mediana: e' robusta agli outlier (un peer con beta 2,5 per un
    evento specifico non sposta il risultato). Perche' bottom-up: la media di
    molte stime rumorose ha un errore molto piu' basso della singola regressione.
    """
    unlev = [unlever_beta(b, de, t) for b, de, t in zip(peer_betas, peer_de, peer_tax)]
    bu = float(np.median(unlev))
    return {"unlevered": unlev, "median_unlevered": bu, "relevered": relever_beta(bu, target_de, tax_rate)}


def synthetic_rating(interest_coverage: float) -> tuple[str, float]:
    """Rating e spread dal rapporto EBIT / oneri finanziari (tabella sopra)."""
    for threshold, rating, spread in SYNTHETIC_RATING_TABLE:
        if interest_coverage >= threshold:
            return rating, spread
    return SYNTHETIC_RATING_TABLE[-1][1], SYNTHETIC_RATING_TABLE[-1][2]


def after_tax_cost_of_debt(kd_pre_tax: float, marginal_tax_rate: float) -> float:
    """Kd netto = Kd lordo x (1 - aliquota marginale).

    Si usa l'aliquota MARGINALE perche' lo scudo fiscale degli interessi si
    misura sull'ultimo euro di imponibile.
    """
    return kd_pre_tax * (1 - marginal_tax_rate)


def wacc(ke: float, kd_after_tax: float, debt_weight: float) -> float:
    """WACC = Ke x E/(D+E) + Kd netto x D/(D+E), con pesi TARGET a valori di mercato.

    Perche' target e non attuali: il WACC sconta flussi lunghi molti anni; la
    struttura rilevante e' quella a cui la societa' tende, non la fotografia di oggi.
    """
    if not 0 <= debt_weight < 1:
        raise ValueError("Il peso del debito deve essere tra 0 e 1.")
    return ke * (1 - debt_weight) + kd_after_tax * debt_weight


def debt_to_equity_from_weight(debt_weight: float) -> float:
    """D/E coerente con un peso D/(D+E)."""
    return debt_weight / (1 - debt_weight)
