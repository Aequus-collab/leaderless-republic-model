# The recorded runs

Folder names carry the date and the round (`tur`). Results are kept as they came out. The working notes of each run, in Turkish, are not included.

## The runs the book quotes

| Folder in `runs/` | What it is | In the book |
|---|---|---|
| `2026-12-19_D63_gosterge/kalici_borc0_telafi027` | The final run | Volume III, chapter 13; Appendix A, tables 1 to 6 |
| `2026-12-26_yearly_output/final_run` | The same run with every year written out | the same |
| `2026-12-19_NIHAI_tur13/geri_gelmez` | The thirteenth round, which failed at year 25 | Table 7 |
| `2026-12-19_D63_gosterge/gosterge_gider` | First repair: the rate follows interest as a share of spending. Failed | Chapter 13, Three repairs |
| `2026-12-19_D63_gosterge/altin_kilit` | Second repair: no removal while debt rises. Changed nothing | the same |
| `2026-12-19_D63_gosterge/kalici_kaynak` | Third repair: permanent cuts only from permanent money. Worked | the same |
| `2026-12-26_yearly_output/households_final_run` | Households, on the calendar of the final run | Chapter 14; tables 8 and 9 |
| `2026-12-19_M2_hane_tur2_D56` | Households, earlier calculation | Volume I, chapter 6 |
| `2026-12-19_M1_backcast_tur6` | Test against the past, sixth round, accepted | Table 10 |
| `2026-12-18_T9_kisa_liste_kat_tur1` | Drawing a board by lot | Table 11 |

## The road there

| Folders | What they are |
|---|---|
| `M1_backcast_tur1` to `tur5` | Earlier rounds of the test against the past |
| `T5_tur1` to `tur7` | Which taxes can go, in what order, and what they cost; `tur5` and `tur7` feed the projection |
| `T3T8_tur1` | The fund, the ceiling on interest, the informal economy, communication, education |
| `D41D42_tur1` | Family package and the surcharge on pay gaps |
| `D43_dinamik_tur1`, `D43_kaynakli` | A turnover rate that moves by formula against a fixed one |
| `D48_kdv_sepet`, `D48_tasit_esneklik` | The basket free of VAT; how vehicle sales react to price |
| `NIHAI_tur1` to `tur8` | Rounds that still contained parameters without a source |
| `NIHAI_tur9` to `tur12` | Rounds with sourced parameters only; `aile0` is without the family package, `A_dar`, `B_orta` and `C_genis` are three baskets |
| `NIHAI_tur13` | The thirteenth round and its variants. `ana` is a first version in which a removed tax could partly return |
| `D63_gosterge`, folders `kontrol_*` | Checks that new rules, switched off, change nothing |
| `M2_hane_tur1` | Households, first round |

## Runs that were wrong

`runs/invalid/` holds 23 runs that contained a mistake. The mistake is in the name of the folder.

| In the name | Mistake |
|---|---|
| `diyanet_cift_sayim` | The saving on religious services was counted twice |
| `kur_cift_sayim`, `faiz_kur_birlesik` | The exchange rate effect was counted twice, or mixed with interest |
| `eski_sinir`, `kurkapali_eski_sinir` | An outdated limit for the exchange rate effect |
| `tarim_eski_yontem` | Farm support handled by an outdated method |
| `varsayim_hatasi` | An error in the assumptions |
| `ciro_dali_hatasi` | An error in the branch that calculates the turnover tax |
| `D41_eksik`, `D35_oncesi`, `D40_oncesi` | Run before a decision had been put into the model |
| `birakma0` | Run without the fund for quitting tobacco and alcohol |
| `nakitdisi_okunmadi` | The table of non-cash debt had not been read |
| `taslak_faiz_denklemi_hatali` | A draft with a wrong interest equation |

A set of scenarios in which three ways of choosing the boards were scored by judgement is not published here, because the scores are opinions and the book does not quote them as findings.
