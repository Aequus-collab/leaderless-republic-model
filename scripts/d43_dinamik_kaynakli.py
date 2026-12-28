"""D43 membran ve katalizör, kaynaklı model (D48, 19 Ara 2026): sabit ciro oranı ile dinamik kuralın karşılaştırması.

Girdiler nihai_tur.py tur 9 ile aynıdır (IMF senaryoları, ayrı ölçülmüş TL ve döviz faizi, GV tarife payı, bırakma fonu yüzde 2,
aile paketi, banka satışı, yalnız alt tasarruf bandı). Bu dosya tur 9 paketini yıl yıl geri beslemeli döngüde yeniden kurar.
Doğrulama: "sabit" kural, nihai_tur.py tur 9 sonuçlarıyla aynı borcu vermelidir (main sonunda karşılaştırılır).
Dinamik: oran(y+1) = oran(y) + KAT x (faiz/gelir(y) - HEDEF), adım en çok ADIM, membran [ALT, UST]; katsayılar d43_dinamik_tur1 önerisi (kaynaksız).
Kullanım: python3 scripts/d43_dinamik_kaynakli.py <run_klasoru>
"""
import csv, json, os, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import t5_tur1 as T1  # noqa: E402
import t5_tur3 as T3  # noqa: E402
import t5_tur4 as T4  # noqa: E402
import t5_tur7 as T7  # noqa: E402
import t3_t8_tur1 as T38  # noqa: E402
import nihai_tur as N  # noqa: E402

HEDEF, KAT, ADIM, ALT = 5.0, 0.10, 0.25, 1.11
USTLER = (4.0, 5.0)   # 4,0: d43_dinamik_tur1 önerisi; 5,0: tur 9 ızgarasının üst ucu
SABITLER = (3.0, 3.5, 4.0, 4.5)
BASLANGIC = (2.5, 3.5)


def main(run):
    if os.path.exists(run):
        sys.exit(f"DUR: {run} zaten var")
    P = T1.panel_2025(); Y = P["gsyih_cari"]; pct = lambda x: 100 * x / Y
    d0, fdd0, fg0, i0 = pct(P["my_borc_toplam"]), pct(P["my_faiz_disi_denge"]), pct(P["my_gider_faiz_haric"]), P["my_ortuk_faiz"] / 100
    S = N.senaryolar_kaynakli()
    T3.PERSONEL_AZALMA = (0.0, 0.0)
    T3.KESINTI.update({"bina": (0.28, 0.28), "temsil": (0.0, 0.0)})
    a0 = T7.T5_tasarruf()[0]
    t5 = json.load(open(os.path.join(T7.TUR5, "ozet.json"), encoding="utf-8"))
    ta = t5["otv_bilesen"]["otv_tutun"] + t5["otv_bilesen"]["otv_alkol"]
    b5 = {}
    for r in csv.DictReader(open(os.path.join(T7.TUR5, "bloklar.csv"), encoding="utf-8")):
        b5.setdefault(r["kayip_bandi"], []).append((r["blok"], float(r["gsyih_yuzde"]), int(r["en_erken_yil_no"])))
    b5, kf, gvk = N.tur9_ayar(b5, t5, Y)
    b5 = {k: [(t, st) for _, t, st in v] for k, v in b5.items()}
    t7a = float(list(csv.DictReader(open(os.path.join(N.T38RUN, "t7_iletisim.csv"), encoding="utf-8")))[0]["maliyet_gsyih"])
    oz = json.load(open(os.path.join(T38.TUR7, "ozet.json"), encoding="utf-8"))["ciro"]
    satis, kv = oz["satis_2025_tahmin_milyon_tl"] / Y * 100, oz["gerekli_ciro_orani_yuzde"]
    pay = lambda y, n: min(1.0, (y - T1.BAZ) / n)
    dis_ek = pct(T4.fkod_2025()["1.2.0"][1])
    A = lambda y: a0(y) + 0.180 * (pay(y, 5) - pay(y, T3.ADAY_YIL)) - dis_ek * pay(y, T3.ADAY_YIL)
    aile = float(os.environ.get("LR_AILE", 2.35 - 0.5))
    # D50 (19 Ara 2026 kararı): faiz/gider yüzde 5'in üstündeyken yeni vergi kaldırma adımı beklemeye alınır;
    # LR_BORCA_BAGLI=tavan ise yalnız ciro tavandayken (varyant);
    # kaldırılmış vergi geri gelmez, ama vergi kaldırmaya giden tutar önceki yılın düzeyini aşamaz. Açık: LR_BORCA_BAGLI=1.
    borca_bagli = os.environ.get("LR_BORCA_BAGLI", "")
    fgid_2025 = 100 * P["my_gider_faiz"] / P["my_gider_toplam"]   # HMB 2025, panel
    # D53 (19 Ara 2026 kararı): eski vergiler bitene kadar dinamik ciro başlangıç oranının altına inmez. Açık: LR_ONCE_VERGI=1
    once_vergi = os.environ.get("LR_ONCE_VERGI") == "1"
    # Kaldırılmış vergi geri gelmez (KARAR_LISTESI D50 metni): bir bloğun kaldırılan tutarı sonraki yıl azalmaz, açık borca yazılır. Açık: LR_GERI_GELMEZ=1
    geri_gelmez = os.environ.get("LR_GERI_GELMEZ") == "1"
    # D53 genişletme: faiz kuralı tutmuş ve net borç sıfır ya da altındaysa temel birincil fazla (fdd0) da önce eski vergilere gider. Açık: LR_FAZLA_BORC0=1
    fazla_borc0 = os.environ.get("LR_FAZLA_BORC0") == "1"
    # D63 (19 Ara 2026): katalizör değişmez 3'ün kendi göstergesine (faiz/gider, Madde 6) bağlanır; varsayılan eski davranış faiz/gelir. Açık: LR_GOSTERGE=gider
    gosterge_gider = os.environ.get("LR_GOSTERGE") == "gider"
    # D63 deneme 2 (Altın Kural, Madde 6): borç oranı bir önceki yıla göre arttıysa o yıl yeni vergi kaldırılmaz (kaldırma borçla finanse edilmez). Açık: LR_ALTIN_KILIT=1
    altin_kilit = os.environ.get("LR_ALTIN_KILIT") == "1"
    # D63 deneme 3 (kalıcı kaynak): kalıcı vergi kaldırma yalnız ciro taban oranının (BAS0) getirdiği gelirle finanse edilir; katalizörün geçici ek geliri borca gider. Açık: LR_KALICI_KAYNAK=1
    kalici_kaynak = os.environ.get("LR_KALICI_KAYNAK") == "1"
    # D64 (19 Ara 2026): yaşam eşiği telafisi (Madde 1); en alt yüzde 20'nin ölçülen net yükü doğrudan ödenir. Değer GSYİH yüzdesi, en kötü durum: docs/F3/doktrin_saglamlastirma.md. Varsayılan 0.
    alt_telafi = float(os.environ.get("LR_ALT_TELAFI", "0"))
    rows, ozet, blok_dokum = [], [], []   # M2: blok başına kaldırılan tutar, ufuk yıllarında
    BLOK_AD = ['ÖİV', 'taşıt ÖTV yumuşatma', 'temel KDV', 'faiz vergisi', 'GV tarife', 'kalan taşıt ÖTV', 'petrol dayanıklı kola ÖTV', 'tütün alkol ÖTV', 'iletişim kotası']
    for sn, s in S.items():
        for ki, kb in enumerate(("alt", "ust")):
            vergi = [(t, st) for t, st in b5[kb][:4]] + [(gvk[ki], 2)] + [(t, st) for t, st in b5[kb][4:6]] + \
                    [(ta * 0.5 * (1 + kf[ki]) + ta * 0.5 * kf[ki], 5), (t7a, 1)]
            kurallar = [(f"sabit_{o}", o, False, None) for o in SABITLER] + [(f"dinamik_bas_{b}_tavan_{u}", b, True, u) for b in BASLANGIC for u in USTLER]
            for ad, oran, dinamik, UST in kurallar:
                BAS0 = oran
                d, seri, oranlar, bitis = d0, {}, [], None
                ver_once, fgid_once, kilit_yil, bitti = 0.0, fgid_2025, 0, False
                onceki_k = [0.0] * len(vergi)
                d_eski = d0
                for y in range(T1.BAZ + 1, 2051):
                    n_ = y - T1.BAZ
                    g, p, r = s["g"][y] / 100, s["p"][y] / 100, s["r"] / 100
                    w = min(1.0, n_ / (T1.ORTUK_HEDEF_YIL - T1.BAZ))
                    i = s["i_yol"][y]
                    n = (1 + g) * (1 + p)
                    gelir = A(y) + (oran - kv) / 100 * satis + 0.03 * N.BANKA_SATIS_GSYIH * pay(y, T3.ADAY_YIL)
                    on = [0.0, ta * 0.5 * N.BIRAKMA_PAYI, aile * pay(y, T3.ADAY_YIL), 0.4 * A(y), alt_telafi]
                    ek = fdd0 if (fazla_borc0 and fgid_once <= 5 and d <= 0 and fdd0 > 0) else 0.0
                    kalan, harc, ver, tam = gelir + ek, 0.0, 0.0, True
                    for t in on:
                        k = min(t, max(0.0, kalan)); harc += k; kalan -= k
                        tam = tam and abs(k - t) < 1e-9
                    tavan = UST if dinamik else oran
                    kilit = (bool(borca_bagli) and fgid_once > 5 and (borca_bagli != "tavan" or (oranlar and oranlar[-1] >= tavan - 1e-9))) or (altin_kilit and d > d_eski + 1e-12)
                    sinir = ver_once if kilit else float("inf")
                    kilit_yil += kilit
                    ks = []
                    if kalici_kaynak and dinamik:
                        kalan = min(kalan, kalan - (oran - BAS0) / 100 * satis)
                    for t, st in vergi:
                        k = min(t, max(0.0, kalan), max(0.0, sinir - ver)) if n_ >= st else 0.0
                        if geri_gelmez:
                            k = max(k, onceki_k[len(ks)])
                            onceki_k[len(ks)] = k
                        ks.append(k)
                        tam = tam and abs(k - t) < 1e-9
                        ver += k; kalan -= k
                    if bitis is None and tam and n_ >= 5:
                        bitis = y
                    net = gelir + ek - harc - ver
                    faiz = i * d / n
                    kur = s.get("kur_carpani", 1.0) * T1.DOVIZ_PAYI * d / n * ((1 + p) / (1 + T1.P_ABD / 100) - 1)
                    fdd = fdd0 - ek + net
                    d_eski = d
                    d = d / n + faiz + kur - fdd
                    gfd = fg0 - A(y) + harc
                    fgel, fgid = 100 * faiz / (gfd + fdd), 100 * faiz / (gfd + faiz)
                    seri[y] = (d, fgid, fgel, oran)
                    if y in T1.UFUK.values():
                        for bi, (kk, (tt, _)) in enumerate(zip(ks, vergi)):
                            blok_dokum.append({'senaryo': sn, 'kayip_bandi': kb, 'kural': ad, 'yil': y, 'blok': BLOK_AD[bi], 'blok_tam_gsyih': round(tt, 4), 'kaldirilan_gsyih': round(kk, 4)})
                    ver_once, fgid_once = ver, fgid
                    bitti = bitti or (tam and n_ >= 5)
                    oranlar.append(oran)
                    if dinamik:
                        taban = BAS0 if (once_vergi and not bitti) else ALT
                        oran = min(UST, max(taban, oran + max(-ADIM, min(ADIM, KAT * ((fgid if gosterge_gider else fgel) - HEDEF)))))
                for uf, yy in T1.UFUK.items():
                    x = seri[yy]
                    rows.append({"senaryo": sn, "kayip_bandi": kb, "kural": ad, "ufuk": uf, "borc_gsyih": round(x[0], 2), "faiz_gider": round(x[1], 2),
                                 "faiz_gelir": round(x[2], 2), "ciro_orani": round(x[3], 2), "tam_kalkis": bitis or "kalkmaz"})
                ozet.append({"senaryo": sn, "kayip_bandi": kb, "kural": ad, "faiz_gider_5_tutan_ufuk_3te": sum(seri[yy][1] <= 5 for yy in T1.UFUK.values()),
                             "ilk_uyum_faiz_gider_5": next((y for y in sorted(seri) if all(seri[z][1] <= 5 for z in seri if z >= y)), "yok"),
                             "oran_min": round(min(oranlar), 2), "oran_max": round(max(oranlar), 2), "oran_ort": round(statistics.mean(oranlar), 2),
                             "oran_std_yillik_degisim": round(statistics.pstdev([b - a for a, b in zip(oranlar, oranlar[1:])]), 3),
                             "borc_25": round(seri[2050][0], 2), "tam_kalkis": bitis or "kalkmaz", "kilitli_yil": kilit_yil,
                             "kalan_vergi_25": round(sum(t for t, _ in vergi) - ver, 3)})
    os.makedirs(run)
    for ad, rr in (("results.csv", rows), ("karsilastirma.csv", ozet), ("bloklar_ufuk.csv", blok_dokum)):
        with open(os.path.join(run, ad), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rr[0].keys())); w.writeheader(); w.writerows(rr)
    for o in ozet:
        print(o["senaryo"], o["kayip_bandi"], o["kural"], o["faiz_gider_5_tutan_ufuk_3te"], o["ilk_uyum_faiz_gider_5"], o["oran_min"], o["oran_max"], o["oran_ort"], o["borc_25"], o["tam_kalkis"])
    return rows


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("kullanım: d43_dinamik_kaynakli.py <run_klasoru>")
    main(sys.argv[1])
