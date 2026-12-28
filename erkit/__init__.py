"""erkit - Equity Research Kit.

Il mio toolkit per le valutazioni del portfolio. La parte pubblica e'
`erkit.valuation_utils`: le formule usate nei modelli Excel (costo del capitale,
DCF con stub period e mid-year convention, terminal value, reverse DCF,
multipli, diluizione, indici di bilancio, scenari e Monte Carlo), in Python
puro e testate con risultati calcolati a mano (tests/test_valuation_utils.py).

Il generatore che costruisce i modelli Excel e i pitch a partire dai bilanci
resta privato.

Scopo esclusivamente didattico: nessuna raccomandazione di investimento.
"""

__version__ = "0.1.0"
