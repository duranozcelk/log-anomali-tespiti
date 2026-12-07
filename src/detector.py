# detector.py  —  ADIM 3b: Isolation Forest + uyarı raporu
#
# 1) Isolation Forest modelini öznitelik tablosunda eğitir (etiket kullanmadan).
# 2) Kural sonucuyla birleştirip her IP'ye bir etiket verir:
#       IP bir kurala uyduysa         -> Saldırı
#       uymadı ama model şüphelendiyse -> Şüpheli
#       ikisi de değilse              -> Normal
#
# Girdi : data/oznitelikler_1dk.csv         (features.py'nin çıktısı)
#         reports/kural_eslesme_raporu.csv  (rules.py'nin çıktısı)
# Çıktı : reports/uyari_raporu.csv          (her IP için tek satır)
# Çalıştırma (proje klasöründeyken): python src/detector.py

import pandas as pd
from sklearn.ensemble import IsolationForest

# --- Ayarlar ---
PENCERE_DK    = 1      # 1 veya 5 dakikalık öznitelik tablosu
CONTAMINATION = 0.01   # pencerelerin yüzde kaçı anomali sayılsın (0.01 = %1)

OZNITELIKLER = ["istek_sayisi", "hata_orani", "saniyede_farkli_url",
                "giris_denemesi", "toplam_mb", "gece_orani"]

# --- 1) Girdileri oku ---
tablo = pd.read_csv(f"data/oznitelikler_{PENCERE_DK}dk.csv")   # her satır = bir IP'nin bir penceresi
kural_raporu = pd.read_csv("reports/kural_eslesme_raporu.csv")
kural_raporu = kural_raporu.set_index("ip")                      # kural_raporu.loc[ip] ile arayabilmek için

# --- 2) Modeli eğit ve her pencereyi skorla ---
# n_estimators=100: 100 ağaç.  random_state=42: her çalıştırmada aynı sonuç.
model = IsolationForest(n_estimators=100, contamination=CONTAMINATION, random_state=42)
model.fit(tablo[OZNITELIKLER])                     # etiket VERİLMEZ, sadece 6 sayı verilir

tablo["anomali_mi"]    = model.predict(tablo[OZNITELIKLER]) == -1    # predict: -1 = anomali, 1 = normal
tablo["anomali_skoru"] = -model.score_samples(tablo[OZNITELIKLER])   # 0-1 arası, 1'e yakın = şüpheli

print(f"Anomali bulunan pencere: {tablo['anomali_mi'].sum()} / {len(tablo)}")

# --- 3) Pencerelerden IP'lere geç ---
# Her IP'nin her sütundaki EN YÜKSEK değeri (gün içindeki en uç anı)
ip_tablosu = tablo.groupby("ip")[OZNITELIKLER + ["anomali_skoru"]].max()
# Her IP'nin kaç penceresi anomali bulundu
ip_tablosu["anomali_pencere"] = tablo.groupby("ip")["anomali_mi"].sum()

# "Neden" yazarken kullanılacak sınırlar: IP'lerin %99'u her öznitelikte bu değerin altında kalır.
# interpolation="higher": sınır, veride gerçekten görülmüş bir değer olsun.
sinirlar = ip_tablosu[OZNITELIKLER].quantile(0.99, interpolation="higher")

# --- 4) Her IP için etiket ve neden ---
satirlar = []
for ip, degerler in ip_tablosu.iterrows():
    kurala_uydu = ip in kural_raporu.index
    model_supheli = degerler["anomali_pencere"] > 0

    # Modelin nedeni: hangi öznitelikler IP'lerin %99'undan yüksek?
    uc_degerler = []
    for oznitelik in OZNITELIKLER:
        if degerler[oznitelik] > sinirlar[oznitelik]:
            uc_degerler.append(f"{oznitelik} {round(degerler[oznitelik], 2):g} "
                               f"(IP'lerin %99'u en fazla {round(sinirlar[oznitelik], 2):g})")
    if len(uc_degerler) > 0:
        model_nedeni = "; ".join(uc_degerler)
    else:
        model_nedeni = "özniteliklerin birleşimi olağan dışı"

    if kurala_uydu:
        kural = kural_raporu.loc[ip]
        etiket = "Saldırı"
        neden = f"{kural['saldiri_turu']} kuralı ({kural['eslesen_istek']} istek): {kural['kurallar']}"
        if model_supheli:
            neden = neden + " | Model: " + model_nedeni
    elif model_supheli:
        etiket = "Şüpheli"
        neden = model_nedeni
    else:
        etiket = "Normal"
        neden = "-"

    satirlar.append({
        "ip":              ip,
        "etiket":          etiket,
        "anomali_skoru":   round(degerler["anomali_skoru"], 3),
        "anomali_pencere": int(degerler["anomali_pencere"]),
        "neden":           neden,
    })

rapor = pd.DataFrame(satirlar)

# Sırala: önce Saldırı, sonra Şüpheli, sonra Normal; her grupta skor büyükten küçüğe
rapor = rapor.sort_values("anomali_skoru", ascending=False)
rapor = pd.concat([rapor[rapor["etiket"] == "Saldırı"],
                   rapor[rapor["etiket"] == "Şüpheli"],
                   rapor[rapor["etiket"] == "Normal"]])

rapor.to_csv("reports/uyari_raporu.csv", index=False, encoding="utf-8-sig")

# --- 5) Ekrana yaz ---
print()
print(rapor["etiket"].value_counts().to_string())
print()
print("Uyarı verilen IP'ler:")
for _, satir in rapor[rapor["etiket"] != "Normal"].iterrows():
    print(f"  {satir['ip']:16s} {satir['etiket']:8s} skor {satir['anomali_skoru']:.3f}")
    print(f"      Neden: {satir['neden']}")
print()
print("Kaydedildi: reports/uyari_raporu.csv")
