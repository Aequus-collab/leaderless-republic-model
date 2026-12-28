"""M1 tur 6: tur 3 modeli, TUFE'ye endeksli anapara artisi borc stokuna EKLENMEZ.

Kullanım (depo kökünden): python3 scripts/m1_tur6.py <run_klasoru>
Gerekce (olcum, dipnot degil): HMB Merkezi Yonetim Borc Stoku Doviz-Faiz Yapisi tablosunda TUFE'ye endeksli
ic borc stoku, aylik TUFE artisina ragmen ihrac olmayan aylarda sabit ya da neredeyse sabit kaliyor
(2026 Nisan-Ekim 739.278,7 milyon TL degismedi; 2022 Nisan-Aralik 385,7 -> 397,7 milyar TL, ayni donemde TUFE
yaklasik yuzde 40 artti). Bu, stokun enflasyon farki eklenmemis (nominal) degerle yazildigini gosteriyor.
Tablonun dipnotu yalniz "(*) Gecici" diyor; yontem yazili degil.
Tek degisiklik: endeks(t) = 0. Diger her sey tur 3.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m1_baseline as m  # noqa: E402
import m1_stok_akis as sa  # noqa: E402
import m1_tur3 as t3  # noqa: E402


def main(run):
    m.yukle_hmb(); m.yukle_oecd(); m.yukle_imf(); m.yukle_wb(); m.turet()
    ayr = sa.ayristir(sa.yukle_yapi(), sa.yukle_dis_usd())
    ayr6 = [{**x, "tufe_endeksli_etkisi": 0.0, "tufe_endeksli_etkisi_tur3": x["tufe_endeksli_etkisi"]} for x in ayr]
    fin, nds = t3.yukle_finansman(), t3.yukle_nakit_disi()
    if os.path.exists(run):
        sys.exit(f"DUR: {run} zaten var")
    os.makedirs(run)
    sonuc = t3.model3("tek_adim", ayr6, fin, nds) + t3.model3("dinamik", ayr6, fin, nds)
    sa.yaz_csv(os.path.join(run, "results.csv"), sonuc)
    t3s = {(x["kip"], x["yil"]): x for x in t3.model3("tek_adim", ayr, fin, nds) + t3.model3("dinamik", ayr, fin, nds)}
    kars = [{"kip": x["kip"], "yil": x["yil"], "tur3_hata_borc_gsyih_puan": t3s[(x["kip"], x["yil"])]["hata_borc_gsyih_puan"],
             "tur6_hata_borc_gsyih_puan": x["hata_borc_gsyih_puan"], "tur6_hata_denge_gsyih_puan": x["hata_denge_gsyih_puan"],
             "tur6_d32_gecti": x["d32_gecti"]} for x in sonuc]
    sa.yaz_csv(os.path.join(run, "karsilastirma_tur3_tur6.csv"), kars)
    json.dump({"tarih": "2026-12-19", "donem_backcast": [2015, 2025], "kipler": ["tek_adim", "dinamik"],
               "degisiklik": "TUFE endeksli anapara artisi borc stokuna eklenmez (HMB stoku nominal; olcumle, dipnotla degil)",
               "model": "tur 3 ile ayni (m1_tur3.model3), endeks terimi 0",
               "model_notu": "nakit_tahakkuk + borclanma_disi_finansman = resmi denge + gozlenen net borclanma; muhasebe mutabakatidir",
               "kabul_esigi": "D32 sıkı: dinamik borc/GSYIH ±2, denge/GSYIH ±0,5", "betik": "scripts/m1_tur6.py"},
              open(os.path.join(run, "inputs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for k in kars:
        print(k["kip"], k["yil"], "tur3", round(k["tur3_hata_borc_gsyih_puan"], 2), "tur6", round(k["tur6_hata_borc_gsyih_puan"], 2),
              "denge", round(k["tur6_hata_denge_gsyih_puan"], 2), "D32", k["tur6_d32_gecti"])


if __name__ == "__main__":
    main(sys.argv[1])
