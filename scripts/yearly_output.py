"""Year-by-year output of the four main runs. Does NOT change the model.

Reads d43_dinamik_kaynakli.py in memory, adds one line that records every year, and runs it with the flags of each run.
Gate: the results must equal the recorded ones in runs/ (numerically; a zero may carry either sign).
Usage: python3 scripts/yearly_output.py <output_folder>
"""
import csv, os, sys
B = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, B)
RUNS = os.path.join(os.path.dirname(B), "runs")
ORTAK = {"LR_SEPET": "A_dar", "LR_BORCA_BAGLI": "1", "LR_ONCE_VERGI": "1", "LR_TARIFE": "T1_yumusak", "LR_GERI_GELMEZ": "1"}
KOSU = {"failed_round_13": ({}, "2026-12-19_NIHAI_tur13/geri_gelmez"),
        "repair_1_indicator": ({"LR_GOSTERGE": "gider"}, "2026-12-19_D63_gosterge/gosterge_gider"),
        "repair_2_debt_lock": ({"LR_ALTIN_KILIT": "1"}, "2026-12-19_D63_gosterge/altin_kilit"),
        "final_run": ({"LR_KALICI_KAYNAK": "1", "LR_FAZLA_BORC0": "1", "LR_ALT_TELAFI": "0.27"}, "2026-12-19_D63_gosterge/kalici_borc0_telafi027")}
CAPA = "                    seri[y] = (d, fgid, fgel, oran)\n"
EK = CAPA + "                    YILLIK.append({'senaryo': sn, 'kayip_bandi': kb, 'kural': ad, 'yil': y, 'borc_gsyih': d, 'faiz_gider': fgid, 'faiz_gelir': fgel, 'ciro_orani': oran, 'kilit': int(kilit), 'buyume': 100*g, 'enflasyon': 100*p, 'faiz_gsyih': faiz, 'kur_gsyih': kur, 'faiz_disi_denge': fdd, 'faizsiz_gider': gfd, 'kaldirilan_vergi': ver, 'kalan_eski_vergi': sum(t for t, _ in vergi) - ver, **{'b%d' % (i+1): k for i, k in enumerate(ks)}})\n"


def cells(path):
    out = []
    for row in csv.reader(open(path, encoding="utf-8")):
        for c in row:
            try:
                out.append(float(c) + 0.0)
            except ValueError:
                out.append(c)
    return out


def main(run):
    if os.path.exists(run):
        sys.exit(f"STOP: {run} already exists")
    src = open(os.path.join(B, "d43_dinamik_kaynakli.py"), encoding="utf-8").read()
    if src.count(CAPA) != 1:
        sys.exit("STOP: anchor line not found")
    ok = True
    for ad, (bayrak, eski) in KOSU.items():
        for k in [k for k in os.environ if k.startswith("LR_")]:
            del os.environ[k]
        os.environ.update({**ORTAK, **bayrak})
        g = {"__name__": "yearly", "__file__": os.path.join(B, "d43_dinamik_kaynakli.py"), "YILLIK": []}
        so, sys.stdout = sys.stdout, open(os.devnull, "w")
        try:
            exec(compile(src.replace(CAPA, EK), "d43", "exec"), g)
            g["main"](os.path.join(run, ad))
        finally:
            sys.stdout.close()
            sys.stdout = so
        for f in ("results.csv", "karsilastirma.csv", "bloklar_ufuk.csv"):
            same = cells(os.path.join(run, ad, f)) == cells(os.path.join(RUNS, eski, f))
            ok = ok and same
            print(f"  {ad}/{f}:", "same as recorded run" if same else "DIFFERENT")
        y = g["YILLIK"]
        with open(os.path.join(run, ad, "yillik.csv"), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(y[0]))
            w.writeheader()
            w.writerows([{k: round(v, 6) if isinstance(v, float) else v for k, v in r.items()} for r in y])
    return ok


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: yearly_output.py <output_folder>")
    sys.exit(0 if main(sys.argv[1]) else 1)
