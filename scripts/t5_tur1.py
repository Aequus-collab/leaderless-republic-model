"""T5 ilk tur: dolaylı vergi (a) dar / (b) geniş, 3 senaryo x 3 ufuk, M1 (kabul edildi, D33) borç dinamiği üzerinde.

Kullanım (depo kökünden): python3 scripts/t5_tur1.py <run_klasoru>

Kapsam ve etiketler: her girdi "resmi", "tahmin" ya da "varsayım" etiketiyle varsayimlar.csv'ye yazılır.
Sektör: merkezi yönetim (my_*), M1 ile aynı. Baz yıl 2025. Sonuçlar % GSYİH.
Model (oranlar, her yıl), M1 stok-akış kimliğiyle aynı yapı (faiz ve değerleme ayrı):
  n = (1 + g) x (1 + p)                                       nominal büyüme çarpanı
  faiz(t) = i_ortuk(t) x d(t-1) / n                           (M1 örtük faiz tanımı: faiz / önceki yıl stok)
  kur(t)  = doviz_payi x d(t-1) / n x ((1 + p) / (1 + p_abd) - 1)   (reel kur sabit varsayımı)
  d(t) = d(t-1) / n + faiz(t) + kur(t) - fdd(t) + sfa
  fdd(t) = fdd_2025 - kayip x faz(t)                          (ikamesiz; ikame gereği = kayip x faz)
  gider(t) = faiz dışı gider_2025 + faiz(t)
  i_ortuk: 2025 gerçekleşmesinden (resmi) 2035'te (1 + r)(1 + p) - 1 düzeyine doğrusal (varsayım).
Endeksli senetlerin biriken enflasyon farkı stokta görünmez (M1 tur 6); vadede faiz olarak ödenir. Bu yükümlülük ayrıca
izlenmedi (N/A); faiz yolu örtük faizle sınırlıdır.
Dağılım: dilim_payi_kalem_icinde (her kalem harcamasının dilimlere dağılımı) ile kaldırılan verginin dilim payı;
düzey (% tüketim) HBA eksik beyanı yüzünden verilmez.
"""
import csv
import json
import os
import sys

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(KOK, "data")
GELIR = os.path.join(D, "processed", "hmb", "hmb_muhasebat_20261218", "my_2006_2025_gelirler_detay2__01.csv")
PANEL = os.path.join(D, "processed", "m1_panel_TUR.csv")
M2 = os.path.join(D, "processed", "m2_haneler_TUR.csv")
IMF = os.path.join(D, "raw", "imf_weo_sdmx_TUR_20261218.csv")

BAZ = 2025
UFUK = {"7": 2032, "15": 2040, "25": 2050}
FAZ_YIL = 7  # doktrin: dolaylı vergi dönüşümü Yıl 7'de tamam (XLS 3. sayfa); doğrusal geçiş, varsayım

VARSAYIM = []


def etiket(ad, deger, tur, kaynak):
    if isinstance(kaynak, str):
        kaynak = kaynak.replace(KOK + os.sep, "")   # kayda mutlak yol yazılmaz
    VARSAYIM.append({"ad": ad, "deger": deger, "etiket": tur, "kaynak": kaynak})
    return deger


# 1. RESMİ GİRDİLER

def gelir_kalemleri():
    """HMB Muhasebat Detay2, 2025 sütunu, milyon TL. Satır adı tam eşleşmeli; bulunamazsa durur."""
    R = list(csv.reader(open(GELIR, encoding="utf-8")))
    if R[3][-1].strip() != "2025":
        sys.exit("DUR: gelir dosyasının son sütunu 2025 değil")
    ad = {
        "kdv_dahilde": "a) Dahilde Alınan Katma Değer Vergisi",
        "otv_petrol": "Petrol ve Doğalgaz Ürünleri (I)",
        "otv_motorlu": "Motorlu Taşıtlar (II)",
        "otv_alkol": "Alkollü İçkiler (III-a)",
        "otv_tutun": "Tütün Mamülleri (III-b)",
        "otv_kola": "Kolalı Gazozlar (III-c)",
        "otv_dayanikli": "Dayanıklı Tüketim ve Diğer Mallar (IV)",
        "otv_toplam": "b) Özel Tüketim Vergisi",
        "bsmv": "c) Banka ve Sigorta Muameleleri Vergisi",
        "sans": "d) Şans Oyunları Vergisi",
        "oiv": "e) Özel İletişim Vergisi",
        "dijital": "f) Dijital Hizmet Vergisi",
        "konaklama": "g) Konaklama Vergisi",
        "dahilde_diger": "h) Dahilde Alınan Diğer Mal ve Hizmet Vergileri",
        "gumruk": "a) Gümrük Vergileri",
        "kdv_ithalde": "b) İthalde Alınan Katma Değer Vergisi",
        "dis_ticaret_diger": "c) Diğer Dış Ticaret Gelirleri",
        "dahilde_toplam": "3. Dahilde Alınan Mal ve Hizmet Vergileri",
        "dis_ticaret_toplam": "4. Uluslararası Ticaret ve Muamelelerden Alınan Vergiler",
    }
    out = {}
    for k, a in ad.items():
        bul = [r for r in R if r[0].strip() == a]
        if len(bul) != 1:
            sys.exit(f"DUR: '{a}' satırı {len(bul)} kez bulundu")
        out[k] = float(bul[0][-1]) / 1000
    parca_d = sum(out[k] for k in ["kdv_dahilde", "otv_toplam", "bsmv", "sans", "oiv", "dijital", "konaklama", "dahilde_diger"])
    parca_t = sum(out[k] for k in ["gumruk", "kdv_ithalde", "dis_ticaret_diger"])
    otv = sum(out[k] for k in ["otv_petrol", "otv_motorlu", "otv_alkol", "otv_tutun", "otv_kola", "otv_dayanikli"])
    for ad_, a, b, tol in [("dahilde", parca_d, out["dahilde_toplam"], 1), ("dis ticaret", parca_t, out["dis_ticaret_toplam"], 1),
                           ("otv", otv, out["otv_toplam"], 1)]:
        if abs(a - b) > tol:
            sys.exit(f"DUR: {ad_} kalemleri toplamı {a} tablo toplamı {b} ile uyuşmuyor")
    return out


def panel_2025():
    p = {r["yil"]: r for r in csv.DictReader(open(PANEL, encoding="utf-8"))}[str(BAZ)]
    return {k: float(p[k]) for k in ["gsyih_cari", "my_borc_toplam", "my_gider_faiz", "my_gider_faiz_haric", "my_faiz_disi_denge",
                                     "my_gelir_toplam", "my_gider_toplam", "kur_tl_usd", "my_ortuk_faiz"]}


def imf_tahmin():
    out = {}
    for r in csv.DictReader(open(IMF, encoding="utf-8")):
        if r["kod"] in ("NGDP_RPCH", "PCPIPCH") and int(r["yil"]) > BAZ:
            out.setdefault(r["kod"], {})[int(r["yil"])] = float(r["deger"])
    return out


def haneler_2025():
    """kalem payı (dilim içinde, %) ve Türkiye toplam tüketim (TL/ay), 13 COICOP 2018 grubu, sırasıyla."""
    pay, top = {}, []
    for r in csv.DictReader(open(M2, encoding="utf-8")):
        if r["yil"] != str(BAZ) or r["kapsam"] != "Turkiye":
            continue
        if r["tablo"] == "kalem_payi_dilim_icinde" and r["kalem"] != "Toplam tüketim harcaması":
            pay.setdefault(r["kalem"], {})[r["dilim"]] = float(r["deger"])
        if r["tablo"] == "toplam_tuketim_tl_ay":
            top.append((r["kalem"], float(r["deger"])))
    kalemler = list(pay)
    if len(kalemler) != 13 or len(top) != 13:
        sys.exit(f"DUR: 13 grup beklenirken {len(kalemler)} kalem payı, {len(top)} toplam tüketim")
    for d in ["1", "2", "3", "4", "5"]:
        s = sum(pay[k][d] for k in kalemler)
        if abs(s - 100) > 0.1:
            sys.exit(f"DUR: dilim {d} kalem payları toplamı {s}")
    return kalemler, pay, top


# 2. ETKİN VERGİ ORANLARI (KALEM BAZINDA, VERGİ DAHİL FİYAT ÜZERİNDEN)

# KDV kanuni oranları %1, %10, %20 (resmi; KDV Kanunu md. 28, Cumhurbaşkanı Kararı 2023). COICOP grubu düzeyinde hangi
# oranın uygulandığı grubun içeriğine bağlı; grup oranı VARSAYIM, alt ve üst sınırla.
KDV_BANT = [  # (alt, üst) yüzde; grup sırası COICOP 2018 01..13
    (1, 10), (20, 20), (10, 20), None, (10, 20), (1, 10), (10, 20), (20, 20), (10, 20), (0, 10), (10, 10), (0, 0), (10, 20)]
KONUT_HIZMET_PAYI = (20, 50)  # 04 içinde su, elektrik, gaz, yakıt payı (%); kira KDV dışı. Varsayım (alt kırılım elde yok)
KONUT_HIZMET_KDV = (10, 20)   # varsayım


def kdv_orani(i, uc):
    if i == 3:
        return KONUT_HIZMET_PAYI[uc] / 100 * KONUT_HIZMET_KDV[uc]
    return KDV_BANT[i][uc]


def etkin_oranlar(g, C):
    """C: grup başına yıllık hane tüketimi (milyon TL). Dönüş: oran[i][uc] = vergi / vergi dahil tüketim."""
    otv_grup = {1: g["otv_alkol"] + g["otv_tutun"], 0: g["otv_kola"], 6: g["otv_petrol"] + g["otv_motorlu"],
                4: g["otv_dayanikli"], 7: g["oiv"], 11: g["bsmv"], 8: g["sans"], 10: g["konaklama"]}
    out = []
    for i in range(13):
        sat = []
        for uc in (0, 1):
            t = kdv_orani(i, uc) / 100
            kdv = t / (1 + t)
            sat.append(kdv + otv_grup.get(i, 0) / C[i])
        out.append(sat)
    return out, otv_grup


# 3. SENARYOLAR

def senaryolar(imf):
    g_baz = {y: imf["NGDP_RPCH"].get(y, imf["NGDP_RPCH"][2031]) for y in range(BAZ + 1, 2051)}
    p_imf = imf["PCPIPCH"]

    def p_yol(hedef, hedef_yil):
        out = {}
        for y in range(BAZ + 1, 2051):
            if y <= 2031:
                out[y] = p_imf[y]
            elif y >= hedef_yil:
                out[y] = hedef
            else:
                out[y] = p_imf[2031] + (hedef - p_imf[2031]) * (y - 2031) / (hedef_yil - 2031)
        return out
    return {
        "kotumser": {"g": {y: v - 1.5 for y, v in g_baz.items()}, "p": p_yol(8.0, 2040), "r": 5.0},
        "baz": {"g": g_baz, "p": p_yol(3.0, 2035), "r": 3.0},
        "iyimser": {"g": {y: v + 1.0 for y, v in g_baz.items()}, "p": p_yol(3.0, 2033), "r": 2.0},
    }


def senaryo_etiketleri():
    etiket("büyüme baz 2026-2031", "IMF WEO NGDP_RPCH", "tahmin", "IMF WEO, data/raw/imf_weo_sdmx_TUR_20261218.csv")
    etiket("büyüme baz 2032-2050", "2031 IMF değeri (yüzde 4,01) sabit", "varsayım", "IMF ufku 2031'de bitiyor")
    etiket("büyüme kötümser", "baz eksi 1,5 puan", "varsayım", "")
    etiket("büyüme iyimser", "baz artı 1,0 puan", "varsayım", "")
    etiket("enflasyon 2026-2031", "IMF WEO PCPIPCH; GSYİH deflatörü = TÜFE", "tahmin", "IMF WEO; deflatör eşitliği varsayım")
    etiket("enflasyon baz", "2035'te yüzde 3'e doğrusal", "varsayım", "doktrin bandı yüzde 2-4 ortası")
    etiket("enflasyon kötümser", "2040'ta yüzde 8'e doğrusal", "varsayım", "")
    etiket("enflasyon iyimser", "2033'te yüzde 3'e doğrusal", "varsayım", "")
    etiket("borç reel etkin faizi r baz/kötümser/iyimser", "yüzde 3 / 5 / 2", "varsayım",
           "2015-2025 gerçekleşen reel etkin faiz yüksek enflasyon sürprizleri yüzünden negatif; projeksiyona taşınmadı")
    etiket("faiz dışı denge (temel)", "2025 değerinde sabit, % GSYİH", "varsayım", "HMB 2025 gerçekleşme (resmi) sabit tutuldu")
    etiket("faiz dışı gider", "2025 değerinde sabit, % GSYİH", "varsayım", "HMB 2025 (resmi)")
    etiket("stok-akış ayarı (sfa)", "0; duyarlılık -0,5 / +0,5 puan her yıl (yalnız baz)", "varsayım",
           "M1 tur 3: emanet, avans, kasa/banka 2019-2025 yılda -1,5 ile +2,1 puan")
    etiket("dolaylı vergi tabanı", "GSYİH ile aynı oranda büyür (esneklik 1)", "varsayım", "")
    etiket("geçiş takvimi", f"kayıp doğrusal, {FAZ_YIL}. yılda tam", "varsayım", "doktrin Yıl 7 (XLS 3. sayfa)")
    etiket("ikame (rant ve arazi vergisi)", "ikamesiz yol hesaplandı; tam ikamede yol temel ile aynıdır; gereken ikame % GSYİH olarak verildi", "varsayım", "arazi değeri N/A")


# 4. YOL

DOVIZ_PAYI = 0.5312  # resmi: HMB borç stoku döviz-faiz yapısı, Aralık 2025, döviz stok / toplam stok
P_ABD = 2.0          # varsayım: ABD enflasyonu, uzun dönem
ORTUK_HEDEF_YIL = 2035


def yol(s, d0, fdd0, fg0, i0, kayip, sfa=0.0):
    d, out = d0, {}
    for y in range(BAZ + 1, 2051):
        g, p, r = s["g"][y] / 100, s["p"][y] / 100, s["r"] / 100
        i_uzun = (1 + r) * (1 + p) - 1
        w = min(1.0, (y - BAZ) / (ORTUK_HEDEF_YIL - BAZ))
        i = (1 - w) * i0 + w * i_uzun
        n = (1 + g) * (1 + p)
        faiz = i * d / n
        kur = DOVIZ_PAYI * d / n * ((1 + p) / (1 + P_ABD / 100) - 1)
        faz = min(1.0, (y - BAZ) / FAZ_YIL)
        fdd = fdd0 - kayip * faz
        d = d / n + faiz + kur - fdd + sfa
        gider = fg0 + faiz
        out[y] = {"borc_gsyih": d, "faiz_gsyih": faiz, "faiz_gider_payi": 100 * faiz / gider, "fdd_gsyih": fdd,
                  "ortuk_faiz": 100 * i, "ikame_gerekli_gsyih": kayip * faz}
    return out


def main(run):
    if os.path.exists(run):
        sys.exit(f"DUR: {run} zaten var")
    g, P, imf = gelir_kalemleri(), panel_2025(), imf_tahmin()
    Y = P["gsyih_cari"]
    kalemler, pay, top = haneler_2025()
    C = [v * 12 / 1e6 for _, v in top]  # TL/ay -> milyon TL/yıl
    C_top = sum(C)
    etiket("hane tüketimi 2025", f"{C_top:,.0f} milyon TL/yıl (aylık x 12)", "resmi", "TÜİK HBA toplam tüketim, m2_haneler")
    oran, otv_grup = etkin_oranlar(g, C)
    senaryo_etiketleri()

    # Kayıplar (% GSYİH, 2025 tabanı)
    genis_kalemler = ["kdv_dahilde", "kdv_ithalde", "otv_toplam", "bsmv", "sans", "oiv", "dijital", "konaklama", "dahilde_diger",
                      "gumruk", "dis_ticaret_diger"]
    kayip_b = sum(g[k] for k in genis_kalemler)
    etiket("(b) geniş tanım kapsamı", " + ".join(genis_kalemler), "resmi", "HMB Muhasebat Detay2 2025; damga vergisi ve harçlar dışarıda (tüketim vergisi değil)")
    kayip_a = []
    for uc in (0, 1):
        kdv_ye = 0.0
        for i in (0, 7):  # gıda, bilgi ve iletişim
            t = kdv_orani(i, uc) / 100
            kdv_ye += C[i] * t / (1 + t)
        t = KONUT_HIZMET_KDV[uc] / 100
        kdv_ye += C[3] * KONUT_HIZMET_PAYI[uc] / 100 * t / (1 + t)
        kayip_a.append(kdv_ye + g["oiv"])
    etiket("(a) dar tanım kapsamı", "yaşam eşiği: gıda ve alkolsüz içecek, su ve enerji (konut grubunun hizmet payı), bilgi ve iletişim KDV'si + ÖİV; tek konut kirası KDV dışı",
           "varsayım", "TANIMLAR T5 (a); kalem eşlemesi COICOP 2'li düzey, kaba")
    kdv_hane = [sum(C[i] * (kdv_orani(i, uc) / 100) / (1 + kdv_orani(i, uc) / 100) for i in range(13)) for uc in (0, 1)]
    kdv_gercek = g["kdv_dahilde"] + g["kdv_ithalde"]
    # (a) tahsilata ölçekli: HBA tabanlı KDV hesabı gerçek tahsilattan küçük (HBA eksik beyanı + hane dışı KDV); ölçek varsayım
    kayip_a_olcekli = [(kayip_a[uc] - g["oiv"]) * kdv_gercek / kdv_hane[uc] + g["oiv"] for uc in (0, 1)]
    etiket("(a) tahsilata ölçekli", "yaşam eşiği KDV'si x (gerçek KDV tahsilatı / HBA tabanlı KDV hesabı)", "varsayım",
           "ölçeksiz değer alt sınırdır; ölçekli değer hane dışı KDV'yi de yaşam eşiğine yükleyebilir (üst sınıra yakın)")

    d0 = 100 * P["my_borc_toplam"] / Y
    fdd0 = 100 * P["my_faiz_disi_denge"] / Y
    fg0 = 100 * P["my_gider_faiz_haric"] / Y
    i0 = P["my_ortuk_faiz"] / 100
    etiket("örtük faiz 2025", f"yüzde {100 * i0:.2f}", "resmi", "M1 panel my_ortuk_faiz (HMB faiz / önceki yıl stok)")
    etiket("örtük faiz yolu", f"2025 değerinden {ORTUK_HEDEF_YIL}'te (1 + r)(1 + p) - 1 düzeyine doğrusal", "varsayım", "")
    etiket("döviz payı", f"{DOVIZ_PAYI}", "resmi", "HMB borç stoku döviz-faiz yapısı, Aralık 2025; projeksiyonda sabit (varsayım)")
    etiket("kur değerlemesi", f"reel kur sabit: TL, enflasyon farkı kadar değer kaybeder; ABD enflasyonu yüzde {P_ABD}", "varsayım", "")
    S = senaryolar(imf)
    # Kalibrasyon: 2026 baz yılı, HMB programı (Bakanlık açıklaması 17 Şub 2026: faiz/GSYİH 3,5, faiz/toplam harcama 14,5)
    k26 = yol(S["baz"], d0, fdd0, fg0, i0, 0.0)[2026]
    secenek = {"temel": [("", 0.0)], "a_dar": [("alt_hba", 100 * kayip_a[0] / Y), ("ust_hba", 100 * kayip_a[1] / Y),
                                              ("alt_olcekli", 100 * kayip_a_olcekli[0] / Y), ("ust_olcekli", 100 * kayip_a_olcekli[1] / Y)],
               "b_genis": [("", 100 * kayip_b / Y)]}
    satir = []
    for sn, s in S.items():
        for sec, kayiplar in secenek.items():
            for bant, kayip in kayiplar:
                for sfa in ((-0.5, 0.0, 0.5) if sn == "baz" else (0.0,)):
                    yl = yol(s, d0, fdd0, fg0, i0, kayip, sfa)
                    for uf, yy in UFUK.items():
                        x = yl[yy]
                        satir.append({"secenek": sec, "kayip_bandi": bant, "senaryo": sn, "sfa": sfa, "ufuk_yil": uf, "yil": yy,
                                      **{k: round(v, 3) for k, v in x.items()},
                                      "faiz_gider_5_kosullu": "GECTI" if x["faiz_gider_payi"] <= 5 else "KIRILDI"})
    os.makedirs(run)
    with open(os.path.join(run, "results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(satir[0]))
        w.writeheader()
        w.writerows(satir)

    # Dağılım: kaldırılan verginin dilim payı vs dilimin tüketim payı (dilim_payi_kalem_icinde)
    dp = {}
    for r in csv.DictReader(open(M2, encoding="utf-8")):
        if r["yil"] == str(BAZ) and r["kapsam"] == "Turkiye" and r["tablo"] == "dilim_payi_kalem_icinde":
            dp.setdefault(r["kalem"], {})[r["dilim"]] = float(r["deger"])
    for k in kalemler + ["Toplam tüketim harcaması"]:
        s_ = sum(dp[k][d_] for d_ in "12345")
        if abs(s_ - 100) > 0.1:
            sys.exit(f"DUR: {k} dilim payları toplamı {s_}")
    otv_grup_d = {i: v for i, v in otv_grup.items() if i != 11}  # BSMV dağıtılmadı (hane tüketim vergisi değil)
    dag = []
    for uc, ucad in ((0, "alt"), (1, "ust")):
        Ta, Tb = [0.0] * 13, [0.0] * 13
        for i in range(13):
            t = kdv_orani(i, uc) / 100
            kdv = C[i] * t / (1 + t)
            Tb[i] = kdv + otv_grup_d.get(i, 0)
            if i == 0:
                Ta[i] = kdv
            if i == 7:
                Ta[i] = kdv + g["oiv"]
            if i == 3:
                tt = KONUT_HIZMET_KDV[uc] / 100
                Ta[i] = C[i] * KONUT_HIZMET_PAYI[uc] / 100 * tt / (1 + tt)
        for dl in "12345":
            pa = sum(Ta[i] * dp[k][dl] for i, k in enumerate(kalemler)) / sum(Ta)
            pb = sum(Tb[i] * dp[k][dl] for i, k in enumerate(kalemler)) / sum(Tb)
            dag.append({"bant": ucad, "dilim": dl, "tuketim_payi": dp["Toplam tüketim harcaması"][dl],
                        "a_dar_vergi_indirimi_payi": round(pa, 2), "b_genis_vergi_indirimi_payi": round(pb, 2),
                        "duzey_yuzde_tuketim": "N/A"})
    with open(os.path.join(run, "dagilim.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(dag[0]))
        w.writeheader()
        w.writerows(dag)

    degismez = [
        {"degismez": "Bütçe payları toplamı <= %100", "durum": "modellenmedi", "not": "doktrin bütçe payları M1'de yok"},
        {"degismez": "Varlık fonu reel anaparası azalmıyor", "durum": "modellenmedi", "not": "fon M1'de yok (T3)"},
        {"degismez": "Faiz gideri <= giderin %5'i", "durum": "koşullu hesaplandı",
         "not": "results.csv faiz_gider_5_kosullu; örtük faiz yolu, enflasyon ve r varsayım; denklem D32 geriye dönük testinin dışında"},
        {"degismez": "Enflasyon %2-4 bandı", "durum": "girdi, sonuç değil", "not": "baz ve iyimser senaryoda varsayım olarak yüzde 3; model enflasyon üretmiyor"},
        {"degismez": "En alt %10 hane kaybetmiyor", "durum": "değerlendirilemedi",
         "not": "veri %20'lik dilimde; ikame vergisinin (rant ve arazi) yansıması yok; yalnız vergi indiriminin dilim payı var (dagilim.csv)"},
        {"degismez": "Yerel ve merkez bütçe görevlerini finanse ediyor", "durum": "modellenmedi", "not": "yerel bütçe M1'de yok"},
    ]
    with open(os.path.join(run, "degismezler.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["degismez", "durum", "not"])
        w.writeheader()
        w.writerows(degismez)
    etiket("dağılım: vergi yansıması", "dolaylı verginin tamamı tüketiciye yansır; ÖTV ve BSMV gruplara eşlendi (petrol ve motorlu taşıt -> ulaştırma, alkol ve tütün -> 02, kola -> gıda, dayanıklı -> mobilya, ÖİV -> iletişim, BSMV -> sigorta ve finans, şans -> eğlence, konaklama -> lokanta)",
           "varsayım", "gümrük, dijital hizmet ve ithalde KDV'nin hane dışı kısmı dağılıma girmedi")

    with open(os.path.join(run, "varsayimlar.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["ad", "deger", "etiket", "kaynak"])
        w.writeheader()
        w.writerows(VARSAYIM)
    girdi = {"tarih": "2026-12-19", "m1_durumu": "M1 kabul edildi (PLANNING D33, tur 6); muhasebe mutabakatı; dinamik borç hatası -1,24 ile +0,34 puan",
             "baz_yil": BAZ, "gsyih_2025_milyon_tl": Y, "kur_tl_usd_2025": P["kur_tl_usd"],
             "borc_gsyih_2025": d0, "faiz_disi_denge_gsyih_2025": fdd0, "faiz_disi_gider_gsyih_2025": fg0,
             "faiz_gider_payi_2025": 100 * P["my_gider_faiz"] / P["my_gider_toplam"],
             "kayip_b_milyon_tl": kayip_b, "kayip_b_gsyih": 100 * kayip_b / Y,
             "kayip_a_milyon_tl_alt_ust": kayip_a, "kayip_a_gsyih_alt_ust": [100 * k / Y for k in kayip_a],
             "kayip_a_olcekli_milyon_tl_alt_ust": kayip_a_olcekli, "kayip_a_olcekli_gsyih_alt_ust": [100 * k / Y for k in kayip_a_olcekli],
             "kalibrasyon_2026_baz": {"faiz_gsyih": k26["faiz_gsyih"], "faiz_gider_payi_faiz_disi_gider_sabit": k26["faiz_gider_payi"],
                                      "hmb_program_2026": "faiz/GSYİH 3,5; faiz/toplam harcama 14,5 (Bakanlık açıklaması 17 Şub 2026)"},
             "kdv_hane_hesap_milyon_tl_alt_ust": kdv_hane, "kdv_gercek_dahilde_ithalde_milyon_tl": kdv_gercek,
             "hane_tuketimi_milyon_tl": C_top, "hane_tuketimi_gsyih": 100 * C_top / Y,
             "gelir_kalemleri_2025_milyon_tl": g, "otv_grup_eslemesi": {kalemler[i]: v for i, v in otv_grup.items()},
             "betik": "scripts/t5_tur1.py"}
    json.dump(girdi, open(os.path.join(run, "inputs.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: girdi[k] for k in ["borc_gsyih_2025", "faiz_disi_denge_gsyih_2025", "faiz_gider_payi_2025", "kayip_b_gsyih",
                                            "kayip_a_gsyih_alt_ust", "kayip_a_olcekli_gsyih_alt_ust", "kalibrasyon_2026_baz", "kdv_hane_hesap_milyon_tl_alt_ust", "kdv_gercek_dahilde_ithalde_milyon_tl",
                                            "hane_tuketimi_gsyih"]}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
