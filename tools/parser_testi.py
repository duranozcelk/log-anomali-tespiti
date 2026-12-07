# parser_testi.py  —  HAFTA 3: Ayrıştırıcı testi
#
# 5 sağlam + 4 bilerek bozulmuş log satırını src/parser.py'deki satiri_ayristir
# fonksiyonuna verir; sağlamların doğru parçalandığını, bozukların ayrıldığını kontrol eder.
# Çalıştırma (proje klasöründeyken): python tools/parser_testi.py

import sys

import pandas as pd

sys.path.insert(0, "src")                # Python "src" klasöründeki dosyaları da bulabilsin
from parser import satiri_ayristir       # src/parser.py dosyasındaki fonksiyon

ornek_satirlar = [
    # --- 5 SAĞLAM SATIR ---
    # 1) Nginx, Combined Log Format
    '185.220.101.45 - - [14/Mar/2026:03:12:07 +0300] "GET /admin/config.php HTTP/1.1" 404 153 "-" "python-requests/2.31"',
    # 2) Apache, Common Log Format (sonunda tarayıcı bilgisi YOK)
    '127.0.0.1 - frank [14/Mar/2026:13:55:36 +0300] "GET /index.html HTTP/1.0" 200 2326',
    # 3) Boyutu "-" olan satır
    '85.12.40.7 - - [14/Mar/2026:10:15:51 +0300] "GET /sepet HTTP/1.1" 304 - "-" "Mozilla/5.0"',
    # 4) URL'si kodlanmış SQL Injection
    '193.34.76.22 - - [14/Mar/2026:15:40:00 +0300] "GET /urun.php?id=5%27%20OR%201=1-- HTTP/1.1" 500 800 "-" "curl/8.4.0"',
    # 5) Brute-force denemesi (POST)
    '185.220.101.45 - - [14/Mar/2026:02:15:00 +0300] "POST /login HTTP/1.1" 401 350 "-" "python-requests/2.31.0"',

    # --- 4 BOZUK SATIR ---
    'bu satir tamamen bozuk bir metin',                                                        # 6) log değil
    '185.220.101.45 - - [14/Mar/2026:03:12:07 +0300] "GET /admin',                            # 7) yarıda kesilmiş
    '10.0.0.5 - - [32/Mar/2026:10:00:00 +0300] "GET / HTTP/1.1" 200 512 "-" "Mozilla/5.0"',   # 8) 32 Mart yok
    '10.0.0.6 - - [14/Mar/2026:10:00:00 +0300] "GET / HTTP/1.1" 20 512 "-" "Mozilla/5.0"',    # 9) durum kodu 2 haneli
]

temiz = []
bozuk = []
for satir in ornek_satirlar:
    kayit = satiri_ayristir(satir)
    if kayit is None:
        bozuk.append(satir)
    else:
        temiz.append(kayit)

tablo = pd.DataFrame(temiz)
print("Ayrıştırılan tablo:")
print(tablo.to_string())
print()
print("Bozuk diye ayrılan satırlar:")
for satir in bozuk:
    print("  " + satir)
print()

# (açıklama, doğru mu?) çiftleri
kontroller = [
    ("5 sağlam satır tabloya alındı",            len(tablo) == 5),
    ("4 bozuk satır ayrıldı",                    len(bozuk) == 4),
    ("1. satırın IP'si doğru",                   tablo["ip"][0] == "185.220.101.45"),
    ("1. satırın URL'si doğru",                  tablo["url"][0] == "/admin/config.php"),
    ("Common formatta tarayıcı yerine '-' var",  tablo["ua"][1] == "-"),
    ("Boyutu '-' olan satır 0 yapıldı",          tablo["boyut"][2] == 0),
    ("Kodlu URL olduğu gibi duruyor",            tablo["url"][3] == "/urun.php?id=5%27%20OR%201=1--"),
    ("Zaman sütunu tarih-saat türünde",          str(tablo["zaman"].dtype).startswith("datetime64")),
]

gecen = 0
for aciklama, dogru_mu in kontroller:
    if dogru_mu:
        print("  [GEÇTİ]", aciklama)
        gecen = gecen + 1
    else:
        print("  [KALDI]", aciklama)

print()
print(f"SONUÇ: {len(kontroller)} kontrolden {gecen} tanesi geçti.")
