"""
Yapay Zeka İçerik Motoru (module_ai.py)

Görevi: Google Gemini API'yi kullanarak tasarım görseline (veya adına) göre 
Trendyol SEO'suna uygun ilgi çekici bir Ürün Başlığı ve Satış Odaklı HTML Açıklama metni oluşturmak.
"""

import sys

try:
    import google.generativeai as genai
except ImportError:
    print("❌ AI Motoru Hatası: 'google-generativeai' kütüphanesi eksik!")
    print("   Lütfen komut satırında 'pip install google-generativeai' çalıştırın.")
    genai = None

class AICreator:
    def __init__(self, config_ai: dict):
        self.aktif = config_ai.get("aktif", False)
        self.api_key = config_ai.get("gemini_api_key", "")
        self.marka = config_ai.get("varsayilan_marka", "Markam")
        
        self.ai_hazir = False
        
        if self.aktif and self.api_key and self.api_key != "BURAYA_GEMINI_API_KEY_GELECEK":
            if genai is not None:
                try:
                    genai.configure(api_key=self.api_key)
                    # Kullanılabilir en stabil ve hızlı metin modeli (Ücretsiz kotası geniştir)
                    self.model = genai.GenerativeModel('gemini-1.5-flash')
                    self.ai_hazir = True
                    print("✅ AI İçerik Motoru (Gemini) başarıyla başlatıldı.")
                except Exception as e:
                    print(f"❌ Gemini Başlatma Hatası: {e}")
                    self.ai_hazir = False
            else:
                 self.ai_hazir = False
        else:
             print("⚠️  AI Motoru kapalı veya API Key girilmemiş (Varsayılan metinler kullanılacak).")

    def icerik_olustur(self, tasarim_adi: str, kategori_adi: str, set_turu: str) -> dict:
        """
        AI'ye prompt (komut) gönderip Ürün Başlığı ve HTML Açıklamayı geri döndürür.
        """
        
        # Dosya ismindeki alt çizgileri boşluğa çevir (ör: Doga_Manzarasi_01 -> Doga Manzarasi 01)
        temiz_isim = tasarim_adi.replace("_", " ").replace("-", " ")
        
        if not self.ai_hazir:
            # Eğer AI kapalıysa, Excel hata vermesin diye düz ve standart bir metin döneriz.
            return {
                "baslik": f"{self.marka} - {temiz_isim} {kategori_adi} Tasarımlı {set_turu} Duvar Tablosu",
                "aciklama": f"<ul><li>{temiz_isim} temalı kanvas / afiş tablomuz kaliteden ödün vermez.</li><li>Boyut ve Çerçeveli seçenekler mevcuttur.</li></ul>"
            }

        prompt = f"""
Sen Trendyol'da çok başarılı satışlar yapan bir e-ticaret uzmanısın. Satışını yaptığın ürünler yüksek kaliteli, çerçeveli / çerçevesiz seçenekleri olan Duvar Posterleri ve Tablolarıdır.

Bana aşağıdaki ürün için 1 adet Ürün Başlığı ve 1 adet HTML formatında Ürün Açıklaması yazmanı istiyorum.

[ÜRÜN BİLGİLERİ]
Tema / Görsel İçeriği: "{temiz_isim}"
Kategori: "{kategori_adi}"
Set Türü: "{set_turu}" (Tekli, 2'li set, 3'lü set vb.)
Marka: "{self.marka}"

[KURALLAR]
1. ÜRÜN BAŞLIĞI: 
   - Trendyol SEO kurallarına tam uysun. 
   - Asla 80 karakteri geçmesin. 
   - Dikkat çekici olsun. İçinde 'Afiş', 'Poster', 'Tablo', 'Çerçeveli' kelimeleri geçebilir ancak ebatlardan KESİNLİKLE bahsetme (çünkü ebatlar varyanttan seçiliyor, başlıkta yer almamalı).

2. ÜRÜN AÇIKLAMASI (Sadece HTML Dönecek):
   - Mutlaka liste işareti (<ul><li>) kullan. Okunması çok kolay olsun.
   - Yazılar sadece kalın(<b>) ve listeler (<ul>, <br>) gibi temel HTML tagları olsun. Css vb style kullanma (Trendyol kabul etmiyor).
   - Sipariş verilecek tüm tabloların müşterinin seçeceği boyutta (21x30, 30x40, 40x50, 50x70, 60x90 cm) gönderileceğini belirt.
   - Ayrıca siyah, beyaz, ahşap çerçeve seçenekleri veya sadece poster seçeneğinin mevcut olduğunu vurgula.
   - Kullanılan kağıt kalitesinden güzelce bahset. Güven ver. Paketlemenin çok sağlam olduğunu yaz.

LÜTFEN ÇIKTIYI SADECE AŞAĞIDAKİ GİBİ '|' (boru) Karakteri ile Ayırarak Ver. Başka hiçbir açıklama katma!

Örnek İstenen Format:
Marka Adı Çerçeveli Siyah Mermer Desenli 3'lü Set Duvar Tablosu | <b>Harika Bir Ürün</b> ... HTML İçerikleri ...
"""

        try:
            cevap = self.model.generate_content(prompt)
            metin = cevap.text.strip()
            
            # AI'nin cevabını "|" işaretinden ikiye (Başlık | Açıklama) ayırıyoruz.
            parcalar = metin.split("|", 1)
            
            if len(parcalar) == 2:
                baslik = parcalar[0].strip()
                aciklama = parcalar[1].strip()
                
                # Başlıktaki Markdown garipliklerini (eğer koyduysa) veya tırnakları temizle
                baslik = baslik.replace('**', '').replace('"', '').strip()
                
                return {
                    "baslik": baslik,
                    "aciklama": aciklama
                }
            else:
                 raise ValueError("AI, İstenilen '|' ayracını koymadı.")
                 
        except Exception as e:
            print(f"   ⚠️ AI İçerik Üretilirken Hata: {e} | Yedek Standart Metne Geçiliyor.")
            return {
                "baslik": f"{self.marka} - {temiz_isim} {kategori_adi} Tasarımı {set_turu}",
                "aciklama": f"<ul><li>{temiz_isim} konseptli şık duvar duvar tablosu/posteri.</li><li>Lütfen çerçeve ve ebat seçiminizi dikkatli yapınız.</li><li>Özenle paketlenip gönderilecektir.</li></ul>"
            }


# ---------------------------------------------------------
# Test & Debugging
# ---------------------------------------------------------
if __name__ == "__main__":
    # Test için geçerli bir API KEY girersen görebilirsin
    test_config = {
        "aktif": False, # Test için false
        "gemini_api_key": "BURAYA_KEY_YAZARAK_TEST_EDEBIIRSIN_YOKSA_DUMMY_DEGER_DONER",
        "varsayilan_marka": "ArtStudio"
    }
    ai = AICreator(test_config)
    
    tasarim = "Karanlik_Ormanda_Yuruyen_Kurt"
    kat = "Doğa"
    set_durumu = "3'lü Set"
    
    sonuc = ai.icerik_olustur(tasarim, kat, set_durumu)
    print("\n--- ÜRETİLEN BAŞLIK ---")
    print(sonuc["baslik"])
    print("\n--- ÜRETİLEN HTML AÇIKLAMA ---")
    print(sonuc["aciklama"])
