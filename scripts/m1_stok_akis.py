"""M1 tur 2: stok-akış farkının ayrıştırılması ve geriye dönük test (yalnız geçmiş veri).

Kullanım (depo kökünden):
    python3 scripts/m1_stok_akis.py runs/2026-12-18_M1_backcast_tur2

Girdi: m1_baseline.py'nin yükleyicileri (aynı panel) + HMB borç stoku döviz-faiz yapısı (2003-2025)
       + HMB merkezi yönetim dış borç stoku (milyon ABD doları, aylık; Aralık değeri kullanılır).

Borç artışı ayrıştırması, her yıl t için (milyon TL):
  ΔD(t)        = D(t) - D(t-1)                                  (HMB toplam stok)
  açık(t)      = -bütçe dengesi(t)                              (HMB denge tablosu)
  kur(t)       = döviz cinsi stok(t-1) x (r(t) / r(t-1) - 1)
                 r = örtük yıl sonu kur = dış borç stoku TL / dış borç stoku USD (Aralık)
  endeksli(t)  = TÜFE'ye endeksli stok(t-1) x TÜFE yıllık ortalama değişimi(t) / 100   (yaklaşık)
  diğer(t)     = ΔD - açık - kur - endeksli                     (açıklanamayan kalan)

Tur 2 modeli: D(t) = D(t-1) - denge_model(t) + kur(t) + endeksli(t). Kur ve endeksli gözlenen stoklardan
hesaplanır (dış girdi); faiz = örtük faiz x modelin önceki yıl borcu (dinamik kipte).
Kabul eşiği yok. Var olan çıktının üzerine yazmaz.
"""
import csv, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m1_baseline as m

HMBK = os.path.join(m.HMB, "hmb_kamu_finansmani_20261218")
YAPI = os.path.join(HMBK, "my_borc_stoku_doviz_faiz_yapisi__25.csv")
DIS_USD = os.path.join(HMBK, "my_dis_borc_stoku__03.csv")
OUT_AYR = os.path.join(m.D, "processed", "m1_stok_akis_farki_TUR.csv")
OUT_SOZ = os.path.join(m.D, "processed", "m1_stok_akis_farki_sozluk.csv")


def yukle_yapi():
    """Sütunlar: 4 iç TÜFE'ye endeksli, 8 dış toplam, 15 döviz stok toplam, 19 toplam stok."""
    rows = list(csv.reader(open(YAPI, encoding="utf-8")))
    if rows[5][4].strip() != "TÜFE'YE ENDEKSLİ" or rows[4][13].strip() != "DÖVİZ STOK" or rows[5][15].strip() != "TOPLAM":
        sys.exit("DUR: döviz-faiz yapısı dosyasının başlığı beklenen gibi değil")
    out = {}
    for r in rows[6:29]:
        if r[1].strip().isdigit():
            out[int(r[1])] = {"tufe_endeksli": float(r[4]), "dis_tl": float(r[8]), "doviz_tl": float(r[15]), "toplam": float(r[19])}
    return out


def yukle_dis_usd():
    rows = list(csv.reader(open(DIS_USD, encoding="utf-8")))
    if rows[14][1].strip() != "TOPLAM" or "ABD" not in rows[3][1]:
        sys.exit("DUR: dış borç (USD) dosyasının yapısı beklenen gibi değil")
    out = {}
    for j, c in enumerate(rows[3]):
        if c.strip().isdigit() and j + 11 < len(rows[4]) and rows[4][j + 11].strip() == "Aralık" and rows[14][j + 11].strip():
            out[int(c)] = float(rows[14][j + 11])
    return out


def ayristir(yapi, usd):
    sonuc = []
    for y in range(2006, 2026):
        p, pp = m.panel[y], m.panel[y - 1]
        a, ap = yapi[y], yapi[y - 1]
        if abs(a["toplam"] - p["my_borc_toplam"]) > 1:
            sys.exit(f"DUR: {y} toplam stok iki HMB dosyasında farklı")
        r, rp = a["dis_tl"] / usd[y], ap["dis_tl"] / usd[y - 1]
        dD = p["my_borc_toplam"] - pp["my_borc_toplam"]
        acik = -p["my_denge"]
        kur = ap["doviz_tl"] * (r / rp - 1)
        endeks = ap["tufe_endeksli"] * p["tufe_degisim_wb"] / 100
        diger = dD - acik - kur - endeks
        g = p["gsyih_cari"]
        sonuc.append({"yil": y, "ortuk_yil_sonu_kur": r, "borc_artisi": dD, "acik": acik, "kur_etkisi": kur,
                      "tufe_endeksli_etkisi": endeks, "diger_aciklanamayan": diger,
                      "borc_artisi_gsyih": 100 * dD / g, "acik_gsyih": 100 * acik / g, "kur_etkisi_gsyih": 100 * kur / g,
                      "tufe_endeksli_etkisi_gsyih": 100 * endeks / g, "diger_aciklanamayan_gsyih": 100 * diger / g})
    return sonuc


def model2(kip, ayr, bas=2015, son=2025):
    a = {x["yil"]: x for x in ayr}
    sonuc, D_onceki = [], m.panel[bas - 1]["my_borc_toplam"]
    for y in range(bas, son + 1):
        r, rp = m.panel[y], m.panel[y - 1]
        if kip == "tek_adim":
            D_onceki = rp["my_borc_toplam"]
        i = r["my_gider_faiz"] / rp["my_borc_toplam"]
        gelir = sum(r[v] for v in m.VERGI_GRUPLARI) + r["my_gelir_toplam"] - r["my_vergi_toplam"]
        faiz = i * D_onceki
        gider = r["my_gider_faiz_haric"] + faiz
        denge = gelir - gider
        D = D_onceki - denge + a[y]["kur_etkisi"] + a[y]["tufe_endeksli_etkisi"]
        g = r["gsyih_cari"]
        s = {"kip": kip, "yil": y, "denge_model": denge, "denge_resmi": r["my_denge"],
             "borc_model": D, "borc_resmi": r["my_borc_toplam"],
             "borc_gsyih_model": 100 * D / g, "borc_gsyih_resmi": 100 * r["my_borc_toplam"] / g,
             "faiz_gider_payi_model": 100 * faiz / gider, "faiz_gider_payi_resmi": r["my_faiz_gider_payi"],
             "denge_gsyih_model": 100 * denge / g, "denge_gsyih_resmi": 100 * r["my_denge"] / g}
        s["hata_denge_gsyih_puan"] = s["denge_gsyih_model"] - s["denge_gsyih_resmi"]
        s["hata_borc_gsyih_puan"] = s["borc_gsyih_model"] - s["borc_gsyih_resmi"]
        s["hata_faiz_gider_payi_puan"] = s["faiz_gider_payi_model"] - s["faiz_gider_payi_resmi"]
        sonuc.append(s)
        D_onceki = D
    return sonuc


def yaz_csv(yol, satirlar):
    if os.path.exists(yol):
        sys.exit(f"DUR: {yol} zaten var, üzerine yazılmaz")
    with open(yol, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(satirlar[0].keys()))
        w.writeheader()
        for s in satirlar:
            w.writerow({k: (round(v, 6) if isinstance(v, float) else v) for k, v in s.items()})


SOZLUK = [
    ["ortuk_yil_sonu_kur", "Örtük yıl sonu kur = HMB dış borç stoku TL / HMB dış borç stoku ABD doları (Aralık)", "TL / ABD doları (döviz sepetinin ABD doları karşılığı)"],
    ["borc_artisi", "Merkezi yönetim toplam borç stoku yıllık değişimi", "milyon TL"],
    ["acik", "Bütçe açığı = eksi bütçe dengesi (merkezi yönetim, nakit)", "milyon TL"],
    ["kur_etkisi", "Döviz cinsi stok(t-1) x (örtük kur(t)/örtük kur(t-1) - 1); dış borç sepetinin kuru bütün döviz cinsi stoka uygulanır", "milyon TL"],
    ["tufe_endeksli_etkisi", "TÜFE'ye endeksli stok(t-1) x yıllık ortalama TÜFE değişimi (Dünya Bankası); Aralık-Aralık endeks katsayısı elde yok, yaklaşık", "milyon TL"],
    ["diger_aciklanamayan", "Kalan: borç artışı - açık - kur etkisi - TÜFE endeksli etkisi", "milyon TL"],
    ["*_gsyih", "Aynı kalemin cari GSYİH'ya oranı (Dünya Bankası NY.GDP.MKTP.CN)", "% GSYİH"],
]


def main(run):
    m.yukle_hmb(); m.yukle_oecd(); m.yukle_imf(); m.yukle_wb(); m.turet()
    ayr = ayristir(yukle_yapi(), yukle_dis_usd())
    for p in (run, OUT_AYR, OUT_SOZ):
        if os.path.exists(p):
            sys.exit(f"DUR: {p} zaten var, üzerine yazılmaz")
    yaz_csv(OUT_AYR, ayr)
    with open(OUT_SOZ, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sutun", "aciklama", "birim"])
        w.writerows(SOZLUK)
        w.writerow(["kaynak", os.path.relpath(YAPI, os.path.dirname(m.KOK)) + " ; " + os.path.relpath(DIS_USD, os.path.dirname(m.KOK))
                    + " ; data/processed/m1_panel_TUR.csv", ""])
    os.makedirs(run)
    t2 = model2("tek_adim", ayr) + model2("dinamik", ayr)
    yaz_csv(os.path.join(run, "results.csv"), t2)
    t1 = {(x["kip"], x["yil"]): x for x in m.model("tek_adim") + m.model("dinamik")}
    karsi = []
    for x in t2:
        o = t1[(x["kip"], x["yil"])]
        karsi.append({"kip": x["kip"], "yil": x["yil"],
                      "tur1_hata_borc_gsyih_puan": o["hata_borc_gsyih_puan"], "tur2_hata_borc_gsyih_puan": x["hata_borc_gsyih_puan"],
                      "tur1_hata_denge_gsyih_puan": o["hata_denge_gsyih_puan"], "tur2_hata_denge_gsyih_puan": x["hata_denge_gsyih_puan"],
                      "tur1_hata_faiz_gider_payi_puan": o["hata_faiz_gider_payi_puan"], "tur2_hata_faiz_gider_payi_puan": x["hata_faiz_gider_payi_puan"]})
    yaz_csv(os.path.join(run, "karsilastirma_tur1_tur2.csv"), karsi)
    json.dump({"tarih": "2026-12-18", "donem_backcast": [2015, 2025], "donem_ayristirma": [2006, 2025], "kipler": ["tek_adim", "dinamik"],
               "yeni_girdiler": ["HMB borç stoku döviz-faiz yapısı 2003-2025 (döviz cinsi stok, TÜFE'ye endeksli stok)",
                                 "HMB dış borç stoku milyon ABD doları, Aralık (örtük yıl sonu kur için)",
                                 "Dünya Bankası FP.CPI.TOTL.ZG yıllık ortalama TÜFE değişimi"],
               "model": "D(t) = D(t-1) - denge_model(t) + kur_etkisi(t) + tufe_endeksli_etkisi(t)",
               "kabul_esigi": "yok (yazar kararı)", "ayristirma_dosyasi": "data/processed/m1_stok_akis_farki_TUR.csv",
               "betik": "scripts/m1_stok_akis.py"},
              open(os.path.join(run, "inputs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return ayr, karsi


def yazdir(ayr, karsi):
    for x in ayr:
        print(x["yil"], "kur", round(x["ortuk_yil_sonu_kur"], 3), "ΔD", round(x["borc_artisi_gsyih"], 2), "açık", round(x["acik_gsyih"], 2),
              "kur", round(x["kur_etkisi_gsyih"], 2), "endeks", round(x["tufe_endeksli_etkisi_gsyih"], 2), "diğer", round(x["diger_aciklanamayan_gsyih"], 2))
    for x in karsi:
        print(x["kip"], x["yil"], "borç/GSYİH hata t1→t2", round(x["tur1_hata_borc_gsyih_puan"], 2), round(x["tur2_hata_borc_gsyih_puan"], 2),
              "faiz/gider", round(x["tur1_hata_faiz_gider_payi_puan"], 2), round(x["tur2_hata_faiz_gider_payi_puan"], 2),
              "denge", round(x["tur1_hata_denge_gsyih_puan"], 2), round(x["tur2_hata_denge_gsyih_puan"], 2))


if __name__ == "__main__":
    yazdir(*main(sys.argv[1]))
