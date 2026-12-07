# =====================================================================
# calistir.py  —  BÜTÜN SİSTEMİ TEK KOMUTLA ÇALIŞTIRIR (canlı demo)
# ---------------------------------------------------------------------
# GÖREV : 1-7. haftaların bütün betiklerini doğru sırayla çalıştırmak
#         ve sonunda uyarı raporunu ve başarı sonuçlarını özetlemek.
#
# ÇALIŞTIRMA :
#   python calistir.py               -> kısa çıktı: her adım için tek satır + sonuç özeti
#   python calistir.py --ayrintili   -> her adımın kendi çıktısını da gösterir
# =====================================================================

import os
import sys
import time
import subprocess

import pandas as pd


# =====================================================================
# 1) AYARLAR
# =====================================================================

PROJE_KLASORU   = os.path.dirname(os.path.abspath(__file__))   # ...\log-anomali-tespiti
REPORTS_KLASORU = os.path.join(PROJE_KLASORU, "reports")

# Çalıştırılacak adımlar, sırasıyla:  (hafta, açıklama, dosya)
ADIMLAR = [
    ("Hafta 1", "Normal trafik üretimi",             os.path.join("tools", "normal_trafik_uret.py")),
    ("Hafta 2", "Saldırı ekleme + cevap anahtarı",   os.path.join("tools", "saldiri_uret.py")),
    ("Hafta 3", "Ayrıştırıcı testi",                 os.path.join("tools", "parser_testi.py")),
    ("Hafta 3", "Log ayrıştırma",                    os.path.join("src", "parser.py")),
    ("Hafta 4", "Öznitelik çıkarımı",                os.path.join("src", "features.py")),
    ("Hafta 4", "Öznitelik grafikleri",              os.path.join("tools", "oznitelik_grafikleri.py")),
    ("Hafta 5", "Kural testi",                       os.path.join("tools", "kural_testi.py")),
    ("Hafta 5", "Kural tabanlı filtre",              os.path.join("src", "rules.py")),
    ("Hafta 6", "Isolation Forest + uyarı raporu",   os.path.join("src", "detector.py")),
    ("Hafta 7", "Başarı ölçümü ve deneyler",         os.path.join("src", "evaluate.py")),
]


# =====================================================================
# 2) TEK BİR ADIMI ÇALIŞTIRAN FONKSİYON
# =====================================================================

def adimi_calistir(dosya, ayrintili):
    """Bir Python dosyasını, şu an kullanılan Python ile çalıştırır.
    Başarılıysa True, hata verdiyse False döndürür."""
    tam_yol = os.path.join(PROJE_KLASORU, dosya)

    # sys.executable: şu an çalışan Python (venv açıksa venv'in Python'u)
    komut = [sys.executable, tam_yol]

    # Alt programın Türkçe karakterleri bozmadan yazması için
    ortam = dict(os.environ)
    ortam["PYTHONIOENCODING"] = "utf-8"

    if ayrintili:
        # Çıktıyı doğrudan ekrana bırak
        sonuc = subprocess.run(komut, cwd=PROJE_KLASORU, env=ortam)
        return sonuc.returncode == 0

    # Kısa mod: çıktıyı yakala, sadece hata olursa göster
    sonuc = subprocess.run(komut, cwd=PROJE_KLASORU, env=ortam, capture_output=True)
    if sonuc.returncode != 0:
        print(sonuc.stdout.decode("utf-8", errors="replace")[-2000:])
        print(sonuc.stderr.decode("utf-8", errors="replace")[-2000:])
        return False
    return True


# =====================================================================
# 3) SONUÇ ÖZETİ
# =====================================================================

def ozet_yaz():
    """Uyarı raporundan uyarı verilen IP'leri, sonuç tablosundan ana sonucu yazar."""
    # detector.py'deki varsayılan ayarları oku (pencere süresi ve contamination)
    sys.path.insert(0, os.path.join(PROJE_KLASORU, "src"))
    from detector import PENCERE_DK, CONTAMINATION

    rapor = pd.read_csv(os.path.join(REPORTS_KLASORU, "uyari_raporu.csv"))
    sonuclar = pd.read_csv(os.path.join(REPORTS_KLASORU, "sonuc_tablosu.csv"))

    print()
    print("=" * 90)
    print("UYARI RAPORU  (reports/uyari_raporu.csv)")
    print("=" * 90)
    print(rapor["etiket"].value_counts().reindex(["Saldırı", "Şüpheli", "Normal"]).to_string())
    print()
    uyarilar = rapor[rapor["etiket"] != "Normal"]
    for _, satir in uyarilar.iterrows():
        print(f"  {satir['ip']:16s} {satir['etiket']:8s} skor {satir['anomali_skoru']:.3f}")
        print(f"      Neden: {satir['neden']}")

    print()
    print("=" * 90)
    print(f"BAŞARI  ({PENCERE_DK} dk pencere, contamination {CONTAMINATION})  -  hedef: F1 >= 0,80 ve FP oranı <= %2")
    print("=" * 90)
    ana = sonuclar[(sonuclar["pencere_dk"] == PENCERE_DK) & (sonuclar["contamination"] == CONTAMINATION)]
    sutunlar = ["yapilandirma", "TP", "FP", "FN", "precision", "recall", "f1", "fp_orani", "hedef_saglandi"]
    print(ana[sutunlar].to_string(index=False))
    print()
    print("Grafikler ve tablolar: reports klasörü")


# =====================================================================
# 4) ANA PROGRAM
# =====================================================================

def main():
    ayrintili = "--ayrintili" in sys.argv       # komutta --ayrintili yazıldı mı?

    print("LOG ANOMALİ TESPİTİ  -  bütün adımlar çalıştırılıyor")
    print(f"Python: {sys.executable}")
    print()

    baslangic = time.time()
    for i in range(len(ADIMLAR)):
        hafta, aciklama, dosya = ADIMLAR[i]
        if ayrintili:
            print()
            print("#" * 90)
            print(f"# ADIM {i + 1}/{len(ADIMLAR)}  {hafta}: {aciklama}  ({dosya})")
            print("#" * 90)

        adim_baslangic = time.time()
        basarili = adimi_calistir(dosya, ayrintili)
        sure = time.time() - adim_baslangic

        if not basarili:
            print(f"[HATA]  {i + 1:2d}. {hafta}  {aciklama:34s} ({dosya})")
            print()
            print("Bu adım hata verdi; sonraki adımlar çalıştırılmadı.")
            print("İpucu: venv açık mı? (satırın başında (venv) yazmalı)  ->  venv\\Scripts\\activate")
            return
        if not ayrintili:
            print(f"[TAMAM] {i + 1:2d}. {hafta}  {aciklama:34s} {sure:5.1f} sn")

    print()
    print(f"Bütün adımlar {time.time() - baslangic:.1f} saniyede tamamlandı.")
    ozet_yaz()


if __name__ == "__main__":
    main()
