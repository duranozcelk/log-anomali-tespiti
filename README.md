# Log Anomali Tespiti

**Sunucu Erişim Loglarında Makine Öğrenmesi Tabanlı Anomali ve İç Tehdit Tespiti**

Araştırma ve Yöntem Teknikleri dersi dönem projesi · Duran Özçelik

Bu proje, Nginx/Apache erişim loglarını otomatik olarak ayrıştırıp her IP adresinin
davranışını sayısal özniteliklere dönüştüren **hibrit** bir saldırı tespit sistemidir (IDS).

- **Açık saldırılar** (SQL Injection, XSS), URL içinde aranan kalıplarla **kural tabanlı** olarak yakalanır.
- **Davranışsal saldırılar** (brute-force, dizin tarama, gece veri çekme), etiket gerektirmeyen
  **Isolation Forest** algoritmasıyla yakalanır.
- Sonuç, her IP'yi **Saldırı / Şüpheli / Normal** olarak etiketleyen ve nedenini yazan bir uyarı raporudur.

> Bu sistem bir **alarm** sistemidir: şüpheli IP'leri raporlar, ancak engellemez.

---

## Sonuçlar

Test verisi: 7.278 istek, 204 IP (4'ü saldırgan). Varsayılan ayar: 1 dakikalık pencere, contamination %1.

| Yapılandırma | Yakalanan saldırgan | Yanlış alarm | Precision | Recall | F1 | Hedef |
|---|---|---|---|---|---|---|
| Yalnızca kural | 1 / 4 | 0 | 1,00 | 0,25 | 0,40 | Sağlanmadı |
| Yalnızca model | 3 / 4 | 0 | 1,00 | 0,75 | 0,86 | Sağlandı |
| **Hibrit** | **4 / 4** | **0** | **1,00** | **1,00** | **1,00** | **Sağlandı** |

Hedef: F1 ≥ 0,80 ve yanlış alarm (False Positive) oranı ≤ %2.
Bütün deneylerin sonuçları `reports/sonuc_tablosu.csv` dosyasında, grafikler `reports` klasöründedir.

---

## Sistem akışı

```
Ham log  ->  Adım 1          ->  Adım 2              ->  Adım 3                     ->  Adım 4
test.log     Ayrıştırma          Öznitelik çıkarımı      Hibrit tespit                  Doğrulama
             parser.py           features.py             rules.py + detector.py         evaluate.py
             (metin -> tablo)    (IP x 1/5 dk pencere)   (kural + Isolation Forest)     (Precision/Recall/F1)
```

---

## Kurulum

Windows komut satırında, proje klasörünün içindeyken:

```cmd
:: 1) Sanal ortam oluştur (yalnızca ilk seferde)
python -m venv venv

:: 2) Sanal ortamı aç (HER SEFERİNDE; satırın başında (venv) görmelisin)
venv\Scripts\activate

:: 3) Kütüphaneleri kur (yalnızca ilk seferde)
pip install -r requirements.txt
```

Mac/Linux'ta 2. adım: `source venv/bin/activate`

---

## Çalıştırma

### Tek komutla (canlı demo)

```cmd
python calistir.py
```

Bütün adımları sırayla çalıştırır (yaklaşık 10 saniye), sonunda uyarı raporunu ve başarı
tablosunu ekrana yazar. Her adımın kendi çıktısını da görmek için:

```cmd
python calistir.py --ayrintili
```

### Adım adım

| Sıra | Komut | Hafta | Ne yapar? |
|---|---|---|---|
| 1 | `python tools\normal_trafik_uret.py` | 1 | 200 normal kullanıcının sahte trafiğini üretir |
| 2 | `python tools\saldiri_uret.py` | 2 | 4 saldırı ekler, test logunu ve cevap anahtarını yazar |
| 3 | `python tools\parser_testi.py` | 3 | Ayrıştırıcıyı sağlam ve bozuk satırlarla dener |
| 4 | `python src\parser.py` | 3 | Logu tabloya çevirir |
| 5 | `python src\features.py` | 4 | Her IP için 6 öznitelik hesaplar (1 ve 5 dk) |
| 6 | `python tools\oznitelik_grafikleri.py` | 4 | Öznitelik dağılım grafiklerini çizer |
| 7 | `python tools\kural_testi.py` | 5 | Kuralları kodlanmış saldırılarla dener |
| 8 | `python src\rules.py` | 5 | URL'lerde SQLi/XSS kalıbı arar |
| 9 | `python src\detector.py` | 6 | Isolation Forest'ı çalıştırır, uyarı raporunu yazar |
| 10 | `python src\evaluate.py` | 7 | Başarıyı ölçer, deneyleri yapar, grafikleri çizer |

Her adım bir önceki adımın çıktısını okur; sıra önemlidir.

---

## Klasör yapısı

```
log-anomali-tespiti/
├── calistir.py              Bütün sistemi tek komutla çalıştırır (demo)
├── requirements.txt         Kurulacak kütüphaneler
├── README.md                Bu dosya
├── tools/                   Veri üretimi, testler ve keşifsel grafikler
│   ├── normal_trafik_uret.py
│   ├── saldiri_uret.py
│   ├── parser_testi.py
│   ├── oznitelik_grafikleri.py
│   └── kural_testi.py
├── src/                     Sistemin asıl modülleri
│   ├── parser.py            Adım 1: log ayrıştırma
│   ├── features.py          Adım 2: öznitelik çıkarımı
│   ├── rules.py             Adım 3a: kural tabanlı filtre
│   ├── detector.py          Adım 3b: Isolation Forest + uyarı raporu
│   └── evaluate.py          Adım 4: doğrulama ve deneyler
├── data/                    Üretilen veriler
└── reports/                 Raporlar ve grafikler
```

---

## Çıktı dosyaları

| Dosya | Üreten | İçerik |
|---|---|---|
| `data/test.log` | saldiri_uret.py | Normal + saldırı trafiği (7.278 satır) |
| `data/etiketler.csv` | saldiri_uret.py | Cevap anahtarı: 4 saldırgan IP (yalnızca evaluate.py okur) |
| `data/temiz_log.csv` | parser.py | Ayrıştırılmış log tablosu |
| `reports/ayristirma_ozeti.txt` | parser.py | Ayrıştırma başarı oranı (%100) |
| `data/oznitelikler_1dk.csv`, `_5dk.csv` | features.py | Her IP'nin her penceresi için 6 öznitelik |
| `reports/oznitelik_dagilimi_*.png` | oznitelik_grafikleri.py | Normal ve saldırgan IP'lerin öznitelik dağılımları |
| `reports/kural_eslesme_raporu.csv` | rules.py | Kurala uyan IP'ler ve eşleşen kurallar |
| **`reports/uyari_raporu.csv`** | detector.py | **Her IP için etiket, anomali skoru ve neden** |
| `reports/sonuc_tablosu.csv` | evaluate.py | 6 deney x 3 yapılandırmanın metrikleri |
| `reports/hata_incelemesi.csv` | evaluate.py | Her yanlış alarm ve kaçırılan saldırı |
| `reports/*.png` | evaluate.py | Karmaşıklık matrisleri, karşılaştırma ve skor grafikleri |

---

## Ayarlar

Modelin ayarları `src/detector.py` dosyasının başındadır:

| Ayar | Varsayılan | Anlamı |
|---|---|---|
| `PENCERE_DK` | 1 | Hangi öznitelik tablosu kullanılır (1 veya 5 dakika) |
| `CONTAMINATION` | 0.01 | Pencerelerin yüzde kaçı anomali sayılır (%1) |
| `AGAC_SAYISI` | 100 | Isolation Forest'taki ağaç sayısı |
| `RASTGELE_TOHUM` | 42 | Her çalıştırmada aynı sonuç çıkması için |

---

## Sık karşılaşılan hatalar

| Hata | Çözüm |
|---|---|
| `ModuleNotFoundError: No module named 'sklearn'` | Sanal ortam açık değil: `venv\Scripts\activate`. Kütüphanenin pip adı `scikit-learn`'dür (`pip install sklearn` çalışmaz). |
| `... bulunamadı. Önce şunu çalıştır: ...` | Adımlar sırayla çalıştırılmalı; ya da `python calistir.py` kullan. |
| `git push` sırasında `getaddrinfo() thread failed to start` | Ağ bağlantısı sorunu; interneti kontrol et, Git Bash'i yeniden aç, gerekirse bilgisayarı yeniden başlat. |

---

## Kullanılan araçlar

Python 3 · Pandas · scikit-learn · Matplotlib · Regex (`re`) · `urllib.parse` · Git

## Kaynaklar

- Chandola, V., Banerjee, A. ve Kumar, V. (2009). Anomaly detection: A survey. *ACM Computing Surveys*, 41(3).
- Liu, F. T., Ting, K. M. ve Zhou, Z.-H. (2008). Isolation Forest. *ICDM 2008*, 413–422.
- McKinney, W. (2010). Data structures for statistical computing in Python. *SciPy 2010*, 56–61.
- OWASP Foundation (2021). OWASP Top 10:2021. https://owasp.org/Top10/
- Pedregosa, F. vd. (2011). Scikit-learn: Machine learning in Python. *JMLR*, 12, 2825–2830.
