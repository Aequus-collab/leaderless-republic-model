"""Compares a run with the figures printed in Appendix A of Volume III (Light Taxes Long States).

Usage: python3 scripts/check_book.py <output_folder>     (the folder written by run_all.py)
Every line of the appendix that comes from the model is checked. Exit code 1 if any figure differs.
"""
import csv, os, sys
from decimal import Decimal, ROUND_HALF_UP

RULE = "dinamik_bas_3.5_tavan_5.0"            # turnover tax starts at 3.5, may not exceed 5
FIXED = "sabit_4.5"                           # fixed rate of 4.5, for comparison
SC = ("imf_baz_r_imf", "imf_baz_r_tarihsel", "imf_politika")   # first, second, third scenario
FAV, CAU = "alt", "ust"                       # favourable and cautious estimate of lost revenue

bad = []
count = 0


def rows(*p):
    with open(os.path.join(*p), encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def check(name, printed, model, nd=2):
    global count
    count += 1
    rounded = Decimal(str(model)).quantize(Decimal(1).scaleb(-nd), rounding=ROUND_HALF_UP)   # the book rounds halves up
    if rounded != Decimal(str(printed)).quantize(Decimal(1).scaleb(-nd)):
        bad.append(f"{name}: book {printed}, model {model}")


def main(out):
    fin = os.path.join(out, "yearly", "final_run")
    res = {(r["senaryo"], r["kayip_bandi"], r["kural"], r["ufuk"]): r for r in rows(fin, "results.csv")}
    summ = {(r["senaryo"], r["kayip_bandi"], r["kural"]): r for r in rows(fin, "karsilastirma.csv")}
    H = ("7", "15", "25")

    t1 = ((-2.42, -1.55, -0.52), (-2.40, -1.68, -0.67), (-0.80, -1.27, -1.25))
    t2 = ((-0.98, -0.74, -0.28), (-1.15, -0.81, -0.35), (0.17, -0.39, -0.39))
    t3 = ((3.65, 3.50, 3.50, 4.22, 3.61), (3.78, 3.50, 3.50, 4.28, 3.62), (4.00, 3.50, 3.50, 4.40, 3.66))
    t4 = ((1.43, 2.99), (1.43, 2.99), (1.53, 3.09))
    t6 = ((0, 1.14, -5.76, 2.70), (0, 1.14, -5.44, 3.25), (0, 1.24, -8.49, -2.02))
    for i, s in enumerate(SC):
        for j, h in enumerate(H):
            for band in (FAV, CAU):
                r = res[(s, band, RULE, h)]
                check(f"Table 1 {s} year {h} {band}", t1[i][j], r["borc_gsyih"])
                check(f"Table 2 {s} year {h} {band}", t2[i][j], r["faiz_gider"])
                check(f"Table 3 {s} year {h} {band}", t3[i][j], r["ciro_orani"])
        for band in (FAV, CAU):
            check(f"Table 3 {s} highest {band}", t3[i][3], summ[(s, band, RULE)]["oran_max"])
            check(f"Table 3 {s} average {band}", t3[i][4], summ[(s, band, RULE)]["oran_ort"])
            check(f"Table 2 {s} first year under 5 {band}", 2030, summ[(s, band, RULE)]["ilk_uyum_faiz_gider_5"], 0)
        for band, a, d in ((FAV, t6[i][0], t6[i][2]), (CAU, t6[i][1], t6[i][3])):
            check(f"Table 6 {s} taxes left {band}", a, summ[(s, band, FIXED)]["kalan_vergi_25"])
            check(f"Table 6 {s} net debt {band}", d, res[(s, band, FIXED, "25")]["borc_gsyih"])
        check(f"Table 4 {s} favourable", t4[i][0], summ[(s, FAV, RULE)]["kalan_vergi_25"])
        check(f"Table 4 {s} cautious", t4[i][1], summ[(s, CAU, RULE)]["kalan_vergi_25"])

    # Table 5: removed, whole (favourable, cautious)
    t5 = {"ÖİV": (0.08, 0.08, 0.08, 0.08), "taşıt ÖTV yumuşatma": (0.38, 0.38, 0.75, 0.75), "temel KDV": (0.52, 0.52, 0.84, 0.84),
          "faiz vergisi": (0.69, 0.69, 1.92, 1.92), "GV tarife": (0.74, 0.74, 0.40, 0.67), "kalan taşıt ÖTV": (1.12, 1.12, 0, 0.75),
          "petrol dayanıklı kola ÖTV": (0.46, 1.18, 0, 1.26), "tütün alkol ÖTV": (0, 0.64, 0, 0.64), "iletişim kotası": (0, 0.08, 0, 0.08)}
    for r in rows(fin, "bloklar_ufuk.csv"):
        if r["senaryo"] == SC[0] and r["kural"] == RULE and r["yil"] == "2050":
            k = 0 if r["kayip_bandi"] == FAV else 2
            check(f"Table 5 {r['blok']} removed {r['kayip_bandi']}", t5[r["blok"]][k], r["kaldirilan_gsyih"])
            check(f"Table 5 {r['blok']} whole {r['kayip_bandi']}", t5[r["blok"]][k + 1], r["blok_tam_gsyih"])

    f13 = {(r["senaryo"], r["kayip_bandi"], r["kural"], r["ufuk"]): r for r in rows(out, "yearly", "failed_round_13", "results.csv")}
    for s, v in zip(SC, (13.6, 7.2, 15.2)):
        check(f"Table 7 {s} net debt", v, f13[(s, FAV, RULE, "25")]["borc_gsyih"], 1)
    check("Table 7 interest, first scenario", 5.9, f13[(SC[0], FAV, RULE, "25")]["faiz_gider"], 1)

    t8 = {FAV: ((2.43, .77, -1.07, -2.92), (3.24, 1.58, -.26, -2.11), (3.97, 2.31, .47, -1.38), (4.17, 2.51, .67, -1.18), (4.63, 2.97, 1.13, -.72)),
          CAU: ((2.34, .68, -1.16, -3.01), (2.51, .85, -.99, -2.84), (2.70, 1.04, -.80, -2.65), (2.69, 1.03, -.81, -2.66), (2.71, 1.05, -.79, -2.64))}
    hh = rows(out, "households", "pass_through", "dilim_net_kaynakli.csv")
    for r in hh:
        if r["senaryo"] == SC[0] and r["ufuk"] == "25" and r["kaldirma"] == "ust_tam":
            for v, c in zip(t8[r["kayip_bandi"]][int(r["dilim"]) - 1], ("rahatlama", "net_pc0.40", "net_pc0.70", "net_pc1.00")):
                check(f"Table 8 fifth {r['dilim']} {r['kayip_bandi']} {c}", v, r[c])
            if r["dilim"] == "1":
                check("Table 8 break-even", {FAV: .53, CAU: .51}[r["kayip_bandi"]], r["basabas_ciro_yansimasi"])
    check("Chapter 14 worst case, poorest fifth", -5.77, min(float(r["net_pc1.00"]) for r in hh if r["dilim"] == "1"))

    t9 = {"20": (206040, 0, 0), "50": (405788, 4.18, 2.33), "80": (799355, 13.42, 9.55), "95": (1527473, 18.48, 13.75), "99": (2652047, 23.26, 18.73)}
    seen = 0
    for r in rows(out, "households", "gv_yuzdelik.csv"):
        if r["yuzdelik"] in t9:
            seen += 1
            for v, c in zip(t9[r["yuzdelik"]], ("brut_yillik_tl", "etkin_eski", "etkin_yeni")):
                check(f"Table 9 percentile {r['yuzdelik']} {c}", v, r[c])
    if seen != 5:
        bad.append(f"Table 9: {seen} of 5 percentiles found")

    bt = [r for r in rows(out, "past_test", "results.csv") if r["kip"] == "dinamik"]
    e = [float(r["hata_borc_gsyih_puan"]) for r in bt]
    check("Table 10 debt error, lowest", -1.24, min(e))
    check("Table 10 debt error, highest", 0.34, max(e))
    check("Table 10 balance error, largest", 0.08, max(abs(float(r["hata_denge_gsyih_puan"])) for r in bt))

    t11 = {"2": (.200, .080), "3": (.226, .108), "5": (.242, .125)}
    for r in rows(out, "board_draw", "results.csv"):
        if r["koltuk_kohort_s"] == "3" and r["grup_payi_q"] == "1/3" and r["kat_k"] in t11:
            check(f"Table 11 {r['kat_k']} names, one round", t11[r["kat_k"]][0], r["p_kohort_cogunlugu"], 3)
            check(f"Table 11 {r['kat_k']} names, full cycle", t11[r["kat_k"]][1], r["p_kurul_cogunlugu_3_kohort"], 3)

    for b in bad:
        print("  DIFFERENT", b)
    print(f"  {count - len(bad)} of {count} figures match the printed appendix")
    return not bad


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: check_book.py <output_folder>")
    sys.exit(0 if main(sys.argv[1]) else 1)
