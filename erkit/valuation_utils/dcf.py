"""Valutazione intrinseca: DCF FCFF, terminal value, ponte EV -> equity, reverse DCF.

Le funzioni replicano i fogli DCF, Reverse_DCF e Sensitivity del modello Excel.
Convenzioni:

* una sola data di valutazione; ogni flusso e' attualizzato a quella data;
* mid-year convention: i flussi di un anno arrivano in media a meta' anno;
* il primo anno di forecast puo' essere gia' in parte trascorso (stub): si
  conta solo la quota di flusso successiva alla data di valutazione;
* terminal value calcolato due volte (perpetuita' e multiplo di uscita) e
  confrontato tramite g implicito e multiplo implicito.
"""
from __future__ import annotations

import datetime as dt
from collections.abc import Sequence
from dataclasses import dataclass, field

DAYS_PER_YEAR = 365  # stessa convenzione del nome DaysYear nel modello Excel


# --------------------------------------------------------------------------- tempi
def discount_timing(
    valuation_date: dt.date, fy_ends: Sequence[dt.date], mid_year: bool = True
) -> list[dict]:
    """Per ogni anno di forecast: quota di flusso dopo la data, anni a fine esercizio, anni di sconto.

    end_frac = anni tra data di valutazione e fine esercizio (minimo 0)
    frac     = quota dell'anno successiva alla data (tra 0 e 1): il flusso dell'anno
               viene moltiplicato per questa quota (stub period)
    t_disc   = end_frac - frac/2 con mid-year, altrimenti end_frac
    """
    out = []
    for d in fy_ends:
        end_frac = max(0.0, (d - valuation_date).days / DAYS_PER_YEAR)
        frac = min(1.0, end_frac)
        t_disc = end_frac - frac / 2 if mid_year else end_frac
        out.append({"end_frac": end_frac, "frac": frac, "t_disc": t_disc})
    return out


def discount_factors(t_disc: Sequence[float], rates: Sequence[float] | float) -> list[float]:
    """Fattori di sconto cumulati, ammettendo un WACC diverso per anno.

    DF_t = DF_t-1 / (1 + WACC_t) ^ (t_t - t_t-1). Con WACC costante equivale a
    1 / (1 + WACC) ^ t, ma permette un WACC diverso anno per anno.
    """
    if isinstance(rates, (int, float)):
        rates = [float(rates)] * len(t_disc)
    dfs, prev_t, prev_df = [], 0.0, 1.0
    for t, r in zip(t_disc, rates):
        df = prev_df / (1 + r) ** (t - prev_t)
        dfs.append(df)
        prev_t, prev_df = t, df
    return dfs


# --------------------------------------------------------------------------- terminal value
def gordon_terminal_value(fcff_next: float, wacc: float, g: float) -> float:
    """TV = FCFF_{N+1} / (WACC - g). Richiede WACC > g (altrimenti il valore e' infinito)."""
    if wacc <= g:
        raise ValueError("WACC deve essere maggiore di g.")
    return fcff_next / (wacc - g)


def kvd_terminal_fcff(nopat_next: float, g: float, ronic: float) -> float:
    """FCFF normalizzato del terminal con la formula value driver (KVD, McKinsey).

    FCFF = NOPAT_{N+1} x (1 - g / RONIC)

    Perche': crescere costa. Per crescere al tasso g investendo a un rendimento
    RONIC bisogna reinvestire g/RONIC del NOPAT (g = RONIC x tasso di reinvestimento).
    Evita un errore frequente: terminal value in crescita con capex sotto gli ammortamenti.
    """
    if ronic <= 0:
        raise ValueError("RONIC deve essere positivo.")
    return nopat_next * (1 - g / ronic)


def implied_reinvestment_rate(g: float, ronic: float) -> float:
    """Tasso di reinvestimento coerente con g e RONIC: g / RONIC."""
    return g / ronic


def value_driver_growth(ronic: float, reinvestment_rate: float) -> float:
    """g = RONIC x tasso di reinvestimento (formula usata da Dom Development: 0,97%)."""
    return ronic * reinvestment_rate


def exit_multiple_terminal_value(metric_n: float, multiple: float) -> float:
    """TV = EBITDA (o altra metrica) dell'anno N x multiplo di uscita."""
    return metric_n * multiple


def implied_exit_multiple(tv_perpetuity: float, ebitda_n: float) -> float:
    """Multiplo EV/EBITDA implicito nel TV da perpetuita': serve a capire se g e' plausibile."""
    return tv_perpetuity / ebitda_n


def implied_perpetual_growth(tv_exit: float, fcff_n: float, wacc: float) -> float:
    """g implicito nel TV da multiplo: risolve TV = FCFF_N x (1+g)/(WACC-g) per g."""
    return (tv_exit * wacc - fcff_n) / (tv_exit + fcff_n)


# --------------------------------------------------------------------------- ponte EV -> equity
@dataclass
class EVBridge:
    """Ponte dall'enterprise value al valore dell'equity (tutte le voci, non solo il debito netto).

    Ogni voce e' alla data dell'ultimo stato patrimoniale disponibile prima
    della data di valutazione. Pensioni al netto d'imposta.
    """

    financial_debt: float = 0.0
    lease_liabilities: float = 0.0
    pensions: float = 0.0
    pension_tax_rate: float = 0.0
    minorities: float = 0.0
    investments: float = 0.0
    cash: float = 0.0
    other_adjustments: float = 0.0  # positivo = aggiunge valore all'equity

    @property
    def net_debt(self) -> float:
        """Posizione finanziaria netta inclusi leasing IFRS 16 (convenzione del modello)."""
        return self.financial_debt + self.lease_liabilities - self.cash

    def equity_value(self, ev: float) -> float:
        return (
            ev
            - self.financial_debt
            - self.lease_liabilities
            - self.pensions * (1 - self.pension_tax_rate)
            - self.minorities
            + self.investments
            + self.cash
            + self.other_adjustments
        )


def fair_value_12m(value_per_share_today: float, ke: float, dps_next_12m: float, months: int = 12) -> float:
    """Valore per azione a 12 mesi = valore oggi x (1 + Ke)^(mesi/12) - dividendi attesi.

    Perche': chi detiene l'azione si aspetta di essere remunerato al costo
    dell'equity; parte della remunerazione arriva come dividendo, che quindi va
    tolto dal valore futuro.
    """
    return value_per_share_today * (1 + ke) ** (months / 12) - dps_next_12m


# --------------------------------------------------------------------------- DCF completo
@dataclass
class DCFResult:
    pv_fcff: float
    pv_tv_perpetuity: float
    pv_tv_exit: float
    pv_tv: float
    ev: float
    tv_share: float
    tv_perpetuity: float
    tv_exit: float
    implied_exit_multiple: float
    implied_g: float
    details: list[dict] = field(default_factory=list)


def dcf_fcff(
    fcff: Sequence[float],
    ebitda_n: float,
    nopat_next: float,
    timing: Sequence[dict],
    wacc: float | Sequence[float],
    g: float,
    exit_multiple: float,
    perpetuity_weight: float = 0.5,
    ronic: float | None = None,
) -> DCFResult:
    """EV con DCF FCFF, stub period, mid-year, doppio terminal value.

    fcff        FCFF per anno di forecast (anno pieno; lo stub e' applicato qui)
    ebitda_n    EBITDA dell'ultimo anno esplicito (per il multiplo di uscita)
    nopat_next  NOPAT dell'anno N+1 per il terminal normalizzato (KVD)
    timing      output di discount_timing
    wacc        costante o lista per anno
    ronic       None = RONIC uguale al WACC terminale
    """
    rates = [wacc] * len(fcff) if isinstance(wacc, (int, float)) else list(wacc)
    t_disc = [t["t_disc"] for t in timing]
    dfs = discount_factors(t_disc, rates)
    details, pv_sum = [], 0.0
    for f, t, df in zip(fcff, timing, dfs):
        pv = f * t["frac"] * df
        pv_sum += pv
        details.append({"fcff": f, "frac": t["frac"], "t_disc": t["t_disc"], "df": df, "pv": pv})
    w_n = rates[-1]
    r = ronic if ronic is not None else w_n
    fcff_tv = kvd_terminal_fcff(nopat_next, g, r)
    tv_p = gordon_terminal_value(fcff_tv, w_n, g)
    tv_x = exit_multiple_terminal_value(ebitda_n, exit_multiple)
    # perpetuita': stesso istante medio dei flussi dell'anno N (coerente con mid-year);
    # multiplo: fine anno N (momento della "vendita" ipotetica).
    df_n_mid = dfs[-1]
    df_n_end = df_n_mid / (1 + w_n) ** (timing[-1]["end_frac"] - timing[-1]["t_disc"])
    pv_tv_p = tv_p * df_n_mid
    pv_tv_x = tv_x * df_n_end
    pv_tv = perpetuity_weight * pv_tv_p + (1 - perpetuity_weight) * pv_tv_x
    ev = pv_sum + pv_tv
    return DCFResult(
        pv_fcff=pv_sum,
        pv_tv_perpetuity=pv_tv_p,
        pv_tv_exit=pv_tv_x,
        pv_tv=pv_tv,
        ev=ev,
        tv_share=pv_tv / ev if ev else float("nan"),
        tv_perpetuity=tv_p,
        tv_exit=tv_x,
        implied_exit_multiple=implied_exit_multiple(tv_p, ebitda_n),
        implied_g=implied_perpetual_growth(tv_x, fcff[-1], w_n),
        details=details,
    )


# --------------------------------------------------------------------------- reverse DCF
def simple_dcf_value(
    revenue0: float,
    cagr: float,
    margin0: float,
    margin_target: float,
    years: int,
    tax: float,
    sales_to_capital: float,
    wacc: float,
    g: float,
    ronic: float | None = None,
) -> float:
    """EV di un DCF semplificato a parametri (usato dal reverse DCF).

    Ricavi_t = R0 x (1+CAGR)^t; margine EBIT lineare da m0 a m_target in N anni;
    reinvestimento = delta ricavi / (sales-to-capital); mid-year; Gordon su NOPAT
    normalizzato con reinvestimento g/RONIC (RONIC = WACC se non indicato, ipotesi prudente).
    Versione didattica senza stub, senza ponte alla data e senza multiplo di uscita; il foglio
    Reverse_DCF usa la stessa logica ma con i tempi del DCF completo, la base del primo anno di
    forecast e il terminal 50/50 perpetuita'/multiplo, ed e' controllato contro il DCF (entro 10%).
    """
    pv = 0.0
    rev_prev = revenue0
    fcff_n = nopat_n = 0.0
    for t in range(1, years + 1):
        rev = revenue0 * (1 + cagr) ** t
        m = margin0 + (margin_target - margin0) * t / years
        nopat = rev * m * (1 - tax)
        fcff = nopat - (rev - rev_prev) / sales_to_capital
        pv += fcff / (1 + wacc) ** (t - 0.5)
        rev_prev = rev
        fcff_n, nopat_n = fcff, nopat
    r = wacc if ronic is None else ronic
    tv = nopat_n * (1 + g) * (1 - g / r) / (wacc - g)
    return pv + tv / (1 + wacc) ** (years - 0.5)


def reverse_dcf_implied_cagr(
    target_ev: float,
    lo: float = -0.10,
    hi: float = 0.30,
    tol: float = 1e-7,
    **params,
) -> float:
    """CAGR dei ricavi che rende l'EV del DCF semplificato pari all'EV di mercato.

    E' la domanda del reverse DCF: "quale crescita sta scontando il prezzo?"
    (Cargojet: il mercato sconta il 6% di CAGR). Ricerca per bisezione,
    perche' l'EV e' monotono crescente nel CAGR quando il margine supera il
    costo del reinvestimento.
    """
    f = lambda c: simple_dcf_value(cagr=c, **params) - target_ev  # noqa: E731
    flo, fhi = f(lo), f(hi)
    if flo * fhi > 0:
        raise ValueError("Il CAGR implicito non e' nell'intervallo di ricerca.")
    for _ in range(200):
        mid = (lo + hi) / 2
        fm = f(mid)
        if abs(fm) < tol:
            return mid
        if flo * fm < 0:
            hi, fhi = mid, fm
        else:
            lo, flo = mid, fm
    return (lo + hi) / 2
