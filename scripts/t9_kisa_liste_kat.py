"""T9 (c) kisa liste kati: meclis k x s kisilik kisa liste daraltir, s koltuk kurayla dolar.

Kullanım (depo kökünden): python3 scripts/t9_kisa_liste_kat.py <run_klasoru>
Hesap tam (hipergeometrik), rastgele sayi yok. Varsayimlar (kaynak degil, varsayim):
- kurul 9 uye, her 2 yilda 3 koltuk (TANIMLAR T9 "her 2 yilda ucte biri"); s=5 duyarlilik icin.
- 2/3'u olmayan bir grup, nitelikli cogunlukla pazarlik edilen listede q payini alir (q = 1/3 ya da 1/2).
- Grup 2/3'e sahipse listenin tamamini belirler; o durumda kat hic koruma saglamaz (DV-04'un isi).
"""
import csv
import os
import sys
from fractions import Fraction
from math import comb


def p_cogunluk(n, m, s):
    """n kisilik listede m grup adayi; s koltuk kurayla: grubun s'nin yarisindan fazlasini alma olasiligi."""
    esik = s // 2 + 1
    return sum(comb(m, x) * comb(n - m, s - x) for x in range(esik, min(m, s) + 1)) / comb(n, s)


def dagilim(n, m, s):
    return [comb(m, x) * comb(n - m, s - x) / comb(n, s) for x in range(s + 1)]


def kurul_cogunlugu(n, m, s, donem, kurul, baslangic=0):
    """donem kadar kohort; her kohortta bagimsiz kura. Grubun kurulda cogunluga ulasma olasiligi (baslangicta 0 uye)."""
    d = {baslangic: 1.0}
    for _ in range(donem):
        yeni = {}
        for k, p in d.items():
            for x, px in enumerate(dagilim(n, m, s)):
                yeni[k + x] = yeni.get(k + x, 0) + p * px
        d = yeni
    return sum(p for k, p in d.items() if k >= kurul // 2 + 1)


def main(run):
    if os.path.exists(run):
        sys.exit(f"DUR: {run} zaten var")
    os.makedirs(run)
    satirlar = []
    for s, kurul in [(3, 9), (5, 15)]:
        for q in (Fraction(1, 3), Fraction(1, 2)):
            for k in (1, 2, 3, 4, 5):
                n = k * s
                m_tam = q * n
                m = int(m_tam)  # tam sayiya asagi yuvarlama; m_tam tam degilse not
                satirlar.append({
                    "koltuk_kohort_s": s, "kurul_uye": kurul, "grup_payi_q": str(q), "kat_k": k, "liste_n": n,
                    "grup_aday_m": m, "m_yuvarlandi": "evet" if m != m_tam else "hayir",
                    "beklenen_grup_koltuk": round(s * m / n, 4),
                    "aday_basina_koltuk_olasiligi": round(1 / k, 4),
                    "p_kohort_cogunlugu": round(p_cogunluk(n, m, s), 4),
                    "p_kurul_cogunlugu_3_kohort": round(kurul_cogunlugu(n, m, s, 3, kurul), 4)})
    with open(os.path.join(run, "results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(satirlar[0]))
        w.writeheader()
        w.writerows(satirlar)
    for r in satirlar:
        print(*r.values())


if __name__ == "__main__":
    main(sys.argv[1])
