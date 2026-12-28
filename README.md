# Equity research e valuation: il mio portfolio

Qui raccolgo le valutazioni che ho costruito da zero su tre società quotate italiane, molto diverse tra loro. Per ognuna c'è un pitch di due pagine, che è quello che presenterei a un gestore, e il modello Excel completo da cui vengono tutti i numeri. Nella cartella `erkit/valuation_utils` c'è il codice Python con le formule che uso, testate.

> **Solo studio, nessun consiglio finanziario.** Sono esercizi personali di valutazione. Non sono raccomandazioni di investimento né inviti a comprare o vendere. Per questo non uso rating Buy/Hold/Sell né target price, solo il confronto "valore stimato superiore / in linea / inferiore al prezzo" (soglie ±10%). Uso solo fonti pubbliche e non ho posizioni sui titoli analizzati.

## I casi

<!-- CASES:START -->
| Società | Settore | Data | Prezzo | Valore stimato 12m | Scostamento | Esito | Documenti |
|---|---|---|---|---|---|---|---|
| [ICOP S.p.A. Società Benefit](cases/01-ICOP/README.md) | fondazioni speciali, microtunneling, opere marittime | 17/12/2026 | 26,80 | 29,23 | 9,1% | Valore stimato in linea con il prezzo | [pitch](cases/01-ICOP/pitch-ICOP.pdf) · [modello](cases/01-ICOP/model-ICOP.xlsx) |
| [Fincantieri S.p.A.](cases/02-FCT/README.md) | navi da crociera, navi militari, offshore, underwater | 17/12/2026 | 13,22 | 15,77 | 19,3% | Valore stimato superiore al prezzo | [pitch](cases/02-FCT/pitch-FCT.pdf) · [modello](cases/02-FCT/model-FCT.xlsx) |
| [Moncler S.p.A.](cases/03-MONC/README.md) | piumini e abbigliamento di lusso | 17/12/2026 | 35,14 | 41,28 | 17,5% | Valore stimato superiore al prezzo | [pitch](cases/03-MONC/pitch-MONC.pdf) · [modello](cases/03-MONC/model-MONC.xlsx) |
<!-- CASES:END -->

Prezzi e dati di mercato al 17/12/2026. Il nome della società apre la pagina del caso, con il profilo dell'azienda, la tesi e le scelte specifiche di quel modello.

## Da dove partire

1. **Un pitch (2 minuti).** Per esempio [Moncler](cases/03-MONC/pitch-MONC.pdf), dove il prezzo sconta una crescita di appena l'1,8% l'anno per un marchio con margini intatti, oppure [Fincantieri](cases/02-FCT/pitch-FCT.pdf), dove il prezzo sconta già stime prudenti e non il piano.
2. **Un modello Excel.** Il foglio `Cover` riassume il risultato e `Guida` spiega la struttura. Le ipotesi sono nelle celle blu di `Inputs` e `Drivers`; da lì si segue il percorso `IS`, `BS`, `CF`, `WACC`, `DCF`, `Reverse_DCF`, `Comps`, `Scenarios` fino al `Football`. Il foglio `Checks` contiene circa 60 controlli automatici ed è OK in tutti i casi.
3. **Il codice.** [`erkit/valuation_utils`](erkit/valuation_utils) contiene le stesse formule dei modelli in Python, con test calcolati a mano.

## Come lavoro

**Ricavi costruiti dai driver, non da una percentuale di crescita.** Per Fincantieri parto dal portafoglio ordini e dal suo tasso di conversione, per Moncler da negozi e ricavo per negozio, per ICOP da una crescita stimata segmento per segmento (Italia, estero, USA, Palingeo), coerente con un portafoglio ordini pari a circa 2,5 anni di ricavi.

**Tre prospetti integrati.** Lo stato patrimoniale quadra ogni anno senza voci di chiusura forzate e la cassa viene dal rendiconto.

**DCF come metodo principale (80-85%), multipli dei peer come controllo (15-20%).** Uso una sola data di valutazione, la mid-year convention e un terminal value coerente con il reinvestimento necessario a crescere (`NOPAT × (1 − g/RONIC)`). Il reverse DCF dice quanta crescita sta scontando il prezzo, e spesso è la parte più interessante della tesi.

**Ogni caso ha i suoi problemi.** Il metodo è lo stesso, le società no:

| Caso | Cosa ha richiesto un trattamento specifico |
|---|---|
| ICOP | Solo due anni di bilanci IFRS confrontabili (prima c'erano i principi italiani), perimetro cambiato con due acquisizioni, circolante da impresa a commessa |
| Fincantieri | Warrant esercitati nel 2026, acquisizione Underwater valutata a parte, contenzioso amianto, supplier finance |
| Moncler | IFRS 16 (leasing dei negozi nel ponte), marchi a vita indefinita, aliquota del terminal pari a quella effettiva |

**Verifica di plausibilità prima di chiudere.** Controllo i multipli impliciti nel valore che trovo contro peer e storia, il range a 52 settimane e la distanza dai target degli analisti. Quando sono lontano dal consenso, rifaccio il modello un'ipotesi alla volta per capire da dove nasce la differenza.

## Perché stime prudenti

Il contesto in cui ho fatto queste valutazioni è fragile: guerre e tensioni geopolitiche, debito pubblico alto in molti paesi, dazi e tassi che potrebbero restare elevati più a lungo del previsto. Per questo, quando un'ipotesi è discrezionale, scelgo il lato prudente:

| Ipotesi | Scelta |
|---|---|
| Costo del capitale | Beta e costo del debito nella parte alta delle stime; WACC mai sotto quello dei broker, quando i loro report sono disponibili |
| Crescita perpetua | Al massimo 1,75% |
| Multiplo di uscita | Vicino o sotto la mediana dei peer |
| Margini | Fermi o al massimo all'obiettivo della società |
| Ricavi | Non sopra il piano della società né il consenso |
| Scenari | Bear / base / bull pesati 20 / 60 / 20 |

Il risultato è un valore volutamente conservativo. Quando il modello indica un valore superiore al prezzo ci arriva senza ipotesi ottimistiche; quando lo indica inferiore, il reverse DCF mostra quanta crescita in più sta scontando il mercato.

## Il codice Python

`erkit/valuation_utils` è una piccola libreria senza dipendenze da Excel, solo numpy: costo del capitale (CAPM, beta da regressione, Blume e bottom-up, rating sintetico, WACC), DCF con stub period e mid-year convention, terminal value (Gordon e value driver), ponte EV → equity, reverse DCF, multipli e statistiche dei peer, treasury stock method e Black-Scholes, indici di bilancio (DuPont, ROIC, Piotroski, Beneish, Altman), sensitività, tornado e Monte Carlo.

```python
from erkit.valuation_utils import (
    capm_cost_of_equity, after_tax_cost_of_debt, wacc, reverse_dcf_implied_cagr,
)

ke = capm_cost_of_equity(rf=0.032, beta=1.05, erp=0.0462, crp=0.005)   # 8,55%
k = wacc(ke, after_tax_cost_of_debt(0.045, 0.24), debt_weight=0.05)    # 8,29%

# quale crescita dei ricavi giustifica un EV di 10 miliardi?
cagr = reverse_dcf_implied_cagr(
    target_ev=10_000, revenue0=3_000, margin0=0.25, margin_target=0.25,
    years=8, tax=0.28, sales_to_capital=2.0, wacc=k, g=0.0175, ronic=0.15,
)                                                                       # 6,1%
```

Per eseguire i test: `pip install numpy pytest` e poi `pytest tests`. Ogni valore atteso è calcolato a mano nel commento del test.

I modelli Excel e i pitch li genero con un mio strumento Python a partire da bilanci e ipotesi, poi li rifinisco a mano. Il generatore resta privato; se vi interessa vederlo, sono disponibile a mostrarlo.

## Fonti e limiti

I dati vengono da bilanci consolidati, relazioni trimestrali, presentazioni e comunicati delle società (siti investor relations); prezzi e multipli dei peer vengono da fonti di mercato gratuite. Nessun dato di provider a pagamento. Ho controllato i numeri, ma possono esserci errori: in caso di dubbio fanno fede le fonti originali.

---

*English: a personal equity research and valuation portfolio on three Italian listed companies. Each case has a 2-page pitch and a self-checking Excel model (integrated three statements, DCF, comps, reverse DCF, scenarios, sensitivities); `erkit/valuation_utils` contains the same formulas in tested Python. Estimates are deliberately prudent given a fragile macro backdrop. For study purposes only, not investment advice.*

Licenza MIT per il codice ([LICENSE](LICENSE)); i dati delle società restano dei rispettivi titolari.
