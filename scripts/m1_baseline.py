"""M1 makro temel çizgi (F2 adım 1): yalnız geçmiş veri. Projeksiyon yok, senaryo yok.

Kullanım (depo kökünden):
    python3 scripts/m1_baseline.py <run_klasoru>
Örnek run klasörü: runs/2026-12-18_M1_backcast_tur1

Ne yapar:
1. Ham ve işlenmiş dosyalardan tek yıllık panel kurar: data/processed/m1_panel_TUR.csv
   ve her sütunun kaynağını, birimini, ham dosyasını yazan m1_panel_sozluk.csv.
   Bütün para tutarları milyon TL'ye çevrilir; çevirme katsayısı sözlükte yazılıdır.
2. Stok-akış iskeleti (PLANNING §18.3): borç stoku -> faiz gideri (örtük faiz = faiz / önceki yıl
   borç stoku), vergi türlerine göre gelir -> toplam gelir, gider -> denge -> borç stoku.
   Bütçe dengesi varsayım değil, modelin sonucudur.
3. 2015-2025 geriye dönük test, iki kipte:
   tek_adim: önceki yıl borç stoku gözlenen değerdir (faiz bu kipte tanım gereği gözlenene eşittir).
   dinamik:  2014 gözlenen borçtan başlar, sonraki yıllarda modelin kendi borç stoku kullanılır.
   Kabul eşiği yok; hata büyüklükleri olduğu gibi yazılır.
Hiçbir ham dosya değiştirilmez. Var olan çıktı dosyasının üzerine yazmaz, durur.
"""
import csv, json, os, sys

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(KOK, "data")
HMB = os.path.join(D, "processed", "hmb")
OECD = os.path.join(D, "raw", "oecd_api_20261218", "oecd_rev_TUR_DF_REVTUR_dogru_kimlik.csv")
DETAY2 = os.path.join(HMB, "hmb_muhasebat_20261218", "my_2006_2025_gelirler_detay2__01.csv")
DENGE = os.path.join(HMB, "hmb_muhasebat_20261218", "my_2006_2025_denge__01.csv")
BORC = os.path.join(HMB, "hmb_kamu_finansmani_20261218", "my_borc_stoku_enstruman__26.csv")
IMF = os.path.join(D, "raw", "imf_weo_sdmx_TUR_20261218.csv")
WB = os.path.join(D, "raw", "worldbank_TUR.csv")
WB_VERGI = os.path.join(D, "raw", "wb_20261218", "GC.TAX.TOTL.GD.ZS.json")
WB_KUR = os.path.join(D, "raw", "kur_tufe_20261218", "wb_PA.NUS.FCRF_TUR.json")
VERGI_GRUPLARI = ["my_vergi_gelir_kazanc", "my_vergi_mulkiyet", "my_vergi_dahilde_mal_hizmet", "my_vergi_uluslararasi_ticaret",
                  "my_vergi_damga", "my_vergi_harclar", "my_vergi_diger"]

panel = {}   # yil -> {sutun: deger}
sozluk = []  # [sutun, aciklama, birim, kaynak, ham_dosya, donusum]


def koy(sutun, yil, deger):
    panel.setdefault(int(yil), {})[sutun] = deger


def tanimla(sutun, aciklama, birim, kaynak, ham, donusum=""):
    sozluk.append([sutun, aciklama, birim, kaynak, os.path.relpath(ham, os.path.dirname(KOK)), donusum])


def sayi(s):
    s = (s or "").strip()
    if s in ("", "..", "-"):
        return None
    return float(s)


def hmb_tablo(yol, etiket_sutunu):
    """HMB CSV'sinden {etiket: {yil: deger}}. Yıl başlığı, en az 10 dört haneli yıl içeren ilk satırdır."""
    rows = list(csv.reader(open(yol, encoding="utf-8")))
    hdr_i = next(i for i, r in enumerate(rows) if sum(c.strip().isdigit() and len(c.strip()) == 4 for c in r) >= 10)
    yillar = {j: int(c) for j, c in enumerate(rows[hdr_i]) if c.strip().isdigit() and len(c.strip()) == 4}
    out = {}
    for r in rows[hdr_i + 1:]:
        if len(r) > etiket_sutunu and r[etiket_sutunu].strip():
            out[r[etiket_sutunu].strip()] = {y: sayi(r[j]) for j, y in yillar.items() if j < len(r)}
    return out


def yukle_hmb():
    d2 = hmb_tablo(DETAY2, 0)
    gruplar = [
        ("my_vergi_gelir_kazanc", "1. Gelir ve  Kazanç Üzerinden Alınan Vergiler"),
        ("my_vergi_mulkiyet", "2. Mülkiyet Üzerinden Alınan Vergiler"),
        ("my_vergi_dahilde_mal_hizmet", "3. Dahilde Alınan Mal ve Hizmet Vergileri"),
        ("my_vergi_uluslararasi_ticaret", "4. Uluslararası Ticaret ve Muamelelerden Alınan Vergiler"),
        ("my_vergi_damga", "5. Damga Vergisi"),
        ("my_vergi_harclar", "6. Harçlar"),
        ("my_vergi_diger", "7. Başka Yerde Sınıflandırılmayan Diğer Vergiler"),
        ("my_vergi_toplam", "I-Vergi Gelirleri"),
        ("my_gelir_toplam", "Merkezi Yönetim Gelirleri"),
    ]
    for sutun, etiket in gruplar:
        for y, v in d2[etiket].items():
            if v is not None:
                koy(sutun, y, v / 1000)
        tanimla(sutun, "Merkezi yönetim bütçesi, " + etiket, "milyon TL", "HMB Muhasebat GM, 2006-2025 bütçe gelirleri (Detay2)", DETAY2, "bin TL / 1000")
    de = hmb_tablo(DENGE, 1)
    for sutun, etiket in [("my_gider_toplam", "Harcamalar"), ("my_gider_faiz_haric", "1-Faiz Hariç Harcama"),
                          ("my_gider_faiz", "2-Faiz Harcamaları"), ("my_denge", "Bütçe Dengesi"), ("my_faiz_disi_denge", "Faiz Dışı Denge")]:
        for y, v in de[etiket].items():
            if v is not None:
                koy(sutun, y, v / 1000)
        tanimla(sutun, "Merkezi yönetim bütçesi, " + etiket, "milyon TL", "HMB Muhasebat GM, 2006-2025 bütçe denge tablosu", DENGE, "bin TL / 1000")
    rows = list(csv.reader(open(BORC, encoding="utf-8")))
    hdr = rows[3]
    ji, jd, jt = hdr.index("İÇ BORÇ STOKU"), hdr.index("DIŞ BORÇ STOKU"), hdr.index("TOPLAM STOK (I+II+III)")
    for r in rows[4:]:
        if len(r) > 1 and r[1].strip().isdigit():
            koy("my_borc_ic", r[1], sayi(r[ji]))
            koy("my_borc_dis", r[1], sayi(r[jd]))
            koy("my_borc_toplam", r[1], sayi(r[jt]))
    for s, a in [("my_borc_ic", "iç borç stoku"), ("my_borc_dis", "dış borç stoku (TL karşılığı)"), ("my_borc_toplam", "toplam borç stoku")]:
        tanimla(s, "Merkezi yönetim " + a + ", yıl sonu", "milyon TL", "HMB Kamu Finansmanı, borç stoku enstrüman dağılımı 1986-2025", BORC,
                "yok; dosya dipnotu: 1986-1997 kredi kalemine TCMB kısa vadeli avansları dahil")


def yukle_oecd():
    kodlar = {"_T": "toplam", "T_1000": "1000_gelir_kar", "T_1100": "1100_bireysel", "T_1200": "1200_kurumlar",
              "T_2000": "2000_sgk_primi", "T_3000": "3000_bordro", "T_4000": "4000_mulkiyet", "T_5000": "5000_mal_hizmet",
              "T_5111": "5111_kdv", "T_5121": "5121_ozel_tuketim", "T_6000": "6000_diger"}
    adlar = {}
    for x in csv.DictReader(open(OECD, encoding="utf-8")):
        if not x["SECTOR: Institutional sector"].startswith("S13:"):
            continue
        if not x["CTRY_SPECIFIC_REVENUE: Country-specific revenue category"].startswith("_T"):
            continue
        kod, ad = x["STANDARD_REVENUE: Revenue category"].split(": ", 1)
        if kod in kodlar:
            sutun = "gy_vergi_" + kodlar[kod]
            koy(sutun, x["TIME_PERIOD: Time period"], float(x["OBS_VALUE"]))
            adlar[sutun] = ad
    for sutun in sorted(adlar):
        tanimla(sutun, "Genel yönetim (S13), " + adlar[sutun], "milyon TL", "OECD Revenue Statistics, DSD_REV_OECD@DF_REVTUR 2.2", OECD, "yok (UNIT_MULT 6 = milyon)")


def yukle_imf():
    adlar = {"NGDP_RPCH": ("imf_reel_buyume", "% yıllık"), "PCPIPCH": ("imf_tufe_degisim", "% yıllık ortalama"),
             "GGR_NGDP": ("imf_gy_gelir_gsyih", "% GSYİH"), "GGX_NGDP": ("imf_gy_gider_gsyih", "% GSYİH"),
             "GGXCNL_NGDP": ("imf_gy_net_borc_verme_gsyih", "% GSYİH"), "GGXONLB_NGDP": ("imf_gy_faiz_disi_denge_gsyih", "% GSYİH"),
             "GGXWDG_NGDP": ("imf_gy_brut_borc_gsyih", "% GSYİH")}
    for x in csv.DictReader(open(IMF, encoding="utf-8")):
        if int(x["yil"]) <= 2025:  # yalnız geçmiş; 2026 ve sonrası IMF tahmini, M1'e girmez
            koy(adlar[x["kod"]][0], x["yil"], float(x["deger"]))
    for k, (s, b) in adlar.items():
        tanimla(s, "IMF WEO " + k, b, "IMF WEO, api.imf.org IMF.RES/WEO 9.0.0, ülke güncelleme 25.09.2026", IMF,
                "2026 ve sonrası (IMF tahmini) panele alınmadı; 2025 değeri IMF'nin o tarihteki tahmini olabilir")


def yukle_wb():
    adlar = {"NY.GDP.MKTP.CN": ("gsyih_cari", "milyon TL", 1e-6, "TL / 1.000.000"),
             "NY.GDP.MKTP.KN": ("gsyih_sabit", "milyon TL (sabit fiyat)", 1e-6, "TL / 1.000.000"),
             "FP.CPI.TOTL.ZG": ("tufe_degisim_wb", "% yıllık", 1, ""),
             "SP.POP.TOTL": ("nufus", "kişi", 1, ""),
             "GC.DOD.TOTL.GD.ZS": ("wb_my_borc_gsyih", "% GSYİH", 1, "")}
    for x in csv.DictReader(open(WB, encoding="utf-8")):
        if x["kod"] in adlar:
            s, _, k, _ = adlar[x["kod"]]
            koy(s, x["yil"], float(x["deger"]) * k)
    for kod, (s, b, _, don) in adlar.items():
        tanimla(s, "Dünya Bankası WDI " + kod, b, "Dünya Bankası WDI, indirme 2026-12-17", WB, don)
    for yol, s, b, ac in [(WB_VERGI, "wb_vergi_gsyih", "% GSYİH", "GC.TAX.TOTL.GD.ZS vergi geliri"),
                          (WB_KUR, "kur_tl_usd", "TL / USD, yıl ortalaması", "PA.NUS.FCRF resmi kur (kaynağı IMF IFS); 2005 öncesi yeni TL")]:
        d = json.load(open(yol, encoding="utf-8"))
        for x in d[1]:
            if x["value"] is not None:
                koy(s, x["date"], float(x["value"]))
        tanimla(s, "Dünya Bankası WDI " + ac, b, "Dünya Bankası WDI, indirme 2026-12-18", yol)


def turet():
    for y, r in panel.items():
        g = r.get("gsyih_cari")
        if g and r.get("my_borc_toplam") is not None:
            r["my_borc_gsyih"] = 100 * r["my_borc_toplam"] / g
        if r.get("my_gider_faiz") is not None and r.get("my_gider_toplam"):
            r["my_faiz_gider_payi"] = 100 * r["my_gider_faiz"] / r["my_gider_toplam"]
        onceki = panel.get(y - 1, {}).get("my_borc_toplam")
        if r.get("my_gider_faiz") is not None and onceki:
            r["my_ortuk_faiz"] = 100 * r["my_gider_faiz"] / onceki
    tanimla("my_borc_gsyih", "Merkezi yönetim borç stoku / GSYİH (türetilmiş)", "% GSYİH", "hesap: my_borc_toplam / gsyih_cari", BORC, "100 x oran")
    tanimla("my_faiz_gider_payi", "Faiz harcaması / toplam harcama (türetilmiş)", "%", "hesap: my_gider_faiz / my_gider_toplam", DENGE, "100 x oran")
    tanimla("my_ortuk_faiz", "Örtük faiz = faiz harcaması(t) / borç stoku(t-1) (türetilmiş)", "%", "hesap: my_gider_faiz / önceki yıl my_borc_toplam", BORC, "100 x oran")


def yaz_panel():
    out = os.path.join(D, "processed", "m1_panel_TUR.csv")
    soz = os.path.join(D, "processed", "m1_panel_sozluk.csv")
    for p in (out, soz):
        if os.path.exists(p):
            sys.exit(f"DUR: {p} zaten var, üzerine yazılmaz")
    sutunlar = [s[0] for s in sozluk]
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["yil"] + sutunlar)
        for y in sorted(panel):
            w.writerow([y] + ["" if panel[y].get(s) is None else repr(round(panel[y][s], 6)) for s in sutunlar])
    with open(soz, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sutun", "aciklama", "birim", "kaynak", "ham_dosya", "donusum"])
        w.writerows(sozluk)
    return out, soz


def model(kip, bas=2015, son=2025):
    """Stok-akış: faiz(t) = i(t) x D(t-1); denge = gelir - faiz hariç gider - faiz; D(t) = D(t-1) - denge(t)."""
    sonuc, D_onceki = [], panel[bas - 1]["my_borc_toplam"]
    for y in range(bas, son + 1):
        r, rp = panel[y], panel[y - 1]
        if kip == "tek_adim":
            D_onceki = rp["my_borc_toplam"]
        i = r["my_gider_faiz"] / rp["my_borc_toplam"]           # gözlenen örtük faiz (girdi)
        vergi_m = sum(r[v] for v in VERGI_GRUPLARI)
        vergi_disi = r["my_gelir_toplam"] - r["my_vergi_toplam"]  # gözlenen (girdi)
        gelir_m = vergi_m + vergi_disi
        faiz_m = i * D_onceki
        gider_m = r["my_gider_faiz_haric"] + faiz_m
        denge_m = gelir_m - gider_m
        D_m = D_onceki - denge_m
        g = r["gsyih_cari"]
        s = {"kip": kip, "yil": y, "ortuk_faiz_yuzde": 100 * i,
             "vergi_toplam_model": vergi_m, "vergi_toplam_resmi": r["my_vergi_toplam"],
             "faiz_model": faiz_m, "faiz_resmi": r["my_gider_faiz"],
             "denge_model": denge_m, "denge_resmi": r["my_denge"],
             "denge_gsyih_model": 100 * denge_m / g, "denge_gsyih_resmi": 100 * r["my_denge"] / g,
             "borc_model": D_m, "borc_resmi": r["my_borc_toplam"],
             "borc_gsyih_model": 100 * D_m / g, "borc_gsyih_resmi": 100 * r["my_borc_toplam"] / g,
             "faiz_gider_payi_model": 100 * faiz_m / gider_m, "faiz_gider_payi_resmi": r["my_faiz_gider_payi"]}
        s["hata_vergi_toplami_milyon_tl"] = s["vergi_toplam_model"] - s["vergi_toplam_resmi"]
        s["hata_denge_milyon_tl"] = s["denge_model"] - s["denge_resmi"]
        s["hata_denge_gsyih_puan"] = s["denge_gsyih_model"] - s["denge_gsyih_resmi"]
        s["hata_borc_milyon_tl"] = s["borc_model"] - s["borc_resmi"]
        s["hata_borc_gsyih_puan"] = s["borc_gsyih_model"] - s["borc_gsyih_resmi"]
        s["hata_faiz_gider_payi_puan"] = s["faiz_gider_payi_model"] - s["faiz_gider_payi_resmi"]
        sonuc.append(s)
        D_onceki = D_m
    return sonuc


def yaz_run(run):
    if os.path.exists(run):
        sys.exit(f"DUR: {run} zaten var, üzerine yazılmaz")
    os.makedirs(run)
    sonuc = model("tek_adim") + model("dinamik")
    with open(os.path.join(run, "results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(sonuc[0].keys()))
        w.writeheader()
        for s in sonuc:
            w.writerow({k: (round(v, 6) if isinstance(v, float) else v) for k, v in s.items()})
    girdi = {"tarih": "2026-12-18", "donem": [2015, 2025], "kipler": ["tek_adim", "dinamik"],
             "baslangic_borc_2014_milyon_tl": panel[2014]["my_borc_toplam"],
             "gozlenen_girdiler": ["7 vergi grubu (HMB Detay2)", "vergi dışı gelir = toplam gelir - vergi gelirleri (HMB Detay2)",
                                   "faiz hariç harcama (HMB denge tablosu)", "örtük faiz = faiz(t) / borç(t-1) (HMB denge ve borç stoku)",
                                   "cari GSYİH (Dünya Bankası)"],
             "model_ciktilari": ["denge", "borç stoku", "borç/GSYİH", "faiz/gider"],
             "kabul_esigi": "yok (yazar kararı)", "panel": "data/processed/m1_panel_TUR.csv",
             "betik": "scripts/m1_baseline.py"}
    json.dump(girdi, open(os.path.join(run, "inputs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return sonuc


if __name__ == "__main__":
    yukle_hmb(); yukle_oecd(); yukle_imf(); yukle_wb(); turet()
    print(*yaz_panel())
    for x in yaz_run(sys.argv[1]):
        print(x["kip"], x["yil"], "denge %GSYİH m/r", round(x["denge_gsyih_model"], 2), round(x["denge_gsyih_resmi"], 2),
              "borç/GSYİH m/r", round(x["borc_gsyih_model"], 1), round(x["borc_gsyih_resmi"], 1),
              "faiz/gider hata", round(x["hata_faiz_gider_payi_puan"], 2), "vergi farkı", round(x["hata_vergi_toplami_milyon_tl"], 2))
