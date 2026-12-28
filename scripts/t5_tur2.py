"""T5 tur 2: arazi / rant vergisi, yedek yol (emlak vergisi tahsilatı + 1319 sayılı Kanun oranları).

Kullanım (depo kökünden): python3 scripts/t5_tur2.py <run_klasoru>

Soru: arazi ve rant vergisi T5 tur 1'in açığını, (a) dar %0,51-2,04 ve (b) geniş %10,05 GSYİH, ne ölçüde kapatır?
Piyasa değeri tabanı (konut stoku x m2 x birim fiyat) N/A: TÜİK konut stoku ve ortalama m2 yok.
Yedek yol: vergi değeri tabanı = emlak vergisi tahsilatı / yasal oran. Yasal oran 1319 md. 8 ve 18 (kanun metni
2026-12-19 mevzuat.gov.tr'den okundu): mesken binde 1, diğer bina binde 2, arazi binde 1, arsa binde 3; büyükşehir
sınırında yüzde 100 artırımlı (binde 2-6). Cumhurbaşkanı oranları üç katına kadar artırabilir.
Taban aralığı: tahsilat / binde 6 (alt) ile tahsilat / binde 1 (üst). İkisi de piyasa değerinin ALT SINIRIDIR:
vergi değeri piyasa değerinin altında, tahsilat tahakkukun altında. Taban bina dahildir; saf arazi payı N/A.
Tabandan bağımsız sonuç: oranlar k katına çıkarsa ek gelir = (k - 1) x tahsilat (tahsil oranı ve taban sabit varsayımı).
"""
import csv
import json
import os
import sys

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(KOK, "data")
MULK = os.path.join(D, "processed", "oecd_mulkiyet_vergileri_TUR.csv")
PANEL = os.path.join(D, "processed", "m1_panel_TUR.csv")
EVDS = os.path.join(D, "raw", "t5tur2_arazi_20261219", "evds_otomatik_20261219")

BAZ = 2025
KUR_2025 = 39.45  # TL/USD 2025 ortalaması, Dünya Bankası (T5 tur 1 ile aynı)
ACIK = {"a_alt": 0.51, "a_ust": 2.04, "b": 10.05}  # % GSYİH, T5 tur 1
ORAN_MIN, ORAN_MAX = 0.001, 0.006  # 1319 md. 8/18 + büyükşehir artırımı
KAT = (3,)  # Cumhurbaşkanı yetkisi üst sınırı

VARS = []


def etiket(ad, deger, tur, kaynak):
    VARS.append({"ad": ad, "deger": deger, "etiket": tur, "kaynak": kaynak})
    return deger


def satir(yol, yil):
    for x in csv.DictReader(open(yol, encoding="utf-8")):
        if x["yil"] == str(yil):
            return x
    sys.exit(f"DUR: {yol} içinde {yil} yok")


def seri(dosya, sutun, yil, n):
    v = [float(x[sutun]) for x in csv.DictReader(open(os.path.join(EVDS, dosya), encoding="utf-8"))
         if x["Tarih"].startswith(f"{yil}-") and x.get(sutun)]
    if len(v) != n:
        sys.exit(f"DUR: {dosya} {sutun} {yil} gözlem sayısı {len(v)}, beklenen {n}")
    return v


def main(run):
    os.makedirs(run, exist_ok=True)
    m = satir(MULK, BAZ)
    gsyih = etiket("gsyih_cari_2025_milyon_tl", float(satir(PANEL, BAZ)["gsyih_cari"]), "resmi", "Dünya Bankası WDI, m1_panel_TUR.csv")
    ev = etiket("emlak_vergisi_2025_milyon_tl", float(m["emlak_vergisi"]), "resmi", "OECD Revenue Statistics L_1453, genel yönetim")
    tapu = etiket("tapu_harci_2025_milyon_tl", float(m["tapu_harci"]), "resmi", "OECD Revenue Statistics L_4882")
    etiket("oran_min", ORAN_MIN, "resmi", "1319 md. 8 ve 18: mesken ve arazi binde 1")
    etiket("oran_max", ORAN_MAX, "resmi", "1319 md. 18 arsa binde 3, büyükşehir yüzde 100 artırımlı")
    etiket("tapu_harci_orani_toplam", 0.04, "resmi", "492 (4) sayılı tarife 20/a, 2012/3735 BKK: devreden ve devralan için ayrı ayrı binde 20")
    etiket("tahsil_orani", 1.0, "varsayım", "tahakkuk verisi yok; 1 alınması tabanı aşağı çeker (alt sınır yönünde)")
    for k, v in ACIK.items():
        etiket(f"acik_{k}_gsyih", v, "resmi türetilmiş", "runs/2026-12-19_T5_tur1")

    pct = lambda x: 100 * x / gsyih
    ev_g = pct(ev)
    taban = {"alt_binde6": ev / ORAN_MAX, "ust_binde1": ev / ORAN_MIN}
    fiyat = sum(seri("bie_birimfiyat.csv", "TP_BIRIMFIYAT_TR", BAZ, 4)) / 4
    kira = sum(seri("bie_bk.csv", "TP_BK_TR", BAZ, 4)) / 4
    satis = sum(seri("bie_akonutsat1.csv", "TP_AKONUTSAT1_KTRTOPLAM", BAZ, 12))  # KTRTOPLAM = konut; TRTOPLAM = iş yeri (EVDS serielist)
    satis_isyeri = sum(seri("bie_akonutsat1.csv", "TP_AKONUTSAT1_TRTOPLAM", BAZ, 12))

    sonuc = []
    for ak, a in ACIK.items():
        sonuc.append({"acik": ak, "acik_gsyih": a, "olcu": "gereken_emlak_vergisi_kati", "taban": "bagimsiz",
                      "deger": round(1 + a / ev_g, 2), "birim": "mevcut tahsilatın katı"})
        for kat in KAT:
            sonuc.append({"acik": ak, "acik_gsyih": a, "olcu": f"oranlar_{kat}_kat_kapatma_payi", "taban": "bagimsiz",
                          "deger": round(100 * (kat - 1) * ev_g / a, 1), "birim": "% açık"})
        for tk, t in taban.items():
            sonuc.append({"acik": ak, "acik_gsyih": a, "olcu": "gereken_ek_efektif_oran", "taban": tk,
                          "deger": round(100 * a / pct(t), 3), "birim": "% vergi değeri / yıl"})

    with open(os.path.join(run, "results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(sonuc[0]))
        w.writeheader()
        w.writerows(sonuc)
    with open(os.path.join(run, "varsayimlar.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["ad", "deger", "etiket", "kaynak"])
        w.writeheader()
        w.writerows(VARS)
    ozet = {
        "emlak_vergisi_gsyih": round(ev_g, 4),
        "emlak_vergisi_milyar_usd": round(ev / 1000 / KUR_2025, 2),
        "tapu_harci_gsyih": round(pct(tapu), 4),
        "beyan_devir_bedeli_ust_sinir_gsyih": round(pct(tapu / 0.04), 2),
        "taban_gsyih": {k: round(pct(v), 2) for k, v in taban.items()},
        "taban_milyar_usd": {k: round(v / 1000 / KUR_2025, 1) for k, v in taban.items()},
        "oranlar_3_kat_ek_gelir_gsyih": round(2 * ev_g, 4),
        "birim_fiyat_2025_ort_tl_m2": round(fiyat, 1),
        "birim_kira_2025_ort_tl_m2_ay": round(kira, 2),
        "brut_kira_getirisi_yuzde": round(100 * 12 * kira / fiyat, 2),
        "konut_satis_2025_adet": int(satis),
        "isyeri_satis_2025_adet": int(satis_isyeri),
        "piyasa_degeri_tabani": "N/A: TÜİK konut stoku ve ortalama m2 yok",
    }
    json.dump(ozet, open(os.path.join(run, "ozet.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(ozet, ensure_ascii=False, indent=1))
    for s in sonuc:
        print(s)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("kullanım: t5_tur2.py <run_klasoru>")
    main(sys.argv[1])
