from pathlib import Path
import pandas as pd
import plotly.graph_objects as go

from spc_analiz import (
    VARSAYILAN_LIMITLER,
    kontrol_limitleri_hesapla,
    sapmalari_bul,
    veri_yukle,
)


def kontrol_karti_olustur(
    df: pd.DataFrame,
    sutun_adi: str,
    lsl: float | None = None,
    usl: float | None = None,
) -> go.Figure:
    """Secilen kalite parametresi icin interaktif Plotly SPC kontrol karti uretir."""
    # Bos veya metin iceren hucreleri temizle; satir sirasini duzenle
    temiz_df = df.copy()
    temiz_df["_deger"] = pd.to_numeric(temiz_df[sutun_adi], errors="coerce")
    temiz_df = temiz_df.dropna(subset=["_deger"]).reset_index(drop=True)

    ozet = kontrol_limitleri_hesapla(temiz_df, sutun_adi)
    sapmalar = sapmalari_bul(temiz_df, sutun_adi, ozet["ucl"], ozet["lcl"])

    # X eksenini belirle: olcum_no varsa onu kullan, yoksa satir sirasi (1, 2, 3...)
    if "olcum_no" in temiz_df.columns:
        x_tumu = temiz_df["olcum_no"]
        x_sapma = sapmalar["olcum_no"]
        x_baslik = "Olcum No"
    else:
        x_tumu = temiz_df.index + 1
        x_sapma = sapmalar.index + 1
        x_baslik = "Olcum Sirasi"

    # Fareyle uzerine gelince gosterilecek ek bilgiler (tarih, vardiya, parti varsa)
    kimlik_sutunlari = ("tarih_saat", "vardiya", "parti_kodu")
    kimlik_var = all(sutun in temiz_df.columns for sutun in kimlik_sutunlari)

    if kimlik_var:
        ek_veri_tumu = temiz_df[list(kimlik_sutunlari)].to_numpy()
        hover_tumu = (
            "<b>Olcum %{x}</b><br>"
            "Deger: %{y:.3f}<br>"
            "Tarih: %{customdata[0]}<br>"
            "Vardiya: %{customdata[1]} | Parti: %{customdata[2]}"
            "<extra></extra>"
        )
    else:
        ek_veri_tumu = None
        hover_tumu = "<b>Olcum %{x}</b><br>Deger: %{y:.3f}<extra></extra>"

    fig = go.Figure()

    # 1) Tum olcumleri zaman sirasina gore baglayan cizgi ve noktalar
    fig.add_trace(
        go.Scatter(
            x=x_tumu,
            y=temiz_df["_deger"],
            mode="lines+markers",
            name="Olcumler",
            line=dict(color="#1f77b4", width=1.8),
            marker=dict(color="#1f77b4", size=6),
            customdata=ek_veri_tumu,
            hovertemplate=hover_tumu,
        )
    )

    # 2) Kontrol limiti disina cikan noktalari kirmizi baklava isaretiyle vurgula
    if not sapmalar.empty:
        if kimlik_var:
            ek_veri_sapma = sapmalar[
                list(kimlik_sutunlari) + ["sapma_yonu"]
            ].to_numpy()
            hover_sapma = (
                "<b>SAPMA - Olcum %{x}</b><br>"
                "Deger: %{y:.3f}<br>"
                "Durum: %{customdata[3]}<br>"
                "Tarih: %{customdata[0]}<br>"
                "Vardiya: %{customdata[1]} | Parti: %{customdata[2]}"
                "<extra></extra>"
            )
        else:
            ek_veri_sapma = sapmalar[["sapma_yonu"]].to_numpy()
            hover_sapma = (
                "<b>SAPMA - Olcum %{x}</b><br>"
                "Deger: %{y:.3f}<br>"
                "Durum: %{customdata[0]}"
                "<extra></extra>"
            )

        fig.add_trace(
            go.Scatter(
                x=x_sapma,
                y=sapmalar["_deger"],
                mode="markers",
                name="Limit Disi (Sapma)",
                marker=dict(
                    color="crimson",
                    size=11,
                    symbol="diamond",
                    line=dict(color="darkred", width=1),
                ),
                customdata=ek_veri_sapma,
                hovertemplate=hover_sapma,
            )
        )

    # 3) Yatay kontrol limit cizgileri (sag tarafta etiketli)
    fig.add_hline(
        y=ozet["ortalama"],
        line_color="seagreen",
        line_width=2,
        annotation_text=f"Ort: {ozet['ortalama']:.3f}",
        annotation_position="bottom right",
        annotation_font_color="seagreen",
    )
    fig.add_hline(
        y=ozet["ucl"],
        line_color="crimson",
        line_dash="dash",
        line_width=1.8,
        annotation_text=f"UCL: {ozet['ucl']:.3f}",
        annotation_position="top right",
        annotation_font_color="crimson",
    )
    fig.add_hline(
        y=ozet["lcl"],
        line_color="crimson",
        line_dash="dash",
        line_width=1.8,
        annotation_text=f"LCL: {ozet['lcl']:.3f}",
        annotation_position="bottom right",
        annotation_font_color="crimson",
    )

    # 4) Varsa spesifikasyon (tolerans) sinirlari - cakismanin onune gecmek icin sol tarafta etiketli
    sinir_degerleri = [ozet["min_deger"], ozet["max_deger"], ozet["lcl"], ozet["ucl"]]
    if lsl is not None and usl is not None:
        fig.add_hline(
            y=usl,
            line_color="darkorange",
            line_dash="dot",
            line_width=1.8,
            annotation_text=f"USL: {usl:.2f}",
            annotation_position="top left",
            annotation_font_color="darkorange",
        )
        fig.add_hline(
            y=lsl,
            line_color="darkorange",
            line_dash="dot",
            line_width=1.8,
            annotation_text=f"LSL: {lsl:.2f}",
            annotation_position="bottom left",
            annotation_font_color="darkorange",
        )
        sinir_degerleri.extend([lsl, usl])

    # Grafigin ust ve alt kenarlarinda etiketlerin kesilmemesi icin %12 bosluk birak
    alt = min(sinir_degerleri)
    ust = max(sinir_degerleri)
    pay = (ust - alt) * 0.12 if ust > alt else 1.0
    fig.update_yaxes(range=[alt - pay, ust + pay])

    fig.update_layout(
        title=f"SPC Kontrol Karti - {sutun_adi}",
        xaxis_title=x_baslik,
        yaxis_title=sutun_adi,
        template="plotly_white",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
        ),
        margin=dict(l=60, r=40, t=70, b=50),
    )

    return fig


def tum_grafikleri_kaydet(
    dosya_yolu: str | Path, cikti_klasoru: str | Path = "grafikler"
) -> None:
    """Tum kalite parametreleri icin ayri HTML kontrol karti olusturur."""
    df = veri_yukle(dosya_yolu)
    klasor = Path(cikti_klasoru)
    klasor.mkdir(exist_ok=True)

    for sutun, (lsl, usl) in VARSAYILAN_LIMITLER.items():
        fig = kontrol_karti_olustur(df, sutun, lsl=lsl, usl=usl)
        cikti_yolu = klasor / f"spc_{sutun}.html"
        fig.write_html(cikti_yolu)
        print(f"Grafik kaydedildi: {cikti_yolu}")


if __name__ == "__main__":
    veri_yolu = Path("data") / "uretim_kalite_verisi.csv"
    tum_grafikleri_kaydet(veri_yolu)
    