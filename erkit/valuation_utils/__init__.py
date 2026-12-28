"""Libreria di funzioni finanziarie pure (senza Excel).

Ogni funzione replica una formula del modello Excel: serve a verificare il
modello (test con risultato noto), a fare analisi rapide nei notebook e a
spiegare in colloquio cosa fa ogni cella. Moduli:

    cost_of_capital  CAPM, beta (regressione, Blume, bottom-up), rating sintetico, WACC
    dcf              tempi di sconto, terminal value, KVD, ponte EV->equity, reverse DCF
    ratios           DuPont, ROIC, giorni di circolante, Piotroski, Beneish, Altman Z'
    relative         multipli, statistiche dei peer, regressione, bande storiche
    options          treasury stock method, Black-Scholes
    risk             sensitivita', scenari, tornado, Monte Carlo
    outcome          esito neutrale della valutazione e formati dei numeri
"""
from erkit.valuation_utils.cost_of_capital import (
    after_tax_cost_of_debt,
    blume_adjusted_beta,
    bottom_up_beta,
    capm_cost_of_equity,
    regression_beta,
    relever_beta,
    synthetic_rating,
    unlever_beta,
    wacc,
)
from erkit.valuation_utils.dcf import (
    EVBridge,
    dcf_fcff,
    discount_factors,
    discount_timing,
    fair_value_12m,
    gordon_terminal_value,
    implied_exit_multiple,
    implied_perpetual_growth,
    kvd_terminal_fcff,
    reverse_dcf_implied_cagr,
    simple_dcf_value,
    value_driver_growth,
)
from erkit.valuation_utils.options import black_scholes_call, diluted_shares, treasury_stock_method
from erkit.valuation_utils.outcome import fmt_m, fmt_mult, fmt_pct, fmt_price, gap, valuation_outcome
from erkit.valuation_utils.ratios import (
    YearData,
    altman_z_prime,
    beneish_m_score,
    dupont,
    piotroski_f_score,
    roic,
    working_capital_days,
)
from erkit.valuation_utils.relative import historical_band, regression_implied_multiple, summary_stats
from erkit.valuation_utils.risk import monte_carlo, probability_weighted, sensitivity_grid, tornado

__all__ = [name for name in dir() if not name.startswith("_")]
