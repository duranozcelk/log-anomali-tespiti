# saldiri_uret.py  —  HAFTA 2: Saldırı ekleme
#
# Normal logun içine 4 tür sahte saldırı ekleyip test logunu üretir.
# Gerçek bir saldırı YAPILMAZ, sadece saldırıların logda nasıl göründüğü taklit edilir.
#
# Girdi : data/normal_trafik.log   (normal_trafik_uret.py'nin çıktısı)
# Çıktı : data/test.log            (normal + saldırı satırları, zamana göre sıralı)
#         data/etiketler.csv       (hangi IP saldırgan -> CEVAP ANAHTARI)
# Çalıştırma (proje klasöründeyken): python tools/saldiri_uret.py

import random
from datetime import datetime, timedelta

random.seed(7)   # Her çalıştırmada AYNI saldırılar üretilsin

# Saldırgan IP adresleri
BRUTE_FORCE_IP  = "185.220.101.45"
DIZIN_TARAMA_IP = "45.142.212.10"
VERI_CEKME_IP   = "91.134.20.7"
ENJEKSIYON_IP   = "193.34.76.22"


def log_satiri(ip, zaman, metot, url, durum, boyut, tarayici):
    """Bilgileri birleştirip tek bir log satırı yazar."""
    zaman_metni = zaman.strftime("%d/%b/%Y:%H:%M:%S")
    return f'{ip} - - [{zaman_metni} +0300] "{metot} {url} HTTP/1.1" {durum} {boyut} "-" "{tarayici}"'


# Her eleman (zaman, log_satiri) çiftidir; en sonda zamana göre sıralanacak.
kayitlar = []

# --- Normal logu oku ---
with open("data/normal_trafik.log", encoding="utf-8") as dosya:
    for satir in dosya:
        satir = satir.strip()
        # '85.12.40.7 - - [14/Mar/2026:10:15:32 +0300] ...'  ->  '14/Mar/2026:10:15:32'
        zaman_metni = satir.split("[")[1].split(" ")[0]
        zaman = datetime.strptime(zaman_metni, "%d/%b/%Y:%H:%M:%S")
        kayitlar.append((zaman, satir))
normal_sayisi = len(kayitlar)


# --- SALDIRI 1: BRUTE-FORCE (şifre deneme) ---
# 02:15'ten itibaren 500 kez POST /login, her deneme arası 0,4-0,8 sn (yaklaşık 5 dakika).
# Logdaki izi: çok sayıda POST /login, neredeyse hepsi 401 (yanlış şifre).
zaman = datetime(2026, 3, 14, 2, 15, 0)
for i in range(500):
    if random.randint(1, 100) <= 98:
        durum = 401        # %98 yanlış şifre
    else:
        durum = 200        # %2 doğru şifre
    kayitlar.append((zaman, log_satiri(BRUTE_FORCE_IP, zaman, "POST", "/login", durum, 350, "python-requests/2.31.0")))
    zaman = zaman + timedelta(milliseconds=random.randint(400, 800))


# --- SALDIRI 2: DİZİN TARAMA (gizli dosya arama) ---
# 04:05'ten itibaren 2000 farklı adres, her istek arası 60-120 ms (yaklaşık 3 dakika).
# Logdaki izi: çok sayıda FARKLI URL, çoğu 404, insanüstü hız.
gizli_yollar = [
    "/admin", "/admin/config.php", "/wp-admin", "/phpmyadmin", "/.env",
    "/.git/config", "/backup.zip", "/db.sql", "/config.php.bak", "/server-status",
]
zaman = datetime(2026, 3, 14, 4, 5, 0)
for i in range(2000):
    if i < len(gizli_yollar):
        url = gizli_yollar[i]              # önce bilinen gizli yollar
    else:
        url = "/dosya" + str(i) + ".php"   # sonra uydurma yollar: /dosya10.php, /dosya11.php ...
    if random.randint(1, 100) <= 95:
        durum = 404        # %95 bulunamadı
    else:
        durum = 200
    kayitlar.append((zaman, log_satiri(DIZIN_TARAMA_IP, zaman, "GET", url, durum, 300, "python-requests/2.31.0")))
    zaman = zaman + timedelta(milliseconds=random.randint(60, 120))


# --- SALDIRI 3: GECE VERİ ÇEKME ---
# 03:00'ten itibaren 60 dosya, her biri 13-17 MB, arası 20-30 sn (toplam ~900 MB, ~25 dakika).
# Logdaki izi: her istek başarılı (200) görünür; şüpheli olan gece saati + veri miktarı.
zaman = datetime(2026, 3, 14, 3, 0, 0)
for i in range(60):
    url = "/export/yedek_" + str(i) + ".zip"
    boyut = random.randint(13, 17) * 1024 * 1024      # MB -> bayt
    kayitlar.append((zaman, log_satiri(VERI_CEKME_IP, zaman, "GET", url, 200, boyut, "curl/8.4.0")))
    zaman = zaman + timedelta(seconds=random.randint(20, 30))


# --- SALDIRI 4: SQL INJECTION ve XSS ---
# 15:40'tan itibaren 50 istek, arası 5-15 sn. Gündüz olduğu için normal trafiğe karışır.
# Logdaki izi: URL'nin içeriği. Saldırganlar karakterleri kodlar:
#   %20 = boşluk    %27 = '    %3C = <    %3E = >
zararli_urller = [
    "/urun.php?id=5%27%20OR%201=1--",               # 5' OR 1=1--
    "/ara?q=1%20UNION%20SELECT%20kullanici,sifre",   # 1 UNION SELECT kullanici,sifre
    "/urun.php?id=1;DROP%20TABLE%20kullanicilar",    # 1;DROP TABLE kullanicilar
    "/ara?q=<script>alert(1)</script>",              # kodlanmamış XSS
    "/ara?q=%3Cscript%3Ealert(1)%3C/script%3E",      # <script>alert(1)</script>
    "/profil?ad=<img/src=x/onerror=alert(1)>",       # kodlanmamış XSS
]
zaman = datetime(2026, 3, 14, 15, 40, 0)
for i in range(50):
    url = random.choice(zararli_urller)
    durum = random.choice([200, 403, 500])
    kayitlar.append((zaman, log_satiri(ENJEKSIYON_IP, zaman, "GET", url, durum, 800, "curl/8.4.0")))
    zaman = zaman + timedelta(seconds=random.randint(5, 15))


# --- Hepsini zamana göre sırala ve test.log'a yaz ---
kayitlar.sort()
with open("data/test.log", "w", encoding="utf-8") as dosya:
    for zaman, satir in kayitlar:
        dosya.write(satir + "\n")

# --- Cevap anahtarı. Bu dosya modele VERİLMEZ, sadece evaluate.py puanlamak için okur. ---
with open("data/etiketler.csv", "w", encoding="utf-8") as dosya:
    dosya.write("ip,saldiri_turu\n")
    dosya.write(BRUTE_FORCE_IP  + ",brute_force\n")
    dosya.write(DIZIN_TARAMA_IP + ",dizin_tarama\n")
    dosya.write(VERI_CEKME_IP   + ",gece_veri_cekme\n")
    dosya.write(ENJEKSIYON_IP   + ",sqli_xss\n")

print(f"Tamam: data/test.log yazıldı -> {len(kayitlar)} satır "
      f"({normal_sayisi} normal + {len(kayitlar) - normal_sayisi} saldırı)")
print("Tamam: data/etiketler.csv yazıldı (4 saldırgan IP)")
