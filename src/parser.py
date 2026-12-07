# parser.py  —  ADIM 1: Log ayrıştırma
#
# Ham log dosyasını satır satır okur, her satırı parçalarına ayırır ve bir tabloya çevirir.
# Girdi : data/test.log
# Çıktı : data/temiz_log.csv            (her satır = 1 istek)
#         data/bozuk_satirlar.log       (formata uymayan satırlar)
#         reports/ayristirma_ozeti.txt  (başarı oranı)
# Çalıştırma (proje klasöründeyken): python src/parser.py

import re
from datetime import datetime

import pandas as pd

# Bir log satırını parçalarına ayıran kalıp. (?P<ad>...) yakalanan parçaya bir isim verir.
# Örnek satır:
# 185.220.101.45 - - [14/Mar/2026:03:12:07 +0300] "GET /admin/config.php HTTP/1.1" 404 153 "-" "python-requests/2.31"
LOG_KALIBI = re.compile(
    r'(?P<ip>\S+) \S+ \S+ '                     # 185.220.101.45 - -
    r'\[(?P<zaman>[^\]]+)\] '                   # [14/Mar/2026:03:12:07 +0300]
    r'"(?P<metot>\S+) (?P<url>\S+) [^"]*" '     # "GET /admin/config.php HTTP/1.1"
    r'(?P<durum>\d{3}) '                        # 404
    r'(?P<boyut>\d+|-)'                         # 153  (veri yoksa "-")
    r'(?: "[^"]*" "(?P<ua>[^"]*)")?'            # "-" "python-requests/2.31"  (bu kısım olmayabilir)
)


def satiri_ayristir(satir):
    """Sağlam bir satırı sözlüğe çevirir. Satır bozuksa None döndürür."""
    eslesme = LOG_KALIBI.match(satir)
    if eslesme is None:
        return None                             # kalıba uymadı -> bozuk

    # "14/Mar/2026:03:12:07 +0300" -> "14/Mar/2026:03:12:07" -> gerçek tarih-saat
    zaman_metni = eslesme.group("zaman").split(" ")[0]
    try:
        zaman = datetime.strptime(zaman_metni, "%d/%b/%Y:%H:%M:%S")
    except ValueError:
        return None                             # tarih geçersiz (ör. 32 Mart) -> bozuk

    boyut = eslesme.group("boyut")
    if boyut == "-":
        boyut = 0                               # veri gönderilmediyse 0 say

    ua = eslesme.group("ua")
    if ua is None:
        ua = "-"                                # Common Log Format'ta tarayıcı bilgisi yok

    return {
        "ip":    eslesme.group("ip"),
        "zaman": zaman,
        "metot": eslesme.group("metot"),
        "url":   eslesme.group("url"),
        "durum": int(eslesme.group("durum")),
        "boyut": int(boyut),
        "ua":    ua,
    }


# Aşağıdaki kısım sadece "python src/parser.py" ile çalıştırınca çalışır.
# tools/parser_testi.py bu dosyadan sadece satiri_ayristir fonksiyonunu alır; o zaman burası çalışmaz.
if __name__ == "__main__":
    temiz_satirlar = []     # sağlam satırların sözlükleri
    bozuk_satirlar = []     # bozuk satırların kendisi

    # errors="replace": dosyada okunamayan bir karakter varsa program çökmesin
    with open("data/test.log", encoding="utf-8", errors="replace") as dosya:
        for satir in dosya:
            satir = satir.strip()
            if satir == "":
                continue                        # boş satırı atla
            kayit = satiri_ayristir(satir)
            if kayit is None:
                bozuk_satirlar.append(satir)
            else:
                temiz_satirlar.append(kayit)

    # Sağlam satırlardan tablo yap ve kaydet
    tablo = pd.DataFrame(temiz_satirlar)
    tablo.to_csv("data/temiz_log.csv", index=False)

    # Bozuk satırları silmeden ayrı dosyaya yaz
    with open("data/bozuk_satirlar.log", "w", encoding="utf-8") as dosya:
        for satir in bozuk_satirlar:
            dosya.write(satir + "\n")

    # Özet
    toplam = len(temiz_satirlar) + len(bozuk_satirlar)
    oran = 100 * len(temiz_satirlar) / toplam
    ozet = (
        "AYRIŞTIRMA ÖZETİ\n"
        f"Toplam satır        : {toplam}\n"
        f"Başarıyla ayrıştı   : {len(temiz_satirlar)}\n"
        f"Bozuk (ayrı dosyada): {len(bozuk_satirlar)}\n"
        f"Başarı oranı        : %{oran:.2f}\n"
    )
    print(ozet)
    with open("reports/ayristirma_ozeti.txt", "w", encoding="utf-8") as dosya:
        dosya.write(ozet)

    print("Tablonun ilk 5 satırı:")
    print(tablo.head().to_string())
    print()
    print("Kaydedildi: data/temiz_log.csv, data/bozuk_satirlar.log, reports/ayristirma_ozeti.txt")
