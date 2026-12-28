"""D43 membran ve katalizör, tur 1 (19 Ara 2026): sabit ciro oranı ile dinamik kural karşılaştırması.

Kullanım (depo kökünden): python3 scripts/d43_dinamik_tur1.py <run_klasoru>
Paket: nihai tur 4 ile aynı (T5 referans + T7a + T8b + D41 + fon R4). Değişen yalnız ciro oranı:
sabit 2,5 / 3,0 ya da dinamik: oran(y+1) = oran(y) + KAT x (faiz/gelir(y) - HEDEF), adım en çok ADIM puan,
membran [ALT, UST]. Başlangıç 2,5. Formül kanunda, ilan yılda bir.
"""
import csv
import json
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import t5_tur1 as T1  # noqa: E402
import t5_tur7 as T7  # noqa: E402
import t3_t8_tur1 as T38  # noqa: E402

HEDEF, KAT, ADIM, ALT, UST, BAS = 5.0, 0.10, 0.25, 1.11, 4.0, 2.5   # öneri; ALT = KV'ye nötr oran


def main(run):
    if os.path.exists(run):
        sys.exit(f"DUR: {run} zaten var")
    P, imf = T1.panel_2025(), T1.imf_tahmin()
    Y = P["gsyih_cari"]
    pct = lambda x: 100 * x / Y
    S = T1.senaryolar(imf)
    T1.senaryo_etiketleri()
    d0, fdd0, fg0, i0 = pct(P["my_borc_toplam"]), pct(P["my_faiz_disi_denge"]), pct(P["my_gider_faiz_haric"]), P["my_ortuk_faiz"] / 100
    tas = T7.T5_tasarruf()
    t5 = json.load(open(os.path.join(T7.TUR5, "ozet.json"), encoding="utf-8"))
    ta = t5["otv_bilesen"]["otv_tutun"] + t5["otv_bilesen"]["otv_alkol"]
    kf = [k / sum(t5["otv_bilesen"].values()) for k in t5["kdv_on_otv_gsyih_alt_ust"]]
    gvk = sorted(float(r["kayip_gsyih"]) for r in csv.DictReader(open(os.path.join(T38.TUR7, "gv_kayip.csv"), encoding="utf-8"))
                 if r["medyan_kat"] == "1.3" and r["istisna"] == "istisna_var" and r["tarife"] == "T2_orta")
    b5 = {}
    for r in csv.DictReader(open(os.path.join(T7.TUR5, "bloklar.csv"), encoding="utf-8")):
        b5.setdefault(r["kayip_bandi"], []).append((r["blok"], float(r["gsyih_yuzde"]), int(r["en_erken_yil_no"])))
    t7a = float(list(csv.DictReader(open(os.path.join(T38.KOK, "runs", "2026-12-19_T3T8_tur1", "t7_iletisim.csv"), encoding="utf-8")))[0]["maliyet_gsyih"])
    oz = json.load(open(os.path.join(T38.TUR7, "ozet.json"), encoding="utf-8"))["ciro"]
    satis_g, kv = oz["satis_2025_tahmin_milyon_tl"] / Y * 100, oz["gerekli_ciro_orani_yuzde"]
    rows, ozet = [], []
    for sn, s in S.items():
        for ki, kb in enumerate(("alt", "ust")):
            vergi = [t for _, t, _ in b5[kb][:4]] + [gvk[ki]] + [t for _, t, _ in b5[kb][4:6]] + [ta * 0.5 * (1 + kf[ki]) + ta * 0.5 * kf[ki], t7a]
            bas = [st for _, _, st in b5[kb][:4]] + [2] + [st for _, _, st in b5[kb][4:6]] + [5, 1]
            for ci, cb in enumerate(("alt", "ust")):
                A = tas[ci]
                for kural in ("sabit_2.5", "sabit_3.0", "dinamik"):
                    oran = BAS if kural != "sabit_3.0" else 3.0
                    d, seri, oranlar, bitis = d0, {}, [], None
                    for y in range(T1.BAZ + 1, 2051):
                        n_ = y - T1.BAZ
                        g, p, r = s["g"][y] / 100, s["p"][y] / 100, s["r"] / 100
                        w = min(1.0, n_ / (T1.ORTUK_HEDEF_YIL - T1.BAZ))
                        i = (1 - w) * i0 + w * ((1 + r) * (1 + p) - 1)
                        n = (1 + g) * (1 + p)
                        on = [T7.KREDI_STOK[ki] * min(1.0, n_ / T7.KREDI_YIL) * i, ta * 0.5 * 0.1, 1.0 * min(1.0, n_ / 3), 0.05, 0.4 * A(y)]
                        kalan = A(y) + (oran - kv) / 100 * satis_g
                        harc = 0.0
                        for t in on:
                            k = min(t, max(0.0, kalan)); harc += k; kalan -= k
                        ver, tam = 0.0, True
                        for t, st in zip(vergi, bas):
                            k = min(t, max(0.0, kalan)) if n_ >= st else 0.0
                            tam = tam and abs(k - t) < 1e-9
                            ver += k; kalan -= k
                        if bitis is None and tam and n_ >= 5:
                            bitis = y
                        net = A(y) + (oran - kv) / 100 * satis_g - harc - ver
                        faiz = i * d / n
                        kur = T1.DOVIZ_PAYI * d / n * ((1 + p) / (1 + T1.P_ABD / 100) - 1)
                        fdd = fdd0 + net
                        d = d / n + faiz + kur - fdd
                        gfd = fg0 - A(y) + harc
                        fgel = 100 * faiz / (gfd + fdd)
                        seri[y] = (d, 100 * faiz / (gfd + faiz), fgel, oran)
                        oranlar.append(oran)
                        if kural == "dinamik":
                            oran = min(UST, max(ALT, oran + max(-ADIM, min(ADIM, KAT * (fgel - HEDEF)))))
                    tut = 0
                    for uf, yy in T1.UFUK.items():
                        x = seri[yy]
                        tut += x[2] <= 5
                        rows.append({"senaryo": sn, "kayip_bandi": kb, "tasarruf_bandi": cb, "kural": kural, "ufuk": uf, "borc_gsyih": round(x[0], 2),
                                     "faiz_gider": round(x[1], 2), "faiz_gelir": round(x[2], 2), "ciro_orani": round(x[3], 2), "tam_kalkis": bitis or "kalkmaz"})
                    ozet.append({"senaryo": sn, "kayip_bandi": kb, "tasarruf_bandi": cb, "kural": kural, "faiz_gelir_5_tutan_ufuk_sayisi_3te": tut,
                                 "oran_oynakligi_std_yillik_degisim": round(statistics.pstdev([b - a for a, b in zip(oranlar, oranlar[1:])]), 3),
                                 "oran_min": round(min(oranlar), 2), "oran_max": round(max(oranlar), 2), "borc_25": round(seri[2050][0], 2),
                                 "ilk_uyum_faiz_gelir_5": next((y for y in sorted(seri) if all(seri[z][2] <= 5 for z in seri if z >= y)), "yok")})
    os.makedirs(run)
    for ad, rr in (("results.csv", rows), ("karsilastirma.csv", ozet)):
        with open(os.path.join(run, ad), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rr[0].keys()))
            w.writeheader()
            w.writerows(rr)
    top = {}
    for o in ozet:
        t = top.setdefault(o["kural"], [0, 0, []])
        t[0] += o["faiz_gelir_5_tutan_ufuk_sayisi_3te"]; t[1] += 3; t[2].append(o["borc_25"])
    for k, (a, b, br) in top.items():
        print(k, f"tutan {a}/{b}", "borç25 min", min(br), "max", max(br))
    for o in ozet:
        if o["senaryo"] == "baz":
            print(o["kayip_bandi"], o["tasarruf_bandi"], o["kural"], o["faiz_gelir_5_tutan_ufuk_sayisi_3te"], o["oran_min"], o["oran_max"], o["borc_25"], o["ilk_uyum_faiz_gelir_5"])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("kullanım: d43_dinamik_tur1.py <run_klasoru>")
    main(sys.argv[1])
