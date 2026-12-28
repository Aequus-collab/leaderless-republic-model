"""D41 (aile, doğum, mahalle dayanışması) ve D42 (işyeri ücret uçurumu), tur 1, 19 Ara 2026.

Kullanım (depo kökünden): python3 scripts/d41_d42_tur1.py <run_klasoru>
Kaynaklı girdiler: TÜİK Doğum İstatistikleri 2025 (TDH 1,42; 895.374 canlı doğum; basın aktarımı),
HMB Fkod3 10.4 aile ve çocuk yardımı 2025, TÜİK Gini 0,431 (brüt, th1), 2025 brüt asgari ücret.
Varsayımlar etiketli: doğurganlık tepkisi, paket büyüklüğü, ücret oranı tavanında sıkıştırma, şirket dağılımı.
"""
import csv
import os
import random
import sys
from statistics import NormalDist

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import t5_tur1 as T1  # noqa: E402
import t5_tur6 as T6  # noqa: E402

TDH0, DOGUM0 = 1.42, 895_374          # TÜİK 2025
AILE_104 = 35_808.857                  # milyon TL, HMB Fkod3 10.4.0, 2025 (yalnız merkezi yönetim bu kalem)
PAKET = (0.5, 1.0, 1.5)                # varsayım: yeni aile paketi, GSYİH %, 3 yılda kurulur
TEPKI = (0.0, 0.05, 0.10)              # varsayım: GSYİH'nın %1'i başına TDH artışı (0: yalnız zamanlama etkisi)
GONULLU = (0.05, 0.10)                 # varsayım: gönüllülük kredisi ve zaman bankası maliyeti, GSYİH %
TAVAN = (10, 20, 50)                   # D42 oran tavanı seçenekleri (kat)
SIKISMA = (0.25, 0.5)                  # varsayım: tavan üstü fazlanın sıkıştırılan payı
CIRO_TABAN = 1.11 * 1.755              # ciro vergisi KV'ye nötr gelir, GSYİH % (T5 tur 7)
PAY_TABAN = (0.1, 0.3)                 # varsayım: ciro tabanının tavanı aşan şirketlerdeki payı (Türkiye şirket oranı verisi N/A)
EK_ORAN = (0.10, 0.25, 0.50)           # ciro vergisine ek, kademe (Portland 10 ve 25 emsali; 50 seçenek)


def gini(x):
    x = sorted(x)
    n, s = len(x), sum(x)
    return sum((2 * (i + 1) - n - 1) * v for i, v in enumerate(x)) / (n * s)


def main(run):
    if os.path.exists(run):
        sys.exit(f"DUR: {run} zaten var")
    P = T1.panel_2025()
    Y = P["gsyih_cari"]
    d41 = []
    for pk in PAKET:
        for tp in TEPKI:
            ek_dogum, kum = {}, 0.0
            for n in range(1, 26):
                faz = min(1.0, n / 3)
                tdh = TDH0 + tp * pk * faz
                ek = DOGUM0 * (tdh / TDH0 - 1)
                kum += ek
                ek_dogum[n] = (ek, kum)
            yil25 = ek_dogum[25][0]
            d41.append({"paket_gsyih": pk, "tepki_tdh_per_1": tp, "tdh_hedef": round(TDH0 + tp * pk, 3),
                        "ek_dogum_yil": round(yil25), "kum_ek_dogum_7": round(ek_dogum[7][1]), "kum_ek_dogum_15": round(ek_dogum[15][1]),
                        "kum_ek_dogum_25": round(ek_dogum[25][1]),
                        "ek_dogum_basi_maliyet_tl_2025": round(pk / 100 * Y * 1e6 / yil25) if yil25 > 0 else "tanımsız (ek doğum yok)",
                        "mevcut_10_4_gsyih": round(100 * AILE_104 / Y, 3)})
    # D42
    random.seed(20261219)
    sig = NormalDist().inv_cdf((1 + T6.GINI_BRUT) / 2) * 2 ** 0.5
    med = 1.3
    ucret = sorted(med * pow(2.718281828459045, sig * random.gauss(0, 1)) for _ in range(200_000))
    ucret = [max(1.0, u) for u in ucret]  # taban asgari ücret (varsayım: şirkette en düşük ücret = asgari ücret)
    g0 = gini(ucret)
    n = len(ucret)
    alt20 = lambda x: sum(sorted(x)[: n // 5]) / sum(x)
    d42 = []
    for k in TAVAN:
        fazla = sum(max(0.0, u - k) for u in ucret)
        ust = sum(1 for u in ucret if u > k) / n
        for c in SIKISMA:
            alt = [i for i, u in enumerate(ucret) if u <= med]
            alt_top = sum(ucret[i] for i in alt)
            yeni = [min(u, k + (u - k) * (1 - c)) if u > k else u for u in ucret]
            for i in alt:
                yeni[i] += fazla * c * ucret[i] / alt_top
            d42.append({"tavan_kat": k, "sikisma": c, "tavan_ustu_calisan_payi_yuzde": round(100 * ust, 3),
                        "tavan_ustu_ucret_kutlesi_payi_yuzde": round(100 * fazla / sum(ucret), 3),
                        "gini_once": round(g0, 4), "gini_sonra": round(gini(yeni), 4),
                        "alt_yuzde20_pay_once": round(100 * alt20(ucret), 2), "alt_yuzde20_pay_sonra": round(100 * alt20(yeni), 2)})
    gelir = [{"pay_taban": p, "ek_oran": e, "ek_gelir_gsyih": round(CIRO_TABAN * p * e, 3)} for p in PAY_TABAN for e in EK_ORAN]
    os.makedirs(run)
    for ad, rows in (("d41_aile_dogum.csv", d41), ("d42_ucret_tavani.csv", d42), ("d42_ciro_eki_gelir.csv", gelir)):
        with open(os.path.join(run, ad), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    with open(os.path.join(run, "varsayimlar.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["ad", "deger", "tur", "kaynak"])
        for r in (["TDH ve doğum 2025", "1,42; 895.374", "resmi", "TÜİK Doğum İstatistikleri 2025, basın aktarımı"],
                  ["aile ve çocuk yardımı 2025", f"{AILE_104} milyon TL", "resmi (yalnız Fkod3 10.4)", "HMB Muhasebat; SGK ve diğer kalemlerdeki aile harcaması N/A"],
                  ["doğurganlık tepkisi", "0 / 0,05 / 0,10 TDH per GSYİH %1", "varsayım", "Macaristan: TDH 2011 1,23, 2021 1,61, 2024 1,38 (OSW); artışın büyük kısmı zamanlama etkisi (AEI derlemesi); OECD 18 ülke: nakit ve 3 yaş altı bakım etkili (Luci-Greulich ve Thévenon 2013, büyüklük alınmadı)"],
                  ["temel TDH yolu", "sabit 1,42; ana nüfusu sabit", "varsayım", "TÜİK projeksiyonu bu turda alınmadı"],
                  ["paket", "0,5 / 1 / 1,5 GSYİH %", "seçenek", ""],
                  ["gönüllülük kredisi", "0,05-0,10 GSYİH %", "varsayım", "tasarruf etkisi N/A"],
                  ["ücret dağılımı", f"log-normal sigma {sig:.3f}, medyan 1,3 x asgari, en düşük ücret asgari", "varsayım + resmi (Gini)", "log-normal üst kuyruğu az gösterir; şirket içi oran verisi Türkiye için N/A"],
                  ["sıkıştırma", "tavan üstü fazlanın %25 ya da %50'si alt yarıya", "varsayım", ""],
                  ["ciro eki tabanı", "tavanı aşan şirketlerin ciro payı 0,1 / 0,3", "varsayım", "Portland: 100:1'de %10, 250:1'de %25 ek (iş lisans vergisine)"]):
            w.writerow(r)
    for r in d41:
        if r["paket_gsyih"] == 1.0:
            print("D41", r)
    for r in d42:
        print("D42", r["tavan_kat"], r["sikisma"], r["tavan_ustu_calisan_payi_yuzde"], r["tavan_ustu_ucret_kutlesi_payi_yuzde"], r["gini_once"], r["gini_sonra"], r["alt_yuzde20_pay_once"], r["alt_yuzde20_pay_sonra"])
    print("D42 gelir", min(g["ek_gelir_gsyih"] for g in gelir), max(g["ek_gelir_gsyih"] for g in gelir))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("kullanım: d41_d42_tur1.py <run_klasoru>")
    main(sys.argv[1])
