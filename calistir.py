# calistir.py  —  Bütün sistemi tek komutla çalıştırır (canlı demo)
#
# Aşağıdaki dosyaları sırayla çalıştırır. Her adım bir öncekinin çıktısını okur.
# Çalıştırma (proje klasöründeyken): python calistir.py

import subprocess
import sys

adimlar = [
    "tools/normal_trafik_uret.py",     # Hafta 1: normal trafik üret
    "tools/saldiri_uret.py",           # Hafta 2: saldırıları ekle, cevap anahtarını yaz
    "tools/parser_testi.py",           # Hafta 3: ayrıştırıcıyı test et
    "src/parser.py",                   # Hafta 3: logu tabloya çevir
    "src/features.py",                 # Hafta 4: öznitelikleri hesapla
    "tools/oznitelik_grafikleri.py",   # Hafta 4: öznitelik grafikleri
    "tools/kural_testi.py",            # Hafta 5: kuralları test et
    "src/rules.py",                    # Hafta 5: kural tabanlı filtre
    "src/detector.py",                 # Hafta 6: Isolation Forest + uyarı raporu
    "src/evaluate.py",                 # Hafta 7: başarı ölçümü
]

for dosya in adimlar:
    print()
    print("#" * 80)
    print("# ÇALIŞIYOR:", dosya)
    print("#" * 80)

    # sys.executable = şu an çalışan Python (venv açıksa venv'in Python'u)
    sonuc = subprocess.run([sys.executable, dosya])

    if sonuc.returncode != 0:          # 0 değilse dosya hata verdi
        print()
        print("HATA:", dosya, "çalışırken hata oluştu, sonraki adımlar çalıştırılmadı.")
        print("İpucu: venv açık mı? (satırın başında (venv) yazmalı) -> venv\\Scripts\\activate")
        sys.exit(1)

print()
print("Bütün adımlar tamamlandı. Uyarı raporu: reports/uyari_raporu.csv")
