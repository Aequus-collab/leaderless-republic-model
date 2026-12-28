"""T5 tur 3: gider tarafı (D34) ve ÖTV + ÖİV ayrı kaldırma senaryosu (c).

Kullanım (depo kökünden): python3 scripts/t5_tur3.py <run_klasoru>

Gider kalemleri: HMB Muhasebat merkezi yönetim bütçe giderleri, ekonomik sınıflandırma 4. düzey (Ekod4), 2025 (resmi).
Kesinti oranları ve takvimler VARSAYIMDIR; her biri varsayimlar.csv'de etiketli. Kesinti GSYİH payı olarak sabit tutulur.
Borç yolu, değişmez denetimi ve dağılım t5_tur1 fonksiyonlarıyla aynı denklemle (M1, D33) yürür; tek fark: faiz dışı
denge yıllık tasarruf kadar iyileşir, faiz dışı gider aynı kadar azalır.
Kamu taşıt ve bina stokunun değeri N/A: tek seferlik satış geliri hesaplanmadı.
"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import t5_tur1 as T1  # noqa: E402

ESLEME = os.path.join(T1.D, "processed", "d35_fonksiyonel_esleme.csv")  # scripts/d35_esleme.py
ADAY_YIL = 7  # varsayım: kesinti adayları 7 yılda doğrusal (doktrin geçiş takvimi)
EKOD = os.path.join(T1.D, "processed", "hmb", "hmb_muhasebat_20261218", "my_2006_2025_giderler_ekod4__02.csv")
VARS = T1.VARSAYIM
etiket = T1.etiket

# Ekod4 satırları: (e1, e2, e3, e4). Ad tablo ile birebir doğrulanır.
KALEM = {
    "personel": (("1", "0", "0", "0"), "Personel Giderleri"),
    "sgk_devlet_primi": (("2", "0", "0", "0"), "Sosyal Güvenlik Kurumlarına Devlet Primi Giderleri"),
    "tasit_kiralama": (("3", "5", "50", "2"), "Taşıt Kiralama Giderleri"),
    "personel_servisi_kiralama": (("3", "5", "50", "12"), "Personel Servisi Kiralama Giderleri"),
    "hava_tasiti_kiralama": (("3", "5", "50", "9"), "Hava Taşıtı Kiralama Giderleri"),
    "tasit_bakim": (("3", "7", "30", "3"), "Taşıt Bakım ve Onarım Giderleri"),
    "tasit_lastik": (("3", "7", "10", "5"), "Taşıtlar İçin Lastik Alımları"),
    "tasit_yedek_parca": (("3", "7", "10", "6"), "Taşıtlar İçin Yedek Parça Alımları"),
    "tasit_tescil": (("3", "4", "30", "3"), "Taşıtların Tescil, Muayene ve Belgelendirme Giderleri"),
    "kara_tasiti_alimi": (("6", "1", "40", "1"), "Kara Taşıtı  Alımları"),
    "sermaye_tasit_kiralama_1": (("6", "5", "60", "2"), "Taşıt Kiralaması Giderleri"),
    "sermaye_tasit_kiralama_2": (("6", "6", "60", "2"), "Taşıt Kiralaması Giderleri"),
    "sermaye_tasit_kiralama_3": (("6", "7", "60", "2"), "Taşıt Kiralaması Giderleri"),
    "sermaye_tasit_kiralama_4": (("6", "9", "30", "5"), "Taşıt Kiralaması Giderleri"),
    "akaryakit": (("3", "2", "30", "2"), "Akaryakıt ve Yağ  Alımları"),
    "akaryakit_genel": (("3", "2", "30", "4"), "Genel Amaçlı Akaryakıt ve Yağ  Alımları"),
    "hizmet_binasi_kira": (("3", "5", "50", "5"), "Hizmet Binası Kiralama Giderleri"),
    "lojman_kira": (("3", "5", "50", "6"), "Lojman Kiralama Giderleri"),
    "bina_kiralamasi_sermaye": (("6", "5", "60", "5"), "Bina Kiralaması Giderleri"),
    "hizmet_binasi_bakim": (("3", "8", "10", "0"), "Hizmet Binası  Bakım ve Onarım Giderleri"),
    "lojman_bakim": (("3", "8", "20", "0"), "Lojman  Bakım ve Onarımı Giderleri"),
    "bina_alim": (("6", "4", "30", "0"), "Bina Alım ve Kamulaştırma Giderleri"),
    "hizmet_binasi_arsa": (("6", "4", "20", "1"), "Hizmet Binası İçin Arsa Alım ve Kamulaştırma Giderleri"),
    "hizmet_binasi_yapim": (("6", "5", "70", "1"), "Hizmet Binası Yapım Giderleri"),
    "hizmet_binasi_buyuk_onarim": (("6", "7", "70", "1"), "Hizmet Binası Büyük Onarım Giderleri"),
    "temsil": (("3", "6", "0", "0"), "Temsil ve Tanıtma Giderleri"),
}

PAKET = {  # (alt kalemler, üst kalemler)
    "tasit": (["tasit_kiralama", "tasit_bakim", "tasit_lastik", "tasit_yedek_parca", "tasit_tescil", "kara_tasiti_alimi",
               "sermaye_tasit_kiralama_1", "sermaye_tasit_kiralama_2", "sermaye_tasit_kiralama_3", "sermaye_tasit_kiralama_4"],
              ["personel_servisi_kiralama", "akaryakit", "akaryakit_genel"]),
    "bina": (["hizmet_binasi_kira", "lojman_kira", "hizmet_binasi_bakim", "lojman_bakim", "bina_alim", "hizmet_binasi_arsa",
              "hizmet_binasi_yapim", "hizmet_binasi_buyuk_onarim"], ["bina_kiralamasi_sermaye"]),
    "temsil": (["temsil"], []),
}
KESINTI = {"tasit": (1.0, 1.0), "bina": (0.20, 0.50), "temsil": (1.0, 1.0)}  # varsayım: (alt, üst) kesilen pay
PERSONEL_AZALMA = (0.10, 0.25)   # varsayım: dijitalleşmeyle personel gideri azalması, 10 yılda doğrusal
PERSONEL_YIL = 10
PAKET_YIL = 3                    # varsayım: taşıt, bina, temsil kesintisi 3 yılda tam ("hemen")


def ekod_2025():
    R = list(csv.reader(open(EKOD, encoding="utf-8")))
    if R[3][-1].strip() != "2025":
        sys.exit("DUR: Ekod4 son sütunu 2025 değil")
    out = {}
    for k, (kod, ad) in KALEM.items():
        bul = [r for r in R if tuple(c.strip() for c in r[1:5]) == kod]
        if len(bul) != 1 or bul[0][5].strip() != ad.strip():
            sys.exit(f"DUR: {kod} {ad} satırı bulunamadı ya da adı uyuşmuyor")
        out[k] = float(bul[0][10]) / 1000  # bin TL -> milyon TL
    return out


def yol3(s, d0, fdd0, fg0, i0, kayip, tasarruf_f):
    d, out = d0, {}
    for y in range(T1.BAZ + 1, 2051):
        g, p, r = s["g"][y] / 100, s["p"][y] / 100, s["r"] / 100
        w = min(1.0, (y - T1.BAZ) / (T1.ORTUK_HEDEF_YIL - T1.BAZ))
        i = (1 - w) * i0 + w * ((1 + r) * (1 + p) - 1)
        n = (1 + g) * (1 + p)
        faiz = i * d / n
        kur = T1.DOVIZ_PAYI * d / n * ((1 + p) / (1 + T1.P_ABD / 100) - 1)
        faz = min(1.0, (y - T1.BAZ) / T1.FAZ_YIL)
        ts = tasarruf_f(y)
        fdd = fdd0 - kayip * faz + ts
        d = d / n + faiz + kur - fdd
        gider = fg0 - ts + faiz
        out[y] = {"borc_gsyih": d, "faiz_gsyih": faiz, "faiz_gider_payi": 100 * faiz / gider, "fdd_gsyih": fdd, "tasarruf_gsyih": ts}
    return out


def main(run):
    if os.path.exists(run):
        sys.exit(f"DUR: {run} zaten var")
    E, g, P, imf = ekod_2025(), T1.gelir_kalemleri(), T1.panel_2025(), T1.imf_tahmin()
    Y = P["gsyih_cari"]
    pct = lambda x: 100 * x / Y
    T1.senaryo_etiketleri()
    etiket("gider kalemleri 2025", "HMB Muhasebat Ekod4 2025, merkezi yönetim", "resmi", EKOD)
    etiket("taşıt paketi alt", "kara taşıtı alımı, taşıt kiralama, bakım, lastik, yedek parça, tescil: yüzde 100 kesilir", "varsayım", "D34: taşıtlar satılır")
    etiket("taşıt paketi üst", "alt + personel servisi kiralama + akaryakıt (3.2.30.2 ve 3.2.30.4) yüzde 100", "varsayım",
           "akaryakıtın taşıt payı N/A; üst sınır tamamını sayar. Hava taşıtı kiralama (13,4 milyar TL) ve güvenlik-savunma taşıtları dışarıda")
    etiket("bina paketi", "hizmet binası ve lojman kira, bakım, alım, arsa, yapım, büyük onarım: yüzde 20 (alt) / 50 (üst) kesilir; üste 6.5.60.5 bina kiralaması eklenir",
           "varsayım", "6.5.60.5'in içeriği (ör. kiralama modeli tesisler) doğrulanmadı; yalnız üst sınırda")
    etiket("temsil", "yüzde 100 kesilir", "varsayım", "")
    etiket("paket takvimi", f"{PAKET_YIL} yılda doğrusal", "varsayım", "D34 'hemen'")
    etiket("dijitalleşme personel azalması", f"personel + SGK devlet primi yüzde {int(100*PERSONEL_AZALMA[0])} (alt) / {int(100*PERSONEL_AZALMA[1])} (üst), {PERSONEL_YIL} yılda doğrusal (doğal ayrılma)",
           "varsayım", "OECD/e-devlet tasarruf literatüründen kaynaklı aralık BULUNAMADI (N/A); oranlar kaynaksız varsayım")
    etiket("memurluktan sivil topluma görev devri", "net etki 0 (gider devlet bütçesinden çıkar, görevin maliyeti başka yerde doğar)", "varsayım",
           "devredilecek görevlerin listesi ve maliyeti N/A")
    etiket("tek seferlik satış (taşıt, bina)", "hesaplanmadı", "N/A",
           "kamu taşıt değeri ve Milli Emlak bina stoku değeri için resmi kaynak bulunamadı; taşıt sayısı 111.599 (Haziran 2024) yalnız basın (BirGün), resmi değil")

    paket = {}
    for ad, (alt_k, ust_k) in PAKET.items():
        a = sum(E[k] for k in alt_k) * KESINTI[ad][0]
        u = (sum(E[k] for k in alt_k) + sum(E[k] for k in ust_k)) * KESINTI[ad][1]
        paket[ad] = (pct(a), pct(u))
    es = list(csv.DictReader(open(ESLEME, encoding="utf-8")))
    gr = {}
    for r in es:
        gr[r["grup"]] = gr.get(r["grup"], 0.0) + float(r["milyon_tl_2025"])
    faizsiz = sum(v for k, v in gr.items() if k not in ("faiz", "transfer"))
    cekirdek_pay = (gr["A"] + gr["B"] + gr["ortak_idare"]) / faizsiz
    aday = pct(gr["kesinti_adayi"])
    etiket("D35 eşleme", "Fkod3 2025 -> 11 alan / kesinti adayı / karar bekliyor", "varsayım (öneri, D35)", ESLEME)
    etiket("verimlilik kesintisinin kapsamı", f"personel kesintisi yalnız çekirdek payına uygulanır: (A + B + ortak idare) / (gider - faiz - transfer) = {cekirdek_pay:.3f}",
           "varsayım", "Ekod ile Fkod çapraz tablosu yok; personel fonksiyonlara gider payıyla dağıtıldı. Taşıt, bina, temsil paketleri tamamına uygulandı")
    etiket("kesinti adayı senaryosu", f"kesinti adayları yüzde 100, {ADAY_YIL} yılda doğrusal", "varsayım", "D35; yalnız 'kesinti_ust_aday' satırlarında")
    pers_tab = pct(E["personel"] + E["sgk_devlet_primi"])
    pers = (pers_tab * cekirdek_pay * PERSONEL_AZALMA[0], pers_tab * cekirdek_pay * PERSONEL_AZALMA[1])
    toplam = tuple(sum(v[i] for v in paket.values()) + pers[i] for i in (0, 1))

    otv_k = ["otv_petrol", "otv_motorlu", "otv_alkol", "otv_tutun", "otv_kola", "otv_dayanikli"]
    kayip_c = pct(sum(g[k] for k in otv_k) + g["oiv"])
    t1 = json.load(open(os.path.join(T1.KOK, "runs", "2026-12-19_T5_tur1", "inputs.json"), encoding="utf-8"))
    aciklar = {"a_alt": t1["kayip_a_gsyih_alt_ust"][0], "a_ust": t1["kayip_a_olcekli_gsyih_alt_ust"][1], "b": t1["kayip_b_gsyih"], "c": kayip_c}

    def tasarruf_f(uc, aday_ekle=False):
        def f(y):
            t = y - T1.BAZ
            ek = aday * min(1.0, t / ADAY_YIL) if aday_ekle else 0.0
            return sum(v[uc] for v in paket.values()) * min(1.0, t / PAKET_YIL) + pers[uc] * min(1.0, t / PERSONEL_YIL) + ek
        return f

    d0, fdd0, fg0, i0 = pct(P["my_borc_toplam"]), pct(P["my_faiz_disi_denge"]), pct(P["my_gider_faiz_haric"]), P["my_ortuk_faiz"] / 100
    S = T1.senaryolar(imf)
    satir = []
    for sn, s in S.items():
        for ak, kay in [("temel", 0.0)] + list(aciklar.items()):
            for kes, f in [("kesintisiz", lambda y: 0.0), ("kesinti_alt", tasarruf_f(0)), ("kesinti_ust", tasarruf_f(1)), ("kesinti_ust_aday", tasarruf_f(1, True))]:
                yl = yol3(s, d0, fdd0, fg0, i0, kay, f)
                for uf, yy in T1.UFUK.items():
                    x = yl[yy]
                    satir.append({"acik": ak, "kayip_gsyih": round(kay, 3), "kesinti": kes, "senaryo": sn, "ufuk_yil": uf, "yil": yy,
                                  **{k: round(v, 3) for k, v in x.items()},
                                  "faiz_gider_5_kosullu": "GECTI" if x["faiz_gider_payi"] <= 5 else "KIRILDI"})
    os.makedirs(run)
    def yaz(ad, rows):
        with open(os.path.join(run, ad), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    yaz("results.csv", satir)
    kap = [{"acik": ak, "acik_gsyih": round(v, 3), "kesinti_alt_gsyih": round(toplam[0], 3), "kesinti_ust_gsyih": round(toplam[1], 3),
            "kapatma_alt_yuzde": round(100 * toplam[0] / v, 1), "kapatma_ust_yuzde": round(100 * toplam[1] / v, 1),
            "ust_arti_aday_gsyih": round(toplam[1] + aday, 3), "kapatma_ust_arti_aday_yuzde": round(100 * (toplam[1] + aday) / v, 1)} for ak, v in aciklar.items()]
    yaz("kapatma.csv", kap)
    kal = [{"kalem": k, "ekod4": ".".join(KALEM[k][0]), "milyon_tl_2025": round(E[k], 1), "gsyih_yuzde": round(pct(E[k]), 4),
            "milyar_usd": round(E[k] / 1000 / P["kur_tl_usd"], 3)} for k in KALEM]
    yaz("gider_kalemleri.csv", kal)

    # (c) dağılım: ÖTV + ÖİV'nin dilim payı (t5_tur1 eşlemesi)
    kalemler, pay, top = T1.haneler_2025()
    C = [v * 12 / 1e6 for _, v in top]
    _, otv_grup = T1.etkin_oranlar(g, C)
    vergi = {i: v for i, v in otv_grup.items() if i in (0, 1, 4, 6, 7)}  # kola, alkol+tütün, dayanıklı, petrol+motorlu, ÖİV
    dp = {}
    for r in csv.DictReader(open(T1.M2, encoding="utf-8")):
        if r["yil"] == str(T1.BAZ) and r["kapsam"] == "Turkiye" and r["tablo"] == "dilim_payi_kalem_icinde":
            dp.setdefault(r["kalem"], {})[r["dilim"]] = float(r["deger"])
    dag = []
    for dl in "12345":
        dag.append({"dilim": dl, "tuketim_payi": dp["Toplam tüketim harcaması"][dl],
                    "c_otv_oiv_indirimi_payi": round(sum(v * dp[kalemler[i]][dl] for i, v in vergi.items()) / sum(vergi.values()), 2),
                    **{f"{kalemler[i][:25]}": round(dp[kalemler[i]][dl], 2) for i in vergi}})
    yaz("dagilim_c.csv", dag)
    bil = [{"bilesen": k, "milyon_tl_2025": round(g[k], 1), "gsyih_yuzde": round(pct(g[k]), 3)} for k in otv_k + ["oiv"]]
    yaz("c_bilesenler.csv", bil)
    etiket("(c) dağılım eşlemesi", "petrol ve motorlu -> ulaştırma; alkol ve tütün -> 02; kola -> gıda; dayanıklı -> mobilya; ÖİV -> iletişim; vergi tamamen tüketiciye yansır",
           "varsayım", "t5_tur1 ile aynı; petrol ÖTV'sinin hane dışı (ticari) kısmı ayrılmadı")
    yaz("varsayimlar.csv", [{k: str(v) for k, v in x.items()} for x in VARS])

    deg = [
        {"degismez": "Faiz gideri <= giderin %5'i", "durum": "koşullu hesaplandı", "not": "results.csv faiz_gider_5_kosullu; tasarruf faiz dışı gideri düşürür, oranı büyütür"},
        {"degismez": "En alt %10 hane kaybetmiyor", "durum": "değerlendirilemedi", "not": "veri %20'lik dilimde; personel azaltımının ve ikamenin hane etkisi yok"},
        {"degismez": "Bütçe payları <= %100, varlık fonu, yerel-merkez finansmanı", "durum": "modellenmedi", "not": "M1 kapsamı dışında"},
        {"degismez": "Enflasyon %2-4", "durum": "girdi, sonuç değil", "not": "t5_tur1 ile aynı"},
    ]
    yaz("degismezler.csv", deg)
    ozet = {"paket_gsyih_alt_ust": {k: [round(a, 3), round(b, 3)] for k, (a, b) in paket.items()},
            "personel_sgk_taban_gsyih": round(pers_tab, 3), "personel_tasarruf_gsyih_alt_ust": [round(x, 3) for x in pers],
            "cekirdek_pay": round(cekirdek_pay, 4), "grup_gsyih": {k: round(pct(v), 3) for k, v in gr.items()}, "kesinti_adayi_gsyih": round(aday, 3),
            "toplam_tasarruf_gsyih_alt_ust": [round(x, 3) for x in toplam], "aciklar_gsyih": {k: round(v, 3) for k, v in aciklar.items()},
            "kur_tl_usd_2025": P["kur_tl_usd"], "gsyih_milyon_tl": Y}
    json.dump(ozet, open(os.path.join(run, "ozet.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(ozet, ensure_ascii=False, indent=1))
    for r in kap: print(r)
    for r in bil: print(r)
    for r in dag: print({k: r[k] for k in ("dilim", "tuketim_payi", "c_otv_oiv_indirimi_payi")})
    for r in satir:
        if r["senaryo"] == "baz": print(r["acik"], r["kesinti"], r["ufuk_yil"], r["borc_gsyih"], r["faiz_gider_payi"], r["faiz_gider_5_kosullu"])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("kullanım: t5_tur3.py <run_klasoru>")
    main(sys.argv[1])
