# The Leaderless Republic: the simulation

Scripts, data and results of the simulation used in *The Leaderless Republic*, a series in three volumes by Aequus. Chapters 12 to 14 of Volume III, *Light Taxes Long States*, describe the model and what it found; Appendix A prints its tables. This repository lets you run it and check them.

## What it does

The model keeps the accounts of Türkiye's central government. It starts from the budget and the debt at the end of 2025 and moves them forward year by year to 2050, under three sets of assumptions taken from the International Monetary Fund's report on Türkiye of February 2026. The contract's tax reform is laid on top: a turnover tax that starts at 3.5 percent, may not exceed 5, and pays for the removal of older taxes one at a time.

There are four parts:

| Part | Question | Script |
|---|---|---|
| Test against the past | Does the bookkeeping reproduce the debt of 2015 to 2025? | `m1_tur6.py` |
| Projection | What happens to debt, interest and the old taxes until 2050? | `d43_dinamik_kaynakli.py` |
| Households | Who gains and who pays, in five income groups? | `m2_hane_etkisi.py`, `m2_yansima_kaynakli.py` |
| Board draw | How likely is it that a group captures a board chosen by lot? | `t9_kisa_liste_kat.py` |

## Run it

You need Python 3.10 or later and one small package that reads old Excel files.

```
pip install -r requirements.txt
python3 run_all.py
```

It takes a few seconds and needs no internet connection. The results go to a folder called `output`. The program then compares them with the recorded runs in `runs/` and with 197 figures printed in Appendix A of Volume III, and lists any that differ. None should.

## What is here

| Path | Content |
|---|---|
| `run_all.py` | Runs everything in order |
| `scripts/` | The model, and the earlier rounds it was built from |
| `data/raw/` | Files as downloaded from the statistical offices |
| `data/processed/` | The same data in clean tables; files ending in `_sozluk` explain the columns |
| `runs/` | The recorded results, including the runs that failed |
| `METHOD.md` | How the model works, its rules and its limits |
| `PARAMETERS.csv` | The 71 parameters, each with the strength of its source |
| `DATA.md` | Where each data file comes from and on what terms |
| `RUNS.md` | What each run is, which ones count and which were wrong |

The model was built in Turkish, so the code comments, column names and file names are Turkish. `METHOD.md` has a short glossary.

## What it cannot tell you

It is a set of accounts and not a forecast of behaviour. It covers the central government only, it holds other spending at its present weight, and it contains no earthquake, war or banking crisis. The share of a turnover tax that ends in prices has not been measured directly, so the household results are given for a range. Decisions taken after 19 December 2026 are not in the numbers. The full list is in `METHOD.md`.

Volume I prints an earlier household calculation in chapter 6. The figures in Volume III replace it; both runs are in `runs/`.

## The book

*The Leaderless Republic* by Aequus: [Volume I, The State That Does Not Age](https://www.amazon.com/dp/B0HTKB4XPY), [Volume II, The Neighborhood Republic](https://www.amazon.com/dp/B0HXQW3MTH), [Volume III, Light Taxes Long States](https://www.amazon.com/dp/B0HXYTFKW3).

## Licence

The code is under the MIT licence (`LICENSE`). The documentation and the model's own results are under [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/); please credit "Aequus, The Leaderless Republic". The source data belong to the institutions that published them and keep their own terms, listed in `DATA.md`. The text of the books is not covered.

If you find an error, please open an issue. A run that contradicts the book is welcome.
