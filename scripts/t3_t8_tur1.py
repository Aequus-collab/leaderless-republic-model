"""T3, T4, T6, T7, T8 tur 1 (19 Ara 2026). Seçilmiş T5 paketi üzerinde (PLANNING §21, M1 + M2 vekil).

Kullanım (depo kökünden): python3 scripts/t3_t8_tur1.py <run_klasoru>

Referans T5 paketi (etiketli): (a+c) + D38 + GV tarifesi T2 orta (medyan 1,3 x asgari ücret, istisna var)
+ tütün/alkol ÖTV %50 yumuşatma + bırakma fonu %10 + faizsiz kredi; kestikçe indir; ciro KV'ye nötr (1,11).
Motor: kos(). Harcama kesintisi gider paydasından düşer; ek gelir (ciro fazlası, kayıt dışılık) gideri değiştirmez;
öncelikli harcamalar (faizsiz kredi, bırakma fonu, eğitim, iletişim kotası) vergi indiriminden önce karşılanır.
"""
import csv
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import t5_tur1 as T1  # noqa: E402
import t5_tur7 as T7  # noqa: E402

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TUR7 = os.path.join(KOK, "runs", "2026-12-19_T5_tur7")
FKOD = os.path.join(KOK, "data", "processed", "hmb", "hmb_muhasebat_20261218", "my_2006_2025_giderler_fkod3__01.csv")
M2 = os.path.join(KOK, "data", "processed", "m2_haneler_TUR.csv")

# T3 fon
FON_REEL_GETIRI = {"dusuk_0": 0.0, "norvec_3": 3.0, "yuksek_5": 5.0}  # 3: Norveç Maliye Bakanlığı beklenen reel getiri (2017'den beri); 0 ve 5 varsayım
FON_SOK = {"yil": 10, "getiri": -20.0}   # varsayım: tek yıl stres
FON_GIRIS = (0.25, 0.5, 1.0)              # varsayım: NTE ve benzeri girişler, GSYİH %, yıllık (XLS NTE serisi kaynaksız, N/A)
# T6 kayıt dışılık
KD_BASLANGIC = (24.6, 27.2)   # TÜİK kayıt dışı istihdam 2025 4. çeyrek 24,6 (basın, TÜİK); Schneider 2014 GSYİH payı 27,2 (AA röportajı). Farklı ölçüler.
KD_HEDEF = {"esik_10": 10.0, "xls_2": 2.0}  # PDF1 yerelleşme eşiği %10 altı; XLS yıl 7 %2
KD_YAKALAMA = (0.3, 0.6)      # varsayım: kayda geçen faaliyetin ortalama vergi yüküne göre vergilenme oranı
KD_YIL = 7
# T7 iletişim
KDV_GENEL = 0.20
# T8 eğitim
EGITIM_HEDEF = 0.40
EGITIM_YIL = 7


def oku_fkod():
    out, ar_ge = {}, 0.0
    for r in csv.reader(open(FKOD, encoding="utf-8")):
        if len(r) > 6 and r[1].strip().isdigit():
            kod, ad, v = f"{r[1]}.{r[2]}.{r[3]}", r[4], r[-1]
            try:
                v = float(v) / 1000.0  # bin TL -> milyon TL
            except ValueError:
                continue
            out[kod] = (ad, v)
            if r[2] == "8" and r[3] == "0":
                ar_ge += v
    return out, ar_ge


def m2_deger(olcu, kalem_bas, dilim, yil="2025"):
    for r in csv.reader(open(M2, encoding="utf-8")):
        if len(r) > 7 and r[0] == yil and r[4] == olcu and r[5].startswith(kalem_bas) and r[6] == dilim:
            return float(r[7])
    raise SystemExit(f"DUR: m2 değer yok {olcu} {kalem_bas} {dilim}")


def kos(s, A, blok, oncelik, gelir_ek, d0, fdd0, fg0, i0):
    """A(y): harcama kesintisi; gelir_ek(y): ek gelir; oncelik: [(ad, f(y))]; blok: [(ad, f(y), baslangic)]."""
    kes_y, bitis = {}, None
    for y in range(T1.BAZ + 1, 2051):
        kalan, kes = A(y) + gelir_ek(y), {}
        for ad, f in oncelik:
            t = f(y)
            k = min(t, max(0.0, kalan))
            kes[ad] = (k, t, "harcama")
            kalan -= k
        for ad, f, st in blok:
            t = f(y)
            k = min(t, max(0.0, kalan)) if y - T1.BAZ >= st else 0.0
            kes[ad] = (k, t, "vergi")
            kalan -= k
        kes_y[y] = kes
        if bitis is None and y - T1.BAZ >= 5 and all(abs(k - t) < 1e-9 for k, t, _ in kes.values()):
            bitis = y
    net = lambda y: A(y) + gelir_ek(y) - sum(k for k, _, _ in kes_y[y].values())
    ek = lambda y: sum(k for k, _, tur in kes_y[y].values() if tur == "harcama")
    yl = T7.yol7(s, d0, fdd0, fg0, i0, net, A, ek)
    acik = {y: round(sum(t - k for k, t, _ in kes_y[y].values()), 3) for y in kes_y}
    return yl, kes_y, bitis, acik


def ilk_uyum(yl, anahtar, esik=5.0):
    for y in sorted(yl):
        if yl[y][anahtar] <= esik and all(yl[z][anahtar] <= esik for z in yl if z > y):
            return y
    return "yok"


def main(run):
    if os.path.exists(run):
        sys.exit(f"DUR: {run} zaten var")
    P, imf = T1.panel_2025(), T1.imf_tahmin()
    Y = P["gsyih_cari"]
    pct = lambda x: 100 * x / Y
    panel = {r["yil"]: r for r in csv.DictReader(open(T1.PANEL, encoding="utf-8"))}["2025"]
    vergi_gsyih = pct(float(panel["my_vergi_toplam"]))
    S = T1.senaryolar(imf)
    d0, fdd0, fg0, i0 = pct(P["my_borc_toplam"]), pct(P["my_faiz_disi_denge"]), pct(P["my_gider_faiz_haric"]), P["my_ortuk_faiz"] / 100
    T1.senaryo_etiketleri()
    tas = T7.T5_tasarruf()
    t5 = json.load(open(os.path.join(T7.TUR5, "ozet.json"), encoding="utf-8"))
    ta = t5["otv_bilesen"]["otv_tutun"] + t5["otv_bilesen"]["otv_alkol"]
    kf = [k / sum(t5["otv_bilesen"].values()) for k in t5["kdv_on_otv_gsyih_alt_ust"]]
    gvk = sorted(float(r["kayip_gsyih"]) for r in csv.DictReader(open(os.path.join(TUR7, "gv_kayip.csv"), encoding="utf-8"))
                 if r["medyan_kat"] == "1.3" and r["istisna"] == "istisna_var" and r["tarife"] == "T2_orta")
    b5 = {}
    for r in csv.DictReader(open(os.path.join(T7.TUR5, "bloklar.csv"), encoding="utf-8")):
        b5.setdefault(r["kayip_bandi"], []).append((r["blok"], float(r["gsyih_yuzde"]), int(r["en_erken_yil_no"])))

    def ortuk(s, y):
        w = min(1.0, (y - T1.BAZ) / (T1.ORTUK_HEDEF_YIL - T1.BAZ))
        return (1 - w) * i0 + w * ((1 + s["r"] / 100) * (1 + s["p"][y] / 100) - 1)

    def paket(s, ki):
        bl = [(b, (lambda y, t=t: t), st) for b, t, st in b5[["alt", "ust"][ki]][:4]] + \
             [("4b GV tarifesi T2", (lambda y, t=gvk[ki]: t), 2)] + [(b, (lambda y, t=t: t), st) for b, t, st in b5[["alt", "ust"][ki]][4:6]] + \
             [("7 tütün+alkol %50 + KDV-on-ÖTV", (lambda y, t=ta * 0.5 * (1 + kf[ki]) + ta * 0.5 * kf[ki]: t), 5)]
        on = [("faizsiz kredi", lambda y: T7.KREDI_STOK[ki] * min(1.0, (y - T1.BAZ) / T7.KREDI_YIL) * ortuk(s, y)),
              ("bırakma fonu %10", (lambda y, t=ta * 0.5 * 0.1: t))]
        return bl, on

    sifir = lambda y: 0.0
    vars_ = []

    def etiket(ad, deger, tur, kaynak):
        vars_.append({"ad": ad, "deger": deger, "tur": tur, "kaynak": kaynak})

    # T3 fon kuralı
    t3 = []
    for gk, g in FON_REEL_GETIRI.items():
        for giris in FON_GIRIS:
            for sok in (False, True):
                for kural in ("R1_deger_3", "R2_deger_3_getiri_tavanli", "R3_getirinin_3u"):
                    v, ana, asinma, tr = 0.0, 0.0, 0, {}
                    for n in range(1, 26):
                        gr = FON_SOK["getiri"] if (sok and n == FON_SOK["yil"]) else g
                        getiri = v * gr / 100
                        if kural == "R1_deger_3":
                            t = 0.03 * v
                        elif kural == "R2_deger_3_getiri_tavanli":
                            t = max(0.0, min(0.03 * v, getiri))
                        else:
                            t = max(0.0, 0.03 * getiri)
                        v = v + getiri - t + giris
                        ana += giris
                        if v < ana - 1e-9:
                            asinma += 1
                        tr[n] = (t, v)
                    t3.append({"getiri": gk, "giris_gsyih": giris, "sok_yil10_-20": sok, "kural": kural,
                               "aktarim_7": round(tr[7][0], 3), "aktarim_15": round(tr[15][0], 3), "aktarim_25": round(tr[25][0], 3),
                               "fon_25_gsyih": round(tr[25][1], 2), "reel_anapara_asinan_yil": asinma})
    etiket("fon reel getirisi", "0 / 3 / 5 %", "3 kaynaklı (Norveç), 0 ve 5 varsayım", "regjeringen.no mali kural, 2017'den beri %3")
    etiket("fon girişi", f"{FON_GIRIS} GSYİH %, her yıl", "varsayım", "NTE ve çip takası katkısı XLS'te kaynaksız: N/A")
    etiket("fon birimi", "GSYİH payı, reel; GSYİH büyümesi fon oranını aşındırmaz varsayımı (basit)", "varsayım", "")

    # Referans paket koşuları
    sonuc, t4, ozet_kos = [], [], {}

    def ekle(ad, ki, ci, sn, s, yl, bitis, acik):
        for uf, yy in T1.UFUK.items():
            x = yl[yy]
            sonuc.append({"kosu": ad, "kayip_bandi": "alt ust".split()[ki], "tasarruf_bandi": "alt ust".split()[ci], "senaryo": sn, "ufuk": uf,
                          "borc_gsyih": round(x["borc_gsyih"], 2), "faiz_gider": round(x["faiz_gider_payi"], 2), "faiz_gelir": round(x["faiz_gelir_payi"], 2),
                          "kalan_vergi_gsyih": acik[yy], "tam_kalkis": bitis or "kalkmaz", "enflasyon": s["p"][yy]})
        t4.append({"kosu": ad, "kayip_bandi": "alt ust".split()[ki], "tasarruf_bandi": "alt ust".split()[ci], "senaryo": sn,
                   "ilk_uyum_gider_5": ilk_uyum(yl, "faiz_gider_payi"), "ilk_uyum_gelir_5": ilk_uyum(yl, "faiz_gelir_payi")})

    # T6 ve T7, T8 girdileri
    fk, ar_ge = oku_fkod()
    egitim, top_gider = fk["9.0.0"][1], fk["0.0.0"][1]
    egitim_gsyih, top_gsyih = pct(egitim), pct(top_gider)
    egitim_payi = 100 * egitim / top_gider
    ek_egitim = max(0.0, EGITIM_HEDEF * top_gsyih - egitim_gsyih)
    etiket("eğitim 2025", f"{egitim_gsyih:.2f} GSYİH %, merkezi yönetim harcamasının %{egitim_payi:.1f}'i", "resmi", "HMB Muhasebat Fkod3, IX-Eğitim")
    etiket("Ar-Ge 2025 (x.8 fonksiyonları)", f"{pct(ar_ge):.3f} GSYİH %", "resmi", "HMB Fkod3 x.8.0 satırları")
    etiket("yerel yönetim eğitim harcaması", "N/A", "N/A", "mahalli idareler fonksiyonel tablosu bu turda alınmadı")
    ilet_ay = m2_deger("toplam_tuketim_tl_ay", "08.", "toplam")
    ilet_gsyih = pct(ilet_ay * 12 / 1e6)
    q1_pay = m2_deger("dilim_payi_kalem_icinde", "Bilgi ve iletişim", "1") / 100
    q1_tuk_payi = m2_deger("kalem_payi_dilim_icinde", "Bilgi ve iletişim", "1")
    kota_maliyet = ilet_gsyih * q1_pay * 5   # kota = en alt %20'nin hane başı ortalama iletişim harcaması, tüm hanelere
    t7 = [{"secenek": "a vergisiz (kota KDV'siz; ÖİV T5'te zaten kalktı)", "maliyet_gsyih": round(kota_maliyet * KDV_GENEL / (1 + KDV_GENEL), 3),
           "en_alt_yuzde20_kazanc_tuketim_payi": round(q1_tuk_payi * KDV_GENEL / (1 + KDV_GENEL), 2)},
          {"secenek": "b ücretsiz kota (devlet öder)", "maliyet_gsyih": round(kota_maliyet, 3), "en_alt_yuzde20_kazanc_tuketim_payi": round(q1_tuk_payi, 2)},
          {"secenek": "c maliyetine fiyat", "maliyet_gsyih": "N/A", "en_alt_yuzde20_kazanc_tuketim_payi": "N/A (operatör maliyet yapısı yayımlanmıyor)"}]
    etiket("hane iletişim harcaması 2025", f"{ilet_gsyih:.3f} GSYİH %", "resmi", "TÜİK hanehalkı tüketimi COICOP 08, TL/ay x 12")
    etiket("iletişim kotası", "en alt %20 hanenin ortalama iletişim harcaması, tüm hanelere", "varsayım (tanım)", "TÜİK HBA 2025 dilim payı")
    kd = []
    for kb_ in KD_BASLANGIC:
        for hk, h in KD_HEDEF.items():
            for yk in KD_YAKALAMA:
                kd.append({"baslangic": kb_, "hedef": hk, "yakalama": yk, "ek_gelir_yil7_gsyih": round(vergi_gsyih * (kb_ - h) / 100 * yk, 3)})
    etiket("vergi/GSYİH 2025", f"{vergi_gsyih:.2f}", "resmi", "HMB merkezi yönetim vergi gelirleri")
    kd_alt = min(r["ek_gelir_yil7_gsyih"] for r in kd)
    kd_f = lambda y, h=kd_alt: h * min(1.0, (y - T1.BAZ) / KD_YIL)

    for sn, s in S.items():
        for ki in (0, 1):
            bl, on = paket(s, ki)
            for ci in (0, 1):
                A = tas[ci]
                for ad, on_ek, gel_ek in (
                        ("ref", [], sifir),
                        ("ref+T8a_toplam40", [("eğitim %40 (toplam)", lambda y: ek_egitim * min(1.0, (y - T1.BAZ) / EGITIM_YIL))], sifir),
                        ("ref+T8b_serbest40", [("eğitim serbest kaynağın %40'ı", lambda y, A=A: 0.4 * A(y))], sifir),
                        ("ref+T7b_kota", [("iletişim kotası", lambda y: kota_maliyet)], sifir),
                        ("ref+T6_kayitdisi_alt", [], kd_f)):
                    yl, kes_y, bitis, acik = kos(s, A, bl, on + on_ek, gel_ek, d0, fdd0, fg0, i0)
                    ekle(ad, ki, ci, sn, s, yl, bitis, acik)
        yl, _, _, acik = kos(s, sifir, [], [], sifir, d0, fdd0, fg0, i0)
        ekle("temel", 0, 0, sn, s, yl, None, acik)

    os.makedirs(run)

    def yaz(ad, rows):
        alan = []
        for r in rows:
            for k in r:
                if k not in alan:
                    alan.append(k)
        with open(os.path.join(run, ad), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=alan)
            w.writeheader()
            w.writerows(rows)
    yaz("t3_fon.csv", t3)
    yaz("t4_faiz_tavani.csv", t4)
    yaz("t6_kayitdisi.csv", kd)
    yaz("t7_iletisim.csv", t7)
    yaz("t8_egitim.csv", [{"egitim_2025_gsyih": round(egitim_gsyih, 3), "merkezi_harcama_gsyih": round(top_gsyih, 2), "egitim_payi_yuzde": round(egitim_payi, 2),
                           "hedef_40_icin_ek_gsyih": round(ek_egitim, 3), "ar_ge_x8_gsyih": round(pct(ar_ge), 3), "yerel": "N/A"}])
    yaz("results.csv", sonuc)
    yaz("varsayimlar.csv", vars_ + [{k: str(v) for k, v in x.items()} for x in T1.VARSAYIM])
    print("T8", round(egitim_gsyih, 3), round(top_gsyih, 2), round(egitim_payi, 2), "ek", round(ek_egitim, 3), "arge", round(pct(ar_ge), 3))
    print("T7", [r["maliyet_gsyih"] for r in t7], "iletisim_gsyih", round(ilet_gsyih, 3), "q1pay", q1_pay, "q1tuk", q1_tuk_payi)
    print("T6 aralik", min(r["ek_gelir_yil7_gsyih"] for r in kd), max(r["ek_gelir_yil7_gsyih"] for r in kd), "vergi_gsyih", round(vergi_gsyih, 2))
    for r in t3:
        if r["giris_gsyih"] == 0.5 and r["getiri"] in ("norvec_3", "dusuk_0"):
            print("T3", r["getiri"], r["sok_yil10_-20"], r["kural"], r["aktarim_7"], r["aktarim_25"], r["fon_25_gsyih"], r["reel_anapara_asinan_yil"])
    for r in t4:
        if r["kayip_bandi"] == "alt" and r["tasarruf_bandi"] == "ust" or r["kosu"] == "temel":
            print("T4", r["kosu"], r["senaryo"], r["ilk_uyum_gider_5"], r["ilk_uyum_gelir_5"])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("kullanım: t3_t8_tur1.py <run_klasoru>")
    main(sys.argv[1])
