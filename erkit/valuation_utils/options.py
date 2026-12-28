"""Diluizione: treasury stock method e Black-Scholes per le azioni potenzialmente diluitive."""
from __future__ import annotations

import math


def treasury_stock_method(price: float, options: float, strike: float) -> float:
    """Azioni aggiuntive con il treasury stock method.

    Se le opzioni sono in the money, la societa' incassa options x strike e con
    quella cassa riacquista azioni al prezzo corrente: le azioni nette emesse
    sono options x (1 - strike / prezzo). Fuori dal denaro: zero.
    """
    if price <= 0 or price <= strike:
        return 0.0
    return options * (price - strike) / price


def diluted_shares(basic: float, price: float, options: float, strike: float) -> float:
    return basic + treasury_stock_method(price, options, strike)


def _norm_cdf(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def black_scholes_call(spot: float, strike: float, years: float, rate: float, vol: float, dividend_yield: float = 0.0) -> float:
    """Valore di una call europea (Black-Scholes-Merton con dividend yield).

    Perche' oltre al TSM: il TSM ignora il valore temporale delle opzioni; per
    piani consistenti (Dom Development) si sottrae all'equity il valore delle
    opzioni calcolato con Black-Scholes.
    """
    if years <= 0 or vol <= 0:
        return max(0.0, spot - strike)
    d1 = (math.log(spot / strike) + (rate - dividend_yield + vol**2 / 2) * years) / (vol * math.sqrt(years))
    d2 = d1 - vol * math.sqrt(years)
    return spot * math.exp(-dividend_yield * years) * _norm_cdf(d1) - strike * math.exp(-rate * years) * _norm_cdf(d2)
