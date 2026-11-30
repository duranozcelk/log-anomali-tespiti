# =====================================================================
# detector.py  —  ADIM 3 / 2. AŞAMA: ISOLATION FOREST + UYARI RAPORU
# ---------------------------------------------------------------------
# GÖREV : 1) Isolation Forest modelini öznitelik tablosu üzerinde eğitmek
#         2) Her pencere için 0-1 arası bir anomali skoru hesaplamak
#         3) Şüpheli IP'ler için "Neden" sütununu üretmek
#         4) Kural sonuçlarıyla (5. hafta) model sonuçlarını birleştirip
#            tek bir uyarı raporu yazmak
#
#   GİRDİ : data/oznitelikler_1dk.csv          (4. hafta, features.py çıktısı)
#           reports/kural_eslesme_raporu.csv   (5. hafta, rules.py çıktısı)
#   ÇIKTI : reports/uyari_raporu.csv           (her IP için tek satır)
#
# NOT : Bu dosya etiketleri (etiketler.csv) KULLANMAZ. Model, hangi IP'nin
#       saldırgan olduğunu bilmeden "sürüden ayrılanları" kendisi bulur.
#
# ÇALIŞTIRMA : python src/detector.py
# =====================================================================

import os

import pandas as pd
from sklearn.ensemble import IsolationForest


# =====================================================================
# 1) AYARLAR
# =====================================================================

BU_DOSYA        = os.path.abspath(__file__)         # ...\log-anomali-tespiti\src\detector.py
SRC_KLASORU     = os.path.dirname(BU_DOSYA)         # ...\log-anomali-tespiti\src
PROJE_KLASORU   = os.path.dirname(SRC_KLASORU)      # ...\log-anomali-tespiti
DATA_KLASORU    = os.path.join(PROJE_KLASORU, "data")
REPORTS_KLASORU = os.path.join(PROJE_KLASORU, "reports")

KURAL_RAPORU  = os.path.join(REPORTS_KLASORU, "kural_eslesme_raporu.csv")
UYARI_RAPORU  = os.path.join(REPORTS_KLASORU, "uyari_raporu.csv")

# --- Model ayarları (7. haftada bunları değiştirip karşılaştıracağız) ---
PENCERE_DK    = 1       # Hangi öznitelik tablosu kullanılsın: 1 veya 5 dakikalık
CONTAMINATION = 0.01    # Verinin yüzde kaçı anomali sayılsın: 0.01 = %1
AGAC_SAYISI   = 100     # Ormandaki ağaç sayısı (raporda: varsayılan 100)
RASTGELE_TOHUM = 42     # Her çalıştırmada aynı sonuç çıksın (tekrarlanabilirlik)

# Modele verilecek 6 öznitelik (features.py ile aynı)
OZNITELIKLER = ["istek_sayisi", "hata_orani", "saniyede_farkli_url",
                "giris_denemesi", "toplam_mb", "gece_orani"]

# "Neden" sütununda görünecek okunaklı adlar
OZNITELIK_ADLARI = {
    "istek_sayisi":        "İstek sayısı",
    "hata_orani":          "Hata oranı",
    "saniyede_farkli_url": "Saniyede farklı URL",
    "giris_denemesi":      "Giriş denemesi",
    "toplam_mb":           "İndirilen veri (MB)",
    "gece_orani":          "Gece isteği oranı",
}


# =====================================================================
# 2) MODELİ EĞİTEN VE SKORLAYAN FONKSİYON
# =====================================================================

def modeli_calistir(pencereler, contamination):
    """Isolation Forest'ı öznitelik tablosu üzerinde eğitir ve her pencereye
    iki yeni sütun ekler:
        anomali_skoru : 0-1 arası. 1'e yaklaştıkça daha şüpheli.
        anomali_mi    : True (anomali) / False (normal)
    """
    pencereler = pencereler.copy()
    X = pencereler[OZNITELIKLER]          # Modelin göreceği tek şey: 6 sayı

    # Modeli kur. Ölçekleme (normalizasyon) gerekmez: ağaçlar her soruyu
    # TEK bir öznitelik üzerinden sorduğu için sayıların büyüklüğü sorun olmaz.
    model = IsolationForest(
        n_estimators=AGAC_SAYISI,
        contamination=contamination,
        random_state=RASTGELE_TOHUM,
    )

    # fit: modeli eğit (100 rastgele ağaç kur). Etiket VERİLMEZ, sadece X verilir.
    model.fit(X)

    # predict: her pencere için 1 (normal) veya -1 (anomali) döndürür
    tahminler = model.predict(X)
    pencereler["anomali_mi"] = (tahminler == -1)

    # score_samples: algoritmanın skorunun EKSİ işaretlisini döndürür.
    # Başına eksi koyunca makaledeki (Liu vd., 2008) 0-1 arası skoru elde ederiz.
    pencereler["anomali_skoru"] = -model.score_samples(X)

    return pencereler


# =====================================================================
# 3) "NEDEN" SÜTUNU İÇİN YARDIMCI FONKSİYONLAR
# =====================================================================

def sayi_yaz(deger):
    """681.0 -> '681'     0.9427 -> '0,94'     (Türkçe ondalık virgül)"""
    if deger == int(deger):
        return str(int(deger))
    return f"{deger:.2f}".replace(".", ",")


def davranis_nedeni(ip_degerleri, sinirlar):
    """Bir IP'nin hangi özniteliklerde 'IP'lerin %99'undan' yüksek olduğunu yazar.

    ip_degerleri : o IP'nin 6 öznitelikteki en yüksek değerleri
    sinirlar     : her öznitelik için IP'lerin %99'unun altında kaldığı değer
    """
    parcalar = []
    for oznitelik in OZNITELIKLER:
        deger = ip_degerleri[oznitelik]
        sinir = sinirlar[oznitelik]
        if deger > sinir:
            ad = OZNITELIK_ADLARI[oznitelik]
            parcalar.append(f"{ad} {sayi_yaz(deger)} (IP'lerin %99'u: en fazla {sayi_yaz(sinir)})")

    if len(parcalar) == 0:
        # Hiçbir öznitelik tek başına uç değil ama birleşimi olağan dışı
        return "Özniteliklerin birleşimi olağan dışı"
    return "; ".join(parcalar)


def kural_nedeni(kural_satiri):
    """rules.py raporundaki bir satırdan okunaklı bir neden metni yazar.
    Örnek: 'SQL Injection / XSS kuralı (50 istek): UNION SELECT, <script>'"""
    turler   = kural_satiri["saldiri_turu"].replace("; ", " / ")
    kurallar = kural_satiri["kurallar"].replace("; ", ", ")
    adet     = kural_satiri["eslesen_istek"]
    return f"{turler} kuralı ({adet} istek): {kurallar}"


# =====================================================================
# 4) KURAL + MODEL SONUÇLARINI BİRLEŞTİREN FONKSİYON
# =====================================================================

def uyari_raporu_olustur(pencereler, kural_raporu):
    """Pencere bazındaki model sonuçlarını IP bazına indirir, kural
    sonuçlarıyla birleştirir. Her IP için TEK satırlık bir tablo döndürür.

    Etiket kuralı (raporundaki tanım):
        Kural eşleştiyse        -> Saldırı
        Değilse, model anomali buldu -> Şüpheli
        İkisi de değilse        -> Normal
    """
    # --- Adım 1: "Neden" için sınırlar ---
    # Her IP'nin her öznitelikteki EN YÜKSEK değeri (gün içindeki en uç anı)
    ip_en_yuksek = pencereler.groupby("ip")[OZNITELIKLER].max()
    # Bu değerlerin %99'luk sınırı: IP'lerin %99'u bu değerin altında kalır.
    # interpolation="higher": sınır olarak iki değerin ortası (7,97 gibi) değil,
    # veride gerçekten görülmüş bir değer (8 gibi) seçilsin.
    sinirlar = ip_en_yuksek.quantile(0.99, interpolation="higher")

    # --- Adım 2: Her IP'nin model sonucunu özetle ---
    ip_skor        = pencereler.groupby("ip")["anomali_skoru"].max()   # en şüpheli penceresinin skoru
    ip_anomali_say = pencereler.groupby("ip")["anomali_mi"].sum()      # kaç penceresi anomali
    ip_pencere_say = pencereler.groupby("ip")["anomali_mi"].count()    # toplam kaç penceresi var

    # Her IP'nin en şüpheli penceresinin zamanı (yönetici "ne zaman oldu?" diye bakabilsin)
    sirali = pencereler.sort_values("anomali_skoru", ascending=False)
    en_supheli = sirali.drop_duplicates("ip").set_index("ip")         # her IP'nin en üstteki satırı kalır

    # --- Adım 3: Kural raporunu "IP -> satır" şeklinde aranabilir yap ---
    kural_raporu = kural_raporu.set_index("ip")

    # --- Adım 4: Her IP için bir rapor satırı oluştur ---
    satirlar = []
    for ip in ip_skor.index:
        kural_eslesti = ip in kural_raporu.index
        model_supheli = ip_anomali_say[ip] > 0

        # Etiket ve neden
        if kural_eslesti:
            etiket = "Saldırı"
            neden = kural_nedeni(kural_raporu.loc[ip])
            if model_supheli:                       # model de yakaladıysa onu da ekle
                neden = neden + " | Model: " + davranis_nedeni(ip_en_yuksek.loc[ip], sinirlar)
        elif model_supheli:
            etiket = "Şüpheli"
            neden = davranis_nedeni(ip_en_yuksek.loc[ip], sinirlar)
        else:
            etiket = "Normal"
            neden = "-"

        satirlar.append({
            "ip":                 ip,
            "etiket":             etiket,
            "anomali_skoru":      round(ip_skor[ip], 3),
            "neden":              neden,
            "kural_karari":       "Saldırı" if kural_eslesti else "Normal",
            "model_karari":       "Şüpheli" if model_supheli else "Normal",
            "anomali_pencere":    f"{ip_anomali_say[ip]}/{ip_pencere_say[ip]}",
            "en_supheli_pencere": en_supheli.loc[ip, "pencere"],
        })

    rapor = pd.DataFrame(satirlar)

    # --- Adım 5: Sırala: önce Saldırı, sonra Şüpheli, sonra Normal; her grupta skor büyükten küçüğe ---
    sira = {"Saldırı": 0, "Şüpheli": 1, "Normal": 2}
    rapor["sira"] = rapor["etiket"].map(sira)
    rapor = rapor.sort_values(["sira", "anomali_skoru"], ascending=[True, False])
    rapor = rapor.drop(columns="sira")
    return rapor


# =====================================================================
# 5) ANA PROGRAM
# =====================================================================

def main():
    oznitelik_dosyasi = os.path.join(DATA_KLASORU, f"oznitelikler_{PENCERE_DK}dk.csv")

    if not os.path.exists(oznitelik_dosyasi):
        print(f"HATA: {oznitelik_dosyasi} bulunamadı. Önce şunu çalıştır: python src/features.py")
        return
    if not os.path.exists(KURAL_RAPORU):
        print(f"HATA: {KURAL_RAPORU} bulunamadı. Önce şunu çalıştır: python src/rules.py")
        return

    # --- Adım 1: Girdileri oku ---
    pencereler   = pd.read_csv(oznitelik_dosyasi, parse_dates=["pencere"])
    kural_raporu = pd.read_csv(KURAL_RAPORU)
    print(f"Okundu: {len(pencereler)} pencere ({PENCERE_DK} dk), {pencereler['ip'].nunique()} IP")
    print(f"Okundu: kural raporunda {len(kural_raporu)} IP")
    print()

    # --- Adım 2: Modeli eğit ve skorla ---
    pencereler = modeli_calistir(pencereler, CONTAMINATION)

    print("MODEL AYARLARI")
    print(f"  Pencere süresi : {PENCERE_DK} dakika")
    print(f"  Contamination  : {CONTAMINATION}  (pencerelerin %{CONTAMINATION * 100:g}'i anomali sayılır)")
    print(f"  Ağaç sayısı    : {AGAC_SAYISI}")
    print(f"  Anomali bulunan pencere: {pencereler['anomali_mi'].sum()} / {len(pencereler)}")
    normal_skorlar  = pencereler[~pencereler["anomali_mi"]]["anomali_skoru"]
    anomali_skorlar = pencereler[pencereler["anomali_mi"]]["anomali_skoru"]
    print(f"  Skor aralığı   : normal pencereler {normal_skorlar.min():.2f}-{normal_skorlar.max():.2f}, "
          f"anomali pencereler {anomali_skorlar.min():.2f}-{anomali_skorlar.max():.2f}")
    print()

    # --- Adım 3: Kural + model -> uyarı raporu ---
    rapor = uyari_raporu_olustur(pencereler, kural_raporu)

    os.makedirs(REPORTS_KLASORU, exist_ok=True)
    rapor.to_csv(UYARI_RAPORU, index=False, encoding="utf-8-sig")   # utf-8-sig: Excel Türkçe karakterleri doğru göstersin

    # --- Adım 4: Ekrana özet yaz ---
    print("UYARI RAPORU ÖZETİ")
    print(rapor["etiket"].value_counts().reindex(["Saldırı", "Şüpheli", "Normal"]).to_string())
    print()

    print("Uyarı verilen IP'ler (Saldırı + Şüpheli):")
    uyarilar = rapor[rapor["etiket"] != "Normal"]
    for _, satir in uyarilar.iterrows():
        print(f"  {satir['ip']:16s} {satir['etiket']:8s} skor {satir['anomali_skoru']:.3f}  "
              f"pencere {satir['anomali_pencere']:6s}  en şüpheli an: {satir['en_supheli_pencere']}")
        print(f"      Neden: {satir['neden']}")
    print()

    print("Karşılaştırma için en yüksek skorlu 3 Normal IP:")
    normaller = rapor[rapor["etiket"] == "Normal"].head(3)
    print(normaller[["ip", "etiket", "anomali_skoru", "neden"]].to_string(index=False))
    print()
    print(f"Kaydedildi: {UYARI_RAPORU}")


# Bu dosya doğrudan çalıştırılınca main() başlar.
# 7. haftada evaluate.py "from detector import modeli_calistir" yapacak; o zaman main() çalışmaz.
if __name__ == "__main__":
    main()
