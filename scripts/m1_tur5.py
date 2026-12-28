"""M1 tur 5: tur 3 modeli, TUFE'ye endeksli anapara artisi HMB referans endeksi ile (3 ay gecikmeli, enterpolasyonlu).

Kullanım (depo kökünden): python3 scripts/m1_tur5.py <run_klasoru>
Yeni girdi: OECD SDMX DF_PRICES_ALL, Turkiye aylik TUFE endeksi (TUIK verisi, OECD yayini; 2015=100),
data/raw/m1tur4_tufe_20261219/oecd_TUR_tufe_aylik_endeks.csv.
Denetim: aylik endeksten hesaplanan yillik ortalama degisim, paneldeki Dunya Bankasi FP.CPI.TOTL.ZG ile
her yil 0,01 puan icinde olmali; degilse durur.
Referans endeks (HMB TUFE'ye Endeksli Devlet Tahvili Yatirimci Kilavuzu, Temmuz 2024, bolum 5):
  RE(a, g) = TUFE(a-3) + (g-1)/AG x (TUFE(a-2) - TUFE(a-3)).
31 Aralik icin: RE = TUFE(Eylul) + 30/31 x (TUFE(Ekim) - TUFE(Eylul)).
Tek degisiklik: endeks(t) = TUFE endeksli stok(t-1) x (RE(31 Ara t) / RE(31 Ara t-1) - 1). Diger her sey tur 3.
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


def referans_endeks_degisimi():
    v = {r["TIME_PERIOD"]: float(r["OBS_VALUE"]) for r in csv.DictReader(open(OECD_TUFE, encoding="utf-8"))}
    out = {}
    for y in range(2004, 2026):
        ort = lambda yy: sum(v[f"{yy}-{a:02d}"] for a in range(1, 13)) / 12  # noqa: E731
        ortalama = 100 * (ort(y) / ort(y - 1) - 1)
        wb = m.panel[y].get("tufe_degisim_wb")
        if wb is None or abs(ortalama - wb) > 0.01:
            sys.exit(f"DUR: {y} aylik endeksten yillik ortalama {ortalama} Dunya Bankasi {wb} ile uyusmuyor")
        re = lambda yy: v[f"{yy}-09"] + 30 / 31 * (v[f"{yy}-10"] - v[f"{yy}-09"])  # noqa: E731
        out[y] = 100 * (re(y) / re(y - 1) - 1)
    return out


def main(run):
    m.yukle_hmb(); m.yukle_oecd(); m.yukle_imf(); m.yukle_wb(); m.turet()
    ayr = sa.ayristir(sa.yukle_yapi(), sa.yukle_dis_usd())
    dd = referans_endeks_degisimi()
    ayr4 = []
    for x in ayr:
        y = dd_yil = x["yil"]
        stok_onceki = x["tufe_endeksli_etkisi"] / (m.panel[dd_yil]["tufe_degisim_wb"] / 100)
        ayr4.append({**x, "tufe_endeksli_etkisi": stok_onceki * dd[y] / 100, "tufe_referans_endeks": dd[y],
                     "tufe_endeksli_etkisi_tur3": x["tufe_endeksli_etkisi"]})
    fin, nds = t3.yukle_finansman(), t3.yukle_nakit_disi()
    if os.path.exists(run):
        sys.exit(f"DUR: {run} zaten var")
    os.makedirs(run)
    sonuc = t3.model3("tek_adim", ayr4, fin, nds) + t3.model3("dinamik", ayr4, fin, nds)
    sa.yaz_csv(os.path.join(run, "results.csv"), sonuc)
    t3s = {(x["kip"], x["yil"]): x for x in t3.model3("tek_adim", ayr, fin, nds) + t3.model3("dinamik", ayr, fin, nds)}
    kars = [{"kip": x["kip"], "yil": x["yil"], "tur3_hata_borc_gsyih_puan": t3s[(x["kip"], x["yil"])]["hata_borc_gsyih_puan"],
             "tur5_hata_borc_gsyih_puan": x["hata_borc_gsyih_puan"], "tur5_hata_denge_gsyih_puan": x["hata_denge_gsyih_puan"],
             "tur5_d32_gecti": x["d32_gecti"]} for x in sonuc]
    sa.yaz_csv(os.path.join(run, "karsilastirma_tur3_tur5.csv"), kars)
    endeks = [{"yil": x["yil"], "tufe_ortalama_wb": m.panel[x["yil"]]["tufe_degisim_wb"], "tufe_referans_endeks": x["tufe_referans_endeks"],
               "endeks_etkisi_tur3_gsyih": 100 * x["tufe_endeksli_etkisi_tur3"] / m.panel[x["yil"]]["gsyih_cari"],
               "endeks_etkisi_tur5_gsyih": 100 * x["tufe_endeksli_etkisi"] / m.panel[x["yil"]]["gsyih_cari"]} for x in ayr4]
    sa.yaz_csv(os.path.join(run, "endeks_kalemi_tur3_tur5.csv"), endeks)
    json.dump({"tarih": "2026-12-19", "donem_backcast": [2015, 2025], "kipler": ["tek_adim", "dinamik"],
               "degisiklik": "TUFE endeksli anapara artisi: HMB referans endeksi 31 Aralik degisimi (TUFE Eylul-Ekim, 3 ay gecikme)", "kaynak_formul": "data/raw/m1tur4_tufe_20261219/hmb_tufe_endeksli_yatirimci_kilavuzu_2024_07.pdf bolum 5",
               "yeni_girdi": os.path.relpath(OECD_TUFE, os.path.dirname(m.KOK)),
               "model": "tur 3 ile ayni (m1_tur3.model3)",
               "model_notu": "nakit_tahakkuk + borclanma_disi_finansman = resmi denge + gozlenen net borclanma; muhasebe mutabakatidir",
               "kabul_esigi": "D32 sıkı: dinamik borc/GSYIH ±2, denge/GSYIH ±0,5", "betik": "scripts/m1_tur5.py"},
              open(os.path.join(run, "inputs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for k in kars:
        if k["kip"] == "dinamik":
            print(k["yil"], "tur3", round(k["tur3_hata_borc_gsyih_puan"], 2), "tur5", round(k["tur5_hata_borc_gsyih_puan"], 2),
                  "denge", round(k["tur5_hata_denge_gsyih_puan"], 2), "D32", k["tur5_d32_gecti"])


if __name__ == "__main__":
    main(sys.argv[1])
