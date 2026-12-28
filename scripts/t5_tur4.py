"""T5 tur 4: karar bekleyen harcamanın ayrılması (D35 öneri eki) ve (a)+(c) birleşik senaryo.

Kullanım (depo kökünden): python3 scripts/t5_tur4.py <run_klasoru>

(a)+(c): temel ihtiyaç kalemlerinde KDV yüzde 0 (T5 tur 1 (a) KDV kısmı) + ÖTV ve ÖİV tamamen kalkar.
Kapanış kaynakları: verimlilik (tur 3 paketleri + çekirdek personel), kesinti adayları (D35 + bu turdaki ayrım),
arazi vergisi (tur 2: emlak vergisi oranları üç katı, ek %0,18 GSYİH; tabandan bağımsız). Borç yolu tur 3 ile aynı (yol3).
"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import t5_tur1 as T1  # noqa: E402
import t5_tur3 as T3  # noqa: E402

FKOD = os.path.join(T1.D, "processed", "hmb", "hmb_muhasebat_20261218", "my_2006_2025_giderler_fkod3__01.csv")
TUR2 = os.path.join(T1.KOK, "runs", "2026-12-19_T5_tur2", "ozet.json")
TUR1 = os.path.join(T1.KOK, "runs", "2026-12-19_T5_tur1", "inputs.json")
etiket = T1.etiket

# Karar bekleyenin ayrımı (öneri; yazar değiştirebilir). (fkod, sınıf); sınıf: cekirdek / aday / aday_aralik / bekliyor
AYRIM = [
    # 4.2.1 tarım: D47 (19 Ara 2026) ile D35 alan 1 çekirdeğine taşındı, artık karar bekleyen değil (d35_fonksiyonel_esleme.csv)
    ("5.0.0", "cekirdek", "çevre (su, atık, hava): alan 1 ve 6"),
    ("4.5.2", "cekirdek", "karayolu işletme (bakım)"),
    ("4.5.4", "cekirdek", "suyolu işletme (bakım)"),
    ("4.5.1", "aday_aralik", "karayolu inşaat: yeni yatırım Altın Kural, kullanıcı ücreti ya da KÖİ ile; bütçe dışına çıkan pay 0-100 (N/A)"),
    ("4.5.3", "aday_aralik", "suyolu inşaat: aynı"),
    ("4.5.6", "aday_aralik", "havayolu tesis inşaat ve işletme: aynı"),
    ("4.5.5", "aday_aralik", "demiryolu inşaat ve işletme birlikte; bakım ve yatırım ayrımı yok (N/A)"),
    ("4.5.9", "cekirdek", "sınıflandırılmayan ulaştırma"),
    ("1.4.0", "aday_aralik", "temel araştırma: ödüllü meydan okuma çekirdeği ile doğrudan hibe ayrımı yok (N/A)"),
    ("1.8.0", "aday_aralik", "genel kamu Ar-Ge: aynı"),
    ("4.8.0", "aday_aralik", "ekonomik Ar-Ge: aynı"),
    ("9.8.0", "aday_aralik", "eğitim Ar-Ge: aynı"),
    ("4.6.0", "bekliyor", "iletişim (ayrımda yok)"),
    ("4.7.0", "bekliyor", "diğer endüstriler, çok amaçlı geliştirme (su ve baraj payı N/A)"),
    ("6.4.0", "bekliyor", "sokak aydınlatma"),
]


def fkod_2025():
    R = list(csv.reader(open(FKOD, encoding="utf-8")))
    return {".".join(c.strip() for c in r[1:4]): (r[4].strip(), float(r[-1]) / 1000) for r in R[4:] if r[1].strip() and r[-1].strip()}


def main(run):
    if os.path.exists(run):
        sys.exit(f"DUR: {run} zaten var")
    F, E, g, P, imf = fkod_2025(), T3.ekod_2025(), T1.gelir_kalemleri(), T1.panel_2025(), T1.imf_tahmin()
    Y = P["gsyih_cari"]
    pct = lambda x: 100 * x / Y
    T1.senaryo_etiketleri()

    es = list(csv.DictReader(open(T3.ESLEME, encoding="utf-8")))
    gr = {}
    for r in es:
        gr[r["grup"]] = gr.get(r["grup"], 0.0) + float(r["milyon_tl_2025"])
    ayr, top = [], {"cekirdek": 0.0, "aday": 0.0, "aday_aralik": 0.0, "bekliyor": 0.0}
    for kod, sinif, not_ in AYRIM:
        ad, v = F[kod]
        top[sinif] += v
        ayr.append({"fkod": kod, "ad": ad, "milyon_tl_2025": round(v, 1), "gsyih_yuzde": round(pct(v), 3), "sinif": sinif, "not": not_})
    if abs(sum(top.values()) - gr["karar_bekliyor"]) > 1.0:
        sys.exit(f"DUR: ayrım toplamı {sum(top.values())} karar bekleyen {gr['karar_bekliyor']} ile uyuşmuyor")
    etiket("karar bekleyenin ayrımı", "tarım aday; çevre ve ulaştırma bakımı çekirdek; ulaştırma yatırımı ve Ar-Ge aralık (0-100); iletişim, çok amaçlı geliştirme, aydınlatma bekliyor",
           "varsayım (öneri, D35 eki)", "fonksiyonel alt kırılımda bakım-yatırım ve hibe-ödül ayrımı yok")

    faizsiz = sum(v for k, v in gr.items() if k not in ("faiz", "transfer"))
    cekirdek_pay = (gr["A"] + gr["B"] + gr["ortak_idare"] + top["cekirdek"]) / faizsiz
    paket = {}
    for ad, (alt_k, ust_k) in T3.PAKET.items():
        paket[ad] = (pct(sum(E[k] for k in alt_k) * T3.KESINTI[ad][0]), pct((sum(E[k] for k in alt_k) + sum(E[k] for k in ust_k)) * T3.KESINTI[ad][1]))
    pers_tab = pct(E["personel"] + E["sgk_devlet_primi"])
    pers = tuple(pers_tab * cekirdek_pay * x for x in T3.PERSONEL_AZALMA)
    verim = tuple(sum(v[i] for v in paket.values()) + pers[i] for i in (0, 1))
    aday = (pct(gr["kesinti_adayi"] + top["aday"]), pct(gr["kesinti_adayi"] + top["aday"] + top["aday_aralik"]))
    arazi = json.load(open(TUR2, encoding="utf-8"))["oranlar_3_kat_ek_gelir_gsyih"]
    etiket("arazi vergisi katkısı", f"{arazi} % GSYİH (tur 2: emlak vergisi oranları üç katı)", "resmi türetilmiş + varsayım (tahsil oranı sabit)", TUR2)
    etiket("personel kesintisi kaynak durumu", "yüzde 10-25 hâlâ kaynaksız varsayım. Bulunan: Estonya hükümeti e-devletin yılda GSYİH'nın yaklaşık %2'si tasarruf sağladığını beyan ediyor (bağımsız doğrulama yok); Danimarka Sayıştayı Digital Post'un yıllık 1 milyar DKK tasarruf hedefine tam ulaşılmasını zor buldu; Türkiye e-Devlet için 15 yılda 587 milyon USD kağıt tasarrufu bakan beyanı. Personel gideri yüzdesi veren bağımsız çalışma bulunamadı (3 arama)",
           "varsayım", "centreforpublicimpact.org, uk.rigsrevisionen.dk/Media/7/1/9-2015.pdf, tgrthaber.com (2026-12-19)")

    t1 = json.load(open(TUR1, encoding="utf-8"))
    a_kdv = (t1["kayip_a_gsyih_alt_ust"][0] - pct(g["oiv"]), t1["kayip_a_olcekli_gsyih_alt_ust"][1] - pct(g["oiv"]))
    otv_oiv = pct(g["otv_toplam"] + g["oiv"])
    kayip = (a_kdv[0] + otv_oiv, a_kdv[1] + otv_oiv)
    etiket("(a)+(c) kayıp", "(a) KDV kısmı (alt: HBA tabanlı alt; üst: tahsilata ölçekli üst) + ÖTV + ÖİV", "resmi türetilmiş + varsayım", "T5 tur 1 inputs.json, HMB 2025")

    kap = []
    for kb, kv in (("alt", kayip[0]), ("ust", kayip[1])):
        for cb, i in (("alt", 0), ("ust", 1)):
            kapanis = verim[i] + aday[i] + arazi
            kap.append({"kayip_bandi": kb, "kayip_gsyih": round(kv, 3), "kesinti_bandi": cb, "verimlilik": round(verim[i], 3), "kesinti_adayi": round(aday[i], 3),
                        "arazi": arazi, "toplam_kapanis": round(kapanis, 3), "kapatma_yuzde": round(100 * kapanis / kv, 1), "kalan_acik": round(kv - kapanis, 3)})

    def tas(i):
        def f(y):
            t = y - T1.BAZ
            return (sum(v[i] for v in paket.values()) + arazi) * min(1.0, t / T3.PAKET_YIL) + pers[i] * min(1.0, t / T3.PERSONEL_YIL) + aday[i] * min(1.0, t / T3.ADAY_YIL)
        return f

    d0, fdd0, fg0, i0 = pct(P["my_borc_toplam"]), pct(P["my_faiz_disi_denge"]), pct(P["my_gider_faiz_haric"]), P["my_ortuk_faiz"] / 100
    S = T1.senaryolar(imf)
    satir = []
    for sn, s in S.items():
        for kb, kv in (("temel", 0.0), ("alt", kayip[0]), ("ust", kayip[1])):
            for kes, f in (("kesintisiz", lambda y: 0.0), ("kapanis_alt", tas(0)), ("kapanis_ust", tas(1))):
                yl = T3.yol3(s, d0, fdd0, fg0, i0, kv, f)
                for uf, yy in T1.UFUK.items():
                    x = yl[yy]
                    satir.append({"kayip_bandi": kb, "kayip_gsyih": round(kv, 3), "kesinti": kes, "senaryo": sn, "ufuk_yil": uf, "yil": yy,
                                  **{k: round(v, 3) for k, v in x.items()}, "faiz_gider_5_kosullu": "GECTI" if x["faiz_gider_payi"] <= 5 else "KIRILDI"})

    # Dağılım: (a) KDV kısmı + ÖTV + ÖİV, kaldırılan verginin dilim payı
    kalemler, pay, topl = T1.haneler_2025()
    C = [v * 12 / 1e6 for _, v in topl]
    _, otv_grup = T1.etkin_oranlar(g, C)
    dp = {}
    for r in csv.DictReader(open(T1.M2, encoding="utf-8")):
        if r["yil"] == str(T1.BAZ) and r["kapsam"] == "Turkiye" and r["tablo"] == "dilim_payi_kalem_icinde":
            dp.setdefault(r["kalem"], {})[r["dilim"]] = float(r["deger"])
    dag = []
    for uc, ucad in ((0, "alt"), (1, "ust")):
        T = [0.0] * 13
        for i in range(13):
            if i in (0, 7):
                t = T1.kdv_orani(i, uc) / 100
                T[i] += C[i] * t / (1 + t)
            if i == 3:
                tt = T1.KONUT_HIZMET_KDV[uc] / 100
                T[i] += C[i] * T1.KONUT_HIZMET_PAYI[uc] / 100 * tt / (1 + tt)
            if i in (0, 1, 4, 6, 7):
                T[i] += otv_grup[i]
        for dl in "12345":
            dag.append({"bant": ucad, "dilim": dl, "tuketim_payi": dp["Toplam tüketim harcaması"][dl],
                        "ac_vergi_indirimi_payi": round(sum(T[i] * dp[k][dl] for i, k in enumerate(kalemler)) / sum(T), 2)})

    os.makedirs(run)

    def yaz(ad, rows):
        with open(os.path.join(run, ad), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    yaz("karar_bekleyen_ayrim.csv", ayr)
    yaz("kapatma.csv", kap)
    yaz("results.csv", satir)
    yaz("dagilim_ac.csv", dag)
    yaz("degismezler.csv", [
        {"degismez": "Faiz gideri <= giderin %5'i", "durum": "koşullu hesaplandı", "not": "results.csv faiz_gider_5_kosullu"},
        {"degismez": "En alt %10 hane kaybetmiyor", "durum": "değerlendirilemedi", "not": "veri %20'lik dilimde; arazi vergisi ve kesintilerin hane etkisi yok; dagilim_ac.csv yalnız indirimin payı"},
        {"degismez": "Bütçe payları <= %100, varlık fonu, yerel-merkez finansmanı", "durum": "modellenmedi", "not": "emlak vergisi yerel gelir: merkeze aktarım kuralı gerekir"},
        {"degismez": "Enflasyon %2-4", "durum": "girdi, sonuç değil", "not": "t5_tur1 ile aynı"}])
    yaz("varsayimlar.csv", [{k: str(v) for k, v in x.items()} for x in T1.VARSAYIM])
    ozet = {"ayrim_gsyih": {k: round(pct(v), 3) for k, v in top.items()}, "cekirdek_pay": round(cekirdek_pay, 4),
            "verimlilik_alt_ust": [round(x, 3) for x in verim], "kesinti_adayi_alt_ust": [round(x, 3) for x in aday], "arazi": arazi,
            "kayip_ac_alt_ust": [round(x, 3) for x in kayip], "a_kdv_alt_ust": [round(x, 3) for x in a_kdv], "otv_oiv": round(otv_oiv, 3)}
    json.dump(ozet, open(os.path.join(run, "ozet.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(ozet, ensure_ascii=False, indent=1))
    for r in ayr: print(r["fkod"], r["sinif"], r["gsyih_yuzde"])
    for r in kap: print(r)
    for r in dag: print(r)
    for r in satir:
        if r["senaryo"] == "baz" or (r["ufuk_yil"] == "25" and r["kesinti"] == "kapanis_ust"):
            print(r["senaryo"], r["kayip_bandi"], r["kesinti"], r["ufuk_yil"], r["borc_gsyih"], r["faiz_gider_payi"], r["faiz_gider_5_kosullu"])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("kullanım: t5_tur4.py <run_klasoru>")
    main(sys.argv[1])
