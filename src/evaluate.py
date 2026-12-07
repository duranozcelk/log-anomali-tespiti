# evaluate.py  —  ADIM 4: Başarı ölçümü
#
# Sistemin kararlarını cevap anahtarıyla (etiketler.csv) karşılaştırır.
#   - 3 yapılandırma:  yalnızca kural  /  yalnızca model  /  hibrit (ikisi birlikte)
#   - 6 ayar denemesi: pencere (1, 5 dk) x contamination (%0,5, %1, %2)
#   - Her biri için TP, FP, FN, TN, Precision, Recall, F1 ve yanlış alarm oranı
#
# Girdi : data/oznitelikler_1dk.csv, data/oznitelikler_5dk.csv  (features.py)
#         reports/kural_eslesme_raporu.csv                      (rules.py)
#         data/etiketler.csv                                    (cevap anahtarı)
# Çıktı : reports/sonuc_tablosu.csv
#         reports/yapilandirma_karsilastirmasi.png
# Çalıştırma (proje klasöründeyken): python src/evaluate.py

import pandas as pd
import matplotlib.pyplot as plt
from sklearn.ensemble import IsolationForest

OZNITELIKLER = ["istek_sayisi", "hata_orani", "saniyede_farkli_url",
                "giris_denemesi", "toplam_mb", "gece_orani"]

# Projenin başarı hedefi: F1 en az 0,80 ve yanlış alarm oranı en fazla %2
HEDEF_F1 = 0.80
HEDEF_FP = 0.02

# Cevap anahtarı: gerçekten saldırgan olan IP'ler
saldirgan_ipler = set(pd.read_csv("data/etiketler.csv")["ip"])

# Kural filtresinin "Saldırı" dediği IP'ler (rules.py'nin çıktısı)
kural_ipleri = set(pd.read_csv("reports/kural_eslesme_raporu.csv")["ip"])

sonuclar = []

for dakika in [1, 5]:
    tablo = pd.read_csv(f"data/oznitelikler_{dakika}dk.csv")
    tum_ipler = set(tablo["ip"])

    for contamination in [0.005, 0.01, 0.02]:
        # Modeli detector.py'deki ile aynı ayarlarla çalıştır
        model = IsolationForest(n_estimators=100, contamination=contamination, random_state=42)
        model.fit(tablo[OZNITELIKLER])
        anomali_mi = model.predict(tablo[OZNITELIKLER]) == -1
        # En az bir penceresi anomali bulunan IP'ler
        model_ipleri = set(tablo[anomali_mi]["ip"])

        # Her yapılandırmanın "saldırgan" dediği IP'ler
        yapilandirmalar = {
            "Yalnızca kural": kural_ipleri,
            "Yalnızca model": model_ipleri,
            "Hibrit":         kural_ipleri | model_ipleri,    # | = iki kümenin birleşimi
        }

        for ad, alarm_ipleri in yapilandirmalar.items():
            # Karmaşıklık matrisi (küme işlemleriyle):
            #   TP: saldırgana saldırgan dedi     FN: saldırganı kaçırdı
            #   FP: masuma saldırgan dedi         TN: masuma normal dedi
            tp = len(alarm_ipleri & saldirgan_ipler)    # & = iki kümede de olanlar
            fp = len(alarm_ipleri - saldirgan_ipler)    # - = birinde olup diğerinde olmayanlar
            fn = len(saldirgan_ipler - alarm_ipleri)
            tn = len(tum_ipler) - tp - fp - fn

            if tp + fp > 0:
                precision = tp / (tp + fp)      # alarmların yüzde kaçı gerçek saldırı
            else:
                precision = 0
            recall = tp / (tp + fn)             # saldırganların yüzde kaçı yakalandı
            if precision + recall > 0:
                f1 = 2 * precision * recall / (precision + recall)
            else:
                f1 = 0
            fp_orani = fp / (fp + tn)           # masumların yüzde kaçına yanlış alarm verildi

            if f1 >= HEDEF_F1 and fp_orani <= HEDEF_FP:
                hedef = "Evet"
            else:
                hedef = "Hayır"

            sonuclar.append({
                "pencere_dk":      dakika,
                "contamination":   contamination,
                "yapilandirma":    ad,
                "TP": tp, "FP": fp, "FN": fn, "TN": tn,
                "precision":       round(precision, 3),
                "recall":          round(recall, 3),
                "f1":              round(f1, 3),
                "fp_orani":        round(fp_orani, 4),
                "hedef_saglandi":  hedef,
                "yanlis_alarmlar": " ".join(sorted(alarm_ipleri - saldirgan_ipler)),
                "kacirilanlar":    " ".join(sorted(saldirgan_ipler - alarm_ipleri)),
            })

tablo = pd.DataFrame(sonuclar)
tablo.to_csv("reports/sonuc_tablosu.csv", index=False, encoding="utf-8-sig")

# --- Ekrana yaz ---
sutunlar = ["yapilandirma", "TP", "FP", "FN", "TN", "precision", "recall", "f1", "fp_orani", "hedef_saglandi"]

varsayilan = tablo[(tablo["pencere_dk"] == 1) & (tablo["contamination"] == 0.01)]
print("ANA SONUÇ  (1 dk pencere, contamination 0.01)")
print(varsayilan[sutunlar].to_string(index=False))
print()
print("BÜTÜN DENEYLER")
print(tablo[["pencere_dk", "contamination"] + sutunlar].to_string(index=False))
print()
print("HİBRİT SİSTEMİN HATALARI")
for _, satir in tablo[tablo["yapilandirma"] == "Hibrit"].iterrows():
    print(f"  {satir['pencere_dk']} dk, contamination {satir['contamination']}: "
          f"yanlış alarm: {satir['yanlis_alarmlar'] or '-'}   kaçırılan: {satir['kacirilanlar'] or '-'}")

# --- Grafik: varsayılan ayarda 3 yapılandırmanın Precision, Recall, F1 değerleri ---
grafik_verisi = varsayilan.set_index("yapilandirma")[["precision", "recall", "f1"]]
eksen = grafik_verisi.plot.bar(figsize=(8, 5), rot=0)
eksen.axhline(HEDEF_F1, color="gray", linestyle="--", label="Hedef F1 = 0.80")
eksen.set_ylim(0, 1.1)
eksen.set_xlabel("")
eksen.set_title("Üç yapılandırmanın karşılaştırması (1 dk pencere, contamination %1)")
eksen.legend()
plt.tight_layout()
plt.savefig("reports/yapilandirma_karsilastirmasi.png", dpi=150)

print()
print("Kaydedildi: reports/sonuc_tablosu.csv, reports/yapilandirma_karsilastirmasi.png")
