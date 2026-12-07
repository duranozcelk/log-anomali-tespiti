# rules.py  —  ADIM 3a: Kural tabanlı filtre
#
# Her isteğin URL'sini bilinen saldırı kalıplarıyla (Regex) karşılaştırır.
# Kalıba uyan IP, modele sorulmadan "Saldırı" etiketi alır.
#
# Girdi : data/temiz_log.csv                (parser.py'nin çıktısı)
# Çıktı : data/kural_eslesmeleri.csv        (kurala uyan her istek)
#         reports/kural_eslesme_raporu.csv  (kurala uyan her IP, özet)
# Çalıştırma (proje klasöründeyken): python src/rules.py

import re
from urllib.parse import unquote

import pandas as pd

# Her kural: (kuralın adı, saldırı türü, aranacak kalıp)
# re.IGNORECASE: büyük/küçük harf fark etmez (UNION SELECT = union select)
# \s* boşluk olabilir de olmayabilir de   \s+ en az bir boşluk   \d+ bir veya daha fazla rakam   '? tırnak olabilir
KURALLAR = [
    # SQL Injection
    ("' OR 1=1",      "SQL Injection", re.compile(r"'\s*or\s+'?\d+'?\s*=\s*'?\d+", re.IGNORECASE)),  # 5' OR 1=1   5' or '1'='1
    ("UNION SELECT",  "SQL Injection", re.compile(r"union\s+(all\s+)?select", re.IGNORECASE)),       # 1 UNION SELECT ...
    ("DROP TABLE",    "SQL Injection", re.compile(r"drop\s+table", re.IGNORECASE)),                  # 1;DROP TABLE ...
    ("' -- (yorum)",  "SQL Injection", re.compile(r"'\s*--")),                                       # admin'--
    # XSS
    ("<script>",           "XSS", re.compile(r"<\s*script", re.IGNORECASE)),                         # <script>alert(1)
    ("javascript:",        "XSS", re.compile(r"javascript\s*:", re.IGNORECASE)),                     # ?url=javascript:alert(1)
    ("onerror= / onload=", "XSS", re.compile(r"on(error|load)\s*=", re.IGNORECASE)),                 # <img src=x onerror=...>
]


def kural_bul(url):
    """URL bir kurala uyuyorsa (kural adı, saldırı türü), uymuyorsa (None, None) döndürür.
    İlk eşleşen kural yazılır."""
    for kural_adi, saldiri_turu, kalip in KURALLAR:
        if kalip.search(url):           # kalıp URL'nin herhangi bir yerinde geçiyor mu?
            return kural_adi, saldiri_turu
    return None, None


# Aşağıdaki kısım sadece "python src/rules.py" ile çalıştırınca çalışır.
# tools/kural_testi.py bu dosyadan sadece kural_bul fonksiyonunu alır; o zaman burası çalışmaz.
if __name__ == "__main__":
    tablo = pd.read_csv("data/temiz_log.csv")
    print(f"Okundu: {len(tablo)} istek")

    # Her URL'yi önce çöz, sonra kurallarla karşılaştır.
    # Saldırganlar kalıbı gizlemek için karakterleri kodlar:  %27 -> '   %20 -> boşluk   %3C -> <
    #   unquote("/urun.php?id=5%27%20OR%201=1--")  ->  "/urun.php?id=5' OR 1=1--"
    cozulmus_urller = []
    kurallar = []
    turler = []
    for url in tablo["url"]:
        cozulmus = unquote(url)
        kural, tur = kural_bul(cozulmus)
        cozulmus_urller.append(cozulmus)
        kurallar.append(kural)
        turler.append(tur)
    tablo["cozulmus_url"] = cozulmus_urller
    tablo["kural"] = kurallar
    tablo["saldiri_turu"] = turler

    # Sadece kurala uyan istekler (kural sütunu boş olmayanlar)
    eslesenler = tablo[tablo["kural"].notna()]
    # utf-8-sig: Excel Türkçe karakterleri doğru göstersin
    eslesenler[["ip", "zaman", "url", "cozulmus_url", "kural", "saldiri_turu"]].to_csv(
        "data/kural_eslesmeleri.csv", index=False, encoding="utf-8-sig")

    # IP başına özet: her saldırgan IP için tek satır
    ip_satirlari = []
    for ip, istekler in eslesenler.groupby("ip"):
        ip_satirlari.append({
            "ip":            ip,
            "etiket":        "Saldırı",
            "saldiri_turu":  "; ".join(sorted(set(istekler["saldiri_turu"]))),   # tekrarsız, alfabetik
            "kurallar":      "; ".join(sorted(set(istekler["kural"]))),
            "eslesen_istek": len(istekler),
        })
    ip_raporu = pd.DataFrame(ip_satirlari, columns=["ip", "etiket", "saldiri_turu", "kurallar", "eslesen_istek"])
    ip_raporu = ip_raporu.sort_values("eslesen_istek", ascending=False)
    ip_raporu.to_csv("reports/kural_eslesme_raporu.csv", index=False, encoding="utf-8-sig")

    print(f"Kurala uyan istek: {len(eslesenler)}   Kurala uyan IP: {len(ip_raporu)}")
    print()
    print("Hangi kural kaç kez eşleşti:")
    print(eslesenler["kural"].value_counts().to_string())
    print()
    print("Kurala uyan IP'ler:")
    print(ip_raporu.to_string(index=False))
    print()
    print("Kaydedildi: data/kural_eslesmeleri.csv, reports/kural_eslesme_raporu.csv")
