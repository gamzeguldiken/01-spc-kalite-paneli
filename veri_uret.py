import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

# Her calistirmada ayni ornek veriyi uretmek icin sabit baslangic (seed)
random.seed(42)

# Cikti klasorunu ve dosya yolunu belirle
veri_klasoru = Path("data")
veri_klasoru.mkdir(exist_ok=True)
dosya_yolu = veri_klasoru / "uretim_kalite_verisi.csv"

# Ornek urun: 500 g cam kavanoz meyve receli dolum hatti (temsili ic kontrol hedefleri)
# 5 gun x 3 vardiya x 8 olcum = 120 satir veri
baslangic_tarihi = datetime(2027, 1, 6, 8, 0)  # 6 Ocak 2027, saat 08:00
vardiyalar = ["Sabah", "Aksam", "Gece"]

satirlar = []
olcum_no = 1

for gun in range(5):
    for vardiya_index, vardiya_adi in enumerate(vardiyalar):
        parti_kodu = f"P{gun + 1:02d}-{vardiya_adi[0]}"
        for olcum_index in range(8):
            # Her olcum bir oncekinden 1 saat sonra alinmis gibi tarih-saat olustur
            gecen_saat = (gun * 24) + (vardiya_index * 8) + olcum_index
            zaman = baslangic_tarihi + timedelta(hours=gecen_saat)

            # Normal uretim dagilimi (hedef deger, standart sapma)
            net_gramaj = random.gauss(500.0, 1.8)
            ph = random.gauss(3.20, 0.05)
            brix = random.gauss(65.0, 0.45)
            # Recelde nem orani yaklasik (100 - brix) civarindadir
            nem = (100.0 - brix) + random.gauss(0.0, 0.25)

            # Bilerek eklenen sapma senaryolari (SPC grafiginde yakalamak icin)
            if olcum_no in (28, 29, 30):
                # Dolum nozulunda gecici eksik dolum sapmasi
                net_gramaj -= 9.5
            elif olcum_no == 67:
                # Asitlik (pH) dozaj sapmasi
                ph += 0.32
            elif olcum_no in (95, 96):
                # Fazla buharlastirma: Brix artarken nem duser
                brix += 3.6
                nem -= 3.6

            satirlar.append([
                olcum_no,
                zaman.strftime("%Y-%m-%d %H:%M"),
                vardiya_adi,
                parti_kodu,
                round(net_gramaj, 2),
                round(ph, 2),
                round(brix, 2),
                round(nem, 2),
            ])
            olcum_no += 1

# CSV dosyasina yaz
basliklar = [
    "olcum_no",
    "tarih_saat",
    "vardiya",
    "parti_kodu",
    "net_gramaj_g",
    "ph",
    "brix",
    "nem_yuzde",
]

with open(dosya_yolu, mode="w", newline="", encoding="utf-8") as dosya:
    yazici = csv.writer(dosya)
    yazici.writerow(basliklar)
    yazici.writerows(satirlar)

print(f"Tamamlandi! {len(satirlar)} satirlik sentetik veri olusturuldu:")
print(f"Dosya konumu: {dosya_yolu}")
