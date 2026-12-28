"""T5 tur 5: (a+c) kademeli takvim (D36, D37) + vergi üstüne vergi ve faiz vergisi (D38), kural "kestikçe indir".

Kullanım (depo kökünden): python3 scripts/t5_tur5.py <run_klasoru>

Kural: her yıl kaldırılan vergilerin toplamı (seviye, % GSYİH) o yıl gerçekleşmiş gider kesintisi + arazi vergisi
(tur 4 tas yolu) toplamını aşmaz. Bloklar sırayla ve her biri en erken başlangıç yılından sonra doldurulur.
Böylece faiz dışı denge temel yoldan kötüleşmez; kesinti fazlası borç azaltır.
Bloklar (sıra varsayımdır, yazar değiştirebilir):
  1 ÖİV (yıl 1)  2 taşıt ÖTV yumuşatma (yıl 1)  3 temel KDV (a) (yıl 1)  4 faiz stopajı (yıl 2)
  5 kalan taşıt ÖTV (yıl 3)  6 petrol + dayanıklı + kola ÖTV (yıl 3)  7 tütün + alkol ÖTV (yıl 5; değişke: kalır)
Her ÖTV bloğu KDV matrahındaki ÖTV payını (3065 md. 24/b) da taşır: ÖTV kalkınca o KDV de kendiliğinden kalkar.
ÖİV KDV matrahına girmez (6802 md. 39), BSMV kendi matrahına girmez (6802 md. 31): bunlarda vergi üstüne vergi yok.
"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import t5_tur1 as T1  # noqa: E402
import t5_tur3 as T3  # noqa: E402
import t5_tur4 as T4  # noqa: E402

etiket = T1.etiket
TUR1 = os.path.join(T1.KOK, "runs", "2026-12-19_T5_tur1", "inputs.json")
TUR2 = os.path.join(T1.KOK, "runs", "2026-12-19_T5_tur2", "ozet.json")

# Vergi üstüne vergi: KDV genel oranı ve nihai tüketiciye kalan pay
KDV_GENEL = 0.20                 # resmi: genel oran yüzde 20 (2023'ten beri; ÖTV'li malların çoğu genel oranda). Kalem bazında oran N/A
NIHAI_PAY = (0.5, 1.0)           # varsayım: KDV-on-ÖTV'nin indirilemeyip nihai tüketicide kalan payı (işletme yakıtı vb. indirilir)
# Faiz stopajı tahmini (resmi alt kalem yayımlanmıyor)
BANKA_FAIZ_GIDERI = 6_630_000.0  # milyon TL, 2025; ikincil kaynak (BDDK Aylık Bülten, ekonomigazetesi.com köşe yazısı tablosu)
MEVDUAT_PAYI = (0.60, 0.80)      # varsayım: banka faiz giderinin mevduata ödenen kısmı
ETKIN_STOPAJ = (0.10, 0.175)     # varsayım: mevduat faizine etkin stopaj (TL kısa vade 2025'te yüzde 15'ten 17,5'e; uzun vade daha düşük)
DIGER_FAIZ = (0.10, 0.30)        # varsayım: DİBS, repo, özel tahvil, fon ve yıllık beyan faiz vergisi, mevduat stopajına oranla
TASIT_YUMUSATMA = (0.25, 0.50)   # varsayım: yıl 1-2 yumuşatmanın taşıt ÖTV gelirinden götürdüğü pay (dilim bazında tahsilat N/A)
DAVRANIS_ESNEKLIK = (-0.77, -1.99)  # D48 dolaylı: Norveç kayıt vergisi esnekliği, artış 0,77 / indirim 1,99 (Environmental and Resource Economics 2021, doi 10.1007/s10640-021-00578-6); vergiye esneklik, fiyata değil
# eski kaynaksız aralık (-0.5, -1.5), yedek t5_tur5.py.pre-20261219-D48

# ÖTV (II) sayılı liste, binek otomobil oranları, 4760 mevzuat metninden (raw/t5tur2_arazi_20261219/kanun_20261219/kanun_4760.txt)
TASIT_DILIM = [
    ("benzin/dizel <=1600 cc", 80),
    ("benzin/dizel 1600-2000 cc, matrah <=1,65 milyon TL", 150),
    ("benzin/dizel 1600-2000 cc, matrah >1,65 milyon TL", 170),
    ("benzin/dizel >2000 cc", 220),
    ("elektrik <=160 kW, matrah <=1,65 milyon TL", 25),
    ("elektrik <=160 kW, matrah >1,65 milyon TL", 55),
    ("elektrik >160 kW, matrah <=1,65 milyon TL", 65),
    ("elektrik >160 kW, matrah >1,65 milyon TL", 75),
]
SECENEK = {"A_tavan_150": lambda t: min(t, 150), "B_tavan_80": lambda t: min(t, 80), "C_tavan_40": lambda t: min(t, 40), "sifir": lambda t: 0}


def faiz_vergisi_tl():
    alt = BANKA_FAIZ_GIDERI * MEVDUAT_PAYI[0] * ETKIN_STOPAJ[0] * (1 + DIGER_FAIZ[0])
    ust = BANKA_FAIZ_GIDERI * MEVDUAT_PAYI[1] * ETKIN_STOPAJ[1] * (1 + DIGER_FAIZ[1])
    return alt, ust


def takvim(bloklar, A, ufuk=2050):
    """bloklar: [(ad, tutar, baslangic_yili_sirasi)], A(y): o yıl kullanılabilir tasarruf. Döner: yıl -> {blok: kesilen}."""
    out = {}
    for y in range(T1.BAZ + 1, ufuk + 1):
        kalan = A(y)
        kes = {}
        for ad, tutar, bas in bloklar:
            if y - T1.BAZ < bas:
                kes[ad] = 0.0
                continue
            k = min(tutar, max(0.0, kalan))
            kes[ad] = k
            kalan -= k
        out[y] = kes
    return out


def main(run):
    if os.path.exists(run):
        sys.exit(f"DUR: {run} zaten var")
    F, E, g, P, imf = T4.fkod_2025(), T3.ekod_2025(), T1.gelir_kalemleri(), T1.panel_2025(), T1.imf_tahmin()
    Y = P["gsyih_cari"]
    pct = lambda x: 100 * x / Y
    T1.senaryo_etiketleri()

    # Tasarruf yolu: tur 4 ile aynı hesap
    es = list(csv.DictReader(open(T3.ESLEME, encoding="utf-8")))
    gr = {}
    for r in es:
        gr[r["grup"]] = gr.get(r["grup"], 0.0) + float(r["milyon_tl_2025"])
    top = {"cekirdek": 0.0, "aday": 0.0, "aday_aralik": 0.0, "bekliyor": 0.0}
    for kod, sinif, _ in T4.AYRIM:
        top[sinif] += F[kod][1]
    faizsiz = sum(v for k, v in gr.items() if k not in ("faiz", "transfer"))
    cekirdek_pay = (gr["A"] + gr["B"] + gr["ortak_idare"] + top["cekirdek"]) / faizsiz
    paket = [0.0, 0.0]
    for ad, (alt_k, ust_k) in T3.PAKET.items():
        paket[0] += pct(sum(E[k] for k in alt_k) * T3.KESINTI[ad][0])
        paket[1] += pct((sum(E[k] for k in alt_k) + sum(E[k] for k in ust_k)) * T3.KESINTI[ad][1])
    pers = [pct(E["personel"] + E["sgk_devlet_primi"]) * cekirdek_pay * x for x in T3.PERSONEL_AZALMA]
    aday = [pct(gr["kesinti_adayi"] + top["aday"]), pct(gr["kesinti_adayi"] + top["aday"] + top["aday_aralik"])]
    arazi = json.load(open(TUR2, encoding="utf-8"))["oranlar_3_kat_ek_gelir_gsyih"]
    tur4 = json.load(open(os.path.join(T1.KOK, "runs", "2026-12-19_T5_tur4", "ozet.json"), encoding="utf-8"))
    for i in (0, 1):
        if abs(paket[i] + pers[i] - tur4["verimlilik_alt_ust"][i]) > 0.002 or abs(aday[i] - tur4["kesinti_adayi_alt_ust"][i]) > 0.002:
            sys.exit("DUR: tasarruf tur 4 ile uyuşmuyor")

    def tas(i):
        def f(y):
            t = y - T1.BAZ
            return (paket[i] + arazi) * min(1.0, t / T3.PAKET_YIL) + pers[i] * min(1.0, t / T3.PERSONEL_YIL) + aday[i] * min(1.0, t / T3.ADAY_YIL)
        return f
    etiket("tasarruf yolu", "tur 4 ile aynı: taşıt, bina, temsil + arazi 3 yılda; personel 10 yılda; kesinti adayı 7 yılda", "varsayım", "t5_tur4")

    # Kayıp kalemleri (% GSYİH)
    t1 = json.load(open(TUR1, encoding="utf-8"))
    a_kdv = (t1["kayip_a_gsyih_alt_ust"][0] - pct(g["oiv"]), t1["kayip_a_olcekli_gsyih_alt_ust"][1] - pct(g["oiv"]))
    otv = {k: pct(g[k]) for k in ("otv_motorlu", "otv_petrol", "otv_dayanikli", "otv_kola", "otv_tutun", "otv_alkol")}
    if abs(sum(otv.values()) - pct(g["otv_toplam"])) > 0.001:
        sys.exit("DUR: ÖTV bileşenleri toplamı tutmuyor")
    kaskad = tuple(KDV_GENEL * x for x in NIHAI_PAY)
    etiket("KDV matrahında ÖTV", "3065 md. 24/b: vergi, resim, harç matraha dahil; ÖTV kalkınca ÖTV x KDV oranı kadar KDV de kalkar", "resmi (mevzuat, 19 Ara 2026)", "mevzuat.gov.tr 3065")
    etiket("KDV-on-ÖTV kaybı", f"ÖTV x {KDV_GENEL} x nihai pay {NIHAI_PAY}", "varsayım (nihai pay) + resmi (oran)", "kalem bazında KDV oranı ve indirim payı N/A")
    etiket("ÖİV KDV matrahı", "dahil edilmez (6802 md. 39): vergi üstüne vergi yok", "resmi (mevzuat)", "mevzuat.gov.tr 6802")
    etiket("BSMV matrahı", "BSMV kendi matrahına girmez (6802 md. 31); bankacılık işlemleri KDV'den istisna", "resmi (mevzuat)", "mevzuat.gov.tr 6802")
    etiket("harç ve damga vergisi üst üste binmesi", "belge ve işlem bazında var olabilir (ör. tapu harcı ile damga), tahsilat ayrımı yayımlanmıyor: N/A", "N/A", "HMB Detay2 yalnız toplam veriyor")
    fz_tl = faiz_vergisi_tl()
    faiz = tuple(pct(x) for x in fz_tl)
    etiket("faiz vergisi (stopaj + beyan)", f"{fz_tl[0]:,.0f} - {fz_tl[1]:,.0f} milyon TL; banka faiz gideri x mevduat payı x etkin stopaj x (1 + diğer faiz)",
           "tahmin (resmi alt kalem yayımlanmıyor; TEPAV da aynı tespiti yapıyor)", "HMB Detay2: GV tevkifatı 2.630.187 milyon TL toplam, alt kırılım yok; SBB 2025 gelir tahmini cetveli de vermiyor")
    if fz_tl[1] > g.get("gv_tevkifat", 2_630_187.3):
        sys.exit("DUR: faiz vergisi tahmini GV tevkifatı toplamını aşıyor")
    etiket("kurumların faiz stopajı", "kurumlar vergisinden mahsup edilir; kaldırılınca net kayıp tahminden küçük olur (pay N/A)", "not", "")

    bantlar = {}
    for kb, ki in (("alt", 0), ("ust", 1)):
        m = 1 + kaskad[ki]
        mot_yum = otv["otv_motorlu"] * TASIT_YUMUSATMA[ki]
        bantlar[kb] = [
            ("1 ÖİV", pct(g["oiv"]), 1),
            ("2 taşıt ÖTV yumuşatma", mot_yum * m, 1),
            ("3 temel KDV (a)", a_kdv[ki], 1),
            ("4 faiz vergisi", faiz[ki], 2),
            ("5 kalan taşıt ÖTV", (otv["otv_motorlu"] - mot_yum) * m, 3),
            ("6 petrol + dayanıklı + kola ÖTV", (otv["otv_petrol"] + otv["otv_dayanikli"] + otv["otv_kola"]) * m, 3),
            ("7 tütün + alkol ÖTV", (otv["otv_tutun"] + otv["otv_alkol"]) * m, 5),
        ]
    etiket("blok sırası ve başlangıç yılı", "ÖİV, taşıt yumuşatma, temel KDV yıl 1; faiz yıl 2; kalan taşıt, akaryakıt, dayanıklı yıl 3; tütün ve alkol yıl 5", "varsayım (yazar notuna göre sıra)", "D36")

    satir_takvim, tam_yil, kalici = [], [], []
    S = T1.senaryolar(imf)
    d0, fdd0, fg0, i0 = pct(P["my_borc_toplam"]), pct(P["my_faiz_disi_denge"]), pct(P["my_gider_faiz_haric"]), P["my_ortuk_faiz"] / 100
    borc = []
    for kb, bl in bantlar.items():
        for degis, blk in (("hepsi_kalkar", bl), ("tutun_alkol_kalir", [b for b in bl if not b[0].startswith("7")])):
            L = sum(b[1] for b in blk)
            for cb, ci in (("alt", 0), ("ust", 1)):
                A = tas(ci)
                tk = takvim(blk, A)
                bitis = None
                for y, kes in tk.items():
                    kesilen = sum(kes.values())
                    if bitis is None and kesilen >= L - 1e-9:
                        bitis = y
                    if y <= 2040 or y in (2045, 2050):
                        satir_takvim.append({"kayip_bandi": kb, "degisken": degis, "tasarruf_bandi": cb, "yil": y, "yil_no": y - T1.BAZ,
                                             "tasarruf_gsyih": round(A(y), 3), "kaldirilan_gsyih": round(kesilen, 3), "borca_kalan_gsyih": round(A(y) - kesilen, 3),
                                             **{b: round(v, 3) for b, v in kes.items()}})
                son = tk[2050]
                tam_yil.append({"kayip_bandi": kb, "degisken": degis, "tasarruf_bandi": cb, "toplam_kayip_gsyih": round(L, 3),
                                "tasarruf_tavan_gsyih": round(A(2050), 3), "tam_kalkis_yili": bitis if bitis else "kalkmaz",
                                "2050_kalan_vergi_gsyih": round(L - sum(son.values()), 3),
                                "kalan_bloklar": "; ".join(f"{b} {round(t - son[b], 3)}" for b, t, _ in blk if t - son[b] > 1e-6) or "yok"})
                fark = lambda y, A=A, tk=tk: A(y) - sum(tk[y].values())
                for sn, s in S.items():
                    yl = T3.yol3(s, d0, fdd0, fg0, i0, 0.0, fark)
                    for uf, yy in T1.UFUK.items():
                        x = yl[yy]
                        borc.append({"kayip_bandi": kb, "degisken": degis, "tasarruf_bandi": cb, "senaryo": sn, "ufuk_yil": uf, "yil": yy,
                                     **{k: round(v, 3) for k, v in x.items()}, "faiz_gider_5_kosullu": "GECTI" if x["faiz_gider_payi"] <= 5 else "KIRILDI"})
    for sn, s in S.items():  # temel yol: hiçbir şey değişmez
        yl = T3.yol3(s, d0, fdd0, fg0, i0, 0.0, lambda y: 0.0)
        for uf, yy in T1.UFUK.items():
            x = yl[yy]
            borc.append({"kayip_bandi": "temel", "degisken": "", "tasarruf_bandi": "", "senaryo": sn, "ufuk_yil": uf, "yil": yy,
                         **{k: round(v, 3) for k, v in x.items()}, "faiz_gider_5_kosullu": "GECTI" if x["faiz_gider_payi"] <= 5 else "KIRILDI"})

    # Taşıt fiyat ve hacim etkisi (dilim başına; ÖTV öncesi fiyat sabit varsayımı)
    tasit = []
    for ad, t in TASIT_DILIM:
        for sec, f in SECENEK.items():
            tn = f(t)
            r = (1 + tn / 100) / (1 + t / 100)
            row = {"dilim": ad, "otv_eski": t, "secenek": sec, "otv_yeni": tn, "fiyat_degisim_yuzde": round(100 * (r - 1), 1)}
            for e in DAVRANIS_ESNEKLIK:
                q = r ** e
                row[f"hacim_degisim_e{e}"] = round(100 * (q - 1), 1)
                row[f"kdv_gelir_degisim_e{e}"] = round(100 * (r * q - 1), 1)
                row[f"otv_gelir_degisim_e{e}"] = round(100 * ((tn / t) * q - 1), 1) if t else "N/A"
            tasit.append(row)
    etiket("taşıt dilimleri", "4760 (II) sayılı liste binek otomobil oranları; metinde en yüksek oran yüzde 220, yüzde 250 bulunamadı", "resmi (mevzuat, 19 Ara 2026)", "kanun_4760.txt")
    etiket("taşıt davranış etkisi", f"fiyat oranı (1 + yeni) / (1 + eski), hacim = oran ^ esneklik {DAVRANIS_ESNEKLIK}; ÖTV öncesi fiyat sabit", "dolaylı (Norveç kayıt vergisi esnekliği, doi 10.1007/s10640-021-00578-6)", "")

    # Dağılım: (a+c) için tur 4 dosyası; KDV-on-ÖTV ÖTV dağılımını izler; faiz ayrı
    dag = [dict(r) for r in csv.DictReader(open(os.path.join(T1.KOK, "runs", "2026-12-19_T5_tur4", "dagilim_ac.csv"), encoding="utf-8"))]
    faiz_dag = [{"gosterge": "1 milyon TL ve üzeri mevduat sahiplerinin toplam mevduattaki payı", "deger": "yüzde 80,6 (Eylül 2025)",
                 "kaynak": "sozcu.com.tr, BDDK aylık verisine dayanan haber (ikincil)"},
                {"gosterge": "1 milyon TL ve üzeri mudi sayısı", "deger": "2.908.329 (Aralık 2025); 2.736.415 (Eylül 2025)", "kaynak": "BDDK verisine dayanan haberler (ikincil)"},
                {"gosterge": "faiz vergisi indiriminin bu gruba giden payı", "deger": "yaklaşık yüzde 80 (oran tüm hesaplarda aynı varsayımıyla; kurum mevduatı dahil)", "kaynak": "türetilmiş, varsayım"},
                {"gosterge": "HBA gelir dilimi (yüzde 20) bazında faiz geliri dağılımı", "deger": "N/A", "kaynak": "elde HBA tüketim tablosu var, faiz geliri dilim tablosu yok"}]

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
    yaz("bloklar.csv", [{"kayip_bandi": kb, "blok": b, "gsyih_yuzde": round(t, 3), "en_erken_yil_no": s} for kb, bl in bantlar.items() for b, t, s in bl])
    yaz("takvim.csv", satir_takvim)
    yaz("tam_kalkis.csv", tam_yil)
    yaz("results.csv", borc)
    yaz("tasit_fiyat_hacim.csv", tasit)
    yaz("dagilim_ac.csv", dag)
    yaz("dagilim_faiz.csv", faiz_dag)
    yaz("vergi_ustune_vergi.csv", [
        {"durum": "KDV matrahında ÖTV (akaryakıt, taşıt, tütün, alkol, dayanıklı, kola)", "mevzuat": "3065 md. 24/b", "gelir_gsyih_alt_ust": f"{round(sum(otv.values()) * kaskad[0], 3)} - {round(sum(otv.values()) * kaskad[1], 3)}", "takvim": "ÖTV bloklarıyla birlikte kalkar"},
        {"durum": "ÖİV ve KDV", "mevzuat": "6802 md. 39: KDV matrahına dahil edilmez", "gelir_gsyih_alt_ust": "0", "takvim": "yok"},
        {"durum": "BSMV", "mevzuat": "6802 md. 31: kendi matrahına girmez; bankacılık KDV istisnası", "gelir_gsyih_alt_ust": "0", "takvim": "yok"},
        {"durum": "harç ve damga vergisinin aynı işlemde üst üste binmesi", "mevzuat": "488, 492 (belge bazında)", "gelir_gsyih_alt_ust": "N/A", "takvim": "envanter gerekir"}])
    yaz("degismezler.csv", [
        {"degismez": "Yıllık açık mali kural içinde (kestikçe indir)", "durum": "yapı gereği sağlandı", "not": "kaldırılan <= tasarruf, her yıl; takvim.csv borca_kalan >= 0"},
        {"degismez": "Faiz gideri <= giderin %5'i", "durum": "koşullu hesaplandı", "not": "results.csv faiz_gider_5_kosullu"},
        {"degismez": "En alt %10 hane kaybetmiyor", "durum": "değerlendirilemedi", "not": "veri %20'lik dilimde"},
        {"degismez": "Enflasyon %2-4", "durum": "girdi, sonuç değil", "not": "t5_tur1 ile aynı"}])
    yaz("varsayimlar.csv", [{k: str(v) for k, v in x.items()} for x in T1.VARSAYIM])
    ozet = {"faiz_vergisi_gsyih_alt_ust": [round(x, 3) for x in faiz], "kdv_on_otv_gsyih_alt_ust": [round(sum(otv.values()) * k, 3) for k in kaskad],
            "otv_bilesen": {k: round(v, 3) for k, v in otv.items()}, "a_kdv": [round(x, 3) for x in a_kdv],
            "tasarruf_tavan_alt_ust": [round(tas(i)(2050), 3) for i in (0, 1)], "gsyih_2025_milyon_tl": round(Y)}
    json.dump(ozet, open(os.path.join(run, "ozet.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(ozet, ensure_ascii=False, indent=1))
    for r in tam_yil: print(r)
    for r in borc:
        if r["senaryo"] == "baz": print(r["kayip_bandi"], r["degisken"], r["tasarruf_bandi"], r["ufuk_yil"], r["borc_gsyih"], r["faiz_gider_payi"], r["faiz_gider_5_kosullu"])
    for r in satir_takvim:
        if r["kayip_bandi"] == "alt" and r["degisken"] == "hepsi_kalkar" and r["tasarruf_bandi"] == "ust" and r["yil_no"] <= 10: print(r)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("kullanım: t5_tur5.py <run_klasoru>")
    main(sys.argv[1])
