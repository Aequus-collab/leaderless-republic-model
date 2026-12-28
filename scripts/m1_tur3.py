"""M1 tur 3: stok-akis farkina HMB finansman tablosundaki kaynakli kalemler eklenir.

Kullanım (depo kökünden): python3 scripts/m1_tur3.py <run_klasoru>
Yeni girdiler (data/raw/hmb_m1tur3_20261219/, HMB Kamu Finansmani, 19 Aralik 2026):
- Merkezi Yonetim Butce Dengesi ve Finansmani 2006-2026 (yillik TOPLAM sutunu):
  tahakkuk-nakit farki (butce emanetleri + diger emanetler + avanslar) ve borclanma disi finansman
  (kasa/banka ve diger islemler, net borc verme, ozellestirme, TMSF gelir fazlalari).
- Nakit Disi Ic Borc Stoku (yil sayfalari): o yil valorlu nakit disi ihrac (stoka nakitsiz eklenen senet).
Model: D(t) = D(t-1) - denge_model(t) + kur(t) + endeks(t) + nakit_tahakkuk(t) + borclanma_disi_finansman(t) + nakit_disi_ihrac(t)
Isaretler: nakit acik = -denge - (emanet + avans); net borclanma = nakit acik - borclanma disi finansman.
Bu yuzden stoka eklenen: -(emanet + diger emanet + avans) ve -(finansman - net borclanma);
HMB tablosunda net borc verme eksi isaretle girer: finansman = borclanma - net borc verme + ozellestirme + TMSF + kasa/banka.
m1_baseline.py ve m1_stok_akis.py degistirilmez; var olan cikti uzerine yazilmaz.
"""
import csv
import json
import os
import re
import sys

import xlrd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m1_baseline as m  # noqa: E402
import m1_stok_akis as sa  # noqa: E402

RAW = os.path.join(m.D, "raw", "hmb_m1tur3_20261219")
FIN = os.path.join(RAW, "hmb_my_butce_dengesi_ve_finansmani_2006_2026.xls")
NDS = os.path.join(RAW, "hmb_nakit_disi_ic_borc_stoku.xls")
ETIKET = {"denge": "MERKEZİ YÖNETİM BÜTÇE DENGESİ", "emanet": "BÜTÇE EMANETLERİ", "avans": "AVANSLAR",
          "nakit_denge": "MERKEZİ YÖNETİM BÜTÇE NAKİT DENGESİ", "borclanma": "BORÇLANMA (NET)",
          "borc_verme": "NET BORÇ VERME", "ozel": "ÖZELLEŞTİRME GELİRİ", "tmsf": "TMSF GELİR FAZLALARI",
          "kasa": "KASA/BANKA VE DİĞER İŞLEMLER", "finansman": "MERKEZİ YÖNETİM BÜTÇE FİNANSMANI",
          "diger_emanet": "DİĞER EMANETLER"}
SECMELI = {"tmsf", "diger_emanet"}  # eski yillarda satir yok; yoksa 0


def yukle_finansman():
    wb = xlrd.open_workbook(FIN)
    out = {}
    for y in range(2006, 2026):
        sh = wb.sheet_by_name(str(y))
        hdr = [str(x).strip() for x in sh.row_values(3)]
        if "TOPLAM" not in hdr:
            sys.exit(f"DUR: {y} sayfasinda TOPLAM sutunu yok")
        c = hdr.index("TOPLAM")
        d = {}
        bas = next(r for r in range(sh.nrows) if str(sh.cell_value(r, 1)).strip().startswith("MERKEZİ YÖNETİM BÜTÇE FAİZ DIŞI"))
        for r in range(bas, sh.nrows):  # baslik satiri ayni etiketle basladigi icin tablo bloğundan taranir
            lab = str(sh.cell_value(r, 1)).strip()
            for k, e in ETIKET.items():
                if lab.startswith(e) and k not in d:
                    if k == "denge" and "FAİZ DIŞI" in lab:
                        continue
                    v = sh.cell_value(r, c)
                    d[k] = float(v) if v not in ("", "-") else 0.0
        for k in SECMELI:
            d.setdefault(k, 0.0)
        eksik = set(ETIKET) - set(d)
        if eksik:
            sys.exit(f"DUR: {y} eksik satir {eksik}")
        if abs(d["denge"] + d["emanet"] + d["diger_emanet"] + d["avans"] - d["nakit_denge"]) > 1:
            sys.exit(f"DUR: {y} nakit dengesi kimligi tutmuyor")
        if abs(d["borclanma"] - d["borc_verme"] + d["ozel"] + d["tmsf"] + d["kasa"] - d["finansman"]) > 1:
            sys.exit(f"DUR: {y} finansman kimligi tutmuyor")
        if abs(d["finansman"] + d["nakit_denge"]) > 1:
            sys.exit(f"DUR: {y} finansman nakit acigi karsilamiyor")
        out[y] = d
    return out


def yukle_nakit_disi():
    """O yil valorlu satirlarin yil sonu tutari (sutun 2 valor: metin ya da Excel tarih sayisi; sutun 4 tutar).
    Tutar yil sonu degeridir; dovize endeksli senetlerde yil icindeki kur artisini da icerir (kucuk cift sayim riski)."""
    wb = xlrd.open_workbook(NDS)
    out = {}
    for y in range(2012, 2026):
        if str(y) not in wb.sheet_names():
            continue
        sh = wb.sheet_by_name(str(y))
        if str(sh.cell_value(3, 2)).strip() != "VALÖR TARİHİ" or str(sh.cell_value(3, 4)).strip() != "TUTAR":
            sys.exit(f"DUR: nakit disi stok {y} sayfasinin basligi beklenen gibi degil")
        top = 0.0
        for r in range(4, sh.nrows):
            v, tutar = sh.cell_value(r, 2), sh.cell_value(r, 4)
            if isinstance(v, float):
                yil = xlrd.xldate_as_tuple(v, wb.datemode)[0]
            else:
                m_ = re.match(r"\s*\d{2}\.\d{2}\.(\d{4})", str(v))
                yil = int(m_.group(1)) if m_ else None
            if yil == y and isinstance(tutar, float):
                top += tutar
        out[y] = top
    return out


def model3(kip, ayr, fin, nds, bas=2015, son=2025):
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
        f = fin[y]
        nt = -(f["emanet"] + f["diger_emanet"] + f["avans"])
        bdf = -(f["finansman"] - f["borclanma"])  # = -(kasa - net borc verme + ozellestirme + TMSF)
        nd = nds.get(y, 0.0)
        D = D_onceki - denge + a[y]["kur_etkisi"] + a[y]["tufe_endeksli_etkisi"] + nt + bdf + nd
        g = r["gsyih_cari"]
        s = {"kip": kip, "yil": y, "nakit_tahakkuk": nt, "borclanma_disi_finansman": bdf, "nakit_disi_ihrac": nd,
             "denge_model": denge, "denge_resmi": r["my_denge"], "borc_model": D, "borc_resmi": r["my_borc_toplam"],
             "borc_gsyih_model": 100 * D / g, "borc_gsyih_resmi": 100 * r["my_borc_toplam"] / g,
             "denge_gsyih_model": 100 * denge / g, "denge_gsyih_resmi": 100 * r["my_denge"] / g}
        s["hata_denge_gsyih_puan"] = s["denge_gsyih_model"] - s["denge_gsyih_resmi"]
        s["hata_borc_gsyih_puan"] = s["borc_gsyih_model"] - s["borc_gsyih_resmi"]
        s["d32_gecti"] = abs(s["hata_borc_gsyih_puan"]) <= 2 and abs(s["hata_denge_gsyih_puan"]) <= 0.5
        sonuc.append(s)
        D_onceki = D
    return sonuc


def main(run):
    m.yukle_hmb(); m.yukle_oecd(); m.yukle_imf(); m.yukle_wb(); m.turet()
    ayr = sa.ayristir(sa.yukle_yapi(), sa.yukle_dis_usd())
    fin, nds = yukle_finansman(), yukle_nakit_disi()
    for y in range(2006, 2026):
        if abs(fin[y]["denge"] - m.panel[y]["my_denge"]) > 0.01 * abs(m.panel[y]["my_denge"]) + 1:
            sys.exit(f"DUR: {y} finansman tablosundaki denge panelle uyusmuyor: {fin[y]['denge']} / {m.panel[y]['my_denge']}")
    if os.path.exists(run):
        sys.exit(f"DUR: {run} zaten var")
    os.makedirs(run)
    sonuc = model3("tek_adim", ayr, fin, nds) + model3("dinamik", ayr, fin, nds)
    sa.yaz_csv(os.path.join(run, "results.csv"), sonuc)
    kalan = []
    for x in ayr:
        y = x["yil"]
        g = m.panel[y]["gsyih_cari"]
        f = fin[y]
        nt, bdf, nd = -(f["emanet"] + f["diger_emanet"] + f["avans"]), -(f["finansman"] - f["borclanma"]), nds.get(y, 0.0)
        kalan.append({"yil": y, "diger_tur2_gsyih": x["diger_aciklanamayan_gsyih"], "nakit_tahakkuk_gsyih": 100 * nt / g,
                      "borclanma_disi_finansman_gsyih": 100 * bdf / g, "kasa_banka_gsyih": -100 * f["kasa"] / g,
                      "nakit_disi_ihrac_gsyih": 100 * nd / g,
                      "kalan_tur3_gsyih": x["diger_aciklanamayan_gsyih"] - 100 * (nt + bdf + nd) / g})
    sa.yaz_csv(os.path.join(run, "kalan_ayristirma.csv"), kalan)
    json.dump({"tarih": "2026-12-19", "donem_backcast": [2015, 2025], "kipler": ["tek_adim", "dinamik"],
               "yeni_girdiler": [os.path.relpath(FIN, os.path.dirname(m.KOK)), os.path.relpath(NDS, os.path.dirname(m.KOK))],
               "model": "D(t) = D(t-1) - denge_model(t) + kur + endeks + nakit_tahakkuk + borclanma_disi_finansman + nakit_disi_ihrac",
               "kabul_esigi": "D32: dinamik kipte her yil borc/GSYIH hatasi en fazla 2, denge/GSYIH hatasi en fazla 0,5 puan",
               "betik": "scripts/m1_tur3.py"}, open(os.path.join(run, "inputs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for x in kalan:
        print(x["yil"], *[round(v, 2) for k, v in x.items() if k != "yil"])
    for x in sonuc:
        if x["kip"] == "dinamik":
            print("dinamik", x["yil"], "borc hata", round(x["hata_borc_gsyih_puan"], 2), "denge hata", round(x["hata_denge_gsyih_puan"], 2), "D32", x["d32_gecti"])


if __name__ == "__main__":
    main(sys.argv[1])
