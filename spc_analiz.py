from pathlib import Path
import pandas as pd


def veri_yukle(dosya_yolu: str | Path) -> pd.DataFrame:
    """CSV dosyasini okuyup tablo (DataFrame) olarak dondurur."""
    yol = Path(dosya_yolu)
    if not yol.exists():
        raise FileNotFoundError(f"Veri dosyasi bulunamadi: {yol}")
    return pd.read_csv(yol, encoding="utf-8")


def kontrol_limitleri_hesapla(
    df: pd.DataFrame, sutun_adi: str, sigma_katsayisi: float = 3.0
) -> dict:
    """Secilen sutun icin ortalama, standart sapma ve UCL/LCL limitlerini hesaplar."""
    if sutun_adi not in df.columns:
        raise ValueError(f"'{sutun_adi}' sutunu veri setinde bulunamadi.")

    # Sayiya donusemeyen veya bos hucreleri temizle
    degerler = pd.to_numeric(df[sutun_adi], errors="coerce").dropna()

    if len(degerler) < 2:
        raise ValueError(
            f"'{sutun_adi}' sutununda hesaplama icin yeterli sayisal veri yok."
        )

    ortalama = float(degerler.mean())
    # ddof=1 ornek standart sapmasini verir (Excel'deki STDEV.S ile ayni)
    std_sapma = float(degerler.std(ddof=1))

    ucl = ortalama + (sigma_katsayisi * std_sapma)
    lcl = ortalama - (sigma_katsayisi * std_sapma)

    return {
        "sutun": sutun_adi,
        "olcum_sayisi": len(degerler),
        "ortalama": ortalama,
        "std_sapma": std_sapma,
        "min_deger": float(degerler.min()),
        "max_deger": float(degerler.max()),
        "ucl": ucl,
        "lcl": lcl,
    }


def sapmalari_bul(
    df: pd.DataFrame, sutun_adi: str, ucl: float, lcl: float
) -> pd.DataFrame:
    """UCL ustunde veya LCL altinda kalan olcumleri filtreleyip dondurur."""
    sayisal = pd.to_numeric(df[sutun_adi], errors="coerce")
    kosul = (sayisal > ucl) | (sayisal < lcl)
    sapmalar = df.loc[kosul].copy()

    if not sapmalar.empty:
        sapmalar["sapma_yonu"] = [
            "UCL ustu (Yuksek)" if deger > ucl else "LCL alti (Dusuk)"
            for deger in sayisal.loc[kosul]
        ]
    else:
        sapmalar["sapma_yonu"] = pd.Series(dtype="object")

    return sapmalar


def rapor_yazdir(df: pd.DataFrame, sutunlar: list[str]) -> None:
    """Belirtilen tum kalite parametreleri icin SPC ozetini terminale yazar."""
    gosterilecek_kimlikler = ["olcum_no", "tarih_saat", "vardiya", "parti_kodu"]

    for sutun in sutunlar:
        ozet = kontrol_limitleri_hesapla(df, sutun)
        sapmalar = sapmalari_bul(df, sutun, ozet["ucl"], ozet["lcl"])

        print("=" * 65)
        print(f"PARAMETRE: {ozet['sutun']}")
        print(f"  Olcum sayisi     : {ozet['olcum_sayisi']}")
        print(f"  Ortalama         : {ozet['ortalama']:.3f}")
        print(f"  Standart sapma   : {ozet['std_sapma']:.3f}")
        print(f"  En dusuk / yuksek: {ozet['min_deger']:.3f} / {ozet['max_deger']:.3f}")
        print(f"  Alt Limit (LCL)  : {ozet['lcl']:.3f}")
        print(f"  Ust Limit (UCL)  : {ozet['ucl']:.3f}")
        print(f"  Limit disi olcum : {len(sapmalar)} adet")

        if sapmalar.empty:
            print("  Durum: Tum olcumler kontrol limitleri icindedir.")
        else:
            print("  Tespit edilen sapmalar:")
            secili_sutunlar = gosterilecek_kimlikler + [sutun, "sapma_yonu"]
            print(sapmalar[secili_sutunlar].to_string(index=False))

    print("=" * 65)


if __name__ == "__main__":
    veri_yolu = Path("data") / "uretim_kalite_verisi.csv"
    kalite_df = veri_yukle(veri_yolu)

    kalite_parametreleri = ["net_gramaj_g", "ph", "brix", "nem_yuzde"]
    print(f"Veri okundu: {len(kalite_df)} satir yuklendi.\n")
    rapor_yazdir(kalite_df, kalite_parametreleri)
    