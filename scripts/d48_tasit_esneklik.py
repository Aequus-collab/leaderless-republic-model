"""D48: taşıt ÖTV seçeneklerinde fiyat, hacim ve gelir değişimi, kaynaklı (Norveç) esneklik aralığıyla.

t5_tur5.main() tasarruf denetimi D47 sonrası durduğu için (tarım çekirdeğe geçti) taşıt tablosu burada ayrı üretilir.
Hesap t5_tur5'teki ile aynı: r = (1+yeni)/(1+eski), hacim = r^e. Esneklik aralığı t5_tur5.DAVRANIS_ESNEKLIK.
Kullanım: python3 -I scripts/d48_tasit_esneklik.py <run_klasoru>
"""
import csv, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import t5_tur5 as T5


def main(run):
    os.makedirs(run)
    rows = []
    for ad, t in T5.TASIT_DILIM:
        for sec, f in T5.SECENEK.items():
            tn = f(t); r = (1 + tn / 100) / (1 + t / 100)
            row = {"dilim": ad, "otv_eski": t, "secenek": sec, "otv_yeni": tn, "fiyat_degisim_yuzde": round(100 * (r - 1), 1)}
            for e in T5.DAVRANIS_ESNEKLIK + (-0.5, -1.5):
                q = r ** e
                row[f"hacim_e{e}"] = round(100 * (q - 1), 1)
                row[f"otv_gelir_e{e}"] = round(100 * ((tn / t) * q - 1), 1) if t else "N/A"
            rows.append(row)
    with open(os.path.join(run, "tasit_esneklik.csv"), "w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    for r in rows:
        print(r)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("kullanım: d48_tasit_esneklik.py <run_klasoru>")
    main(sys.argv[1])
