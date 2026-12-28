"""Nihai feed-forward (tur 1) ve feed-back (tur 2), 19 Ara 2026. PLANNING §21.1: 3 senaryo x 3 ufuk, altı değişmez.

Kullanım (depo kökünden): python3 scripts/nihai_tur.py <1|2> <run_klasoru>

Paket (tur 1, etiketli öneri): T5 referans (a+c, D38, GV T2, tütün/alkol %50, fon %10, faizsiz kredi)
+ T7a iletişim kotası vergisiz + T8b eğitim serbest kaynağın %40'ı + T3 fon kuralı R2 + ciro KV'ye nötr (1,11).
T6 kayıt dışılık geliri sayılmaz (temkinli); ayrı satırda alt uç eklenir.
Tur 3 (feed-back kalibrasyon): sabit ciro oranı ızgarası (1,5 / 2,0 / 2,5 / 3,0 / 3,5); her oran için faiz/gider %5
değişmezinin ilk sağlandığı yıl ve 25. yıl borcu. Amaç: tur 2'nin aşırı fazlası olmadan değişmez 3'ü sağlayan en küçük oran.
Tur 4 (nihai, D41 ve D42 eklendi): tur 3 kalibrasyonu sonrası ciro 2,5 ve 3,0; fon R4; D41 aile paketi GSYİH %1
(3 yılda kurulur) + gönüllülük kredisi %0,05 öncelikli harcama; D42 ciro eki gelir sayılmaz (temkinli, aralık ayrı).
Tur 5 (D44): tur 4 + Diyanet bütçe payı 10 yılda sıfıra (HMB Fkod3 8.4 din hizmetleri 2025, GSYİH %0,180;
kesinti olarak) + açlık çeken ülkeye destek (membran %0,02-0,10, maddi yoksunluk %10 üstündeyken alt uç %0,02; öncelikli harcama).
Tur 6 (D45, 19 Ara): tur 5 + tütün/alkol ÖTV en az %50 indirim (%50 ve %60 iki seçenek, bırakma fonu
kalan ÖTV'nin %10'u korunur) + Diyanet payı 5 yılda sıfıra.
Tur 7 (D46): tur 6 + kamu bankası satış gelirinin fona gitmesiyle fon aktarımı (R4, değerin %3'ü): satış 5 yılda,
gelir alt 0,024 / üst 0,032 GSYİH % (VakıfBank ve Halkbank kamu payı x piyasa değeri aralığı; Ziraat N/A, borsada değil).
DÜZELTME 19 Ara: din hizmetleri (Fkod 8.4) D35 eşlemesinde zaten kesinti adayıydı (7 yılda doğrusal, T3.ADAY_YIL);
tur 5-7'nin ilk koşuları Diyanet'i ikinci kez sayıyordu. Artık yalnız takvim farkı eklenir: 0,180 x (pay(DIY_YIL) - pay(7)).
Tur 8 (D47, 19 Ara): tur 7 + tarım destekleri (Fkod 4.2.1, 2025) kesinti adayından çıkar, D35 alan 1'e
(yaşam eşiği: temiz ve ucuz gıda) döner; ciro 2,5 / 3,0 / 3,5; tütün/alkol %50.
Tur 9 (D48: varsayımla parametre yok): yalnız kaynaklı parametreler.
Kaynak tablosu: runs/KAYNAK_DENETIMI_20261219.md. Senaryolar IMF 2025 Article IV (CR 26/43, Ek VII DSA ve Ek VI
politika senaryosu); kaynaksız kesintiler (personel, bina, temsil, gönüllülük kredisi, kayıt dışılık yakalama) sıfır;
aile paketi OECD PF1.1 ortalamasına kalan fark; fon şoku NBIM 2022; fon girişi kamu bankası satışı.
Tur 2 (feed-back): kırılan değişmezlere göre: ciro oranı kaldırılan vergilerin tamamını karşılar (tasarruf borca ve
önceliklere kalır) ve fon kuralı R4 (yalnız reel anaparanın üstündeki kısım, değerin en çok %3'ü).
"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import t5_tur1 as T1  # noqa: E402
import t5_tur7 as T7  # noqa: E402
import t3_t8_tur1 as T38  # noqa: E402
import t5_tur3 as T3  # noqa: E402
import t5_tur4 as T4  # noqa: E402

KOK = T38.KOK
T38RUN = os.path.join(KOK, "runs", "2026-12-19_T3T8_tur1")
T7A_MALIYET = None  # t7_iletisim.csv'den okunur


def fon_yolu(kural, g, giris, sok, giris_yil=25):
    v, ana, asinma, tr = 0.0, 0.0, 0, {}
    for n in range(1, 26):
        gr = T38.FON_SOK["getiri"] if (sok and n == T38.FON_SOK["yil"]) else g
        getiri = v * gr / 100
        if kural == "R2":
            t = max(0.0, min(0.03 * v, getiri))
        else:  # R4: yalnız reel anaparanın üstü, en çok değerin %3'ü
            t = max(0.0, min(0.03 * v, v + getiri - ana))
        gi = giris if n <= giris_yil else 0.0
        v = v + getiri - t + gi
        ana += gi
        asinma += v < ana - 1e-9
        tr[T1.BAZ + n] = t
    return tr, asinma


R_TL, R_USD = 3.65, 3.24      # d48_doviz_faiz.py çıktısı, 2007-2015 medyanları (kaynak: HMB Ekod4, HMB borç stoku, WB kur, FRED)
R_AGIRLIKLI = round(T1.DOVIZ_PAYI * R_USD + (1 - T1.DOVIZ_PAYI) * R_TL, 2)   # yalnız ortuk() içinde (faizsiz kredi, 0)
I0_TL = 0.3914                # d48_doviz_faiz.py: 2025 TL iç borç etkin nominal faizi (iç faiz / önceki yıl TL stok)
IMF_ETKIN = {2026: 19.5, 2027: 19.2, 2028: 16.4, 2029: 14.9, 2030: 13.9, 2031: 10.6, 2032: 10.3, 2033: 10.3, 2034: 10.7}  # IMF CR 26/43 DSA etkin faiz (genel yönetim)
KDV_ON_OTV_PAY = {"motorlu": 1.0, "dayanikli": 1.0, "kola": 1.0, "tutun": 1.0, "alkol": 1.0}  # D48: KDVK md. 30/b binek otomobil KDV'si indirilemez; tüketim malları nihai tüketici; akaryakıt bandı (0,5-1,0) kaynaksız kalır


TUR9_VARSAYIM = [{"ad": k, "deger": v, "tur": "TUR 9 GEÇERLİ (üst satırlar tur 1-8 mirası)", "kaynak": "runs/KAYNAK_DENETIMI_20261219.md"} for k, v in (
    ("büyüme ve enflasyon", "IMF CR 26/43 baz (Ek VII Şekil 3) ve politika (Metin Tablo 3); 2034 sonrası son değer"),
    ("bütçe faizi", "IMF senaryosu: DSA etkin faizi 19,5...10,7; tarihsel: TL 2025 etkin 39,14'ten 2035'te (1+3,65)(1+p)-1'e, döviz (1+3,24)(1+2)-1, döviz payı 0,5312 (d48_doviz_faiz.py)"),
    ("kur değerlemesi", "döviz payı x ((1+p)/(1+2)-1), ayrı satır; ABD enflasyonu 2 = Fed hedefi"),
    ("GV tarifeye bağlı pay", "0,629, faiz vergisiyle birlikte GV'yi aşmayacak biçimde sınırlı (2024 bütçe verisi, basın aktarımı)"),
    ("KDV matrahındaki ÖTV", "motorlu (KDVK 30/b), dayanıklı, kola, tütün, alkol için tüketici payı 1,0; akaryakıt 0,5-1,0 (kaynaksız bant)"),
    ("tasarruf", "yalnız alt bant; bina yüzde 28 (İngiltere 2010-2018), temsil ve personel 0"),
    ("bırakma fonu", "kalan tütün ve alkol ÖTV'sinin yüzde 2'si (ThaiHealth)"),
    ("aile paketi", "GSYİH 1,85, 7 yılda (OECD PF1.1 farkı); varyant 0"),
    ("fon", "reel getiri 3, şok -14,11 (NBIM 2022), giriş banka satışı 0,59 / 7 yıl"),
    ("faizsiz kredi, gönüllülük kredisi, kayıt dışılık geliri", "0 (kaynak yok)"))]


def tur9_ayar(b5, t5, Y):
    """D48: tur 5 bloklarında KDV matrahındaki ÖTV payını bileşene göre düzelt, GV tarife payını faiz vergisiyle sınırla.
    Alt bantta eski pay 0,5 (kaskad 0,10) idi; motorlu, dayanıklı, kola, tütün, alkol için 1,0 (kaskad 0,20), akaryakıt 0,5 kalır.
    Üst bantta pay zaten 1,0; değişmez. Döner: (b5, kf, gvk)."""
    ob = t5["otv_bilesen"]
    m_alt, m_ust = 1.10, 1.20
    b6_taban = ob["otv_petrol"] + ob["otv_dayanikli"] + ob["otv_kola"]
    b6_yeni = (ob["otv_petrol"] * m_alt + (ob["otv_dayanikli"] + ob["otv_kola"]) * m_ust) / b6_taban
    yeni = {}
    for kb, rows in b5.items():
        out = []
        for ad, t, st in rows:
            if kb == "alt" and ("taşıt ÖTV" in ad):
                t = t / m_alt * m_ust
            elif kb == "alt" and ad.startswith("6 petrol"):
                t = t / m_alt * b6_yeni
            if ad.startswith("3 temel KDV") and os.environ.get("LR_SEPET"):
                # D48 tur 10: kaynaklı temel KDV sepeti (d48_kdv_sepet.py, KAYNAK_DENETIMI satır 59)
                sp = {r["bant"]: float(r["kayip_gsyih"]) for r in csv.DictReader(open(os.path.join(KOK, "runs", "2026-12-19_D48_kdv_sepet", "sepetler.csv"), encoding="utf-8"))
                      if r["sepet"] == os.environ["LR_SEPET"]}
                t = sp[kb]
            out.append((ad, t, st))
        yeni[kb] = out
    kf = [0.20, 0.20]
    g_oran = [float(r["gelir_orani_yeni_eski"]) for r in csv.DictReader(open(os.path.join(T38.TUR7, "gv_kayip.csv"), encoding="utf-8"))
              if r["medyan_kat"] == "1.3" and r["istisna"] == "istisna_var" and r["tarife"] == os.environ.get("LR_TARIFE", "T2_orta")][0]   # D54: T1_yumusak (Madde 2)
    gv_g = 100 * T7.GV_TOPLAM / Y
    gvk = []
    for kb in ("alt", "ust"):
        faiz_g = [t for ad, t, _ in yeni[kb] if ad.startswith("4 faiz")][0]
        pay_ = min(GV_TARIFE_PAYI, 1 - faiz_g / gv_g)   # tarife ve faiz vergisi birlikte GV'yi aşamaz
        gvk.append(gv_g * pay_ * (1 - g_oran))
    return yeni, kf, gvk


def faiz_yolu(s, tarihsel):
    """D48: bütçe faiz oranı yolu (kur değerlemesi ayrı). IMF: DSA etkin faizi, 2034 sonrası sabit.
    Tarihsel: TL kısmı 2025 etkin faizinden 2035'te (1+R_TL)(1+p)-1'e doğrusal; döviz kısmı (1+R_USD)(1+P_ABD)-1; döviz payıyla ağırlıklı."""
    out = {}
    for y in range(T1.BAZ + 1, 2051):
        if not tarihsel:
            out[y] = IMF_ETKIN.get(y, IMF_ETKIN[2034]) / 100
            continue
        w = min(1.0, (y - T1.BAZ) / (T1.ORTUK_HEDEF_YIL - T1.BAZ))
        i_tl = (1 - w) * I0_TL + w * ((1 + R_TL / 100) * (1 + s["p"][y] / 100) - 1)
        i_usd = (1 + R_USD / 100) * (1 + T1.P_ABD / 100) - 1
        out[y] = (1 - T1.DOVIZ_PAYI) * i_tl + T1.DOVIZ_PAYI * i_usd
    return out
BANKA_SATIS_GSYIH = 0.59   # VAKBN + HALKB kamu payının %30'a inene kadar satılan kısmı, % GSYİH (KAP dışı piyasa değeri, dolaylı)
BIRAKMA_PAYI = 0.02   # D48 dolaylı: Tayland ThaiHealth, alkol ve tütün ÖTV'sine yüzde 2 ek (2001 Sağlığı Geliştirme Vakfı Yasası; UNDP Tayland NCD finans notu)
GV_TARIFE_PAYI = 0.93 * 0.623 + 0.05   # D48 dolaylı: 2024 GV'nin yüzde 93'ü kaynakta kesinti, bunun yüzde 62,3'ü ücret; yüzde 5 beyan (Sözcü, 20.01.2025, bütçe verisi aktarımı)


def senaryolar_kaynakli():
    """IMF CR 26/43: Ek VII Şekil 3 (baz, 2026-2034 büyüme ve GSYİH deflatörü), Metin Tablo 3 ve Ek VI (politika:
    TÜFE 16/9/5/5, uzun vadeli hedef %5; büyüme 1,0/4,6/5,8/5,7). IMF ufku dışı: son IMF değeri sabit."""
    g_baz = {2026: 4.2, 2027: 4.1, 2028: 4.0, 2029: 4.0, 2030: 4.0, 2031: 3.5, 2032: 3.5, 2033: 3.5, 2034: 3.5}
    p_baz = {2026: 22.2, 2027: 19.5, 2028: 17.7, 2029: 14.7, 2030: 13.7, 2031: 13.1, 2032: 13.1, 2033: 13.1, 2034: 13.1}
    g_pol = {**g_baz, 2026: 1.0, 2027: 4.6, 2028: 5.8, 2029: 5.7}
    p_pol = {2026: 16.0, 2027: 9.0, 2028: 5.0, 2029: 5.0}
    uzat = lambda d, son: {y: d.get(y, son) for y in range(T1.BAZ + 1, 2051)}
    # D48 ikinci tur: faiz gideri i_yol ile (IMF DSA etkin faizi ya da ölçülmüş TL ve USD faizi), kur değerlemesi ayrı (kur_carpani 1).
    # r alanı yalnız ortuk() içindir (faizsiz kredi, tur 9'da 0).
    S = {
        # r 1,8: IMF DSA 2031-2034 "reel faiz ve göreli enflasyon" katkısı (0,5/0,4/0,4/0,5 GSYİH) / önceki yıl borç
        # (26,2/26,1/25,9/25,8) x 1,035; kur değerlemesi bu katkının içinde, bu yüzden tur 9'da ayrı kur terimi kapalı.
        "imf_baz_r_imf": {"g": uzat(g_baz, 3.5), "p": uzat(p_baz, 13.1), "r": 1.8, "kur_carpani": 1.0},
        # Tarihsel: TL ve döviz borcu ayrı ölçüldü (scripts/d48_doviz_faiz.py, 2007-2015 medyanları):
        # TL iç borç reel 3,65 (GSYİH deflatörüyle), döviz borcu reel 3,24 (USD, ABD TÜFE). Sabit reel kurda döviz borcunun
        # TL maliyeti (1+r_usd)(1+p)-1 olur; ağırlıklı r = pay x 3,24 + (1-pay) x 3,65, kur terimi ayrıca eklenmez.
        "imf_baz_r_tarihsel": {"g": uzat(g_baz, 3.5), "p": uzat(p_baz, 13.1), "r": R_AGIRLIKLI, "kur_carpani": 1.0},
        "imf_politika": {"g": uzat(g_pol, 3.5), "p": uzat(p_pol, 5.0), "r": R_AGIRLIKLI, "kur_carpani": 1.0},
    }
    for ad, sc in S.items():
        sc["i_yol"] = faiz_yolu(sc, ad != "imf_baz_r_imf")   # D48: bütçe faizi; kur değerlemesi kur_carpani ile ayrı
    return S


def main(tur, run):
    if os.path.exists(run):
        sys.exit(f"DUR: {run} zaten var")
    P, imf = T1.panel_2025(), T1.imf_tahmin()
    Y = P["gsyih_cari"]
    pct = lambda x: 100 * x / Y
    S = T1.senaryolar(imf) if tur != 9 else senaryolar_kaynakli()
    T1.senaryo_etiketleri()
    if tur == 9:
        T3.PERSONEL_AZALMA = (0.0, 0.0)
        T3.KESINTI.update({"bina": (0.28, 0.28), "temsil": (0.0, 0.0)})   # D48: bina = İngiltere kamu binası alanı 2010-2018 yüzde 28 azaldı (Cabinet Office, dolaylı)
        T38.FON_SOK["getiri"] = -14.11
        # Kur terimi: IMF borç maliyeti (1,8) göreli enflasyonu (kur değerlemesi) içerir, bu senaryoda kur_carpani 0.
        # Tarihsel senaryolarda TL ve döviz faizi ayrı ölçülüp ağırlıklandı (R_AGIRLIKLI), kur terimi onlarda da 0.
        T7.KREDI_STOK = (0.0, 0.0)   # D39 faizsiz kredi stoku: kaynak yok (D48), yazar kararına
    d0, fdd0, fg0, i0 = pct(P["my_borc_toplam"]), pct(P["my_faiz_disi_denge"]), pct(P["my_gider_faiz_haric"]), P["my_ortuk_faiz"] / 100
    tas = T7.T5_tasarruf()
    if tur == 9:
        tas = (tas[0], tas[0])  # üst bant kaynaksız kalemler içeriyor (ulaştırma yatırımı ve Ar-Ge yüzde 100, akaryakıtın tamamı)
    t5 = json.load(open(os.path.join(T7.TUR5, "ozet.json"), encoding="utf-8"))
    ta = t5["otv_bilesen"]["otv_tutun"] + t5["otv_bilesen"]["otv_alkol"]
    kf = [k / sum(t5["otv_bilesen"].values()) for k in t5["kdv_on_otv_gsyih_alt_ust"]]
    gvk = sorted(float(r["kayip_gsyih"]) for r in csv.DictReader(open(os.path.join(T38.TUR7, "gv_kayip.csv"), encoding="utf-8"))
                 if r["medyan_kat"] == "1.3" and r["istisna"] == "istisna_var" and r["tarife"] == "T2_orta")
    b5 = {}
    for r in csv.DictReader(open(os.path.join(T7.TUR5, "bloklar.csv"), encoding="utf-8")):
        b5.setdefault(r["kayip_bandi"], []).append((r["blok"], float(r["gsyih_yuzde"]), int(r["en_erken_yil_no"])))
    if tur == 9:
        b5, kf, gvk = tur9_ayar(b5, t5, Y)
    t7a = float([r for r in csv.DictReader(open(os.path.join(T38RUN, "t7_iletisim.csv"), encoding="utf-8"))][0]["maliyet_gsyih"])
    kd = [float(r["ek_gelir_yil7_gsyih"]) for r in csv.DictReader(open(os.path.join(T38RUN, "t6_kayitdisi.csv"), encoding="utf-8"))]
    t8 = list(csv.DictReader(open(os.path.join(T38RUN, "t8_egitim.csv"), encoding="utf-8")))[0]
    egitim0, merkez0 = float(t8["egitim_2025_gsyih"]), float(t8["merkezi_harcama_gsyih"])
    satis_gsyih = float(json.load(open(os.path.join(T38.TUR7, "ozet.json"), encoding="utf-8"))["ciro"]["satis_2025_tahmin_milyon_tl"]) / Y * 100
    kv_oran = float(json.load(open(os.path.join(T38.TUR7, "ozet.json"), encoding="utf-8"))["ciro"]["gerekli_ciro_orani_yuzde"])

    def ortuk(s, y):
        w = min(1.0, (y - T1.BAZ) / (T1.ORTUK_HEDEF_YIL - T1.BAZ))
        return (1 - w) * i0 + w * ((1 + s["r"] / 100) * (1 + s["p"][y] / 100) - 1)

    sonuc, deg = [], []
    kural = "R2" if tur == 1 else "R4"
    oranlar = (1.5, 2.0, 2.5, 3.0, 3.5) if tur == 3 else ((2.5, 3.0) if tur in (4, 5, 6, 7) else ((2.5, 3.0, 3.5) if tur == 8 else ((2.5, 3.0, 3.5, 4.0, 4.5, 5.0) if tur == 9 else (None,))))
    DIYANET, DIS_YARDIM = 0.180, 0.02
    DIY_YIL = 5 if tur == 6 else 10
    YUMLAR = (0.5, 0.6) if tur in (6, 7) else (0.5,)
    DIY_YIL = 5 if tur in (6, 7, 8, 9) else DIY_YIL
    BANKA = 0.024 if tur in (7, 8) else 0.0
    TARIM = 0.0  # D47: tarım artık d35_fonksiyonel_esleme.csv'de A (alan 1); kesinti adayı değil, ayrıca düşülmez
    DIS_EK = pct(T4.fkod_2025()["1.2.0"][1]) if tur == 9 else 0.0   # D44: mevcut dış ekonomik yardım ödeneği korunur (HMB Fkod 1.2.0)
    if tur == 9:
        DIS_YARDIM = 0.0
        BANKA_SATIS = BANKA_SATIS_GSYIH
        AILE = float(os.environ.get("LR_AILE", 2.35 - 0.5))  # OECD PF1.1 2021 ortalaması eksi Türkiye (basın aktarımı); varyant 0
    pay = lambda y, n: min(1.0, (y - T1.BAZ) / n)
    for sn, s in S.items():
        for (ki, kb), yum in [(k, y_) for k in enumerate(("alt", "ust")) for y_ in YUMLAR]:
            bl = [(b, (lambda y, t=t: t), st) for b, t, st in b5[kb][:4]] + [("4b GV T2", (lambda y, t=gvk[ki]: t), 2)] + \
                 [(b, (lambda y, t=t: t), st) for b, t, st in b5[kb][4:6]] + \
                 [("7 tütün+alkol", (lambda y, t=ta * yum * (1 + kf[ki]) + ta * (1 - yum) * kf[ki]: t), 5), ("T7a iletişim kotası vergisiz", (lambda y: t7a), 1)]
            L = sum(f(2050) for _, f, _ in bl)
            for ci, cb in enumerate(("alt", "ust")):
                A = tas[ci] if tur < 5 else (lambda y, a=tas[ci]: a(y) + DIYANET * (pay(y, DIY_YIL) - pay(y, T3.ADAY_YIL)) - (TARIM + DIS_EK) * pay(y, T3.ADAY_YIL))
                on = [("faizsiz kredi", lambda y, s=s: T7.KREDI_STOK[ki] * min(1.0, (y - T1.BAZ) / T7.KREDI_YIL) * ortuk(s, y)),
                      ("bırakma fonu %10", (lambda y, t=ta * (1 - yum) * (BIRAKMA_PAYI if tur == 9 else 0.1): t)),
                      ("T8b eğitim serbest kaynağın %40'ı", lambda y, A=A: 0.4 * A(y))]
                if tur in (4, 5, 6, 7, 8):
                    on = on[:2] + [("D41 aile paketi %1", lambda y: 1.0 * min(1.0, (y - T1.BAZ) / 3)), ("D41 gönüllülük kredisi", lambda y: 0.05)] + on[2:] + ([("D44 dış yardım", lambda y: DIS_YARDIM)] if tur >= 5 else [])
                if tur == 9:
                    on = on[:2] + [("D41 aile paketi OECD farkı", lambda y: AILE * pay(y, T3.ADAY_YIL))] + on[2:]
                for (g_ad, g_f), oran_s in [(g, o) for g in ((("T6 yok", lambda y: 0.0),) if tur == 9 else (("T6 yok", lambda y: 0.0), ("T6 alt uç", lambda y, h=min(kd): h * min(1.0, (y - T1.BAZ) / T38.KD_YIL)))) for o in oranlar]:
                    if tur in (3, 4, 5, 6, 7, 8, 9):
                        ciro_ek, ciro_oran = (lambda y, o=oran_s: (o - kv_oran) / 100 * satis_gsyih), oran_s
                    elif tur == 1:
                        ciro_ek, ciro_oran = (lambda y: 0.0), kv_oran
                    else:
                        ciro_ek = lambda y, L=L: sum(f(y) for _, f, st in bl if y - T1.BAZ >= st)
                        ciro_oran = kv_oran + L / satis_gsyih * 100
                    if tur == 9:
                        gel = lambda y, a=g_f, b=ciro_ek: a(y) + b(y) + 0.03 * BANKA_SATIS * pay(y, T3.ADAY_YIL)
                    else:
                        gel = lambda y, a=g_f, b=ciro_ek: a(y) + b(y) + BANKA * min(1.0, (y - T1.BAZ) / 5)
                    yl, kes_y, bitis, acik = T38.kos(s, A, bl, on, gel, d0, fdd0, fg0, i0)
                    fon_tr, asinma = fon_yolu(kural, 3.0, (BANKA_SATIS / T3.ADAY_YIL) if tur == 9 else 0.5, True, T3.ADAY_YIL if tur == 9 else 25)
                    for uf, yy in T1.UFUK.items():
                        x = yl[yy]
                        eg = egitim0 + kes_y[yy]["T8b eğitim serbest kaynağın %40'ı"][0]
                        gider_top = merkez0 - A(yy) + sum(k for k, _, t in kes_y[yy].values() if t == "harcama") + x["faiz_gsyih"] - x["faiz_gsyih"] + x["faiz_gsyih"]
                        sonuc.append({"ilk_uyum_faiz_gider_5": T38.ilk_uyum(yl, "faiz_gider_payi"), "tur": tur, "ta_yumusatma": yum, "senaryo": sn, "ufuk": uf, "kayip_bandi": kb, "tasarruf_bandi": cb, "T6": g_ad, "ciro_orani": round(ciro_oran, 2),
                                      "borc_gsyih": round(x["borc_gsyih"], 2), "faiz_gider": round(x["faiz_gider_payi"], 2), "faiz_gelir": round(x["faiz_gelir_payi"], 2),
                                      "kalan_vergi_gsyih": acik[yy], "tam_kalkis": bitis or "kalkmaz", "egitim_gsyih": round(eg, 2),
                                      "egitim_merkezi_payi": round(100 * eg / gider_top, 1), "enflasyon": round(s["p"][yy], 2), "fon_aktarim_gsyih": round(fon_tr[yy], 3)})
                        deg.append({"tur": tur, "senaryo": sn, "ufuk": uf, "kayip_bandi": kb, "tasarruf_bandi": cb, "T6": g_ad,
                                    "1_paylar_toplami_100": "GECTI (öncelikler kestikçe-indir içinde, eğitim payı %{:.1f})".format(100 * eg / gider_top),
                                    "2_fon_reel_anapara": "GECTI" if asinma == 0 else f"KIRILDI ({asinma} yıl, şok yılı 10)",
                                    "3_faiz_gider_5": "GECTI" if x["faiz_gider_payi"] <= 5 else "KIRILDI",
                                    "4_enflasyon_tcmb5": "GECTI" if s["p"][yy] <= 5 else "KIRILDI (girdi)",   # D49: doktrin bandı 2-4 yerine TCMB orta vadeli hedefi yüzde 5 (TCMB 2026 Para Politikası)
                                    "5_en_alt_yuzde10": "vekil GECTI (GV alt dilim düşer, temel KDV 0, iletişim kotası vergisiz); ciro vergisinin fiyata yansıması ölçülmedi",
                                    "6_yerel_merkez": "N/A (yerel bütçe modelde yok)"})
    os.makedirs(run)
    for ad, rows in (("results.csv", sonuc), ("degismezler.csv", deg)):
        with open(os.path.join(run, ad), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    with open(os.path.join(run, "varsayimlar.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["ad", "deger", "tur", "kaynak", "etiket"], extrasaction="ignore")
        w.writeheader()
        w.writerows([{k: str(v) for k, v in x.items()} for x in T1.VARSAYIM] +
                    [{"ad": "fon", "deger": "reel getiri 3, giriş 0,5 GSYİH %, 10. yıl -20 şok", "tur": "varsayım (giriş, şok); 3 kaynaklı", "kaynak": "T3T8 tur 1"},
                     {"ad": "ciro tabanı", "deger": f"satış/GSYİH {satis_gsyih:.1f}, davranışsız", "tur": "tahmin", "kaynak": "T5 tur 7"}] +
                    (TUR9_VARSAYIM if tur == 9 else []))
    if tur == 3:
        for r in sonuc:
            if r["T6"] == "T6 yok" and r["ufuk"] == "25" and r["senaryo"] in ("baz", "kotumser") and (r["kayip_bandi"], r["tasarruf_bandi"]) in (("ust", "alt"), ("alt", "ust")):
                print(r["senaryo"], r["kayip_bandi"], r["tasarruf_bandi"], r["ciro_orani"], r["ilk_uyum_faiz_gider_5"], r["borc_gsyih"], r["tam_kalkis"])
        return
    for r in sonuc:
        if r["T6"] == "T6 yok" and ((r["kayip_bandi"], r["tasarruf_bandi"]) in (("ust", "alt"), ("alt", "ust"))) and r["ufuk"] != "15":
            print(r["ilk_uyum_faiz_gider_5"], r["ta_yumusatma"], r["senaryo"], r["ufuk"], r["kayip_bandi"], r["tasarruf_bandi"], r["ciro_orani"], r["borc_gsyih"], r["faiz_gider"], r["kalan_vergi_gsyih"], r["tam_kalkis"], r["egitim_gsyih"], r["egitim_merkezi_payi"])


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("1", "2", "3", "4", "5", "6", "7", "8", "9"):
        sys.exit("kullanım: nihai_tur.py <1|2|3|4> <run_klasoru>")
    main(int(sys.argv[1]), sys.argv[2])
