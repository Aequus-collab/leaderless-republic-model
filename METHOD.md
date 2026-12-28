# Method and limits

## Order of calculation

Every year from 2026 to 2050 the model asks the same questions in the same order:

1. How much do the turnover tax, the savings and the other new sources bring in?
2. What do the contract's priorities cost: the family package, 40 percent of the freed money for education, the fund that helps people quit tobacco and alcohol, and the compensation of the poorest fifth?
3. May another old tax go this year, and is there permanent money to pay for it?
4. What do interest and the exchange rate add to the debt?
5. What is the debt at the end of the year, and what will the turnover rate be next year?

A balanced budget is never assumed. The debt ratio of a year is last year's ratio divided by nominal growth, plus interest, plus the exchange rate effect on foreign debt, minus the primary balance.

## The three scenarios

| Name in the files | In the book | Growth and inflation | Interest |
|---|---|---|---|
| `imf_baz_r_imf` | First | IMF baseline | IMF projection of the effective rate |
| `imf_baz_r_tarihsel` | Second | IMF baseline | Real rates Türkiye paid from 2007 to 2015 |
| `imf_politika` | Third | IMF policy scenario | As in the second |

Source: International Monetary Fund, Türkiye: 2025 Article IV Consultation, Country Report No. 26/43, February 2026. After the Fund's horizon the last value is held constant.

Each scenario is run with a favourable estimate (`alt`) and a cautious estimate (`ust`) of the revenue that each removed tax really costs.

## The rules of the final run

Every rule is a decision of the author, dated, and switched on by a flag in `d43_dinamik_kaynakli.py`. The codes appear in the comments of the scripts.

| Code | Decision, all of 19 December 2026 | Reason | Flag |
|---|---|---|---|
| D43, D49 | The turnover tax starts at 3.5 percent and may not exceed 5. It moves by formula, at most a quarter of a point a year | A rate set by rule cannot be raised for an election | rule `dinamik_bas_3.5_tavan_5.0` |
| D45 | Duty on tobacco and alcohol falls by at least half; 2 percent of the rest helps people quit | Lowers these duties without abolishing them | built in |
| D48 | A parameter without a source leaves the calculation | A planner who may guess can produce any result | built in |
| D50 | While interest takes more than 5 percent of spending, no further tax is removed | Debt comes first | `LR_BORCA_BAGLI=1` |
| D50 | A tax that has been removed does not return | A promise that can be withdrawn is not a reform | `LR_GERI_GELMEZ=1` |
| D51 | The basic basket free of VAT is food, household energy and water, and communication | A narrow zero rate reaches the poor better than a broad reduction | `LR_SEPET=A_dar` |
| D53 | Surplus revenue removes old taxes before the turnover rate may fall below its base | The promise to remove the old taxes comes first | `LR_ONCE_VERGI=1` |
| D54 | The income tax schedule starts at 2.5 percent | Set by the doctrine | `LR_TARIFE=T1_yumusak` |
| D63 | A tax may be removed only with the yield of the turnover tax at its base rate; what a higher rate brings goes to debt | The thirteenth round paid for permanent cuts with temporary money and failed | `LR_KALICI_KAYNAK=1` |
| D63 | Revenue beyond what is needed holds net debt at about zero | Money beyond that pays for removing old taxes | `LR_FAZLA_BORC0=1` |
| D64 | The measured net loss of the poorest fifth is paid back, 0.27 percent of national income in the worst case | The household results do not allow a promise without it | `LR_ALT_TELAFI=0.27` |

`scripts/yearly_output.py` sets these flags. To try another rule, change them there or set them yourself and run `d43_dinamik_kaynakli.py`.

## The test against the past

The accounts start from the debt of 2014 and run to 2025 with the true figures for growth, exchange rate, interest and borrowing. The limits were fixed in advance: two points of national income for the debt ratio and half a point for the balance. The error in the debt ratio stays between -1.24 and +0.34 points, and the largest error in the balance is 0.08.

The fourth and fifth rounds, and the third before them, produced too much debt because they added the inflation compensation of indexed bonds to the stock each year. The Treasury's tables record these bonds at nominal value and count the compensation as interest when it is paid. The Treasury does not describe this method in the tables; it is inferred from the monthly figures. The test shows that the bookkeeping is right. Net borrowing is taken from the record, so it is a reconciliation of accounts and no proof of the assumptions about the future.

## Households

The household part uses the Household Budget Survey 2025 of the Turkish Statistical Institute, in fifths of the population. Each removed tax is shared out according to who buys the goods it was charged on. The corporate tax that disappears is taken to rest on consumers for 41 percent. The share of the turnover tax that ends in prices has not been measured directly, so results are given for 40, 70 and 100 percent.

Two approximations matter. Duties on fuel, durable goods and sweetened drinks are all shared out by spending on transport, and household energy is shared out by spending on housing, because the survey does not separate them. The tax on interest and the family package are left out, because no survey shows how they are distributed.

## The board draw

This is exact arithmetic (the hypergeometric distribution), without random numbers. A board has nine seats, three are filled in each round, a hostile group has placed a third of the names on every shortlist, and the draws are independent.

## Limits

- The model covers the central government. Municipalities, social security and public companies are outside it.
- It does not know how people react. Nobody works more, evades more or emigrates because a tax has changed.
- Spending other than interest stays at its present weight, apart from the changes the contract decides.
- The tax base grows with national income for a quarter of a century.
- Inflation is an input. The model says nothing about whether the contract's monetary design would work.
- There is no earthquake, war or banking crisis in it.
- The reaction of the turnover rate to interest (0.10, with a step of at most 0.25) is a design choice without a source.
- The base of the turnover tax, 1.755 times national income, comes from sector balance sheets of 2024 reported by the press and carried to 2025.
- Decisions taken after 19 December 2026 are not included. In the run the basic basket waits for the interest rule and goes in the sixth year; in the contract it goes in the first year, paid for by ending exemptions.
- It was built by people who wished the contract well.

## Rebuilding the earlier steps

The projection reads the results of earlier rounds from `runs/` (the tax blocks of `T5_tur5`, the income tax of `T5_tur7`, the basket of `D48_kdv_sepet` and others). A later decision (D47, farm support is not cut) changed one input after some of those rounds had been recorded, so a rerun of `T5_tur3` to `T5_tur7` and `T3T8_tur1` differs from the recorded files in the savings and debt columns. The files that the projection takes from them are not affected: rebuilding the whole chain gives the same final run.

`t5_tur2.py` cannot be rerun from this repository, because it reads house price tables of the Central Bank of Türkiye that are not redistributed here. Its result is in `runs/2026-12-19_T5_tur2`.

## Glossary

| Turkish | English |
|---|---|
| senaryo, kural, ufuk | scenario, rule, horizon (7, 15 or 25 years) |
| kayıp bandı: alt, üst | estimate of lost revenue: favourable, cautious |
| borç, faiz, gider, gelir | debt, interest, expenditure, revenue |
| GSYİH | national income (GDP) |
| ciro vergisi, ciro oranı | turnover tax, its rate |
| kalan vergi, kaldırılan | old taxes still in force, removed |
| ÖİV | special communication tax |
| ÖTV: taşıt, petrol, tütün, alkol | special consumption duty: vehicles, fuel, tobacco, alcohol |
| KDV | value added tax |
| GV, KV | income tax, corporate tax |
| faiz vergisi | tax on interest income |
| iletişim kotası | communication quota |
| hane, dilim | household, fifth of the population |
| rahatlama, yansıma, başa baş | relief, pass-through to prices, break-even |
| tur, koşu | round, run |
| varsayımlar, değişmezler | assumptions, the rules that must hold |
| yazar | the author |
