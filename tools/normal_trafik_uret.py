# normal_trafik_uret.py  —  HAFTA 1: Normal trafik üretimi
#
# 200 normal kullanıcının siteyi gezmesini taklit eden sahte bir log dosyası üretir.
# Çıktı : data/normal_trafik.log
# Çalıştırma (proje klasöründeyken): python tools/normal_trafik_uret.py

import random
from datetime import datetime, timedelta

random.seed(42)   # Her çalıştırmada AYNI log çıksın

# Normal kullanıcıların gezdiği sayfalar
sayfalar = [
    "/", "/urunler", "/urun.php?id=12", "/urun.php?id=45", "/sepet",
    "/hakkimizda", "/iletisim", "/blog", "/hesabim", "/images/logo.png",
]

# Normal kullanıcıların tarayıcıları (User-Agent)
tarayicilar = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_1 like Mac OS X) Safari/604.1",
    "Mozilla/5.0 (X11; Linux x86_64; rv:121.0) Firefox/121.0",
]

# Her eleman (zaman, log_satiri) çiftidir. Zamanı yanında tutuyoruz ki sonra sıralayabilelim.
kayitlar = []

for kullanici in range(200):
    # Rastgele bir IP adresi, ör. 85.12.40.7
    ip = f"{random.randint(1, 223)}.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 254)}"
    tarayici = random.choice(tarayicilar)

    oturum_sayisi = random.randint(1, 4)      # Kullanıcı siteye günde 1-4 kez girer
    for oturum in range(oturum_sayisi):

        # Girişlerin %90'ı gündüz (08-22), %10'u gece (00-07)
        if random.randint(1, 100) <= 90:
            saat = random.randint(8, 22)
        else:
            saat = random.randint(0, 7)
        zaman = datetime(2026, 3, 14, saat, random.randint(0, 59), random.randint(0, 59))

        sayfa_sayisi = random.randint(3, 15)  # Her girişte 3-15 sayfa gezer
        for i in range(sayfa_sayisi):
            url = random.choice(sayfalar)

            zar = random.randint(1, 100)
            if zar <= 90:          # %90: sayfa geldi
                durum = 200
                boyut = random.randint(500, 50000)
            elif zar <= 97:        # %7: sayfa değişmemiş, veri gönderilmedi (logda "-")
                durum = 304
                boyut = "-"
            else:                  # %3: sayfa bulunamadı
                durum = 404
                boyut = random.randint(150, 600)

            # Örnek: 85.12.40.7 - - [14/Mar/2026:10:15:32 +0300] "GET /sepet HTTP/1.1" 200 5120 "-" "Mozilla/5.0 ..."
            zaman_metni = zaman.strftime("%d/%b/%Y:%H:%M:%S")
            satir = f'{ip} - - [{zaman_metni} +0300] "GET {url} HTTP/1.1" {durum} {boyut} "-" "{tarayici}"'
            kayitlar.append((zaman, satir))

            # Kullanıcı sayfayı okur, 5-20 saniye sonra diğer sayfaya geçer
            zaman = zaman + timedelta(seconds=random.randint(5, 20))

# Gerçek loglar zaman sırasındadır. Çiftler önce zamana göre sıralanır.
kayitlar.sort()

with open("data/normal_trafik.log", "w", encoding="utf-8") as dosya:
    for zaman, satir in kayitlar:
        dosya.write(satir + "\n")

print(f"Tamam: {len(kayitlar)} normal satır yazıldı -> data/normal_trafik.log")
