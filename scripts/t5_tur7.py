"""T5 tur 7: tur 6 + iki düzeltme (19 Ara 2026, D40).
a) Faiz/gider paydası: gider = faiz dışı gider - harcama kesintisi + öncelikli harcama (faizsiz kredi, bırakma fonu) + faiz.
   Vergi indirimi gideri değil geliri düşürür. Tur 6'da payda yalnız net farkı düşüyordu (hata). Gelir paydası da verilir.
b) Ciro vergisi kaldırılan vergilerin yerine: KV'ye nötr oran, kaldırılan vergilerin tamamını karşılayan oran,
   tasarruf tavanından sonra kalan açığı karşılayan oran. Taban davranışsız (2025 satış tahmini sabit), etiketli.

Tur 6 açıklaması:

Kullanım (depo kökünden): python3 scripts/t5_tur6.py <run_klasoru>

1) Gelir vergisi: %2,5 ile başlayan artan oranlı üç tarife; 2025 ücret tarifesine (GVK 103, Tebliğ 329) göre gelir oranı.
   Ücret dağılımı log-normal: medyan = m x brüt asgari ücret, sigma brüt hanehalkı Gini'sinden (TÜİK th1, 2025: 0,431).
   Matrah = brüt x 0,85 (SGK işçi %14 + işsizlik %1). Asgari ücret istisnası varlı ve yoklu iki değişke.
2) Kurumlar vergisi yerine ciro vergisi: 2025 KV tahsilatına eşit gelir için oran; kâra oranı; Pillar Two (5520 ek md. 1-2).
3) Faizsiz kredi: stok (GSYİH payı, varsayım) x devlet borçlanma faizi (örtük faiz yolu) = yıllık maliyet.
4) Birleşik takvim: tur 5 blokları + GV tarife bloğu + faizsiz kredi (öncelikli harcama), 7/15/25 yıl borç.
"""
import csv
import json
import math
import os
import sys
from statistics import NormalDist

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import t5_tur1 as T1  # noqa: E402
import t5_tur3 as T3  # noqa: E402
import t5_tur5 as T5  # noqa: E402

etiket = T1.etiket
TUR5 = os.path.join(T1.KOK, "runs", "2026-12-19_T5_tur5")

# 1) Gelir vergisi
ASGARI_BRUT_AY = 26005.50       # resmi: 2025 brüt asgari ücret (Asgari Ücret Tespit Komisyonu 24.12.2024)
SGK_ISCI = 0.15                 # resmi: SGK işçi %14 + işsizlik %1
GINI_BRUT = 0.431               # resmi: TÜİK th1, 2025 brüt hanehalkı geliri Gini (kişi ücret dağılımı yerine vekil: varsayım)
ESIK = [158000, 330000, 1200000, 4300000]   # resmi: 2025 ücret tarifesi dilim sınırları (Tebliğ 329)
ESKI = [15, 20, 27, 35, 40]                 # resmi: 2025 oranlar
TARIFE = {"T1_yumusak": [2.5, 10, 20, 30, 40], "T2_orta": [2.5, 7.5, 15, 25, 35], "T3_dik": [2.5, 5, 15, 30, 45]}  # öneri
MEDYAN_KAT = (1.0, 1.3, 1.6)    # varsayım: ücret medyanı / brüt asgari ücret
TARIFE_PAYI = (0.7, 0.9)        # varsayım: GV'nin (faiz vergisi hariç) tarifeye bağlı kısmı (ücret + beyan); kalanı kâr payı, kira, serbest meslek stopajı
GV_TOPLAM = 2_813_243.6         # resmi: HMB Detay2 2025, a) Gelir Vergisi, milyon TL
# 2) Ciro vergisi
KV_2025 = 1_223_874.5           # resmi: HMB Detay2 2025, b) Kurumlar Vergisi, milyon TL
NET_SATIS_2024 = 78_245_505.0   # TÜİK/TCMB sektör bilançoları 2024, tüm firmalar net satış, milyon TL (basın aktarımı, ikincil)
FAAL_KAR_2024 = 3_746_226.0     # aynı kaynak, faaliyet kârı
IMALAT = (22_293_000.0, 1_636_000.0)  # aynı kaynak, imalat net satış ve faaliyet kârı
# 3) Faizsiz kredi
KREDI_STOK = (1.0, 3.0)         # varsayım: faizsiz kredi stoku, GSYİH yüzdesi (kaynak yok)
KREDI_YIL = 5                   # varsayım: stok 5 yılda kurulur
FON_2025 = 38.80                # resmi: HMB iç borçlanma nakit kümülatif maliyet, Aralık 2025, yıllık bileşik %
# D40: tütün ve alkol
TA_YUMUSATMA = (0.25, 0.50)     # yazar yönü + öneri: tütün ve alkol ÖTV'si %25 ya da %50 indirilir (kalkmaz)
TA_FON = (0.10, 0.20)           # öneri: kalan tütün ve alkol ÖTV'sinin bırakma teşvik fonuna ayrılan payı
CIRO_ORANLARI = (0.75, 1.11, 1.5)  # öneri: şirket ciro vergisi seçenekleri (yüzde)


def lognormal_kantiller(medyan, sigma, n=4000):
    nd = NormalDist()
    return [medyan * math.exp(sigma * nd.inv_cdf((k + 0.5) / n)) for k in range(n)]


def vergi(m, oran):
    t, alt = 0.0, 0.0
    for es, o in zip(ESIK + [float("inf")], oran):
        if m > alt:
            t += (min(m, es) - alt) * o / 100
        alt = es
    return t


def gv_hesap():
    sigma = math.sqrt(2) * NormalDist().inv_cdf((GINI_BRUT + 1) / 2)
    AU = ASGARI_BRUT_AY * 12
    m_au = AU * (1 - SGK_ISCI)
    satir, egri = [], []
    for k in MEDYAN_KAT:
        G = lognormal_kantiller(k * AU, sigma)
        M = [g * (1 - SGK_ISCI) for g in G]
        eski = [max(0.0, vergi(m, ESKI) - vergi(m_au, ESKI)) for m in M]
        E = sum(eski)
        for ad, o in TARIFE.items():
            for ist in ("istisna_var", "istisna_yok"):
                yeni = [max(0.0, vergi(m, o) - (vergi(m_au, o) if ist == "istisna_var" else 0.0)) for m in M]
                Ny = sum(yeni)
                n5 = len(M) // 5
                pay = lambda v: [round(100 * sum(v[i * n5:(i + 1) * n5]) / sum(v), 1) for i in range(5)]
                satir.append({"medyan_kat": k, "tarife": ad, "istisna": ist, "gelir_orani_yeni_eski": round(Ny / E, 3),
                              "eski_dilim_payi": pay(eski), "yeni_dilim_payi": pay(yeni)})
                if k == 1.3:
                    for q in (0.2, 0.5, 0.8, 0.95, 0.99):
                        i = int(q * len(M))
                        egri.append({"tarife": ad, "istisna": ist, "yuzdelik": int(q * 100), "brut_yillik_tl": round(G[i]),
                                     "etkin_eski": round(100 * eski[i] / G[i], 2), "etkin_yeni": round(100 * yeni[i] / G[i], 2)})
    return sigma, satir, egri


def main(run):
    if os.path.exists(run):
        sys.exit(f"DUR: {run} zaten var")
    g, P, imf = T1.gelir_kalemleri(), T1.panel_2025(), T1.imf_tahmin()
    Y = P["gsyih_cari"]
    pct = lambda x: 100 * x / Y
    T1.senaryo_etiketleri()

    # 1) Gelir vergisi
    sigma, gv, egri = gv_hesap()
    t5 = json.load(open(os.path.join(TUR5, "ozet.json"), encoding="utf-8"))
    faiz_tl = [x * Y / 100 for x in t5["faiz_vergisi_gsyih_alt_ust"]]
    etiket("ücret dağılımı", f"log-normal, sigma {sigma:.3f} (Gini {GINI_BRUT}), medyan {MEDYAN_KAT} x brüt asgari ücret", "varsayım + resmi (Gini, asgari ücret)", "TÜİK th1; ücret dağılımı yayımlanmıyor (GİB beyan dağılımına erişilemedi)")
    etiket("GV tarifeye bağlı kısım", f"(GV toplam - faiz vergisi) x {TARIFE_PAYI}", "varsayım", "HMB Detay2 tevkifatı kaynağına göre kırmıyor")
    gv_kayip = []
    for r in gv:
        for bi, s_ in enumerate(TARIFE_PAYI):
            taban = (GV_TOPLAM - faiz_tl[1 - bi]) * s_   # alt kayıp için büyük faiz, küçük pay
            gv_kayip.append({**{k: r[k] for k in ("medyan_kat", "tarife", "istisna", "gelir_orani_yeni_eski")}, "tarife_payi": s_,
                             "kayip_gsyih": round(pct(taban * (1 - r["gelir_orani_yeni_eski"])), 3)})

    # 2) Ciro vergisi
    g24, g25 = float({r["yil"]: r for r in csv.DictReader(open(T1.PANEL, encoding="utf-8"))}["2024"]["gsyih_cari"]), Y
    satis25 = NET_SATIS_2024 * g25 / g24
    oran = 100 * KV_2025 / satis25
    marj = 100 * FAAL_KAR_2024 / NET_SATIS_2024
    marj_im = 100 * IMALAT[1] / IMALAT[0]
    ciro = {"satis_2025_tahmin_milyon_tl": round(satis25), "gerekli_ciro_orani_yuzde": round(oran, 3),
            "faaliyet_kar_marji_tum": round(marj, 2), "ciro_vergisi_kara_orani_tum": round(100 * oran / marj, 1),
            "faaliyet_kar_marji_imalat": round(marj_im, 2), "ciro_vergisi_kara_orani_imalat": round(100 * oran / marj_im, 1),
            "satis_gsyih_orani_2024": round(NET_SATIS_2024 / g24, 2)}
    ciro_sec = []
    for o in CIRO_ORANLARI:
        gel = satis25 * o / 100
        ciro_sec.append({"oran_yuzde": o, "gelir_milyon_tl": round(gel), "kv_farki_gsyih": round(pct(gel - KV_2025), 3),
                         "kara_orani_tum_yuzde": round(100 * o / marj, 1), "kara_orani_imalat_yuzde": round(100 * o / marj_im, 1)})
    etiket("2025 net satış", "2024 net satış x (GSYİH 2025 / GSYİH 2024)", "tahmin", "sektör bilançoları 2025 henüz yok")
    etiket("ciro vergisi kapsamı", "sektör bilançoları finans dışı firmalar; KV ise bankaları da içerir: oran üst sınır yönünde yanlı değil, kapsam farkı not edildi", "not", "")

    # 3) + 4) Birleşik takvim
    S = T1.senaryolar(imf)
    d0, fdd0, fg0, i0 = pct(P["my_borc_toplam"]), pct(P["my_faiz_disi_denge"]), pct(P["my_gider_faiz_haric"]), P["my_ortuk_faiz"] / 100

    def ortuk(s, y):
        w = min(1.0, (y - T1.BAZ) / (T1.ORTUK_HEDEF_YIL - T1.BAZ))
        return (1 - w) * i0 + w * ((1 + s["r"] / 100) * (1 + s["p"][y] / 100) - 1)

    tasarruf = T5_tasarruf()
    # Ciro ikamesi: referans paket T2 orta, tütün/alkol %50 yumuşatma
    ta0 = t5["otv_bilesen"]["otv_tutun"] + t5["otv_bilesen"]["otv_alkol"]
    kf0 = [k / sum(t5["otv_bilesen"].values()) for k in t5["kdv_on_otv_gsyih_alt_ust"]]
    gvk0 = sorted(r["kayip_gsyih"] for r in gv_kayip if r["medyan_kat"] == 1.3 and r["istisna"] == "istisna_var" and r["tarife"] == "T2_orta")
    b50 = {}
    for r in csv.DictReader(open(os.path.join(TUR5, "bloklar.csv"), encoding="utf-8")):
        b50.setdefault(r["kayip_bandi"], []).append(float(r["gsyih_yuzde"]))
    ciro_ikame = []
    for kb, ki in (("alt", 0), ("ust", 1)):
        L = sum(b50[kb][:6]) + gvk0[ki] + ta0 * 0.5 * (1 + kf0[ki]) + ta0 * 0.5 * kf0[ki]
        for cb, ci in (("alt", 0), ("ust", 1)):
            tav = tasarruf[ci](2050)
            for ad, ek_ in (("KV'ye nötr", 0.0), ("kaldırılan vergilerin tamamı", L), ("tasarruf tavanından sonra kalan açık", max(0.0, L - tav))):
                o = 100 * (KV_2025 + ek_ * Y / 100) / satis25
                ciro_ikame.append({"kayip_bandi": kb, "tasarruf_bandi": cb, "kaldirilan_vergi_gsyih": round(L, 3), "tasarruf_tavani_gsyih": round(tav, 3),
                                   "secenek": ad, "ciro_orani_yuzde": round(o, 2), "kara_orani_tum_yuzde": round(100 * o / marj, 1), "kara_orani_imalat_yuzde": round(100 * o / marj_im, 1)})
    etiket("ciro ikamesi tabanı", "2025 satış tahmini sabit, davranış tepkisi yok; referans paket T2 orta + tütün/alkol %50", "varsayım", "sektör ayrımı N/A")
    bloklar5 = {r["blok"]: None for r in csv.DictReader(open(os.path.join(TUR5, "bloklar.csv"), encoding="utf-8"))}
    b5 = {}
    for r in csv.DictReader(open(os.path.join(TUR5, "bloklar.csv"), encoding="utf-8")):
        b5.setdefault(r["kayip_bandi"], []).append((r["blok"], float(r["gsyih_yuzde"]), int(r["en_erken_yil_no"])))
    secim = [r for r in gv_kayip if r["medyan_kat"] == 1.3 and r["istisna"] == "istisna_var"]
    ta = t5["otv_bilesen"]["otv_tutun"] + t5["otv_bilesen"]["otv_alkol"]
    kask_f = [k / sum(t5["otv_bilesen"].values()) for k in t5["kdv_on_otv_gsyih_alt_ust"]]  # KDV-on-ÖTV / ÖTV (alt, üst)
    takvim_ozet, borc, ornek = [], [], []
    for tarife, yum, fon in [(t, y_, f_) for t in TARIFE for y_ in TA_YUMUSATMA for f_ in TA_FON]:
        gvk = sorted(r["kayip_gsyih"] for r in secim if r["tarife"] == tarife)
        for kb, ki in (("alt", 0), ("ust", 1)):
            ta_blok = ta * yum * (1 + kask_f[ki]) + ta * (1 - yum) * kask_f[ki]
            fon_tut = ta * (1 - yum) * fon
            for cb, ci in (("alt", 0), ("ust", 1)):
                A = tasarruf[ci]
                for sn, s in S.items():
                    kredi = lambda y, s=s: KREDI_STOK[ki] * min(1.0, (y - T1.BAZ) / KREDI_YIL) * ortuk(s, y)
                    blok = [("0 faizsiz kredi maliyeti", kredi, 1), ("0b bırakma fonu", (lambda y, t=fon_tut: t), 1)] + \
                           [(b, (lambda y, t=t: t), st) for b, t, st in b5[kb][:4]] + \
                           [("4b GV tarifesi", (lambda y, t=gvk[ki]: max(0.0, t)), 2)] + [(b, (lambda y, t=t: t), st) for b, t, st in b5[kb][4:6]] + \
                           [("7 tütün + alkol yumuşatma + KDV-on-ÖTV", (lambda y, t=ta_blok: t), 5)]
                    kes_y, bitis = {}, None
                    for y in range(T1.BAZ + 1, 2051):
                        kalan, kes = A(y), {}
                        for ad, f, st in blok:
                            tut = f(y)
                            k_ = min(tut, max(0.0, kalan)) if y - T1.BAZ >= st else 0.0
                            kes[ad] = (k_, tut)
                            kalan -= k_
                        kes_y[y] = kes
                        if bitis is None and all(abs(k_ - t_) < 1e-9 for k_, t_ in kes.values()) and y - T1.BAZ >= 5:
                            bitis = y
                    fark = lambda y, A=A, kes_y=kes_y: A(y) - sum(k_ for k_, _ in kes_y[y].values())
                    ek = lambda y, kes_y=kes_y: kes_y[y]["0 faizsiz kredi maliyeti"][0] + kes_y[y]["0b bırakma fonu"][0]
                    yl = yol7(s, d0, fdd0, fg0, i0, fark, A, ek)
                    for uf, yy in T1.UFUK.items():
                        x = yl[yy]
                        borc.append({"tarife": tarife, "ta_yumusatma": yum, "ta_fon": fon, "kayip_bandi": kb, "tasarruf_bandi": cb, "senaryo": sn, "ufuk_yil": uf, "yil": yy,
                                     **{k: round(v, 3) for k, v in x.items()}, "faiz_gider_5_kosullu": "GECTI" if x["faiz_gider_payi"] <= 5 else "KIRILDI"})
                    if sn == "baz":
                        son = kes_y[2050]
                        takvim_ozet.append({"tarife": tarife, "ta_yumusatma": yum, "ta_fon": fon, "fon_gsyih": round(fon_tut, 3), "fon_tl_milyon": round(fon_tut * Y / 100), "fon_kisi_basi_tl_420651": round(fon_tut * Y / 100 * 1e6 / 420651), "fon_kisi_basi_tl_1milyon": round(fon_tut * Y / 100 * 1e6 / 1e6), "gv_kayip_gsyih": gvk[ki], "kayip_bandi": kb, "tasarruf_bandi": cb,
                                            "tam_kalkis_yili": bitis or "kalkmaz", "2050_kalan_gsyih": round(sum(t_ - k_ for k_, t_ in son.values()), 3),
                                            "kalan": "; ".join(f"{a} {round(t_ - k_, 3)}" for a, (k_, t_) in son.items() if t_ - k_ > 1e-6) or "yok",
                                            "kredi_maliyeti_2026": round(son and kes_y[2026]["0 faizsiz kredi maliyeti"][1], 3),
                                            "kredi_maliyeti_2035": round(kes_y[2035]["0 faizsiz kredi maliyeti"][1], 3)})
                        if tarife == "T2_orta" and yum == 0.5 and fon == 0.1 and kb == "alt" and cb == "ust":
                            for y in (2026, 2027, 2028, 2030, 2032, 2035, 2040):
                                ornek.append({"yil": y, "tasarruf": round(A(y), 3), **{a: round(k_, 3) for a, (k_, _) in kes_y[y].items()}})
    for sn, s in S.items():
        yl = yol7(s, d0, fdd0, fg0, i0, lambda y: 0.0, lambda y: 0.0, lambda y: 0.0)
        for uf, yy in T1.UFUK.items():
            x = yl[yy]
            borc.append({"tarife": "temel", "kayip_bandi": "", "tasarruf_bandi": "", "senaryo": sn, "ufuk_yil": uf, "yil": yy,
                         **{k: round(v, 3) for k, v in x.items()}, "faiz_gider_5_kosullu": "GECTI" if x["faiz_gider_payi"] <= 5 else "KIRILDI"})
    etiket("faizsiz kredi", f"stok {KREDI_STOK} % GSYİH, {KREDI_YIL} yılda kurulur; maliyet = stok x örtük faiz (2025: {100 * i0:.1f}; HMB nakit maliyet Aralık 2025 {FON_2025})", "varsayım (stok) + resmi (faiz)", "öncelikli harcama: tasarruftan önce düşülür")
    etiket("GV bloğu", "medyan 1,3 x asgari ücret, istisna var; alt kayıp bandında küçük, üst bantta büyük kayıp", "varsayım", "")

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
    yaz("gv_tarife.csv", gv)
    yaz("gv_kayip.csv", gv_kayip)
    yaz("gv_etkin_oran.csv", egri)
    yaz("ciro_vergisi.csv", [ciro])
    yaz("ciro_secenekleri.csv", ciro_sec + [{"oran_yuzde": "sektör bazında", "gelir_milyon_tl": "N/A", "kv_farki_gsyih": "", "kara_orani_tum_yuzde": "", "kara_orani_imalat_yuzde": "yalnız toplam ve imalat yayımlandı (sektör bilançoları 2024 basın aktarımı)"}])
    yaz("takvim_ozet.csv", takvim_ozet)
    yaz("ciro_ikame.csv", ciro_ikame)
    yaz("takvim_ornek_T2.csv", ornek)
    yaz("results.csv", borc)
    yaz("pillar_two.csv", [
        {"madde": "kapsam", "metin": "5520 ek md. 1: konsolide hasılatı son dört dönemin en az ikisinde 750 milyon avroyu aşan çok uluslu gruplar", "kaynak": "mevzuat.gov.tr 5520, 19 Ara 2026"},
        {"madde": "asgari oran", "metin": "asgari kurumlar vergisi oranı %15", "kaynak": "5520 ek madde (7524 ile)"},
        {"madde": "kapsanan vergi", "metin": "gelir ve kurumlar vergisi ile benzeri, kâr dağıtımına dayalı, dağıtılmamış kazanç ve öz sermaye üzerinden vergiler", "kaynak": "5520 ek md. 2/1-i"},
        {"madde": "sonuç", "metin": "ciroya dayalı vergi tanımın dışında kalır (kazanç ya da öz sermaye üzerinden değil). Kapsamdaki gruplarda etkin oran sıfır görünür; yerel asgari tamamlayıcı vergi Türkiye'de %15'e tamamlanır. Bu gruplar ciro vergisi + %15 öder; tutar N/A (grup listesi ve GloBE kazancı yayımlanmıyor)", "kaynak": "çıkarım, mevzuata dayalı"}])
    yaz("degismezler.csv", [
        {"degismez": "Yıllık açık mali kural içinde (kestikçe indir)", "durum": "yapı gereği sağlandı", "not": "faizsiz kredi önce düşülür"},
        {"degismez": "Faiz gideri <= giderin %5'i", "durum": "koşullu hesaplandı", "not": "results.csv"},
        {"degismez": "En alt %10 hane kaybetmiyor", "durum": "GV için olumlu yönde (gv_tarife dilim payları), hane bazında değerlendirilemedi", "not": "ücret dağılımı vekil"},
        {"degismez": "Enflasyon %2-4", "durum": "girdi, sonuç değil", "not": ""}])
    yaz("varsayimlar.csv", [{k: str(v) for k, v in x.items()} for x in T1.VARSAYIM])
    ozet = {"ciro": ciro, "gv_sigma": round(sigma, 3)}
    json.dump(ozet, open(os.path.join(run, "ozet.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(ozet, ensure_ascii=False, indent=1))
    for r in ciro_ikame: print(r)
    for r in borc:
        if r["senaryo"] == "baz" and r.get("ta_yumusatma") in (0.5, None) and r.get("ta_fon") in (0.1, None) and r["tarife"] in ("T2_orta", "temel") and r["ufuk_yil"] in (7, 25):
            print(r["tarife"], r["kayip_bandi"], r["tasarruf_bandi"], r["ufuk_yil"], r["borc_gsyih"], r["faiz_gider_payi"], r["faiz_gelir_payi"], r["faiz_gider_5_kosullu"])


def yol7(s, d0, fdd0, fg0, i0, net, kesinti, ek):
    """Borç yolu. net(y): faiz dışı dengeye net katkı (tasarruf - vergi indirimi - öncelikli harcama).
    kesinti(y): harcama kesintisi (gider paydasından düşer). ek(y): öncelikli harcama (paydaya eklenir).
    Gelir paydası = faiz dışı gider + faiz dışı denge."""
    d, out = d0, {}
    for y in range(T1.BAZ + 1, 2051):
        g, p, r = s["g"][y] / 100, s["p"][y] / 100, s["r"] / 100
        w = min(1.0, (y - T1.BAZ) / (T1.ORTUK_HEDEF_YIL - T1.BAZ))
        i = s["i_yol"][y] if "i_yol" in s else (1 - w) * i0 + w * ((1 + r) * (1 + p) - 1)   # D48: bütçe faizi yolu verilmişse o
        n = (1 + g) * (1 + p)
        faiz = i * d / n
        kur = s.get("kur_carpani", 1.0) * T1.DOVIZ_PAYI * d / n * ((1 + p) / (1 + T1.P_ABD / 100) - 1)
        fdd = fdd0 + net(y)
        d = d / n + faiz + kur - fdd
        gfd = fg0 - kesinti(y) + ek(y)
        out[y] = {"borc_gsyih": d, "faiz_gsyih": faiz, "faiz_gider_payi": 100 * faiz / (gfd + faiz), "faiz_gelir_payi": 100 * faiz / (gfd + fdd),
                  "fdd_gsyih": fdd, "tasarruf_gsyih": kesinti(y)}
    return out


def T5_tasarruf():
    """Tur 4/5 tasarruf yolu (alt, üst)."""
    import t5_tur4 as T4
    F, E, P = T4.fkod_2025(), T3.ekod_2025(), T1.panel_2025()
    Y = P["gsyih_cari"]
    pct = lambda x: 100 * x / Y
    gr = {}
    for r in csv.DictReader(open(T3.ESLEME, encoding="utf-8")):
        gr[r["grup"]] = gr.get(r["grup"], 0.0) + float(r["milyon_tl_2025"])
    top = {"cekirdek": 0.0, "aday": 0.0, "aday_aralik": 0.0, "bekliyor": 0.0}
    for kod, sinif, _ in T4.AYRIM:
        top[sinif] += F[kod][1]
    faizsiz = sum(v for k, v in gr.items() if k not in ("faiz", "transfer"))
    cp = (gr["A"] + gr["B"] + gr["ortak_idare"] + top["cekirdek"]) / faizsiz
    paket = [0.0, 0.0]
    for ad, (a_k, u_k) in T3.PAKET.items():
        paket[0] += pct(sum(E[k] for k in a_k) * T3.KESINTI[ad][0])
        paket[1] += pct((sum(E[k] for k in a_k) + sum(E[k] for k in u_k)) * T3.KESINTI[ad][1])
    pers = [pct(E["personel"] + E["sgk_devlet_primi"]) * cp * x for x in T3.PERSONEL_AZALMA]
    aday = [pct(gr["kesinti_adayi"] + top["aday"]), pct(gr["kesinti_adayi"] + top["aday"] + top["aday_aralik"])]
    arazi = json.load(open(T5.TUR2, encoding="utf-8"))["oranlar_3_kat_ek_gelir_gsyih"]

    def tas(i):
        return lambda y: (paket[i] + arazi) * min(1.0, (y - T1.BAZ) / T3.PAKET_YIL) + pers[i] * min(1.0, (y - T1.BAZ) / T3.PERSONEL_YIL) + aday[i] * min(1.0, (y - T1.BAZ) / T3.ADAY_YIL)
    return tas(0), tas(1)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("kullanım: t5_tur6.py <run_klasoru>")
    main(sys.argv[1])
