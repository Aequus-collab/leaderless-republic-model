"""M2 hane etkisi, kaynaklı yansıma katsayılarıyla (D56). Girdi: m2_hane_etkisi.py çıktısı (rahatlama_kdv_yuzde kolonlu).
Kaynaklar: docs/kaynak/ciro_vergisi_yansima.md. Yalnız tüketim kanalı; KV'nin ücret kanalı eklenmez (aynı vergide
tüketici payının üstüne yığılamaz). Ciro yansıması doğrudan ölçülmedi: eksen olarak taranır, başa baş değeri yazılır.
net = (p_kdv*rah_kdv + p_diger*rah_diger) - [p_c*ek + (p_c - s_kv)*kv]   (hane tüketiminin yüzdesi)."""
import csv, json, os, sys

KALDIRMA = {"ust_tam": (1.00, 1.00),        # Benedek vd. 2015 standart oran ~%100; Marion-Muehlegger 2011 akaryakıt ~%100
            "alt_asimetrik": (0.30, 0.13)}   # Benedek vd. indirimli oran ~%30 (KDV); Benzarti vd. 2020 AB indirimleri %13 (ikincil)
S_KV = 0.41                                  # Baker-Sun-Yannelis 2019: KV yükünün ~%41'i tüketicide; Dedola vd. 2022 ~%40
P_CIRO = (0.40, 0.70, 1.00)                  # 0,40 KV fiyat yansıması (en yakın alt kanıt); 1,00 Smart-Bird 2009 / satış vergisi

def main(giris, cikis):
    oz = json.load(open(os.path.join(giris, "ozet.json"), encoding="utf-8"))
    kv = oz["kv_esdeger_ciro"] * oz["satis_gsyih_2025"] / 100
    out = []
    for r in csv.DictReader(open(os.path.join(giris, "dilim_etkisi.csv"), encoding="utf-8")):
        rah, rk, ek = float(r["rahatlama_tuketim_yuzde"]), float(r["rahatlama_kdv_yuzde"]), float(r["ciro_yuk_tam_yansima_yuzde"])
        for ad, (pk, pd) in KALDIRMA.items():
            rel = pk * rk + pd * (rah - rk)
            satir = {"senaryo": r["senaryo"], "kayip_bandi": r["kayip_bandi"], "ufuk": r["ufuk"], "dilim": r["dilim"], "kaldirma": ad, "rahatlama": round(rel, 2)}
            for pc in P_CIRO:
                satir[f"net_pc{pc:.2f}"] = round(rel - (pc * ek + (pc - S_KV) * kv), 2)
            satir["basabas_ciro_yansimasi"] = round((rel + S_KV * kv) / (ek + kv), 2)
            out.append(satir)
    os.makedirs(cikis, exist_ok=True)
    with open(os.path.join(cikis, "dilim_net_kaynakli.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
    oz2 = {"kv_gelir_gsyih": round(kv, 3), "s_kv": S_KV, "kaldirma": KALDIRMA, "p_ciro": P_CIRO}
    for ad in KALDIRMA:
        a = [o for o in out if o["dilim"] == "1" and o["kaldirma"] == ad]
        oz2[ad] = {"en_alt_basabas_min": min(o["basabas_ciro_yansimasi"] for o in a), "en_alt_basabas_max": max(o["basabas_ciro_yansimasi"] for o in a)}
        for pc in P_CIRO:
            n = [o[f"net_pc{pc:.2f}"] for o in a]
            oz2[ad][f"pc{pc:.2f}"] = {"net_min": min(n), "net_max": max(n), "kaybeden": sum(x < 0 for x in n), "satir": len(n)}
    json.dump(oz2, open(os.path.join(cikis, "ozet.json"), "w"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in oz2.items() if k in KALDIRMA}, ensure_ascii=False))

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
