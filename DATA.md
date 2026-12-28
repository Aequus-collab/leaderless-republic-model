# Data

All figures come from public statistics. Files in `data/raw/` are as downloaded in December 2026. The data belong to the institutions named here; cite them, not this repository, when you use a figure on its own. Before commercial use, check the terms of the institution.

| File | Source | Terms |
|---|---|---|
| `raw/hmb_m1tur3_20261219/*.xls`, `processed/hmb/**` | Ministry of Treasury and Finance of Türkiye: budget balance and financing 2006 to 2026, non-cash domestic debt, budget revenue and expenditure 2006 to 2025, debt stock (www.hmb.gov.tr, muhasebat.hmb.gov.tr) | Official public statistics; no separate reuse licence was found on the site. Credit the source |
| `processed/m2_haneler_TUR.csv` | Turkish Statistical Institute (TurkStat), Household Budget Survey, 2002 to 2025 (veriportali.tuik.gov.tr) | Official public statistics; no separate reuse licence was found on the site. Credit the source |
| `raw/imf_weo_sdmx_TUR_20261218.csv` | International Monetary Fund, World Economic Outlook database, version 9.0.0 (api.imf.org). Values after 2025 are IMF projections | [IMF terms](https://www.imf.org/en/about/copyright-and-terms): attribution; permission for commercial reuse |
| `raw/worldbank_TUR.csv`, `raw/wb_20261218/`, `raw/kur_tufe_20261218/wb_*` | World Bank, World Development Indicators: GDP, prices, population, tax revenue, official exchange rate (api.worldbank.org) | [World Bank terms](https://www.worldbank.org/en/about/legal/terms-of-use-for-datasets): attribution |
| `raw/oecd_api_20261218/`, `processed/oecd_mulkiyet_vergileri_TUR.csv` | OECD, Revenue Statistics, Türkiye, 1965 to 2025 (sdmx.oecd.org, dataflow DSD_REV_OECD@DF_REVTUR 2.2) | [OECD terms](https://www.oecd.org/termsandconditions/): attribution |
| `raw/m1tur4_tufe_20261219/` | OECD, consumer price index of Türkiye, monthly, original data TurkStat (sdmx.oecd.org) | As above |
| `raw/d48_kdv_oran_20261219/` | Eurostat, `nama_10_co3_p3`, household consumption by purpose, Türkiye, 2022 and 2023 | [Eurostat reuse policy](https://ec.europa.eu/eurostat/help/copyright-notice): attribution |
| `raw/kur_tufe_20261218/fred_CPIAUCNS_*`, `processed/abd_tufe_yillik.csv` | U.S. Bureau of Labor Statistics, consumer price index, through FRED, Federal Reserve Bank of St. Louis, series CPIAUCNS | Public domain; credit the source |

`processed/m1_panel_TUR.csv` joins the Ministry, World Bank, IMF, OECD and BLS series into one yearly table. `m1_panel_sozluk.csv` names the source of every column. `processed/d35_fonksiyonel_esleme.csv` sorts the Ministry's 2025 spending functions into the contract's core areas and is a decision of this project, not a statistic. `processed/d48_doviz_faiz_TUR.csv` and `m1_stok_akis_farki_TUR.csv` are calculated here.

Values were not altered. Tables were converted from Excel to CSV, reordered and joined.

Not included: house price and rent tables of the Central Bank of Türkiye, used in one early round only, whose terms ask for written permission for commercial use; the documents and laws cited in `PARAMETERS.csv`, which can be read at their publishers.
