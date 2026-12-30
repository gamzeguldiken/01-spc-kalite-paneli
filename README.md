# Üretim Hattı SPC ve Sapma İzleme Paneli

Gıda üretim hatlarına ait kalite kontrol ölçümlerini (net gramaj, pH, Brix, nem) analiz eden, istatistiksel proses kontrol (SPC) limitlerini ve proses yeterlilik indekslerini (`Cp` / `Cpk`) hesaplayan etkileşimli Python ve Streamlit web uygulaması.

> **Canlı Demo:** Yayın bağlantısı kampın dağıtım (deployment) aşamasında eklenecektir.

## Çözülen Problem
Üretim ve kalite kontrol birimlerinde hat ölçümlerinin Excel tablolarında manuel takip edilmesi, anlık sapmaların ve proses yeterliliğindeki düşüşlerin geç fark edilmesine yol açabilir. Bu araç, yüklenen CSV veya Excel (`.xlsx`) verisi üzerinden birkaç saniyede:
- Kontrol limitleri (UCL / LCL) dışına taşan ölçümleri tarih, vardiya ve parti koduyla listeler,
- Seçilen tolerans aralığına (LSL / USL) göre `Cp` ve `Cpk` hesaplar,
- Hatalı veya boş hücreleri program çökmeden temizleyip raporlar,
- Limit dışı sapma tablosunu CSV olarak indirilebilir çıktıya dönüştürür.

## Ekran Görüntüleri

### Panel Özeti ve KPI Kartları
![SPC Panel Özet Görünümü](assets/panel_ozet.png)

### İnteraktif SPC Kontrol Kartı
![SPC Kontrol Kartı Grafiği](assets/kontrol_karti.png)

## Kullanılan Yöntem ve Formüller
Uygulama, tekil ölçümler üzerinde örnek standart sapma ($s$, `ddof=1` — Excel `STDEV.S` karşılığı) kullanır:

- **Üst / Alt Kontrol Limitleri:**
  $$\text{UCL} = \bar{X} + 3s, \qquad \text{LCL} = \bar{X} - 3s$$
- **Proses Yeterlilik İndeksleri (belirtilen LSL / USL için):**
  $$C_p = \frac{\text{USL} - \text{LSL}}{6s}, \qquad C_{pk} = \min\left(\frac{\text{USL} - \bar{X}}{3s},\ \frac{\bar{X} - \text{LSL}}{3s}\right)$$

**Değerlendirme eşikleri (yaygın başlangıç referansı):**
- `Cpk >= 1.33`: Yeterli (İyi)
- `1.00 <= Cpk < 1.33`: Sınırda (İzlenmeli)
- `Cpk < 1.00`: Yetersiz (İyileştirme gerekir)

## Örnek Veri Seti Sonuçları (Temsili 500 g Meyve Reçeli Dolum Hattı)
`veri_uret.py` betiği 5 gün × 3 vardiya × 8 ölçüm = **120 satırlık** sentetik veri üretir ve içine kontrollü sapma senaryoları (eksik dolum, pH kayması, fazla buharlaştırma) yerleştirir:

| Parametre | Ortalama | Std. Sapma | LCL – UCL | LSL – USL (Temsili) | Cp / Cpk | Yakalanan Sapma (Ölçüm No) |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `net_gramaj_g` | 499.832 | 2.507 | 492.312 – 507.353 | 492.00 – 508.00 | 1.064 / 1.041 | 3 adet (28, 29, 30) |
| `ph` | 3.201 | 0.055 | 3.034 – 3.367 | 3.00 – 3.40 | 1.202 / 1.198 | 1 adet (67) |
| `brix` | 65.100 | 0.634 | 63.198 – 67.002 | 63.00 – 67.00 | 1.052 / 0.999 | 2 adet (95, 96) |
| `nem_yuzde` | 34.928 | 0.656 | 32.960 – 36.895 | 33.00 – 37.00 | 1.016 / 0.980 | 2 adet (95, 96) |

## Proje Dosya Yapısı
```text
01-spc-kalite-paneli/
├── assets/                   # README ekran görüntüleri
├── data/
│   └── uretim_kalite_verisi.csv  # Sentetik örnek veri (120 satır)
├── app.py                    # Streamlit web arayüzü
├── spc_analiz.py             # UCL/LCL, sapma tespiti ve Cp/Cpk hesap motoru
├── spc_grafik.py             # İnteraktif Plotly kontrol kartı modülü
├── test_spc.py               # Uç durum doğrulama testleri
├── veri_uret.py              # Sentetik üretim verisi üretici betik
└── requirements.txt          # Gerekli Python kütüphaneleri
```

## Bilgisayarda Nasıl Çalıştırılır?
```bash
# 1. Depoyu bilgisayara indir
git clone [https://github.com/gamzeguldiken/01-spc-kalite-paneli.git](https://github.com/gamzeguldiken/01-spc-kalite-paneli.git)
cd 01-spc-kalite-paneli

# 2. Sanal ortam oluştur ve aktif et (Windows PowerShell)
python -m venv .venv
.venv\Scripts\Activate.ps1

# 3. Gerekli kütüphaneleri kur
pip install -r requirements.txt

# 4. (İsteğe bağlı) Uç durum testlerini çalıştır
python test_spc.py

# 5. Web uygulamasını başlat
streamlit run app.py
```

## Kullanılan Teknolojiler
Python, Pandas, Plotly, Streamlit, OpenPyXL, Git & GitHub.

## Sınırlılıklar ve Doğrulama Notu
- Bu projede kullanılan veri seti ve varsayılan LSL/USL limitleri **tamamen sentetik ve temsili iç kontrol hedefleridir**; yasal mevzuat veya resmi gıda güvenliği sınırı yerine geçmez.
- Hesaplamalarda tekil ölçümlerden genel örnek standart sapma ($s$) kullanıldığı için yeterlilik sonuçları teknik SPC literatüründe $P_p / P_{pk}$ (genel performans) yaklaşımına karşılık gelir.
- Bu araç **karar destek** amaçlıdır; gerçek üretim veya kalite kararları onaylı standartlar, kalibre edilmiş ölçüm sistemleri ve yetkili mühendislik doğrulamasıyla verilmelidir.
