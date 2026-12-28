"""D48: merkezi yönetim döviz (dış) borcunun etkin faizi, ABD doları cinsinden.

KAPI: HMB Muhasebat Ekod4 "Dış Borç Faiz Giderleri" (bin TL), HMB dış borç stoku Aralık (milyon USD),
Dünya Bankası resmi kur yıllık ortalaması (PA.NUS.FCRF), FRED CPIAUCNS (ABD TÜFE).
BORU: i_usd(y) = faiz_TL(y) / kur(y) / stok_USD(y-1); reel = (1+i_usd)/(1+abd_tufe)-1.
MÜHÜR: data/processed/d48_doviz_faiz_TUR.csv; her satırda kaynak dosya adları.
Kullanım: python3 -I scripts/d48_doviz_faiz.py
"""
import csv, json, os, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m1_stok_akis as S

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MUH = os.path.join(KOK, "data", "processed", "hmb", "hmb_muhasebat_20261218")
KUR = os.path.join(KOK, "data", "raw", "kur_tufe_20261218", "wb_PA.NUS.FCRF_TUR.json")
CPI = os.path.join(KOK, "data", "raw", "kur_tufe_20261218", "fred_CPIAUCNS_abd_tufe_aylik_1913_2026_20261218.csv")
OUT = os.path.join(KOK, "data", "processed", "d48_doviz_faiz_TUR.csv")
PANEL = os.path.join(KOK, "data", "processed", "m1_panel_TUR.csv")


def dis_faiz():
    out = {}
    for ad, y0 in (("my_2006_2025_giderler_ekod4__01.csv", 2006), ("my_2006_2025_giderler_ekod4__02.csv", 2021)):
        for r in csv.reader(open(os.path.join(MUH, ad), encoding="utf-8")):
            if len(r) > 6 and r[5].strip() == "Dış Borç Faiz Giderleri" and r[3].strip() in ("", "0"):
                for k, v in enumerate(r[6:]):
                    if v.strip():
                        out[y0 + k] = float(v)
    if not {2006, 2025} <= set(out):
        sys.exit("DUR: dış borç faiz serisi eksik")
    return out


def kur():
    d = json.load(open(KUR, encoding="utf-8"))[1]
    return {int(x["date"]): x["value"] for x in d if x["value"]}


def abd_tufe():
    ay = {}
    for r in csv.DictReader(open(CPI, encoding="utf-8")):
        k = list(r.keys())
        if not r[k[1]].strip():
            continue
        y = int(r[k[0]][:4]); ay.setdefault(y, []).append(float(r[k[1]]))
    ort = {y: statistics.mean(v) for y, v in ay.items() if len(v) == 12}
    return {y: 100 * (ort[y] / ort[y - 1] - 1) for y in ort if y - 1 in ort}


def ic_faiz():
    out = {}
    for ad, y0 in (("my_2006_2025_giderler_ekod4__01.csv", 2006), ("my_2006_2025_giderler_ekod4__02.csv", 2021)):
        for r in csv.reader(open(os.path.join(MUH, ad), encoding="utf-8")):
            if len(r) > 6 and r[1].strip() == "4" and r[2].strip() in ("1", "2") and r[3].strip() in ("", "0") and "Faiz" in r[5]:
                for k, v in enumerate(r[6:]):
                    if v.strip():
                        out[y0 + k] = out.get(y0 + k, 0.0) + float(v)
    return out


def tl_reel():
    """TL (iç) borcun reel etkin faizi: iç faiz / önceki yıl iç stok (toplam - döviz), GSYİH deflatörüyle."""
    fi, yapi = ic_faiz(), S.yukle_yapi()
    P = {int(r["yil"]): r for r in csv.DictReader(open(PANEL, encoding="utf-8"))}
    out = {}
    for y in range(2007, 2026):
        if y in fi and y - 1 in yapi and y in P and y - 1 in P and P[y]["gsyih_sabit"] and P[y - 1]["gsyih_sabit"]:
            ic = yapi[y - 1]["toplam"] - yapi[y - 1]["doviz_tl"]
            i = fi[y] / 1000 / ic  # faiz bin TL, stok milyon TL
            d = (float(P[y]["gsyih_cari"]) / float(P[y]["gsyih_sabit"])) / (float(P[y - 1]["gsyih_cari"]) / float(P[y - 1]["gsyih_sabit"])) - 1
            out[y] = (i, d)
    return out


def main():
    f, k, u, c = dis_faiz(), kur(), S.yukle_dis_usd(), abd_tufe()
    satir = []
    for y in range(2007, 2026):
        if y in f and y in k and y - 1 in u and y in c:
            i = 100 * (f[y] / 1000 / k[y]) / u[y - 1]
            satir.append({"yil": y, "faiz_milyon_usd": round(f[y] / 1000 / k[y], 1), "stok_usd_onceki": round(u[y - 1], 1),
                          "etkin_faiz_usd": round(i, 2), "abd_tufe": round(c[y], 2), "reel_usd": round(100 * ((1 + i / 100) / (1 + c[y] / 100) - 1), 2)})
    with open(OUT, "w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, fieldnames=list(satir[0]) + ["kaynak"]); w.writeheader()
        for s in satir:
            w.writerow({**s, "kaynak": "HMB Ekod4 dış borç faiz; HMB dış borç stoku Aralık; WB PA.NUS.FCRF; FRED CPIAUCNS"})
    for s in satir:
        print(s["yil"], s["etkin_faiz_usd"], s["abd_tufe"], s["reel_usd"])
    t = tl_reel()
    for y, (i, d) in sorted(t.items()):
        print("TL", y, round(100 * i, 2), round(100 * d, 2), round(100 * ((1 + i) / (1 + d) - 1), 2))
    print("medyan reel TL 2007-2015:", round(statistics.median([100 * ((1 + i) / (1 + d) - 1) for y, (i, d) in t.items() if y <= 2015]), 2))
    son = [s["reel_usd"] for s in satir if s["yil"] >= 2016]
    print("medyan reel USD 2016-2025:", round(statistics.median(son), 2), "| 2006-2015:", round(statistics.median([s["reel_usd"] for s in satir if s["yil"] <= 2015]), 2))


if __name__ == "__main__":
    main()
