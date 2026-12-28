"""M2: seçilen paketin gelir dilimlerine (yüzde 20'lik) etkisi, tur 13 takvimiyle 7/15/25. yıl.

Yöntem (kaynak ve varsayım etiketli):
- Dilim dağılımı: TÜİK Hanehalkı Bütçe Araştırması 2025, COICOP 2018, dilim_payi_kalem_icinde (m2_haneler_TUR.csv). Kaynaklı.
- Dolaylı vergi yükü kalem harcamasıyla orantılı ve tam yansıyan kabul edilir (tüketim vergisi standart yük dağılımı). Yöntem varsayımı.
- Kaldırılan blok tutarı (GSYİH yüzdesi, yıl bazında): d43_dinamik_kaynakli.py bloklar_ufuk.csv. Model çıktısı.
- Hane tüketimi / GSYİH: Eurostat nama_10_co3_p3 TR 2023 toplam / m1 paneli gsyih_cari 2023. Kaynaklı.
- Blok kalem eşlemesi: ÖİV ve iletişim kotası 08; taşıt ve petrol-dayanıklı-kola ÖTV 07 (dolaylı vekil); tütün-alkol 02; temel KDV A 01, 04, 08 (d48 kalemler.csv); konut enerji-su payının dilim dağılımı yok, konut ve kira dağılımı vekil.
- Faiz vergisi ve aile paketi: dilim dağılımı verisi yok, N/A, hesaba girmez.
- GV tarifesi: tüketim üzerinden değil, T5 tur 7 gv_etkin_oran.csv yüzdelik etkin oranlarıyla ayrı tablo.
- Ciro vergisi fiyata yansıma: N/A; iki sınır: yansıma 0 ve tam yansıma. Tam yansımada yeni yük ((oran - kv) x satış) nihai kullanımlara dağılır; hanelere düşen kısım hane tüketiminin GSYİH payı kadar (ithalat ve ihracat iadesi N/A), dilimler arasında toplam tüketimle orantılı. Ayrıca başa baş yansıma oranı: en alt dilimin net etkisini sıfırlayan yansıma payı.
- Ondalık (yüzde 10'luk) dilim: HBA tablolarında yok, N/A; en alt yüzde 20 vekil.
"""
import csv
import json
import os
import sys

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KALEM = {"01": "Gıda ve alkolsüz içecekler", "02": "Alkollü içecekler, tütün ve tütün ürünleri", "04": "Konut ve kira",
         "07": "Ulaştırma", "08": "Bilgi ve iletişim", "TOP": "Toplam tüketim harcaması"}
BLOK_KALEM = {"ÖİV": "08", "taşıt ÖTV yumuşatma": "07", "kalan taşıt ÖTV": "07", "petrol dayanıklı kola ÖTV": "07",
              "tütün alkol ÖTV": "02", "iletişim kotası": "08"}
KURAL = "dinamik_bas_3.5_tavan_5.0"


def main(kosu, cikis):
    hb = [r for r in csv.DictReader(open(os.path.join(KOK, "data", "processed", "m2_haneler_TUR.csv"), encoding="utf-8"))
          if r["yil"] == "2025" and r["tablo"] == "dilim_payi_kalem_icinde" and r["kapsam"] == "Turkiye"]
    pay = {}
    for k, ad in KALEM.items():
        pay[k] = {int(r["dilim"]): float(r["deger"]) / 100 for r in hb if r["kalem"].startswith(ad) and r["dilim"] != "toplam"}
        assert len(pay[k]) == 5 and abs(sum(pay[k].values()) - 1) < 0.002, k
    eu = {r["coicop"]: float(r["2023_milyon_tl"]) for r in csv.DictReader(open(os.path.join(KOK, "data", "raw", "d48_kdv_oran_20261219", "eurostat_nama_10_co3_p3_TR_2022_2023.csv"), encoding="utf-8"))}
    gs = {r["yil"]: float(r["gsyih_cari"]) for r in csv.DictReader(open(os.path.join(KOK, "data", "processed", "m1_panel_TUR.csv"), encoding="utf-8")) if r["gsyih_cari"]}
    c_hh = 100 * eu["TOTAL"] / gs["2023"]   # ikisi de milyon TL
    assert 30 < c_hh < 80, c_hh
    kdv = {}
    for r in csv.DictReader(open(os.path.join(KOK, "runs", "2026-12-19_D48_kdv_sepet", "kalemler.csv"), encoding="utf-8")):
        if r["grup"] in ("01", "04", "08"):
            kdv.setdefault(r["bant"], {})[r["grup"]] = float(r["kayip_gsyih"])
    oz = json.load(open(os.path.join(KOK, "runs", "2026-12-19_T5_tur7", "ozet.json"), encoding="utf-8"))["ciro"]
    gs25 = gs["2025"]
    satis, kv = oz["satis_2025_tahmin_milyon_tl"] / gs25 * 100, oz["gerekli_ciro_orani_yuzde"]
    oran = {(r["senaryo"], r["kayip_bandi"], r["ufuk"]): float(r["ciro_orani"]) for r in csv.DictReader(open(os.path.join(kosu, "results.csv"), encoding="utf-8")) if r["kural"] == KURAL}
    UF = {"2032": "7", "2040": "15", "2050": "25"}
    blok = {}
    for r in csv.DictReader(open(os.path.join(kosu, "bloklar_ufuk.csv"), encoding="utf-8")):
        if r["kural"] == KURAL:
            blok.setdefault((r["senaryo"], r["kayip_bandi"], UF[r["yil"]]), {})[r["blok"]] = float(r["kaldirilan_gsyih"])
    out = []
    for (sn, kb, uf), bl in sorted(blok.items()):
        rah = {q: 0.0 for q in range(1, 6)}
        rah_kdv = {q: 0.0 for q in range(1, 6)}
        for ad, v in bl.items():
            if ad == "temel KDV":
                tam = sum(kdv[kb].values())
                parca = {g: v * kdv[kb][g] / tam for g in kdv[kb]}
            elif ad in BLOK_KALEM:
                parca = {BLOK_KALEM[ad]: v}
            else:
                continue   # faiz vergisi (N/A), GV tarife (ayrı tablo)
            for g, x in parca.items():
                for q in range(1, 6):
                    rah[q] += 100 * x * pay[g][q] / (c_hh * pay["TOP"][q])
                    if ad == "temel KDV":
                        rah_kdv[q] += 100 * x * pay[g][q] / (c_hh * pay["TOP"][q])
        ciro_gelir = max(0.0, oran[(sn, kb, uf)] - kv) / 100 * satis   # GSYİH yüzdesi
        ciro_yuk = 100 * ciro_gelir * (c_hh / 100) / c_hh   # hanelere düşen kısım / hane tüketimi
        for q in range(1, 6):
            out.append({"senaryo": sn, "kayip_bandi": kb, "ufuk": uf, "dilim": q, "rahatlama_tuketim_yuzde": round(rah[q], 2), "rahatlama_kdv_yuzde": round(rah_kdv[q], 2),
                        "ciro_yuk_tam_yansima_yuzde": round(ciro_yuk, 2), "net_yansima_0": round(rah[q], 2), "net_tam_yansima": round(rah[q] - ciro_yuk, 2), "basabas_yansima": round(min(1.0, rah[q] / ciro_yuk), 2) if ciro_yuk else "N/A"})
    os.makedirs(cikis)
    with open(os.path.join(cikis, "dilim_etkisi.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    gv = [r for r in csv.DictReader(open(os.path.join(KOK, "runs", "2026-12-19_T5_tur7", "gv_etkin_oran.csv"), encoding="utf-8")) if r["tarife"] == "T1_yumusak" and r["istisna"] == "istisna_var"]
    with open(os.path.join(cikis, "gv_yuzdelik.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(gv[0]) + ["fark_puan"]); w.writeheader()
        for r in gv:
            w.writerow({**r, "fark_puan": round(float(r["etkin_yeni"]) - float(r["etkin_eski"]), 2)})
    json.dump({"hane_tuketimi_gsyih_2023": round(c_hh, 2), "satis_gsyih_2025": round(satis, 1), "kv_esdeger_ciro": kv, "kosu": kosu}, open(os.path.join(cikis, "ozet.json"), "w"), ensure_ascii=False, indent=1)
    alt = [o for o in out if o["dilim"] == 1]
    print("hane tüketimi / GSYİH 2023:", round(c_hh, 2))
    print("en alt yüzde 20, net (tam yansıma) en kötü:", min(o["net_tam_yansima"] for o in alt), "en iyi:", max(o["net_tam_yansima"] for o in alt))
    for o in out:
        print(o["senaryo"], o["kayip_bandi"], o["ufuk"], o["dilim"], o["rahatlama_tuketim_yuzde"], o["ciro_yuk_tam_yansima_yuzde"], o["net_tam_yansima"])


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("kullanım: m2_hane_etkisi.py <tur13_kosu_klasoru> <cikis_klasoru>")
    main(sys.argv[1], sys.argv[2])
