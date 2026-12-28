"""D48 üçüncü tur: temel ihtiyaç KDV sepeti, kaynaklı oranlarla (KAYNAK_DENETIMI satır 59).

Oranlar: KDV oran kararı (BKK 2007/13033, 5189 ve 7346 sayılı CBK değişiklikleriyle; TÜRMOB derlemesi 01.03.2023 + 7346 ile
yüzde 8 -> 10, 18 -> 20). Gıda (I sayılı liste A) yüzde 1; giyim, ayakkabı (II-4..7), ilaç (II-18), sağlık hizmeti (II-21),
tıbbi cihaz (II-22), eğitim (II-15) yüzde 10; elektrik, doğalgaz, şebeke suyu, iletişim, taşıt, akaryakıt listelerde yok -> genel yüzde 20.
Konut grubu içinde su-enerji payı: TÜFE ağırlıkları (konut 2025 15,21 / 2026 11,40; kira 6,80 / 6,76; basın aktarımı) -> dolaylı.
Ölçek: alt = HBA 2025 ölçeksiz; üst = grup başına milli hesap / HBA oranı (Eurostat nama_10_co3_p3 TR 2023 / TÜİK HBA 2023).
"""
import csv, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import t5_tur1 as T

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NA = os.path.join(KOK, "data", "raw", "d48_kdv_oran_20261219", "eurostat_nama_10_co3_p3_TR_2022_2023.csv")
OUT = os.path.join(KOK, "runs", "2026-12-19_D48_kdv_sepet")
ORAN = {0: 1, 2: 10, 3: 20, 5: 10, 6: 20, 7: 20, 9: 10}   # COICOP 2018 grup sırası 01..13 -> 0..12
NA_KOD = {0: "CP01", 2: "CP03", 3: "CP04", 5: "CP06", 6: "CP07", 7: "CP08", 9: "CP10"}
TUFE_KONUT = {"2025": (15.21, 6.80), "2026": (11.40, 6.76)}
SEPET = {"A_dar": (0, 3, 7), "B_orta": (0, 3, 7, 5, 9), "C_genis": (0, 3, 7, 5, 9, 2, 6)}


def hba(yil):
    out = {}
    for r in csv.DictReader(open(T.M2, encoding="utf-8")):
        if r["yil"] == yil and r["kapsam"] == "Turkiye" and r["tablo"] == "toplam_tuketim_tl_ay":
            out[r["kalem"][:2]] = float(r["deger"]) * 12 / 1e6
    if len(out) != 13:
        sys.exit(f"DUR: HBA {yil} 13 grup değil: {len(out)}")
    return out


def main():
    Y = T.panel_2025()["gsyih_cari"]
    g = T.gelir_kalemleri()
    h23, h25 = hba("2023"), hba("2025")
    na = {r["coicop"]: float(r["2023_milyon_tl"]) for r in csv.DictReader(open(NA, encoding="utf-8"))}
    top = sum(h25.values())
    pay = sorted((k - r) / 100 * 100 / (100 * h25["04"] / top) for k, r in TUFE_KONUT.values())   # su-enerji+bakım payı konut grubunda
    os.makedirs(OUT, exist_ok=True)
    satir, kalem = [], []
    for i, t in ORAN.items():
        kod = f"{i + 1:02d}"
        olcek = na[NA_KOD[i]] / h23[kod]
        for bant, ol in (("alt", 1.0), ("ust", olcek)):
            pk = (pay[0] if bant == "alt" else pay[1]) if i == 3 else 1.0
            kayip = h25[kod] * ol * pk * t / (100 + t)
            kalem.append({"grup": kod, "kdv_orani": t, "bant": bant, "olcek_na_hba_2023": round(ol, 3), "konut_su_enerji_payi": round(pk, 3),
                          "kayip_gsyih": round(100 * kayip / Y, 4)})
    for ad, grp in SEPET.items():
        for bant in ("alt", "ust"):
            k = sum(r["kayip_gsyih"] for r in kalem if r["bant"] == bant and int(r["grup"]) - 1 in grp)
            satir.append({"sepet": ad, "bant": bant, "kayip_gsyih": round(k, 3)})
    kdv_top = 100 * (g["kdv_dahilde"] + g["kdv_ithalde"]) / Y
    for f, rows in (("kalemler.csv", kalem), ("sepetler.csv", satir)):
        with open(os.path.join(OUT, f), "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print("konut grubunda su-enerji payi alt/ust", [round(x, 3) for x in pay])
    for r in kalem: print(r)
    for r in satir: print(r)
    print("toplam KDV tahsilati 2025 GSYIH yuzde", round(kdv_top, 2))


if __name__ == "__main__":
    main()
