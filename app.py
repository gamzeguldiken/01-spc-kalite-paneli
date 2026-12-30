from pathlib import Path
import pandas as pd
import streamlit as st

from spc_analiz import (
    VARSAYILAN_LIMITLER,
    kontrol_limitleri_hesapla,
    sapmalari_bul,
    veri_yukle,
    yeterlilik_hesapla,
)
from spc_grafik import kontrol_karti_olustur


# Sayfa basligi ve genis ekran duzeni
st.set_page_config(
    page_title="SPC Kalite Kontrol Paneli",
    page_icon="📊",
    layout="wide",
)

ORNEK_VERI_YOLU = Path("data") / "uretim_kalite_verisi.csv"


def yuklenen_veriyi_oku(dosya) -> pd.DataFrame:
    """Yuklenen CSV veya Excel (.xlsx) dosyasini tabloya donusturur."""
    dosya_adi = dosya.name.lower()
    if dosya_adi.endswith(".xlsx"):
        return pd.read_excel(dosya)
    if dosya_adi.endswith(".csv"):
        # sep=None hem virgul (,) hem Turkce Excel noktali virgul (;) ayracini algilar
        return pd.read_csv(dosya, encoding="utf-8-sig", sep=None, engine="python")
    raise ValueError("Yalnizca CSV veya Excel (.xlsx) dosyalari desteklenir.")


# --- Ust Baslik ---
st.title("Üretim Hattı SPC ve Sapma İzleme Paneli")
st.caption(
    "Gıda üretim hattı kalite ölçümleri için istatistiksel proses kontrol (UCL/LCL), "
    "yeterlilik indeksleri (Cp/Cpk) ve interaktif sapma izleme aracı."
)

# --- Sol Menu (Sidebar) ---
st.sidebar.header("1. Veri Kaynağı")
veri_kaynagi = st.sidebar.radio(
    "Kullanılacak veriyi seçin:",
    ("Örnek reçel hattı verisi (CSV)", "Kendi CSV / Excel dosyamı yükle"),
)

df = None
if veri_kaynagi == "Örnek reçel hattı verisi (CSV)":
    try:
        df = veri_yukle(ORNEK_VERI_YOLU)
        st.sidebar.success(f"Örnek veri yüklendi ({len(df)} satır).")
    except FileNotFoundError:
        st.error(
            f"Örnek veri bulunamadı: `{ORNEK_VERI_YOLU}`. "
            "Önce terminalde `python veri_uret.py` komutunu çalıştırın."
        )
        st.stop()
else:
    yuklenen_dosya = st.sidebar.file_uploader(
        "CSV veya Excel (.xlsx) dosyası seçin",
        type=["csv", "xlsx"],
    )
    if yuklenen_dosya is None:
        st.info(
            "Analize başlamak için sol menüden bir CSV/Excel dosyası yükleyin "
            "veya örnek veri seçeneğine geçin."
        )
        st.stop()
    try:
        df = yuklenen_veriyi_oku(yuklenen_dosya)
        st.sidebar.success(f"{yuklenen_dosya.name} yüklendi ({len(df)} satır).")
    except Exception as hata:
        st.error(f"Dosya okunurken hata oluştu: {hata}")
        st.stop()

# Analize uygun sayisal sutunlari otomatik bul (olcum_no kimlik sutunu haric)
sayisal_sutunlar = [
    sutun
    for sutun in df.columns
    if sutun != "olcum_no"
    and pd.to_numeric(df[sutun], errors="coerce").notna().sum() >= 2
]

if not sayisal_sutunlar:
    st.error(
        "Bu dosyada analiz için uygun (en az 2 sayısal ölçüm içeren) "
        "bir kalite sütunu bulunamadı."
    )
    st.stop()

st.sidebar.header("2. Analiz Ayarları")
secilen_sutun = st.sidebar.selectbox(
    "İncelenecek kalite parametresi:",
    sayisal_sutunlar,
)

try:
    ozet = kontrol_limitleri_hesapla(df, secilen_sutun)
    sapmalar = sapmalari_bul(df, secilen_sutun, ozet["ucl"], ozet["lcl"])
except ValueError as hata:
    st.error(str(hata))
    st.stop()

# Spesifikasyon (tolerans) limitleri kontrolu
st.sidebar.header("3. Tolerans Limitleri (Cp / Cpk)")
spec_aktif = st.sidebar.checkbox("LSL / USL limitlerini uygula", value=True)

grafik_lsl = None
grafik_usl = None
yeterlilik = None
limit_hatasi = False

if spec_aktif:
    if secilen_sutun in VARSAYILAN_LIMITLER:
        varsayilan_lsl, varsayilan_usl = VARSAYILAN_LIMITLER[secilen_sutun]
    else:
        varsayilan_lsl = round(ozet["lcl"], 2)
        varsayilan_usl = round(ozet["ucl"], 2)
        if varsayilan_usl <= varsayilan_lsl:
            varsayilan_lsl = round(ozet["min_deger"] - 1.0, 2)
            varsayilan_usl = round(ozet["max_deger"] + 1.0, 2)

    fark = varsayilan_usl - varsayilan_lsl
    adim = 0.01 if fark <= 2 else (0.1 if fark <= 20 else 0.5)

    lsl = st.sidebar.number_input(
        "Alt Tolerans Limiti (LSL)",
        value=float(varsayilan_lsl),
        step=adim,
        format="%.2f",
        key=f"lsl_{secilen_sutun}",
    )
    usl = st.sidebar.number_input(
        "Üst Tolerans Limiti (USL)",
        value=float(varsayilan_usl),
        step=adim,
        format="%.2f",
        key=f"usl_{secilen_sutun}",
    )

    if usl <= lsl:
        limit_hatasi = True
        st.sidebar.error("Üst limit (USL), alt limitten (LSL) büyük olmalıdır.")
    else:
        grafik_lsl = lsl
        grafik_usl = usl
        yeterlilik = yeterlilik_hesapla(df, secilen_sutun, lsl, usl)

# --- Ozet KPI Kartlari ---
st.subheader(f"Özet İstatistikler — {secilen_sutun}")

k1, k2, k3, k4 = st.columns(4)
k1.metric("Geçerli Ölçüm", f"{ozet['olcum_sayisi']}")
k2.metric("Ortalama", f"{ozet['ortalama']:.3f}")
k3.metric("Standart Sapma", f"{ozet['std_sapma']:.3f}")
k4.metric("Kontrol Dışı (Sapma)", f"{len(sapmalar)} adet")

if ozet["atlanan_sayisi"] > 0:
    st.caption(
        f"Not: Bu sütunda sayısal olmayan veya boş {ozet['atlanan_sayisi']} satır hesaplamadan çıkarıldı."
    )

if limit_hatasi:
    st.warning("Tolerans limitleri hatalı girildiği için Cp/Cpk hesaplanamadı.")
elif yeterlilik is not None:
    y1, y2, y3 = st.columns(3)
    y1.metric(
        "Cp (Potansiyel)",
        f"{yeterlilik['cp']:.3f}" if yeterlilik["cp"] is not None else "-",
    )
    y2.metric(
        "Cpk (Gerçek)",
        f"{yeterlilik['cpk']:.3f}" if yeterlilik["cpk"] is not None else "-",
    )
    y3.metric("Tolerans Dışı (LSL/USL)", f"{yeterlilik['spec_disi_sayisi']} adet")

    if yeterlilik["uyari"]:
        st.warning(yeterlilik["uyari"])
    elif yeterlilik["cpk"] >= 1.33:
        st.success(f"Proses yeterlilik değerlendirmesi: {yeterlilik['durum']}")
    elif yeterlilik["cpk"] >= 1.00:
        st.warning(f"Proses yeterlilik değerlendirmesi: {yeterlilik['durum']}")
    else:
        st.error(f"Proses yeterlilik değerlendirmesi: {yeterlilik['durum']}")

# --- Interaktif Kontrol Karti Grafigi ---
st.subheader("İnteraktif SPC Kontrol Kartı")
fig = kontrol_karti_olustur(df, secilen_sutun, lsl=grafik_lsl, usl=grafik_usl)
st.plotly_chart(fig, use_container_width=True)

# --- Sapma Tablosu ve Indirme ---
st.subheader("Kontrol Limitleri Dışındaki Sapmalar (LCL–UCL)")
if sapmalar.empty:
    st.success("Tüm ölçümler kontrol limitleri (LCL–UCL) içindedir.")
else:
    tercih_sutunlar = [
        "olcum_no",
        "tarih_saat",
        "vardiya",
        "parti_kodu",
        secilen_sutun,
        "sapma_yonu",
    ]
    gosterilecek = [s for s in tercih_sutunlar if s in sapmalar.columns]
    sapma_tablosu = sapmalar[gosterilecek]

    st.dataframe(sapma_tablosu, use_container_width=True, hide_index=True)

    csv_bayt = sapma_tablosu.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        label="Sapma tablosunu CSV olarak indir",
        data=csv_bayt,
        file_name=f"sapmalar_{secilen_sutun}.csv",
        mime="text/csv",
    )

# --- Ham Veri On Izleme ---
with st.expander("Yüklenen ham veriyi görüntüle"):
    st.dataframe(df, use_container_width=True, hide_index=True)

st.divider()
st.caption(
    "Not: Örnek veri ve varsayılan limitler sentetik/temsili iç kontrol değerleridir. "
    "Gerçek üretim ve mevzuat kararları onaylı standartlarla doğrulanmalıdır."
)
