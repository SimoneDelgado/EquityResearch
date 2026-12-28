"""Esito della valutazione e formattazione dei numeri.

PERCHE' NON C'E' UN RATING BUY/HOLD/SELL
----------------------------------------
La CFA Research Challenge usa Buy (> +10%), Hold (tra -10% e +10%) e Sell
(< -10%) con un target price. Pubblicare un giudizio del genere su un titolo
reale puo' configurare una "raccomandazione di investimento" ai sensi del
Regolamento UE 596/2014 (MAR) e del Regolamento delegato 2016/958. Per questo,
in modalita' `educational` (default), le parole cambiano:

    rating         ->  esito della valutazione, descrittivo e neutrale
    target price   ->  valore per azione stimato (fair value) a 12 mesi
    upside         ->  scostamento tra valore stimato e prezzo

Le soglie restano +10% / -10%, ma l'etichetta descrive un confronto numerico
e non suggerisce un'azione. La modalita' `challenge` ripristina Buy/Hold/Sell
solo per uso privato (es. consegna alla Research Challenge).
"""
from __future__ import annotations

LABELS = {
    "educational": {
        "high": "Valore stimato superiore al prezzo",
        "mid": "Valore stimato in linea con il prezzo",
        "low": "Valore stimato inferiore al prezzo",
    },
    "challenge": {"high": "BUY", "mid": "HOLD", "low": "SELL"},
}


def gap(fair_value: float, price: float) -> float:
    """Scostamento percentuale del valore stimato rispetto al prezzo."""
    return fair_value / price - 1


def valuation_outcome(gap_: float, high: float = 0.10, low: float = -0.10, mode: str = "educational") -> str:
    """Classifica lo scostamento con le soglie dichiarate (stessa formula del foglio Football)."""
    labels = LABELS[mode]
    if gap_ > high:
        return labels["high"]
    if gap_ < low:
        return labels["low"]
    return labels["mid"]


# --------------------------------------------------------------------------- formati della nota
# Formati: milioni con una cifra decimale, prezzi con due, percentuali con una, multipli con la x.
def _it(s: str) -> str:
    """Converte 1,234.5 (formato inglese) in 1.234,5 (formato italiano)."""
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def fmt_m(x: float | None, decimals: int = 1) -> str:
    if x is None or x != x:
        return "n.d."
    s = _it(f"{abs(x):,.{decimals}f}")
    return f"({s})" if x < 0 else s


def fmt_price(x: float | None) -> str:
    return "n.d." if x is None or x != x else _it(f"{x:,.2f}")


def fmt_pct(x: float | None, decimals: int = 1, sign: bool = False) -> str:
    if x is None or x != x:
        return "n.d."
    s = f"{x * 100:+,.{decimals}f}%" if sign else f"{x * 100:,.{decimals}f}%"
    return _it(s)


def fmt_mult(x: float | None) -> str:
    return "n.d." if x is None or x != x else _it(f"{x:,.1f}") + "x"


def fmt_bp(x: float | None) -> str:
    return "n.d." if x is None or x != x else f"{x * 10000:+.0f} bp"
