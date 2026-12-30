from pathlib import Path
import pandas as pd


# 500 g cam kavanoz meyve receli icin temsili ic spesifikasyon limitleri (LSL, USL)
VARSAYILAN_LIMITLER: dict[str, tuple[float, float]] = {
    "net_gramaj_g": (492.0, 508.0),
    "ph": (3.00, 3.40),
    "brix": (63.0, 67.0),
    "nem_yuzde": (33.0, 37.0),
}


def veri_yukle(dosya_yolu: str | Path) -> pd.DataFrame:
    """CSV dosyasini okuyup tablo (DataFrame) olarak dondurur."""
    yol = Path(dosya_yolu)
    if not yol.exists():
        raise FileNotFoundError(f"Veri dosyasi bulunamadi: {yol}")
    return pd.read_csv(yol, encoding="utf-8")


def _sayisal_seri_hazirla(
    df: pd.DataFrame, sutun_adi: str
) -> tuple[pd.Series, int]:
    """Secilen sutunu sayisal hale getirir; bos/hatali hucre sayisini da dondurur."""
    if sutun_adi not in df.columns:
        raise ValueError(f"'{sutun_adi}' sutunu veri setinde bulunamadi.")

    ham_sayi = pd.to_numeric(df[sutun_adi], errors="coerce")
    gecerli = ham_sayi.dropna()
    atlanan_sayisi = int(len(df) - len(gecerli))

    if len(gecerli) < 2:
        raise ValueError(
            f"'{sutun_adi}' sutununda hesaplama icin en az 2 sayisal olcum gerekir "
            f"(gecerli: {len(gecerli)}, atlanan: {atlanan_sayisi})."
        )

    return gecerli, atlanan_sayisi


def kontrol_limitleri_hesapla(
    df: pd.DataFrame, sutun_adi: str, sigma_katsayisi: float = 3.0
) -> dict:
    """Secilen sutun icin ortalama, standart sapma ve UCL/LCL limitlerini hesaplar."""
    if sigma_katsayisi <= 0:
        raise ValueError("sigma_katsayisi pozitif bir sayi olmalidir.")

    degerler, atlanan_sayisi = _sayisal_seri_hazirla(df, sutun_adi)

    ortalama = float(degerler.mean())
    # ddof=1 ornek standart sapmasini verir (Excel'deki STDEV.S ile ayni)
    std_sapma = float(degerler.std(ddof=1))

    ucl = ortalama + (sigma_katsayisi * std_sapma)
    lcl = ortalama - (sigma_katsayisi * std_sapma)

    return {
        "sutun": sutun_adi,
        "olcum_sayisi": len(degerler),
        "atlanan_sayisi": atlanan_sayisi,
        "ortalama": ortalama,
        "std_sapma": std_sapma,
        "min_deger": float(degerler.min()),
        "max_deger": float(degerler.max()),
        "ucl": ucl,
        "lcl": lcl,
    }


def yeterlilik_hesapla(
    df: pd.DataFrame, sutun_adi: str, lsl: float, usl: float
) -> dict:
    """Verilen alt/ust spesifikasyon limitlerine (LSL, USL) gore Cp ve Cpk hesaplar."""
    if usl <= lsl:
        raise ValueError(
            f"Ust limit (USL={usl}), alt limitten (LSL={lsl}) buyuk olmalidir."
        )

    degerler, atlanan_sayisi = _sayisal_seri_hazirla(df, sutun_adi)

    ortalama = float(degerler.mean())
    std_sapma = float(degerler.std(ddof=1))
    spec_disi_sayisi = int(((degerler < lsl) | (degerler > usl)).sum())

    # Uc durum: Tum olcumler ayniysa standart sapma 0 olur (sifira bolme riski)
    if degerler.nunique() == 1 or std_sapma == 0.0:
        return {
            "sutun": sutun_adi,
            "lsl": lsl,
            "usl": usl,
            "olcum_sayisi": len(degerler),
            "atlanan_sayisi": atlanan_sayisi,
            "spec_disi_sayisi": spec_disi_sayisi,
            "cp": None,
            "cpk": None,
            "durum": "Hesaplanamadi",
            "uyari": (
                "Standart sapma sifir (tum degerler ayni); Cp/Cpk hesaplanamadi. "
                "Olcum cihazini veya yuvarlama hassasiyetini kontrol edin."
            ),
        }

    cp = (usl - lsl) / (6.0 * std_sapma)
    cpu = (usl - ortalama) / (3.0 * std_sapma)
    cpl = (ortalama - lsl) / (3.0 * std_sapma)
    cpk = min(cpu, cpl)

    if cpk >= 1.33:
        durum = "Yeterli (Iyi)"
    elif cpk >= 1.00:
        durum = "Sinirda (Izlenmeli)"
    else:
        durum = "Yetersiz (Iyilestirme gerekir)"

    return {
        "sutun": sutun_adi,
        "lsl": lsl,
        "usl": usl,
        "olcum_sayisi": len(degerler),
        "atlanan_sayisi": atlanan_sayisi,
        "spec_disi_sayisi": spec_disi_sayisi,
        "cp": float(cp),
        "cpk": float(cpk),
        "durum": durum,
        "uyari": None,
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


def rapor_yazdir(
    df: pd.DataFrame,
    sutunlar: list[str],
    spec_limitleri: dict[str, tuple[float, float]] | None = None,
) -> None:
    """Belirtilen tum kalite parametreleri icin SPC ve Cp/Cpk ozetini terminale yazar."""
    gosterilecek_kimlikler = ["olcum_no", "tarih_saat", "vardiya", "parti_kodu"]

    for sutun in sutunlar:
        ozet = kontrol_limitleri_hesapla(df, sutun)
        sapmalar = sapmalari_bul(df, sutun, ozet["ucl"], ozet["lcl"])

        print("=" * 65)
        print(f"PARAMETRE: {ozet['sutun']}")
        print(
            f"  Olcum sayisi      : {ozet['olcum_sayisi']} "
            f"(atlanan/bos: {ozet['atlanan_sayisi']})"
        )
        print(f"  Ortalama          : {ozet['ortalama']:.3f}")
        print(f"  Standart sapma    : {ozet['std_sapma']:.3f}")
        print(f"  En dusuk / yuksek : {ozet['min_deger']:.3f} / {ozet['max_deger']:.3f}")
        print(f"  Alt Limit (LCL)   : {ozet['lcl']:.3f}")
        print(f"  Ust Limit (UCL)   : {ozet['ucl']:.3f}")

        if spec_limitleri and sutun in spec_limitleri:
            lsl, usl = spec_limitleri[sutun]
            yet = yeterlilik_hesapla(df, sutun, lsl, usl)
            print(f"  Tolerans (LSL-USL): {lsl:.2f} - {usl:.2f}")
            print(f"  Tolerans disi     : {yet['spec_disi_sayisi']} adet")
            if yet["uyari"]:
                print(f"  Cp / Cpk          : {yet['durum']} -> {yet['uyari']}")
            else:
                print(
                    f"  Cp / Cpk          : {yet['cp']:.3f} / {yet['cpk']:.3f} "
                    f"-> {yet['durum']}"
                )

        print(f"  Kontrol disi      : {len(sapmalar)} adet")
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
    rapor_yazdir(kalite_df, kalite_parametreleri, VARSAYILAN_LIMITLER)
    