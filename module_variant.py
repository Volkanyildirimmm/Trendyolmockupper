"""
Varyant ve SKU Motoru (module_variant.py)

Görevi: Trendyol Excel'i için tek bir tasarımdan (sayaca göre) 20 farklı varyantın
Model Kodu, Barkodu ve Tedarikçi Stok Kodlarını üretmek.
"""

from typing import List, Dict

class VariantEngine:
    def __init__(self, config_trendyol: dict):
        self.tasarimci_kodu = config_trendyol.get("tasarimci_kodu", "1")
        self.kategoriler = config_trendyol.get("kategoriler", {})
        self.sayac = config_trendyol.get("en_son_sayac", 0)
        
        # Temel Ebatlarımız (Görseldeki tablodan alınmıştır)
        self.ebatlar = ["21x30", "30x40", "40x50", "50x70", "60x90"]
        
        # Çerçeve Kodları: Null (Afiş), Beyaz, Siyah, Ahşap
        self.cerceveler = [
            {"isim": "Sadece Afiş", "harf": "n"}, # n = null
            {"isim": "Beyaz Çerçeveli", "harf": "b"}, 
            {"isim": "Siyah Çerçeveli", "harf": "s"},
            {"isim": "Ahşap Çerçeveli", "harf": "a"}
        ]
        
        # Set Tipleri (Tekli, 2'li, 3'lü, 4'lü) ve araya giren harfler
        self.set_tipleri = {
            "1_TEKLI_AFIS": {"harf": "", "isim_ek": ""},
            "2_IKILI_SET": {"harf": "d", "isim_ek": "2'li "},
            "3_UCLU_SET": {"harf": "t", "isim_ek": "3'lü "},
            "4_DORTLU_SET": {"harf": "f", "isim_ek": "4'lü "}
        }
    
    def sayaci_arttir(self):
        """Bir tasarıma (ve onun 20 varyantına) işlem bittikten sonra sayacı bir atlatır."""
        self.sayac += 1
        return self.sayac

    def model_kodu_uret(self, set_tipi: str, kategori_kodu: str, gecici_sayac: int) -> str:
        """
        Trendyol Model Kodu: Ürünün tüm varyantlarını çatısı altında toplayan ana koddur.
        Örn: Tekli Afiş için -> L + n + "3454" + 1060 + 1 + 9793 = LN3454106019793
             3'lü Afiş için  -> L + n + t + "3454" + 1060 + 1 + 9793 = Lnt3454106019793
        """
        harf_set = self.set_tipleri.get(set_tipi, {}).get("harf", "")
        # Model kodları her zaman "n" (null/afiş) tabanında "3454" sabit anahtarıyla birleşik kuruluyor.
        on_ek = f"Ln{harf_set}3454".capitalize() 
        kuyruk = f"{kategori_kodu}{self.tasarimci_kodu}{gecici_sayac}"
        
        return f"{on_ek}{kuyruk}"

    def sku_uret(self, cerceve_harf: str, set_harf: str, ebat: str, kategori_kodu: str, gecici_sayac: int) -> str:
        """
        Tedarikçi Stok Kodu & Barkod (Varyant Kodudur)
        Örn (Siyah 3'lü 50x70): L + s + t + 5070 + 1060 + 1 + 9793 = Lst5070106019793
        """
        ebat_kodu = ebat.replace("x", "") # 50x70 -> 5070
        on_ek = f"L{cerceve_harf}{set_harf}{ebat_kodu}".capitalize()
        kuyruk = f"{kategori_kodu}{self.tasarimci_kodu}{gecici_sayac}"
        
        return f"{on_ek}{kuyruk}"

    def varyantlari_olustur(self, set_tipi: str, kategori_kodu: str, gecici_sayac: int) -> List[Dict]:
        """
        Tek bir ürün grubu için 20 varyantı hesaplar ve bir liste olarak döner.
        Listedeki her bir eleman, Excel'deki tek bir SARI varyant satırını temsil eder.
        """
        varyant_listesi = []
        set_harfi = self.set_tipleri.get(set_tipi, {}).get("harf", "")
        isim_eki = self.set_tipleri.get(set_tipi, {}).get("isim_ek", "")
        
        # 1. Aşama: Model Kodunu (Ana Kodu) Belirle
        model_kodu = self.model_kodu_uret(set_tipi, kategori_kodu, gecici_sayac)
        
        # 2. Aşama: 4 Çerçeve x 5 Ebat = 20 Dönüş
        for cerceve in self.cerceveler:
            for ebat in self.ebatlar:
                
                # Barkod & SKU Kombinasyonu
                sku = self.sku_uret(cerceve["harf"], set_harfi, ebat, kategori_kodu, gecici_sayac)
                
                # İnsanların Okuyacağı İsimlendirme (Trendyol Özellik Eşleştirmesi İçin Hazırlık)
                # Örn: Beyaz 3'lü 50x70 Çerçeveli Afiş
                urun_isim_parcasi = f"{cerceve['isim']}".strip()
                if urun_isim_parcasi == "Sadece Afiş":
                    varyant_ozellik_adi = f"{isim_eki}{ebat} Afiş"
                else:
                    varyant_ozellik_adi = f"{cerceve['isim'].split(' ')[0]} {isim_eki}{ebat} Çerçeveli Afiş"
                    
                varyant: Dict = {
                    "Model Kodu": model_kodu,
                    "Barkod": sku,
                    "Tedarikçi Stok Kodu": sku,
                    "Ebat": ebat,
                    "Renk": "Çerçevesiz" if cerceve["harf"] == "n" else cerceve["isim"].split(" ")[0], 
                    "Varyant İsim Özeti": varyant_ozellik_adi
                }
                
                varyant_listesi.append(varyant)
                
        return varyant_listesi


# ---------------------------------------------------------
# Test & Debugging (Sadece bu dosya çalıştırıldığında)
# ---------------------------------------------------------
if __name__ == "__main__":
    test_config = {
        "tasarimci_kodu": "1",
        "en_son_sayac": 9793,
        "kategoriler": {"1060": "Doğa"}
    }
    engine = VariantEngine(test_config)
    
    # 3'lü set için Kategori: 1060, Sayaç: 9793 test edelim
    print("--- 3'LÜ SET TESTİ ---")
    varyantlar = engine.varyantlari_olustur("3_UCLU_SET", "1060", engine.sayac)
    
    print(f"Toplam Üretilen Varyant: {len(varyantlar)}")
    print(f"Bütün 20 Varyantın Model Kodu Aynı Olmalı: {varyantlar[0]['Model Kodu']}")
    print("\nÜretilen İlk 5 SKU:")
    for v in varyantlar[:5]:
        print(f"[{v['Varyant İsim Özeti']}] -> {v['Tedarikçi Stok Kodu']}")
    
    print("\nÜretilen Son 5 SKU:")
    for v in varyantlar[-5:]:
         print(f"[{v['Varyant İsim Özeti']}] -> {v['Tedarikçi Stok Kodu']}")
