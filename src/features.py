# features.py  —  ADIM 2: Öznitelik çıkarımı
#
# İstekleri IP adresine ve zaman penceresine (1 dk ve 5 dk) göre gruplar,
# her grubun davranışını 6 sayıyla (öznitelikle) özetler.
# Etiketleri (etiketler.csv) KULLANMAZ: hangi IP'nin saldırgan olduğunu bilmez.
#
# Girdi : data/temiz_log.csv          (parser.py'nin çıktısı)
# Çıktı : data/oznitelikler_1dk.csv   (her satır = bir IP'nin bir dakikası)
#         data/oznitelikler_5dk.csv   (her satır = bir IP'nin beş dakikası)
# Çalıştırma (proje klasöründeyken): python src/features.py

import pandas as pd

# Modele verilecek 6 öznitelik
OZNITELIKLER = [
    "istek_sayisi",          # penceredeki istek sayısı
    "hata_orani",            # (403 + 404 sayısı) / istek sayısı
    "saniyede_farkli_url",   # farklı URL sayısı / pencere süresi (saniye)
    "giris_denemesi",        # giriş sayfasına yapılan POST sayısı
    "toplam_mb",             # indirilen toplam veri (MB)
    "gece_orani",            # 00:00-06:00 arası istek / istek sayısı
]

tablo = pd.read_csv("data/temiz_log.csv", parse_dates=["zaman"])   # "zaman" sütunu tarih-saat olarak okunsun
print(f"Okundu: {len(tablo)} istek, {tablo['ip'].nunique()} farklı IP")

# Her isteğe True/False işaretleri ekle. Sonra toplayınca "kaç tane?" sorusunun cevabı çıkar.
tablo["hata_mi"]  = tablo["durum"].isin([403, 404])                                 # yasak / bulunamadı
tablo["giris_mi"] = (tablo["metot"] == "POST") & tablo["url"].str.contains("login")  # giriş denemesi
tablo["gece_mi"]  = tablo["zaman"].dt.hour < 6                                      # saat 00-05

for dakika in [1, 5]:
    # Aynı IP'nin aynı penceredeki istekleri bir grup olur.
    # Örnek (5 dk): 02:17:43'teki istek 02:15:00 penceresine düşer.
    gruplar = tablo.groupby(["ip", pd.Grouper(key="zaman", freq=f"{dakika}min")])

    # yeni_sutun = (hangi sütundan, hangi işlem)
    # count: kaç satır   sum: toplam   nunique: kaç FARKLI değer
    sonuc = gruplar.agg(
        istek_sayisi   = ("url", "count"),
        hata_sayisi    = ("hata_mi", "sum"),
        farkli_url     = ("url", "nunique"),
        giris_denemesi = ("giris_mi", "sum"),
        toplam_bayt    = ("boyut", "sum"),
        gece_istek     = ("gece_mi", "sum"),
    )
    sonuc = sonuc.reset_index()                            # ip ve zaman tekrar normal sütun olsun
    sonuc = sonuc.rename(columns={"zaman": "pencere"})     # zaman artık pencerenin başlangıcı

    # Sayılardan oranları hesapla
    sonuc["hata_orani"]          = sonuc["hata_sayisi"] / sonuc["istek_sayisi"]
    sonuc["saniyede_farkli_url"] = sonuc["farkli_url"] / (dakika * 60)
    sonuc["toplam_mb"]           = sonuc["toplam_bayt"] / (1024 * 1024)
    sonuc["gece_orani"]          = sonuc["gece_istek"] / sonuc["istek_sayisi"]

    # Sadece ip, pencere ve 6 özniteliği tut; 4 ondalığa yuvarla
    sonuc = sonuc[["ip", "pencere"] + OZNITELIKLER]
    sonuc[OZNITELIKLER] = sonuc[OZNITELIKLER].round(4)

    dosya_adi = f"data/oznitelikler_{dakika}dk.csv"
    sonuc.to_csv(dosya_adi, index=False)

    print()
    print(f"--- {dakika} dakikalık pencere: {len(sonuc)} satır -> {dosya_adi}")
    print("İstek sayısı en yüksek 5 pencere (etiket kullanmadan bile uç değerler göze çarpar):")
    print(sonuc.sort_values("istek_sayisi", ascending=False).head(5).to_string(index=False))
