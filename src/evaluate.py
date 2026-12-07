# =====================================================================
# evaluate.py  —  ADIM 4: DOĞRULAMA VE BAŞARI ÖLÇÜMÜ
# ---------------------------------------------------------------------
# GÖREV : Sistemin kararlarını cevap anahtarıyla (etiketler.csv)
#         karşılaştırıp başarısını ölçmek.
#   1) Karmaşıklık matrisi ve Precision, Recall, F1, False Positive oranı
#   2) Üç yapılandırmanın karşılaştırılması:
#        yalnızca kural  /  yalnızca model  /  hibrit (ikisi birlikte)
#   3) Ayar denemeleri: contamination (%0,5 - %1 - %2) x pencere (1 - 5 dk)
#   4) Yanlış alarmların ve kaçırılan saldırıların tek tek listelenmesi
#
#   GİRDİ : data/oznitelikler_1dk.csv, data/oznitelikler_5dk.csv  (features.py)
#           reports/kural_eslesme_raporu.csv                      (rules.py)
#           data/etiketler.csv   (CEVAP ANAHTARI - projede ilk kez burada okunuyor)
#   ÇIKTI : reports/sonuc_tablosu.csv          (bütün deneylerin metrikleri)
#           reports/hata_incelemesi.csv        (her yanlış alarm ve kaçırılan saldırı)
#           reports/karmasiklik_matrisleri.png
#           reports/yapilandirma_karsilastirmasi.png
#           reports/ayar_denemeleri.png
#           reports/anomali_skorlari.png
#
# ÇALIŞTIRMA : python src/evaluate.py
# =====================================================================

import os

import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from sklearn.metrics import confusion_matrix, precision_score, recall_score, f1_score

# 6. haftanın fonksiyonlarını ve varsayılan ayarlarını kullanıyoruz.
# (evaluate.py ile detector.py aynı klasörde olduğu için doğrudan import edilebilir)
from detector import modeli_calistir, uyari_raporu_olustur, PENCERE_DK, CONTAMINATION


# =====================================================================
# 1) AYARLAR
# =====================================================================

BU_DOSYA        = os.path.abspath(__file__)         # ...\log-anomali-tespiti\src\evaluate.py
SRC_KLASORU     = os.path.dirname(BU_DOSYA)         # ...\log-anomali-tespiti\src
PROJE_KLASORU   = os.path.dirname(SRC_KLASORU)      # ...\log-anomali-tespiti
DATA_KLASORU    = os.path.join(PROJE_KLASORU, "data")
REPORTS_KLASORU = os.path.join(PROJE_KLASORU, "reports")

ETIKET_DOSYASI = os.path.join(DATA_KLASORU, "etiketler.csv")
KURAL_RAPORU   = os.path.join(REPORTS_KLASORU, "kural_eslesme_raporu.csv")
SONUC_TABLOSU  = os.path.join(REPORTS_KLASORU, "sonuc_tablosu.csv")
HATA_TABLOSU   = os.path.join(REPORTS_KLASORU, "hata_incelemesi.csv")

# Denenecek ayarlar (raporundaki deney tasarımı)
PENCERELER             = [1, 5]                  # dakika
CONTAMINATION_DEGERLERI = [0.005, 0.01, 0.02]    # %0,5 - %1 - %2

# Projenin başarı hedefleri (raporundaki 4. hedef)
HEDEF_F1 = 0.80
HEDEF_FP = 0.02     # False Positive oranı en fazla %2

# Üç yapılandırma: her biri uyarı raporundaki hangi sütuna bakıyor?
#   Yalnızca kural : kural_karari sütunu "Saldırı" ise saldırgan say
#   Yalnızca model : model_karari sütunu "Şüpheli" ise saldırgan say
#   Hibrit         : etiket "Normal" değilse (Saldırı veya Şüpheli) saldırgan say
YAPILANDIRMALAR = ["Yalnızca kural", "Yalnızca model", "Hibrit"]

# Grafik renkleri (renk körlüğüne uygun, sınanmış palet)
MAVI    = "#257de0"
TURUNCU = "#f47230"
YESIL   = "#00b894"
GRI     = "#b3b3b3"
YAZI    = "#191919"
SOLUK   = "#666666"
CIZGI   = "#e6e6e6"


# =====================================================================
# 2) BİR YAPILANDIRMANIN TAHMİNLERİNİ ÇIKARAN FONKSİYON
# =====================================================================

def tahminleri_al(rapor, yapilandirma):
    """Uyarı raporundan, seçilen yapılandırmaya göre her IP için
    1 (saldırgan dedi) veya 0 (normal dedi) listesi çıkarır."""
    if yapilandirma == "Yalnızca kural":
        saldirgan_mi = rapor["kural_karari"] == "Saldırı"
    elif yapilandirma == "Yalnızca model":
        saldirgan_mi = rapor["model_karari"] == "Şüpheli"
    else:  # Hibrit
        saldirgan_mi = rapor["etiket"] != "Normal"
    return saldirgan_mi.astype(int)       # True/False -> 1/0


# =====================================================================
# 3) METRİKLERİ HESAPLAYAN FONKSİYON
# =====================================================================

def metrikleri_hesapla(gercek, tahmin):
    """gercek : her IP için 1 (gerçekten saldırgan) / 0 (gerçekten normal)
       tahmin : her IP için 1 (sistem saldırgan dedi) / 0 (sistem normal dedi)

    Karmaşıklık matrisinin 4 hücresi:
       TP (Doğru Pozitif)  : saldırgana saldırgan dedi      -> doğru
       FN (Yanlış Negatif) : saldırgana normal dedi         -> KAÇIRILAN SALDIRI
       FP (Yanlış Pozitif) : normale saldırgan dedi         -> YANLIŞ ALARM
       TN (Doğru Negatif)  : normale normal dedi            -> doğru
    """
    # labels=[0, 1]: matrisin sırası önce "normal", sonra "saldırgan" olsun.
    # .ravel() 2x2 matrisi düz bir sıraya çevirir: TN, FP, FN, TP
    tn, fp, fn, tp = confusion_matrix(gercek, tahmin, labels=[0, 1]).ravel()

    # zero_division=0: sistem hiç kimseye "saldırgan" demezse 0'a bölme hatası yerine 0 yaz
    precision = precision_score(gercek, tahmin, zero_division=0)    # TP / (TP + FP)
    recall    = recall_score(gercek, tahmin, zero_division=0)       # TP / (TP + FN)
    f1        = f1_score(gercek, tahmin, zero_division=0)           # ikisinin dengeli ortalaması
    fp_orani  = fp / (fp + tn)                                      # masumların yüzde kaçı yanlış alarm aldı

    return {
        "TP": int(tp), "FP": int(fp), "FN": int(fn), "TN": int(tn),
        "precision": round(precision, 3),
        "recall":    round(recall, 3),
        "f1":        round(f1, 3),
        "fp_orani":  round(fp_orani, 4),
    }


# =====================================================================
# 4) TEK BİR DENEYİ ÇALIŞTIRAN FONKSİYON
# =====================================================================

def deney_calistir(pencere_dk, contamination, kural_raporu, etiketler):
    """Bir pencere süresi ve bir contamination değeriyle bütün sistemi çalıştırır.

    Döndürür: (pencereler, rapor)
        pencereler : her pencerenin anomali skoru (grafik için)
        rapor      : 6. haftadaki uyarı raporu + "gercek" ve "gercek_tur" sütunları
    """
    dosya = os.path.join(DATA_KLASORU, f"oznitelikler_{pencere_dk}dk.csv")
    pencereler = pd.read_csv(dosya, parse_dates=["pencere"])

    # 6. haftanın iki fonksiyonu: modeli çalıştır, uyarı raporunu oluştur
    pencereler = modeli_calistir(pencereler, contamination)
    rapor = uyari_raporu_olustur(pencereler, kural_raporu)

    # Cevap anahtarını rapora ekle.  IP -> saldırı türü sözlüğü:
    ip_tur = dict(zip(etiketler["ip"], etiketler["saldiri_turu"]))
    rapor["gercek_tur"] = rapor["ip"].map(ip_tur).fillna("normal")   # listede yoksa "normal"
    rapor["gercek"] = (rapor["gercek_tur"] != "normal").astype(int)   # 1 = gerçekten saldırgan
    return pencereler, rapor


def hatalari_bul(rapor, yapilandirma, pencere_dk, contamination):
    """Bir deneydeki yanlış alarmları (FP) ve kaçırılan saldırıları (FN) listeler."""
    tahmin = tahminleri_al(rapor, yapilandirma)
    satirlar = []
    for i in range(len(rapor)):
        satir = rapor.iloc[i]
        if satir["gercek"] == 0 and tahmin.iloc[i] == 1:
            hata_turu = "Yanlış alarm (FP)"
        elif satir["gercek"] == 1 and tahmin.iloc[i] == 0:
            hata_turu = "Kaçırılan saldırı (FN)"
        else:
            continue            # doğru karar -> listeye ekleme
        satirlar.append({
            "pencere_dk":    pencere_dk,
            "contamination": contamination,
            "yapilandirma":  yapilandirma,
            "hata_turu":     hata_turu,
            "ip":            satir["ip"],
            "gercek_tur":    satir["gercek_tur"],
            "anomali_skoru": satir["anomali_skoru"],
            "kural_karari":  satir["kural_karari"],
            "model_karari":  satir["model_karari"],
            "sistemin_nedeni": satir["neden"],
        })
    return satirlar


# =====================================================================
# 5) GRAFİKLER
# =====================================================================

def virgullu_yaz(deger, konum):
    """Eksendeki sayıları Türkçe yazar: 0.8 -> '0,8'"""
    return f"{deger:g}".replace(".", ",")


def eksen_sadelestir(eksen):
    """Grafikteki gereksiz çizgileri kaldırır, yazıları sakinleştirir."""
    for kenar in ["top", "right", "left"]:
        eksen.spines[kenar].set_visible(False)
    eksen.spines["bottom"].set_color(SOLUK)
    eksen.tick_params(colors=SOLUK, length=0)
    eksen.grid(axis="y", color=CIZGI, linewidth=1)
    eksen.set_axisbelow(True)
    eksen.yaxis.set_major_formatter(FuncFormatter(virgullu_yaz))


def karmasiklik_matrisleri_ciz(sonuclar, kayit_yolu):
    """Varsayılan ayardaki 3 yapılandırmanın karmaşıklık matrislerini yan yana çizer."""
    sekil, eksenler = plt.subplots(1, 3, figsize=(13, 4.4))
    for i in range(3):
        s = sonuclar[i]
        eksen = eksenler[i]
        # Hücreler: [satır, sütun] = [gerçek, tahmin]
        hucreler = [
            (0, 0, "TP", s["TP"], True),  (0, 1, "FN", s["FN"], False),
            (1, 0, "FP", s["FP"], False), (1, 1, "TN", s["TN"], True),
        ]
        for satir, sutun, ad, deger, dogru_mu in hucreler:
            if dogru_mu:
                renk = "#cce3fd"                       # doğru karar: açık mavi
            elif deger > 0:
                renk = "#fdd9c6"                       # hata VAR: açık turuncu
            else:
                renk = "#f5f5f5"                       # hata hücresi ama 0: gri
            eksen.add_patch(plt.Rectangle((sutun, satir), 0.96, 0.96, color=renk))
            eksen.text(sutun + 0.48, satir + 0.36, str(deger), ha="center", va="center",
                       fontsize=24, fontweight="bold", color=YAZI)
            eksen.text(sutun + 0.48, satir + 0.7, ad, ha="center", va="center",
                       fontsize=11, color=SOLUK)
        eksen.set_xlim(0, 2)
        eksen.set_ylim(2, 0)                            # üst satır = gerçekte saldırgan
        eksen.set_xticks([0.48, 1.48])
        eksen.set_xticklabels(["Saldırgan dedi", "Normal dedi"], fontsize=10, color=SOLUK)
        eksen.set_yticks([0.48, 1.48])
        if i == 0:
            eksen.set_yticklabels(["Gerçekte\nsaldırgan (4)", "Gerçekte\nnormal (200)"],
                                  fontsize=10, color=SOLUK)
        else:
            eksen.set_yticklabels([])
        eksen.tick_params(length=0)
        for kenar in eksen.spines.values():
            kenar.set_visible(False)
        eksen.set_title(f"{s['yapilandirma']}\nF1 = {s['f1']:.2f}".replace(".", ","),
                        fontsize=12, color=YAZI)
    sekil.suptitle(f"Karmaşıklık matrisleri ({PENCERE_DK} dk pencere, contamination %{CONTAMINATION * 100:g})",
                   fontsize=13, color=YAZI)
    sekil.tight_layout()
    sekil.savefig(kayit_yolu, dpi=150)
    plt.close(sekil)


def yapilandirma_grafigi_ciz(sonuclar, kayit_yolu):
    """3 yapılandırmanın Precision, Recall ve F1 değerlerini gruplanmış çubuklarla çizer."""
    metrikler = [("precision", "Precision", MAVI), ("recall", "Recall", TURUNCU), ("f1", "F1", YESIL)]
    sekil, eksen = plt.subplots(figsize=(9, 5))
    genislik = 0.24
    for j in range(len(metrikler)):
        anahtar, ad, renk = metrikler[j]
        for i in range(len(sonuclar)):
            x = i + (j - 1) * (genislik + 0.02)
            deger = sonuclar[i][anahtar]
            eksen.bar(x, deger, width=genislik, color=renk, label=ad if i == 0 else None)
            if anahtar == "f1":                        # sadece F1'in değerini yaz (ana ölçüt)
                eksen.text(x, deger + 0.02, f"{deger:.2f}".replace(".", ","),
                           ha="center", fontsize=10, color=YAZI)
    eksen.axhline(HEDEF_F1, color=SOLUK, linestyle="--", linewidth=1, label="Hedef F1 = 0,80")
    eksen.set_xticks(range(len(sonuclar)))
    eksen.set_xticklabels([s["yapilandirma"] for s in sonuclar], fontsize=11, color=YAZI)
    eksen.set_ylim(0, 1.16)
    eksen.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    eksen_sadelestir(eksen)
    eksen.legend(frameon=False, loc="upper left", ncol=4, fontsize=10)
    fp_metni = ", ".join(f"{s['yapilandirma'].lower()} %{s['fp_orani'] * 100:g}" for s in sonuclar)
    eksen.set_title(f"Üç yapılandırmanın karşılaştırması ({PENCERE_DK} dk, contamination %{CONTAMINATION * 100:g})\n"
                    f"Yanlış alarm oranı: {fp_metni}", fontsize=12, color=YAZI)
    sekil.tight_layout()
    sekil.savefig(kayit_yolu, dpi=150)
    plt.close(sekil)


def ayar_grafigi_ciz(tablo, kayit_yolu):
    """Hibrit sistemin F1 ve yanlış alarm oranını, contamination ve pencere süresine göre çizer.
    İki ayrı panel: soldaki F1, sağdaki yanlış alarm oranı (ölçekleri farklı olduğu için)."""
    hibrit = tablo[tablo["yapilandirma"] == "Hibrit"]
    x_etiketleri = [f"%{c * 100:g}".replace(".", ",") for c in CONTAMINATION_DEGERLERI]
    sekil, (sol, sag) = plt.subplots(1, 2, figsize=(12, 4.6))
    # 1 dk: kalın düz çizgi, 5 dk: ince kesikli çizgi. İki çizgi aynı değerlerde
    # üst üste bindiğinde ikisi de görünsün diye çizgi tipleri farklı.
    stiller = {1: (MAVI, "-", 4, 11), 5: (TURUNCU, "--", 2, 7)}

    for pencere_dk in PENCERELER:
        satirlar = hibrit[hibrit["pencere_dk"] == pencere_dk]
        f1_degerleri = list(satirlar["f1"])
        fp_degerleri = list(satirlar["fp_orani"] * 100)
        renk, cizgi, kalinlik, nokta = stiller[pencere_dk]
        ad = f"{pencere_dk} dk pencere"
        sol.plot(x_etiketleri, f1_degerleri, color=renk, linestyle=cizgi, linewidth=kalinlik,
                 marker="o", markersize=nokta, label=ad)
        sag.plot(x_etiketleri, fp_degerleri, color=renk, linestyle=cizgi, linewidth=kalinlik,
                 marker="o", markersize=nokta, label=ad)

    sol.axhline(HEDEF_F1, color=SOLUK, linestyle=":", linewidth=1.5, label="Hedef: en az 0,80")
    sol.set_ylim(0, 1.08)
    sol.set_title("F1-Skoru (yüksek = iyi)", fontsize=12, color=YAZI)

    sag.axhline(HEDEF_FP * 100, color=SOLUK, linestyle=":", linewidth=1.5, label="Hedef: en fazla %2")
    sag.set_ylim(-0.2, max(4, hibrit["fp_orani"].max() * 100 + 0.6))
    sag.set_title("Yanlış alarm oranı, % (düşük = iyi)", fontsize=12, color=YAZI)

    for eksen in [sol, sag]:
        eksen_sadelestir(eksen)
        eksen.set_xlabel("contamination", fontsize=10, color=SOLUK)
    sol.legend(frameon=False, fontsize=10, loc="lower left")
    sag.legend(frameon=False, fontsize=10, loc="upper left")
    sekil.suptitle("Hibrit sistem: ayarların sonuca etkisi", fontsize=13, color=YAZI)
    sekil.tight_layout()
    sekil.savefig(kayit_yolu, dpi=150)
    plt.close(sekil)


def skor_grafigi_ciz(pencereler, etiketler, kayit_yolu):
    """Her pencerenin anomali skorunu, gerçek grubuna göre bir satırda nokta olarak çizer.
    Turuncu = model anomali dedi, gri = model normal dedi."""
    ip_tur = dict(zip(etiketler["ip"], etiketler["saldiri_turu"]))
    pencereler = pencereler.copy()
    pencereler["grup"] = pencereler["ip"].map(ip_tur).fillna("normal")
    gruplar = ["normal", "sqli_xss", "gece_veri_cekme", "brute_force", "dizin_tarama"]
    adlar = ["Normal kullanıcılar", "SQLi / XSS", "Gece veri çekme", "Brute-force", "Dizin tarama"]
    esik = pencereler[pencereler["anomali_mi"]]["anomali_skoru"].min()   # şüphe sınırı

    sekil, eksen = plt.subplots(figsize=(10, 4.6))
    for i in range(len(gruplar)):
        satirlar = pencereler[pencereler["grup"] == gruplar[i]]
        normal_denen = satirlar[~satirlar["anomali_mi"]]
        anomali_denen = satirlar[satirlar["anomali_mi"]]
        # Noktalar üst üste binmesin diye dikeyde hafifçe dağıt (sabit, rastgele değil)
        kaydirma_n = [((k % 9) - 4) * 0.04 for k in range(len(normal_denen))]
        kaydirma_a = [((k % 9) - 4) * 0.04 for k in range(len(anomali_denen))]
        eksen.scatter(normal_denen["anomali_skoru"], [i + k for k in kaydirma_n],
                      s=16, color=GRI, alpha=0.7, edgecolors="none")
        eksen.scatter(anomali_denen["anomali_skoru"], [i + k for k in kaydirma_a],
                      s=40, color=TURUNCU, edgecolors="white", linewidths=1)
    eksen.axvline(esik, color=YAZI, linestyle="--", linewidth=1)
    eksen.text(esik + 0.004, -0.55, f"şüphe sınırı ≈ {esik:.2f}".replace(".", ","),
               fontsize=9, color=YAZI)
    eksen.set_ylim(-0.75, len(gruplar) - 0.5)
    eksen.set_xlabel("Anomali skoru (1'e yaklaştıkça daha şüpheli)", fontsize=10, color=SOLUK)
    eksen_sadelestir(eksen)
    # y ekseninde sayı değil grup adları olsun (sadeleştirmeden SONRA yazılmalı)
    eksen.set_yticks(range(len(gruplar)))
    eksen.set_yticklabels(adlar, fontsize=10, color=YAZI)
    eksen.xaxis.set_major_formatter(FuncFormatter(virgullu_yaz))
    eksen.grid(axis="y", visible=False)
    eksen.grid(axis="x", color=CIZGI)
    eksen.scatter([], [], s=40, color=TURUNCU, label="Model: anomali")
    eksen.scatter([], [], s=16, color=GRI, label="Model: normal")
    eksen.legend(frameon=False, loc="upper left", fontsize=9)
    eksen.set_title(f"Pencerelerin anomali skorları ({PENCERE_DK} dk pencere, her nokta bir IP'nin bir dakikası)",
                    fontsize=12, color=YAZI)
    sekil.tight_layout()
    sekil.savefig(kayit_yolu, dpi=150)
    plt.close(sekil)


# =====================================================================
# 6) ANA PROGRAM
# =====================================================================

def main():
    for dosya in [ETIKET_DOSYASI, KURAL_RAPORU]:
        if not os.path.exists(dosya):
            print(f"HATA: {dosya} bulunamadı. Önceki adımları sırayla çalıştır.")
            return

    etiketler    = pd.read_csv(ETIKET_DOSYASI)
    kural_raporu = pd.read_csv(KURAL_RAPORU)
    print(f"Cevap anahtarı: {len(etiketler)} saldırgan IP")
    print()

    # --- Adım 1: Bütün deneyleri çalıştır (2 pencere x 3 contamination = 6 deney) ---
    sonuc_satirlari = []
    hata_satirlari = []
    for pencere_dk in PENCERELER:
        for contamination in CONTAMINATION_DEGERLERI:
            pencereler, rapor = deney_calistir(pencere_dk, contamination, kural_raporu, etiketler)

            for yapilandirma in YAPILANDIRMALAR:
                tahmin = tahminleri_al(rapor, yapilandirma)
                metrik = metrikleri_hesapla(rapor["gercek"], tahmin)
                hedef = metrik["f1"] >= HEDEF_F1 and metrik["fp_orani"] <= HEDEF_FP
                satir = {"pencere_dk": pencere_dk, "contamination": contamination,
                         "yapilandirma": yapilandirma}
                satir.update(metrik)                       # metrikleri aynı satıra ekle
                satir["hedef_saglandi"] = "Evet" if hedef else "Hayır"
                sonuc_satirlari.append(satir)
                hata_satirlari.extend(hatalari_bul(rapor, yapilandirma, pencere_dk, contamination))

            # Varsayılan ayardaki pencereleri skor grafiği için sakla
            if pencere_dk == PENCERE_DK and contamination == CONTAMINATION:
                varsayilan_pencereler = pencereler

    tablo = pd.DataFrame(sonuc_satirlari)
    hatalar = pd.DataFrame(hata_satirlari)

    # --- Adım 2: Tabloları kaydet ---
    os.makedirs(REPORTS_KLASORU, exist_ok=True)
    tablo.to_csv(SONUC_TABLOSU, index=False, encoding="utf-8-sig")
    hatalar.to_csv(HATA_TABLOSU, index=False, encoding="utf-8-sig")

    # --- Adım 3: Ana sonuç: varsayılan ayarda 3 yapılandırma ---
    varsayilan = tablo[(tablo["pencere_dk"] == PENCERE_DK) & (tablo["contamination"] == CONTAMINATION)]
    print("=" * 100)
    print(f"ANA SONUÇ  ({PENCERE_DK} dk pencere, contamination {CONTAMINATION})")
    print("=" * 100)
    sutunlar = ["yapilandirma", "TP", "FP", "FN", "TN", "precision", "recall", "f1", "fp_orani", "hedef_saglandi"]
    print(varsayilan[sutunlar].to_string(index=False))
    print()

    # --- Adım 4: Ayar denemeleri ---
    print("=" * 100)
    print("AYAR DENEMELERİ  (6 deney x 3 yapılandırma)")
    print("=" * 100)
    print(tablo[["pencere_dk", "contamination"] + sutunlar].to_string(index=False))
    print()

    # --- Adım 5: Hata incelemesi (hibrit sistem, her ayar) ---
    print("=" * 100)
    print("HATA İNCELEMESİ  (hibrit sistem)")
    print("=" * 100)
    hibrit_hatalar = hatalar[hatalar["yapilandirma"] == "Hibrit"]
    for pencere_dk in PENCERELER:
        for contamination in CONTAMINATION_DEGERLERI:
            secim = hibrit_hatalar[(hibrit_hatalar["pencere_dk"] == pencere_dk) &
                                   (hibrit_hatalar["contamination"] == contamination)]
            print(f"{pencere_dk} dk, contamination {contamination}: {len(secim)} hata")
            for _, h in secim.iterrows():
                print(f"   {h['hata_turu']:22s} {h['ip']:16s} gerçek: {h['gercek_tur']:16s} "
                      f"skor {h['anomali_skoru']:.3f}  neden: {h['sistemin_nedeni']}")
    print()

    # --- Adım 6: Grafikler ---
    varsayilan_liste = varsayilan.to_dict("records")       # tablo satırlarını sözlük listesine çevir
    karmasiklik_matrisleri_ciz(varsayilan_liste, os.path.join(REPORTS_KLASORU, "karmasiklik_matrisleri.png"))
    yapilandirma_grafigi_ciz(varsayilan_liste, os.path.join(REPORTS_KLASORU, "yapilandirma_karsilastirmasi.png"))
    ayar_grafigi_ciz(tablo, os.path.join(REPORTS_KLASORU, "ayar_denemeleri.png"))
    skor_grafigi_ciz(varsayilan_pencereler, etiketler, os.path.join(REPORTS_KLASORU, "anomali_skorlari.png"))

    print(f"Kaydedildi: {SONUC_TABLOSU}")
    print(f"Kaydedildi: {HATA_TABLOSU}")
    for ad in ["karmasiklik_matrisleri", "yapilandirma_karsilastirmasi", "ayar_denemeleri", "anomali_skorlari"]:
        print(f"Kaydedildi: {os.path.join(REPORTS_KLASORU, ad + '.png')}")


if __name__ == "__main__":
    main()
