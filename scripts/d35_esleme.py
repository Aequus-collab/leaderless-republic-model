"""D35 eşleme: HMB merkezi yönetim fonksiyonel sınıflandırma (Fkod3, 2025) -> 11 temel alan / kesinti adayı.

Kullanım (depo kökünden): python3 scripts/d35_esleme.py
Çıktı: data/processed/d35_fonksiyonel_esleme.csv. Eşleme öneridir (D35, yazar değiştirebilir).
Gruplar: A (temel ihtiyaç 1-6), B (ön koşul 7-11), kesinti_adayi, karar_bekliyor (11 alan dışı, listede yok),
faiz, transfer (yerel yönetim ve genel nitelikli transferler), ortak_idare, belirsiz.
"""
import csv
import os
import sys

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FKOD = os.path.join(KOK, "data", "processed", "hmb", "hmb_muhasebat_20261218", "my_2006_2025_giderler_fkod3__01.csv")
CIKTI = os.path.join(KOK, "data", "processed", "d35_fonksiyonel_esleme.csv")

ALAN = {1: "yaşam eşiği (gıda, su, enerji, barınma)", 2: "sağlık", 3: "temel eğitim ve erken çocukluk",
        4: "çocukluk güvenliği ve güvenli doğum", 5: "asgari gelir güvencesi", 6: "can-mal ve afet güvenliği",
        7: "adalet ve temel haklar", 8: "dış savunma ve dış ilişkiler", 9: "sağlam para ve mali kural",
        10: "dijital kimlik, mahremiyet, açık veri", 11: "siyasi katılım ve seçim"}

# (f1, f2, f3): (grup, alan, not)
E = {
    ("1", "1", "1"): ("B", 11, "yasama ve yürütme"),
    ("1", "1", "2"): ("B", 9, "finansal ve mali işler"),
    ("1", "1", "3"): ("B", 8, "dışişleri"),
    ("1", "1", "9"): ("belirsiz", None, ""),
    ("1", "2", "0"): ("kesinti_adayi", None, "dış ekonomik yardım"),
    ("1", "3", "1"): ("ortak_idare", None, "genel personel hizmetleri"),
    ("1", "3", "2"): ("B", 10, "planlama ve istatistik (açık veri)"),
    ("1", "3", "9"): ("belirsiz", None, "diğer genel hizmetler; içerik ayrıştırılmadı"),
    ("1", "4", "0"): ("karar_bekliyor", None, "temel araştırma"),
    ("1", "5", "0"): ("faiz", None, "borç yönetimi"),
    ("1", "6", "0"): ("transfer", None, "genel nitelikli transferler (yerel yönetim payları dahil)"),
    ("1", "8", "0"): ("karar_bekliyor", None, "Ar-Ge"),
    ("1", "9", "0"): ("belirsiz", None, ""),
    ("2", "1", "0"): ("B", 8, "askeri savunma"),
    ("2", "2", "0"): ("A", 6, "sivil savunma"),
    ("2", "3", "0"): ("kesinti_adayi", None, "dış askeri yardım"),
    ("2", "8", "0"): ("B", 8, "savunma Ar-Ge"),
    ("2", "9", "0"): ("B", 8, ""),
    ("3", "1", "0"): ("A", 6, "güvenlik (genel ve trafik)"),
    ("3", "2", "0"): ("A", 6, "yangından korunma"),
    ("3", "3", "0"): ("B", 7, "mahkemeler"),
    ("3", "4", "0"): ("B", 7, "cezaevleri"),
    ("3", "8", "0"): ("A", 6, ""),
    ("3", "9", "0"): ("A", 6, "sınıflandırılmayan kamu düzeni"),
    ("4", "1", "1"): ("kesinti_adayi", None, "genel ekonomik ve ticari işler (iş hayatı teşvikleri)"),
    ("4", "1", "2"): ("A", 5, "işgücü işleri (işsizlik güvencesi ile bağlantılı)"),
    ("4", "2", "1"): ("A", 1, "tarım destekleri; D47, 19 Ara 2026: temiz ve ucuz gıda için sübvansiyon şart"),
    ("4", "2", "2"): ("A", 6, "ormancılık (yangın ve afet payı); tamamı afet değil"),
    ("4", "3", "0"): ("kesinti_adayi", None, "yakıt ve enerji (KİT, ticari faaliyet); hane enerji desteği payı N/A"),
    ("4", "4", "0"): ("kesinti_adayi", None, "madencilik, imalat, inşaat (ticari faaliyet)"),
    ("4", "5", "0"): ("karar_bekliyor", None, "ulaştırma altyapısı"),
    ("4", "6", "0"): ("karar_bekliyor", None, "iletişim"),
    ("4", "7", "0"): ("karar_bekliyor", None, "diğer endüstriler; çok amaçlı geliştirme projeleri (su ve baraj payı N/A)"),
    ("4", "8", "0"): ("karar_bekliyor", None, "ekonomik Ar-Ge"),
    ("4", "9", "0"): ("kesinti_adayi", None, ""),
    ("5", "0", "0"): ("karar_bekliyor", None, "çevre koruma"),
    ("6", "1", "0"): ("A", 1, "iskan (barınma)"),
    ("6", "2", "0"): ("A", 1, "toplum refahı"),
    ("6", "3", "0"): ("A", 1, "su temini"),
    ("6", "4", "0"): ("karar_bekliyor", None, "sokak aydınlatma"),
    ("6", "9", "0"): ("belirsiz", None, ""),
    ("7", "0", "0"): ("A", 2, "sağlık (tamamı; temel dışı tedavi payı N/A)"),
    ("8", "1", "0"): ("kesinti_adayi", None, "spor"),
    ("8", "2", "0"): ("kesinti_adayi", None, "kültür"),
    ("8", "3", "0"): ("kesinti_adayi", None, "yayın"),
    ("8", "4", "0"): ("kesinti_adayi", None, "din hizmetleri"),
    ("8", "9", "0"): ("kesinti_adayi", None, ""),
    ("9", "1", "1"): ("A", 3, "okul öncesi"),
    ("9", "1", "2"): ("A", 3, "ilköğretim"),
    ("9", "2", "0"): ("A", 3, "ortaöğretim (12 yıl zorunlu eğitim)"),
    ("9", "4", "0"): ("kesinti_adayi", None, "yükseköğretimin kamu payı"),
    ("9", "5", "0"): ("A", 3, "seviyeye göre sınıflanamayan eğitim"),
    ("9", "6", "0"): ("A", 3, "eğitime yardımcı (yükseköğretim burs ve yurt payı N/A)"),
    ("9", "8", "0"): ("karar_bekliyor", None, "eğitim Ar-Ge"),
    ("9", "9", "0"): ("belirsiz", None, ""),
    ("10", "1", "0"): ("A", 5, "malullük"),
    ("10", "2", "0"): ("A", 5, "yaşlılık"),
    ("10", "4", "0"): ("A", 4, "aile ve çocuk"),
    ("10", "5", "0"): ("A", 5, "işsizlik"),
    ("10", "6", "0"): ("A", 1, "iskan yardımı"),
    ("10", "7", "0"): ("A", 5, "sosyal güvenliği bulunmayanlar"),
    ("10", "9", "0"): ("A", 5, "sınıflandırılmayan sosyal güvenlik (büyük ölçüde SGK açık finansmanı ve emeklilik)"),
}


def main():
    R = list(csv.reader(open(FKOD, encoding="utf-8")))
    if R[3][-1].strip() != "2025":
        sys.exit("DUR: Fkod3 son sütunu 2025 değil")
    deger = {tuple(c.strip() for c in r[1:4]): (r[4].strip(), float(r[-1])) for r in R[4:] if r[1].strip() and r[-1].strip()}
    toplam = deger[("0", "0", "0")][1]
    out, s = [], 0.0
    for k, (grup, alan, not_) in E.items():
        if k not in deger:
            sys.exit(f"DUR: {k} Fkod3'te yok")
        ad, v = deger[k]
        s += v
        out.append({"fkod": ".".join(k), "ad": ad, "milyon_tl_2025": round(v / 1000, 1), "grup": grup,
                    "alan_no": alan or "", "alan": ALAN.get(alan, ""), "not": not_})
    if abs(s - toplam) > 1000:  # bin TL
        sys.exit(f"DUR: eşleme toplamı {s} tablo toplamı {toplam} ile uyuşmuyor (çift sayım ya da eksik satır)")
    with open(CIKTI, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    gr = {}
    for r in out:
        gr[r["grup"]] = gr.get(r["grup"], 0) + r["milyon_tl_2025"]
    print("toplam", round(toplam / 1000, 1), {k: round(v, 1) for k, v in gr.items()})


if __name__ == "__main__":
    main()
