import pandas as pd

from spc_analiz import kontrol_limitleri_hesapla, yeterlilik_hesapla


def test_calistir() -> None:
    print("SPC uc durum testleri basliyor...\n")

    # Test 1: Normal veri (beklenen: Cp ve Cpk hesaplanir)
    df_normal = pd.DataFrame({"net_gramaj_g": [499.0, 500.0, 501.0, 500.5, 499.5]})
    sonuc1 = yeterlilik_hesapla(df_normal, "net_gramaj_g", lsl=492.0, usl=508.0)
    assert sonuc1["cp"] is not None and sonuc1["cpk"] is not None
    assert sonuc1["atlanan_sayisi"] == 0
    print(f"[Gecti] Test 1 - Normal veri: Cp={sonuc1['cp']:.2f}, Cpk={sonuc1['cpk']:.2f}")

    # Test 2: Eksik ve metin karismis veri (beklenen: cokmez, 3 satir atlar)
    df_kirli = pd.DataFrame(
        {"net_gramaj_g": [499.0, None, "", "hatali", 501.0, 500.0]}
    )
    sonuc2 = kontrol_limitleri_hesapla(df_kirli, "net_gramaj_g")
    assert sonuc2["olcum_sayisi"] == 3
    assert sonuc2["atlanan_sayisi"] == 3
    print(
        f"[Gecti] Test 2 - Eksik/hatali veri: "
        f"{sonuc2['olcum_sayisi']} gecerli, {sonuc2['atlanan_sayisi']} atlandi"
    )

    # Test 3: Sifir standart sapma (beklenen: sifira bolme hatasi vermez)
    df_sabit = pd.DataFrame({"ph": [3.10, 3.10, 3.10, 3.10]})
    sonuc3 = yeterlilik_hesapla(df_sabit, "ph", lsl=3.00, usl=3.40)
    assert sonuc3["cp"] is None and sonuc3["cpk"] is None
    assert sonuc3["uyari"] is not None
    print(f"[Gecti] Test 3 - Sifir sapma: {sonuc3['durum']} (uyari uretildi)")

    # Test 4: Yetersiz veri - tek satir (beklenen: ValueError yakalanir)
    df_tek = pd.DataFrame({"brix": [65.0]})
    try:
        yeterlilik_hesapla(df_tek, "brix", lsl=63.0, usl=67.0)
        raise AssertionError("Hata bekleniyordu ama olusmadi!")
    except ValueError as hata:
        print(f"[Gecti] Test 4 - Yetersiz veri korundu: {hata}")

    # Test 5: Hatali limit - LSL >= USL (beklenen: ValueError yakalanir)
    try:
        yeterlilik_hesapla(df_normal, "net_gramaj_g", lsl=510.0, usl=490.0)
        raise AssertionError("Hata bekleniyordu ama olusmadi!")
    except ValueError as hata:
        print(f"[Gecti] Test 5 - Hatali limit korundu: {hata}")

    print("\nTUM TESTLER BASARIYLA GECTI!")


if __name__ == "__main__":
    test_calistir()
    