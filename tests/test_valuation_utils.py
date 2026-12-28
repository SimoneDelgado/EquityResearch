"""Test con risultato noto: ogni valore atteso e' calcolato a mano nel commento."""
import datetime as dt
import math

import pytest

from erkit.valuation_utils import (
    EVBridge,
    after_tax_cost_of_debt,
    altman_z_prime,
    capm_cost_of_equity,
    dcf_fcff,
    discount_factors,
    discount_timing,
    fair_value_12m,
    gordon_terminal_value,
    kvd_terminal_fcff,
    piotroski_f_score,
    regression_beta,
    relever_beta,
    reverse_dcf_implied_cagr,
    simple_dcf_value,
    summary_stats,
    synthetic_rating,
    treasury_stock_method,
    unlever_beta,
    valuation_outcome,
    wacc,
)
from erkit.valuation_utils.cost_of_capital import blume_adjusted_beta
from erkit.valuation_utils.options import black_scholes_call
from erkit.valuation_utils.outcome import fmt_m, fmt_pct
from erkit.valuation_utils.ratios import YearData


def test_capm():
    # 3% + 1,2 x 5,5% + 0,5% = 10,1%
    assert capm_cost_of_equity(0.03, 1.2, 0.055, 0.005) == pytest.approx(0.101)


def test_unlever_relever_roundtrip():
    # 1,2 / (1 + 0,75 x 0,5) = 0,8727...; rilevato alla stessa leva torna 1,2
    bu = unlever_beta(1.2, 0.5, 0.25)
    assert bu == pytest.approx(1.2 / 1.375)
    assert relever_beta(bu, 0.5, 0.25) == pytest.approx(1.2)


def test_blume():
    assert blume_adjusted_beta(1.5) == pytest.approx(0.67 * 1.5 + 0.33)


def test_wacc():
    # 10% x 0,7 + 4% x (1 - 0,25) x 0,3 = 7% + 0,9% = 7,9%
    assert wacc(0.10, after_tax_cost_of_debt(0.04, 0.25), 0.30) == pytest.approx(0.079)


def test_regression_beta_exact():
    x = [0.01, -0.02, 0.03, 0.00, -0.01]
    y = [1.5 * v + 0.001 for v in x]
    r = regression_beta(y, x)
    assert r["beta"] == pytest.approx(1.5)
    assert r["r2"] == pytest.approx(1.0)


def test_synthetic_rating():
    assert synthetic_rating(12.0)[0] == "AAA"
    assert synthetic_rating(2.6)[0] == "BBB"
    assert synthetic_rating(-3)[0] == "D"


def test_gordon_and_kvd():
    # NOPAT 100, g 2%, RONIC 10% -> reinvestimento 20% -> FCFF 80; TV = 80 / (8% - 2%) = 1.333,33
    f = kvd_terminal_fcff(100, 0.02, 0.10)
    assert f == pytest.approx(80)
    assert gordon_terminal_value(f, 0.08, 0.02) == pytest.approx(1333.333, rel=1e-6)
    with pytest.raises(ValueError):
        gordon_terminal_value(10, 0.02, 0.03)


def test_discount_factors_constant_equals_closed_form():
    t = [0.5, 1.5, 2.5]
    dfs = discount_factors(t, 0.08)
    assert dfs == pytest.approx([1.08 ** -0.5, 1.08 ** -1.5, 1.08 ** -2.5])


def test_timing_stub_and_midyear():
    # valutazione al 30/06/2025: l'anno 2025 conta per 184/365 e si sconta a meta' del periodo residuo
    tm = discount_timing(dt.date(2025, 6, 30), [dt.date(2025, 12, 31), dt.date(2026, 12, 31)])
    assert tm[0]["frac"] == pytest.approx(184 / 365)
    assert tm[0]["t_disc"] == pytest.approx(184 / 365 / 2)
    assert tm[1]["t_disc"] == pytest.approx(549 / 365 - 0.5)


def test_dcf_hand_case():
    # Caso a mano: valutazione al 31/12/2024, 2 anni di FCFF 100 e 110, WACC 10%, mid-year,
    # TV 100% perpetuita' con RONIC = WACC: FCFF_TV = NOPAT_3 x (1 - g/WACC).
    v = dt.date(2024, 12, 31)
    tm = discount_timing(v, [dt.date(2025, 12, 31), dt.date(2026, 12, 31)])
    r = dcf_fcff([100, 110], ebitda_n=200, nopat_next=120, timing=tm, wacc=0.10, g=0.02, exit_multiple=8, perpetuity_weight=1.0)
    pv1 = 100 / 1.10 ** 0.5
    pv2 = 110 / 1.10 ** 1.5
    tv = 120 * (1 - 0.02 / 0.10) / (0.10 - 0.02)          # 1.200
    assert r.pv_fcff == pytest.approx(pv1 + pv2)
    assert r.tv_perpetuity == pytest.approx(1200)
    assert r.ev == pytest.approx(pv1 + pv2 + tv / 1.10 ** 1.5)


def test_bridge_and_fair_value_12m():
    b = EVBridge(financial_debt=300, lease_liabilities=50, pensions=40, pension_tax_rate=0.25, minorities=10, investments=20, cash=100)
    # 1.000 - 300 - 50 - 30 - 10 + 20 + 100 = 730
    assert b.equity_value(1000) == pytest.approx(730)
    assert b.net_debt == pytest.approx(250)
    assert fair_value_12m(10.0, 0.10, 0.4) == pytest.approx(10.6)


def test_reverse_dcf_recovers_cagr():
    params = dict(revenue0=1000, margin0=0.10, margin_target=0.12, years=8, tax=0.25, sales_to_capital=2.5, wacc=0.09, g=0.02)
    ev = simple_dcf_value(cagr=0.05, **params)
    assert reverse_dcf_implied_cagr(ev, **params) == pytest.approx(0.05, abs=1e-6)


def test_tsm_and_black_scholes():
    # 2m opzioni, strike 10, prezzo 12,5: 2 x 2,5 / 12,5 = 0,4m azioni
    assert treasury_stock_method(12.5, 2.0, 10.0) == pytest.approx(0.4)
    assert treasury_stock_method(9.0, 2.0, 10.0) == 0
    # valore di riferimento Black-Scholes (S=100, K=100, T=1, r=5%, vol=20%) = 10,4506
    assert black_scholes_call(100, 100, 1, 0.05, 0.20) == pytest.approx(10.4506, abs=1e-3)


def test_summary_stats_excludes():
    s = summary_stats([8, 9, 10, 30], include=[1, 1, 1, 0])
    assert s["n"] == 3 and s["median"] == 9 and s["mean"] == pytest.approx(9)


def test_outcome_neutral_labels():
    assert valuation_outcome(0.15) == "Valore stimato superiore al prezzo"
    assert valuation_outcome(-0.15) == "Valore stimato inferiore al prezzo"
    assert valuation_outcome(0.05, mode="challenge") == "HOLD"


def test_formats_italian():
    assert fmt_m(1234.56) == "1.234,6"
    assert fmt_m(-5) == "(5,0)"
    assert fmt_pct(0.1234) == "12,3%"


def _yd(**kw):
    base = dict(revenue=100, cogs=-60, sga=-20, net_income=10, cfo=15, total_assets=200, current_assets=80, current_liabilities=40,
                long_term_debt=50, receivables=20, ppe=90, depreciation=-8, shares=10, retained_earnings=60, ebit=18,
                total_liabilities=120, book_equity=80)
    base.update(kw)
    return YearData(**base)


def test_piotroski_and_altman():
    prev = _yd(net_income=5, cfo=8, long_term_debt=60, current_assets=70, revenue=90, cogs=-56)
    cur = _yd()
    assert piotroski_f_score(cur, prev)["score"] == 9
    z = altman_z_prime(cur)
    expected = 0.717 * 0.2 + 0.847 * 0.3 + 3.107 * 0.09 + 0.420 * (80 / 120) + 0.998 * 0.5
    assert z["z"] == pytest.approx(expected)
    assert not math.isnan(z["z"])
