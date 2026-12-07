# kural_testi.py  —  HAFTA 5: Kural testi
#
# src/rules.py'deki kural_bul fonksiyonunu elle hazırlanmış URL'lerle dener:
#   - 12 zararlı URL (bir kısmı %27 gibi KODLANMIŞ) -> yakalanmalı
#   - 6 masum URL ("script", "select" gibi kelimeler içerir) -> yakalanmamalı
# Ayrıca URL çözülmeseydi (unquote olmasaydı) hangi saldırıların kaçacağını gösterir.
# Çalıştırma (proje klasöründeyken): python tools/kural_testi.py

import sys
from urllib.parse import unquote

sys.path.insert(0, "src")          # Python "src" klasöründeki dosyaları da bulabilsin
from rules import kural_bul        # src/rules.py dosyasındaki fonksiyon

# (url, beklenen saldırı türü)   None = masum
denemeler = [
    # Zararlı, kodlanmamış
    ("/urun.php?id=5' OR 1=1--",                     "SQL Injection"),
    ("/ara?q=<script>alert(1)</script>",             "XSS"),
    ("/profil?ad=<img/src=x/onerror=alert(1)>",      "XSS"),
    ("/sayfa?url=javascript:alert(1)",               "XSS"),
    # Zararlı, KODLANMIŞ
    ("/urun.php?id=5%27%20OR%201=1--",               "SQL Injection"),   # 5' OR 1=1--
    ("/urun.php?id=5%27%20OR%20%271%27=%271",        "SQL Injection"),   # 5' OR '1'='1
    ("/ara?q=1%20UNION%20SELECT%20kullanici,sifre",  "SQL Injection"),   # 1 UNION SELECT ...
    ("/ara?q=1%20union%20all%20select%20*",          "SQL Injection"),   # küçük harf + ALL
    ("/urun.php?id=1;DROP%20TABLE%20kullanicilar",   "SQL Injection"),   # 1;DROP TABLE ...
    ("/login?user=admin%27--",                       "SQL Injection"),   # admin'--
    ("/ara?q=%3Cscript%3Ealert(1)%3C/script%3E",     "XSS"),             # <script>...
    ("/ara?q=%3CSCRIPT%3Ealert(1)",                  "XSS"),             # <SCRIPT>
    # Masum (yanlış alarm vermemeli)
    ("/urunler",                                     None),
    ("/urun.php?id=12",                              None),
    ("/blog/javascript-dersleri",                    None),   # "javascript" var ama ":" yok
    ("/blog/script-yazmak",                          None),   # "script" var ama "<" yok
    ("/ara?q=select%20kitap",                        None),   # "select" var ama "union" yok
    ("/ara?q=kitap%20or%20defter",                   None),   # "or" var ama tırnak ve 1=1 yok
]

gecen = 0
kacardi = 0
print(f"{'SONUÇ':7s} {'BEKLENEN':14s} {'BULUNAN':14s} {'çözülmeseydi':14s} URL")
for url, beklenen in denemeler:
    kural, bulunan = kural_bul(unquote(url))       # rules.py'deki gibi: önce çöz, sonra ara
    kural, cozmeden = kural_bul(url)               # karşılaştırma: çözmeden ara

    if bulunan == beklenen:
        sonuc = "GEÇTİ"
        gecen = gecen + 1
    else:
        sonuc = "KALDI"

    if beklenen is not None and cozmeden is None:  # zararlı URL çözülmeden bakılınca kaçıyor
        cozmeden_metni = "KAÇARDI"
        kacardi = kacardi + 1
    else:
        cozmeden_metni = "-"

    print(f"{sonuc:7s} {str(beklenen):14s} {str(bulunan):14s} {cozmeden_metni:14s} {url}")

print()
print(f"SONUÇ: {len(denemeler)} testten {gecen} tanesi geçti.")
print(f"URL çözülmeseydi {kacardi} zararlı URL KAÇARDI.")
