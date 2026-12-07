# oznitelik_grafikleri.py  —  HAFTA 4: Öznitelik grafikleri
#
# Normal ve saldırgan IP'lerin öznitelik değerlerini yan yana çizer:
# "hangi öznitelik hangi saldırıyı ele veriyor?" sorusuna görsel cevap.
# Etiketler burada SADECE grafiği renklendirmek için kullanılır; model etiket görmez.
#
# Girdi : data/oznitelikler_1dk.csv, data/oznitelikler_5dk.csv, data/etiketler.csv
# Çıktı : reports/oznitelik_dagilimi_1dk.png, reports/oznitelik_dagilimi_5dk.png
#         reports/oznitelik_ozeti_1dk.csv,    reports/oznitelik_ozeti_5dk.csv
# Çalıştırma (proje klasöründeyken): python tools/oznitelik_grafikleri.py

import pandas as pd
import matplotlib.pyplot as plt

OZNITELIKLER = ["istek_sayisi", "hata_orani", "saniyede_farkli_url",
                "giris_denemesi", "toplam_mb", "gece_orani"]

# Grafikte soldan sağa gruplar ve renkleri
gruplar = ["normal", "brute_force", "dizin_tarama", "gece_veri_cekme", "sqli_xss"]
renkler = ["gray", "red", "orange", "purple", "blue"]

# IP -> saldırı türü sözlüğü, ör. {"185.220.101.45": "brute_force", ...}
etiketler = pd.read_csv("data/etiketler.csv")
ip_turu = dict(zip(etiketler["ip"], etiketler["saldiri_turu"]))

for dakika in [1, 5]:
    tablo = pd.read_csv(f"data/oznitelikler_{dakika}dk.csv")
    # Her satırın IP'sini sözlükte ara; bulunamazsa (saldırgan değilse) "normal"
    tablo["grup"] = tablo["ip"].map(ip_turu).fillna("normal")

    # Her grubun her öznitelikteki ortanca (medyan) değeri
    ozet = tablo.groupby("grup")[OZNITELIKLER].median().reindex(gruplar).round(3)
    ozet.to_csv(f"reports/oznitelik_ozeti_{dakika}dk.csv")
    print(f"--- {dakika} dakikalık pencere: grupların ortanca değerleri")
    print(ozet.to_string())
    print()

    # 2 satır x 3 sütun = 6 küçük grafik, her birinde bir öznitelik
    sekil, eksenler = plt.subplots(2, 3, figsize=(16, 9))
    eksenler = eksenler.flatten()          # 2x3 düzeni düz listeye çevir: eksenler[0] ... eksenler[5]

    for i in range(len(OZNITELIKLER)):
        oznitelik = OZNITELIKLER[i]
        eksen = eksenler[i]
        for x in range(len(gruplar)):
            degerler = tablo[tablo["grup"] == gruplar[x]][oznitelik]
            # Her grubun noktalarını kendi x konumunda dikey bir şerit halinde çiz
            eksen.scatter([x] * len(degerler), degerler, s=30, alpha=0.5, color=renkler[x])
        eksen.set_title(oznitelik)
        eksen.set_xticks(range(len(gruplar)))
        eksen.set_xticklabels(gruplar, fontsize=8)
        # Değerler 0 ile binler arasında: logaritmik eksen küçük ve büyük değerleri birlikte gösterir
        eksen.set_yscale("symlog", linthresh=0.01)

    sekil.suptitle(f"Öznitelik dağılımları ({dakika} dakikalık pencere) - her nokta bir IP'nin bir penceresi")
    sekil.tight_layout()
    sekil.savefig(f"reports/oznitelik_dagilimi_{dakika}dk.png", dpi=120)
    plt.close(sekil)
    print(f"Kaydedildi: reports/oznitelik_dagilimi_{dakika}dk.png")
    print()
