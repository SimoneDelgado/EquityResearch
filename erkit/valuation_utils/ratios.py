"""Analisi di bilancio: indici, DuPont, ROIC, qualita' degli utili.

Le stesse formule sono nel foglio Ratios del modello. Le proxy usate dove il
bilancio per natura non da' la voce richiesta (es. costo del venduto) sono
dichiarate nella docstring: in colloquio bisogna saperle difendere.
"""
from __future__ import annotations

from dataclasses import dataclass


def safe_div(a: float, b: float) -> float:
    return a / b if b else float("nan")


# --------------------------------------------------------------------------- DuPont / ROIC
def dupont(net_income: float, revenue: float, avg_assets: float, avg_equity: float) -> dict:
    """ROE = margine netto x rotazione dell'attivo x leva (attivo / patrimonio).

    Perche' scomporlo: due societa' con lo stesso ROE possono arrivarci con
    margini alti e poca leva o margini bassi e molta leva; il rischio e' diverso.
    """
    margin = safe_div(net_income, revenue)
    turnover = safe_div(revenue, avg_assets)
    leverage = safe_div(avg_assets, avg_equity)
    return {"net_margin": margin, "asset_turnover": turnover, "leverage": leverage, "roe": margin * turnover * leverage}


def roic(ebit: float, tax_rate: float, avg_invested_capital: float) -> float:
    """ROIC = NOPAT / capitale investito netto medio, con NOPAT = EBIT x (1 - t).

    E' l'indice che decide se la crescita crea valore: crescere con ROIC < WACC
    distrugge valore.
    """
    return safe_div(ebit * (1 - tax_rate), avg_invested_capital)


def working_capital_days(revenue: float, cogs: float, receivables: float, inventories: float, payables: float, purchases: float | None = None) -> dict:
    """DSO, DIO, DPO e ciclo di cassa.

    DSO = crediti / ricavi x 365; DIO = magazzino / costo del venduto x 365;
    DPO = debiti / acquisti x 365 (acquisti = costo del venduto se non disponibili).
    Perche' in giorni: i giorni sono stabili quando l'azienda cresce, le cifre
    assolute no; proiettare in giorni lega il circolante ai volumi.
    """
    purchases = cogs if purchases is None else purchases
    dso = safe_div(receivables, revenue) * 365
    dio = safe_div(inventories, abs(cogs)) * 365
    dpo = safe_div(payables, abs(purchases)) * 365
    return {"dso": dso, "dio": dio, "dpo": dpo, "cash_conversion_cycle": dso + dio - dpo}


def balance_from_days(days: float, base: float) -> float:
    """Saldo di circolante dai giorni: base annua / 365 x giorni (formula del forecast)."""
    return abs(base) / 365 * days


def cash_conversion(fcf: float, ebitda: float) -> float:
    """Conversione EBITDA -> FCF: quanta parte dell'EBITDA diventa cassa libera."""
    return safe_div(fcf, ebitda)


def interest_coverage(ebit: float, interest_expense: float) -> float:
    return safe_div(ebit, abs(interest_expense))


# --------------------------------------------------------------------------- Piotroski
@dataclass
class YearData:
    """Dati minimi di un anno per i punteggi di qualita' degli utili."""

    revenue: float
    cogs: float                 # proxy: materie prime + servizi (CE per natura)
    sga: float                  # proxy: personale + altri costi operativi
    net_income: float
    cfo: float
    total_assets: float
    current_assets: float
    current_liabilities: float
    long_term_debt: float
    receivables: float
    ppe: float
    depreciation: float
    shares: float
    retained_earnings: float     # proxy: patrimonio netto - capitale (se non disponibile: patrimonio netto)
    ebit: float
    total_liabilities: float
    book_equity: float
    securities: float = 0.0


def piotroski_f_score(cur: YearData, prev: YearData) -> dict:
    """Piotroski F-score (0-9): 9 test binari su redditivita', leva/liquidita', efficienza.

    Un punteggio alto (8-9) indica fondamentali in miglioramento; basso (0-2)
    in peggioramento. Nella nota serve come prova di qualita', non come segnale.
    """
    roa = safe_div(cur.net_income, prev.total_assets)
    roa_prev = safe_div(prev.net_income, prev.total_assets)
    tests = {
        "roa_positive": roa > 0,
        "cfo_positive": cur.cfo > 0,
        "roa_improving": roa > roa_prev,
        "accruals_cfo_gt_ni": cur.cfo > cur.net_income,
        "leverage_down": safe_div(cur.long_term_debt, cur.total_assets) < safe_div(prev.long_term_debt, prev.total_assets),
        "current_ratio_up": safe_div(cur.current_assets, cur.current_liabilities) > safe_div(prev.current_assets, prev.current_liabilities),
        "no_dilution": cur.shares <= prev.shares,
        "gross_margin_up": safe_div(cur.revenue - abs(cur.cogs), cur.revenue) > safe_div(prev.revenue - abs(prev.cogs), prev.revenue),
        "asset_turnover_up": safe_div(cur.revenue, prev.total_assets) > safe_div(prev.revenue, prev.total_assets),
    }
    return {"score": int(sum(tests.values())), "tests": tests}


def beneish_m_score(cur: YearData, prev: YearData) -> dict:
    """Beneish M-score (8 variabili): probabilita' di manipolazione degli utili.

    M > -1,78 e' la soglia usata comunemente come segnale di attenzione.
    Proxy: COGS = materie prime + servizi; SG&A = personale + altri costi.
    """
    def gm(y: YearData) -> float:
        return safe_div(y.revenue - abs(y.cogs), y.revenue)

    def aq(y: YearData) -> float:
        return 1 - safe_div(y.current_assets + y.ppe + y.securities, y.total_assets)

    dsri = safe_div(safe_div(cur.receivables, cur.revenue), safe_div(prev.receivables, prev.revenue))
    gmi = safe_div(gm(prev), gm(cur))
    aqi = safe_div(aq(cur), aq(prev))
    sgi = safe_div(cur.revenue, prev.revenue)
    depi = safe_div(
        safe_div(abs(prev.depreciation), abs(prev.depreciation) + prev.ppe),
        safe_div(abs(cur.depreciation), abs(cur.depreciation) + cur.ppe),
    )
    sgai = safe_div(safe_div(abs(cur.sga), cur.revenue), safe_div(abs(prev.sga), prev.revenue))
    lvgi = safe_div(
        safe_div(cur.current_liabilities + cur.long_term_debt, cur.total_assets),
        safe_div(prev.current_liabilities + prev.long_term_debt, prev.total_assets),
    )
    tata = safe_div(cur.net_income - cur.cfo, cur.total_assets)
    m = (
        -4.84 + 0.920 * dsri + 0.528 * gmi + 0.404 * aqi + 0.892 * sgi
        + 0.115 * depi - 0.172 * sgai + 4.679 * tata - 0.327 * lvgi
    )
    comps = {"dsri": dsri, "gmi": gmi, "aqi": aqi, "sgi": sgi, "depi": depi, "sgai": sgai, "lvgi": lvgi, "tata": tata}
    return {"m_score": m, "components": comps, "flag": m > -1.78}


def altman_z_prime(y: YearData) -> dict:
    """Altman Z' (versione 1983 con patrimonio contabile, adatta anche a non quotate).

    Z' = 0,717 X1 + 0,847 X2 + 3,107 X3 + 0,420 X4 + 0,998 X5
      X1 = circolante netto / attivo; X2 = utili trattenuti / attivo;
      X3 = EBIT / attivo; X4 = patrimonio netto / passivita' totali; X5 = ricavi / attivo.
    Zone: > 2,9 sicura; 1,23-2,9 grigia; < 1,23 di stress.
    Perche' Z' e non Z: lo storico usa il patrimonio contabile per tutti gli anni,
    mentre la capitalizzazione e' nota solo alla data di valutazione.
    """
    ta = y.total_assets
    x1 = safe_div(y.current_assets - y.current_liabilities, ta)
    x2 = safe_div(y.retained_earnings, ta)
    x3 = safe_div(y.ebit, ta)
    x4 = safe_div(y.book_equity, y.total_liabilities)
    x5 = safe_div(y.revenue, ta)
    z = 0.717 * x1 + 0.847 * x2 + 3.107 * x3 + 0.420 * x4 + 0.998 * x5
    zone = "sicura" if z > 2.9 else ("grigia" if z >= 1.23 else "stress")
    return {"z": z, "zone": zone, "x": [x1, x2, x3, x4, x5]}
