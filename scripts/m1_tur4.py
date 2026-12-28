"""M1 tur 4: tur 3 modeli, TUFE'ye endeksli anapara artisi Aralik-Aralik TUFE ile.

Kullanım (depo kökünden): python3 scripts/m1_tur4.py <run_klasoru>
Yeni girdi: OECD SDMX DF_PRICES_ALL, Turkiye aylik TUFE endeksi (TUIK verisi, OECD yayini; 2015=100),
data/raw/m1tur4_tufe_20261219/oecd_TUR_tufe_aylik_endeks.csv.
Denetim: aylik endeksten hesaplanan yillik ortalama degisim, paneldeki Dunya Bankasi FP.CPI.TOTL.ZG ile
her yil 0,01 puan icinde olmali; degilse durur.
Tek degisiklik: endeks(t) = TUFE endeksli stok(t-1) x Aralik-Aralik TUFE degisimi(t). Diger her sey tur 3.
"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m1_baseline as m  # noqa: E402
import m1_stok_akis as sa  # noqa: E402
import m1_tur3 as t3  # noqa: E402

OECD_TUFE = os.path.join(m.D, "raw", "m1tur4_tufe_20261219", "oecd_TUR_tufe_aylik_endeks.csv")


def aralik_aralik():
    v = {r["TIME_PERIOD"]: float(r["OBS_VALUE"]) for r in csv.DictReader(open(OECD_TUFE, encoding="utf-8"))}
    out = {}
    for y in range(2004, 2026):
        ort = lambda yy: sum(v[f"{yy}-{a:02d}"] for a in range(1, 13)) / 12  # noqa: E731
        ortalama = 100 * (ort(y) / ort(y - 1) - 1)
        wb = m.panel[y].get("tufe_degisim_wb")
        if wb is None or abs(ortalama - wb) > 0.01:
            sys.exit(f"DUR: {y} aylik endeksten yillik ortalama {ortalama} Dunya Bankasi {wb} ile uyusmuyor")
        out[y] = 100 * (v[f"{y}-12"] / v[f"{y - 1}-12"] - 1)
    return out


def main(run):
    m.yukle_hmb(); m.yukle_oecd(); m.yukle_imf(); m.yukle_wb(); m.turet()
    ayr = sa.ayristir(sa.yukle_yapi(), sa.yukle_dis_usd())
    dd = aralik_aralik()
    ayr4 = []
    for x in ayr:
        y = dd_yil = x["yil"]
        stok_onceki = x["tufe_endeksli_etkisi"] / (m.panel[dd_yil]["tufe_degisim_wb"] / 100)
        ayr4.append({**x, "tufe_endeksli_etkisi": stok_onceki * dd[y] / 100, "tufe_aralik_aralik": dd[y],
                     "tufe_endeksli_etkisi_tur3": x["tufe_endeksli_etkisi"]})
    fin, nds = t3.yukle_finansman(), t3.yukle_nakit_disi()
    if os.path.exists(run):
        sys.exit(f"DUR: {run} zaten var")
    os.makedirs(run)
    sonuc = t3.model3("tek_adim", ayr4, fin, nds) + t3.model3("dinamik", ayr4, fin, nds)
    sa.yaz_csv(os.path.join(run, "results.csv"), sonuc)
    t3s = {(x["kip"], x["yil"]): x for x in t3.model3("tek_adim", ayr, fin, nds) + t3.model3("dinamik", ayr, fin, nds)}
    kars = [{"kip": x["kip"], "yil": x["yil"], "tur3_hata_borc_gsyih_puan": t3s[(x["kip"], x["yil"])]["hata_borc_gsyih_puan"],
             "tur4_hata_borc_gsyih_puan": x["hata_borc_gsyih_puan"], "tur4_hata_denge_gsyih_puan": x["hata_denge_gsyih_puan"],
             "tur4_d32_gecti": x["d32_gecti"]} for x in sonuc]
    sa.yaz_csv(os.path.join(run, "karsilastirma_tur3_tur4.csv"), kars)
    endeks = [{"yil": x["yil"], "tufe_ortalama_wb": m.panel[x["yil"]]["tufe_degisim_wb"], "tufe_aralik_aralik": x["tufe_aralik_aralik"],
               "endeks_etkisi_tur3_gsyih": 100 * x["tufe_endeksli_etkisi_tur3"] / m.panel[x["yil"]]["gsyih_cari"],
               "endeks_etkisi_tur4_gsyih": 100 * x["tufe_endeksli_etkisi"] / m.panel[x["yil"]]["gsyih_cari"]} for x in ayr4]
    sa.yaz_csv(os.path.join(run, "endeks_kalemi_tur3_tur4.csv"), endeks)
    json.dump({"tarih": "2026-12-19", "donem_backcast": [2015, 2025], "kipler": ["tek_adim", "dinamik"],
               "degisiklik": "TUFE endeksli anapara artisi: yillik ortalama TUFE yerine Aralik-Aralik TUFE",
               "yeni_girdi": os.path.relpath(OECD_TUFE, os.path.dirname(m.KOK)),
               "model": "tur 3 ile ayni (m1_tur3.model3)",
               "model_notu": "nakit_tahakkuk + borclanma_disi_finansman = resmi denge + gozlenen net borclanma; muhasebe mutabakatidir",
               "kabul_esigi": "D32 sıkı: dinamik borc/GSYIH ±2, denge/GSYIH ±0,5", "betik": "scripts/m1_tur4.py"},
              open(os.path.join(run, "inputs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for k in kars:
        if k["kip"] == "dinamik":
            print(k["yil"], "tur3", round(k["tur3_hata_borc_gsyih_puan"], 2), "tur4", round(k["tur4_hata_borc_gsyih_puan"], 2),
                  "denge", round(k["tur4_hata_denge_gsyih_puan"], 2), "D32", k["tur4_d32_gecti"])


if __name__ == "__main__":
    main(sys.argv[1])
