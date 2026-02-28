"""
Trendyol Excel ve Otomasyon Orkestratörü (main_trendyol.py)

Görevi: Bütün modülleri bir araya getirerek klasörlerdeki tasarımları okumak,
AI'den başlık/açıklama almak, CSV/Excel formatına dönüştürmek ve mockupları kaydetmek/yüklemek.
"""

import sys
import json
from pathlib import Path
from datetime import datetime
import shutil

# Pandas kütüphanesi Excel formatı basmak için şart
try:
    import pandas as pd
except ImportError:
    print("❌ Pandas kütüphanesi bulunamadı! Lütfen 'pip install pandas openpyxl' komutunu çalıştırın.")
    sys.exit(1)

# Yazdığımız kendi modüllerimiz
try:
    from module_variant import VariantEngine
    from module_ai import AICreator
    from module_cloud import CloudUploader
except ImportError as e:
    print(f"❌ Kendi modüllerimizden biri eksik: {e}")
    print("   Lütfen module_variant.py, module_ai.py, module_cloud.py dosyalarının bu klasörde olduğundan emin olun.")
    sys.exit(1)


BASE_DIR = Path(__file__).parent.resolve()
CONFIG_FILE = BASE_DIR / "config.json"
GIRDI_DIR = BASE_DIR / "GIRDI_TASARIMLAR"
CIKTI_EXCEL_DIR = BASE_DIR / "CIKTI_EXCEL"


def load_config():
    if not CONFIG_FILE.exists():
        print(f"❌ {CONFIG_FILE.name} bulunamadı!")
        sys.exit(1)
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def update_sayac(config: dict, yeni_sayac: int):
    """İşlem bittikten sonra sayacı config dosyasına kaydeder."""
    config["trendyol_ayarlar"]["en_son_sayac"] = yeni_sayac
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
         json.dump(config, f, indent=4, ensure_ascii=False)

def verify_folders(config: dict) -> Path:
    """GIRDI_TASARIMLAR klasörünü ve alt klasör hiyerarşisini kontrol eder."""
    if not GIRDI_DIR.exists():
        GIRDI_DIR.mkdir()
        # Trendyol klasör yapısını (Tür/Kategori) otomatik olustur ki kullanıcı anlasın
        urun_tipleri = config.get("trendyol_ayarlar", {}).get("urun_tipleri", {})
        kategoriler = config.get("trendyol_ayarlar", {}).get("kategoriler", {})
        
        for tip_kod, tip_detay in urun_tipleri.items():
            tip_dir = GIRDI_DIR / tip_kod
            tip_dir.mkdir(exist_ok=True)
            for kat_kod, kat_isim in kategoriler.items():
                (tip_dir / f"{kat_kod}_{kat_isim}").mkdir(exist_ok=True)
                
        print("💡 GIRDI_TASARIMLAR klasörü ve gerekli örnek alt klasörler oluşturuldu!")
        print("   Lütfen tasarımlarınızı ilgili kategorinin (örn: 1060_Doga) içine atıp scripti tekrar çalıştırın.")
        sys.exit(0)
    
    CIKTI_EXCEL_DIR.mkdir(exist_ok=True)
    return GIRDI_DIR


def bilesenleri_ayristir(path: Path):
    """Dosya yolundan Ürün Tipi, Kategori Kodu ve Kategori İsmini ayıklar."""
    # Örnek path: GIRDI_TASARIMLAR / 1_TEKLI_AFIS / 1060_Doga / kedi.jpg
    parts = path.parts
    try:
        girdi_index = parts.index("GIRDI_TASARIMLAR")
        urun_tipi_klasoru = parts[girdi_index + 1] # 1_TEKLI_AFIS
        kategori_klasoru = parts[girdi_index + 2]  # 1060_Doga
        
        kat_kod = kategori_klasoru.split("_")[0]
        kat_isim = kategori_klasoru.split("_")[1] if "_" in kategori_klasoru else kategori_klasoru
        
        return urun_tipi_klasoru, kat_kod, kat_isim
    except (ValueError, IndexError):
        return None, None, None


def ana_isleyici():
    print("═" * 60)
    print(" 🚀 TRENDYOL EXCEL OTOMASYONU BAŞLIYOR...")
    print("═" * 60)
    
    config = load_config()
    verify_folders(config)
    
    # Motorları Başlat
    variant_engine = VariantEngine(config.get("trendyol_ayarlar", {}))
    ai_creator = AICreator(config.get("ai_ayarlar", {}))
    cloud_uploader = CloudUploader(config.get("cloud_ayarlar", {}))
    
    marka = config.get("ai_ayarlar", {}).get("varsayilan_marka", "Markam")
    gorsel_sabitleri = config.get("ayarlar", {})
    
    tum_excel_verisi = []
    islenen_tasarim_sayisi = 0
    en_son_kullanilan_sayac = variant_engine.sayac
    
    # Tüm desteklenen dosyaları bul (png, jpg, jpeg) (Sadece kategori klasörleri içindekiler)
    desteklenen = (".png", ".jpg", ".jpeg", ".webp")
    tasarimlar = [f for f in GIRDI_DIR.rglob("*") if f.is_file() and f.suffix.lower() in desteklenen]
    
    if not tasarimlar:
        print("⚠️  İşlenecek tasarım bulunamadı. Lütfen 'GIRDI_TASARIMLAR/.../Kategori' içine dosya koyun.")
        sys.exit(0)

    print(f"📁 Bulunan toplam tasarım sayısı: {len(tasarimlar)}\n")

    for tasarim in tasarimlar:
         # 1. Girdi Klasöründen Bilgileri Çıkar (Tipi ve Kategorisi nedir?)
         urun_tipi, ust_kat_kod, ust_kat_isim = bilesenleri_ayristir(tasarim)
         
         if not urun_tipi or not ust_kat_kod:
             print(f"⚠️  {tasarim.name} atlandı. (Geçerli bir Kategori veya Ürün Tipi klasöründe değil)")
             continue
             
         print(f"✅ İŞLENİYOR: {tasarim.name}")
         print(f"   ► Tip: {urun_tipi} | Kategori: {ust_kat_kod} ({ust_kat_isim}) | Sayaç: {en_son_kullanilan_sayac + 1}")
         
         # Gerekli mockupları önbelleğe yükle
         sabit_config = config.get("mockuplar_sabit", {})
         oda_config = config.get("mockuplar_oda", {})
         
         # UI'dan gelen 'fit_mode' bilgisini mockuplara bas
         arayuz_ayarlari = config.get("arayuz_ayarlari", {})
         fit_mode = arayuz_ayarlari.get("fit_mode", "cover")
         for mock_k, mock_v in sabit_config.items():
              mock_v["fit_mode"] = fit_mode
         for mock_k, mock_v in oda_config.items():
              mock_v["fit_mode"] = fit_mode

         import main as mockup_motoru # Yardımcı resmi işleme fonksiyonları
         
         sabit_mockuplar = mockup_motoru.mockup_dosyalarini_al(mockup_motoru.SABIT_DIR, sabit_config)
         tum_oda_mockuplari = mockup_motoru.mockup_dosyalarini_al(mockup_motoru.ODA_DIR, oda_config)
         
         # Tasarımı RAM'e al
         try:
             tasarim_img = mockup_motoru.Image.open(str(tasarim)).convert("RGBA")
             yonelim = mockup_motoru.tasarim_yonelimi(tasarim_img)
         except Exception as e:
             print(f"❌ Tasarım açılamadı ({tasarim.name}): {e}")
             continue

         # Yerel kaydetme ayarları
         urun_klasoru = CIKTI_EXCEL_DIR / "Uretilen_Gorseller" / str(en_son_kullanilan_sayac + 1)
         urun_klasoru.mkdir(parents=True, exist_ok=True)
         cikti_kalite = gorsel_sabitleri.get("cikti_kalite", 95)
         
         gorseller_link_listesi = []
         dosya_sayaci = 0

         # ─── 1.JPG: ANA ÜRÜN FOTOĞRAFI ───
         dosya_sayaci += 1
         cikti_dosya = urun_klasoru / f"{dosya_sayaci}.jpg"
         mockup_motoru.kaydet(tasarim_img, cikti_dosya, cikti_kalite)
         url = cloud_uploader.upload_image(cikti_dosya, f"{ust_kat_kod}{marka}{en_son_kullanilan_sayac + 1}", f"{dosya_sayaci}.jpg")
         gorseller_link_listesi.append(url)
         print(f"   ► MOCKUP [1]: {dosya_sayaci}.jpg ← {tasarim.name}")

         # ─── SABİT MOCKUP'LAR (2, 3, 4) ───
         uygun_sabit = mockup_motoru.yonelime_gore_filtrele(sabit_mockuplar, yonelim)
         for mockup_yolu, koordinatlar in uygun_sabit:
             dosya_sayaci += 1
             cikti_dosya = urun_klasoru / f"{dosya_sayaci}.jpg"
             mockup_img = mockup_motoru.Image.open(str(mockup_yolu)).convert("RGBA")
             sonuc = mockup_motoru.tasarim_yerlestir(mockup_img, tasarim_img, koordinatlar)
             mockup_motoru.kaydet(sonuc, cikti_dosya, cikti_kalite)
             url = cloud_uploader.upload_image(cikti_dosya, f"{ust_kat_kod}{marka}{en_son_kullanilan_sayac + 1}", f"{dosya_sayaci}.jpg")
             gorseller_link_listesi.append(url)
             print(f"   ► MOCKUP [{dosya_sayaci}]: {dosya_sayaci}.jpg ← {mockup_yolu.name}")

         # ─── ODA MOCKUP'LARI (5+) ───
         uygun_odalar = mockup_motoru.yonelime_gore_filtrele(tum_oda_mockuplari, yonelim)
         import random
         secilecek_sayi = min(gorsel_sabitleri.get("rastgele_oda_sayisi", 5), len(uygun_odalar))
         if secilecek_sayi > 0:
             secilen_odalar = random.sample(uygun_odalar, secilecek_sayi)
             for mockup_yolu, koordinatlar in secilen_odalar:
                 dosya_sayaci += 1
                 cikti_dosya = urun_klasoru / f"{dosya_sayaci}.jpg"
                 mockup_img = mockup_motoru.Image.open(str(mockup_yolu)).convert("RGBA")
                 sonuc = mockup_motoru.tasarim_yerlestir(mockup_img, tasarim_img, koordinatlar)
                 mockup_motoru.kaydet(sonuc, cikti_dosya, cikti_kalite)
                 url = cloud_uploader.upload_image(cikti_dosya, f"{ust_kat_kod}{marka}{en_son_kullanilan_sayac + 1}", f"{dosya_sayaci}.jpg")
                 gorseller_link_listesi.append(url)
                 print(f"   ► MOCKUP [{dosya_sayaci}]: {dosya_sayaci}.jpg ← {mockup_yolu.name}")

         # Gerekli boşlukları tamamla (Trendyol 8 görsel alır)
         while len(gorseller_link_listesi) < 8:
             gorseller_link_listesi.append("")
             
         # 2. Ürün Başlığı ve İçeriğini Yapay Zeka ile Üret!
         # İsimden türü çıkar (1_TEKLI_AFIS -> Tekli Afiş vb.)
         set_turu_isim = config["trendyol_ayarlar"]["urun_tipleri"].get(urun_tipi, {}).get("isim", "Afiş Tablo")
         ai_sonuc = ai_creator.icerik_olustur(tasarim.stem, ust_kat_isim, set_turu_isim)
         
         # Sayacı bu tasarım için sabitle
         en_son_kullanilan_sayac = variant_engine.sayaci_arttir()
         islenen_tasarim_sayisi += 1
         
         # 3. Yirmi (20) Varyantı Tek Kalemde Üret
         varyantlar = variant_engine.varyantlari_olustur(urun_tipi, ust_kat_kod, en_son_kullanilan_sayac)
         
         print(f"   ► AI Başlık: {ai_sonuc['baslik']}")
         print(f"   ► {len(varyantlar)} Adet SKU ve Barkod üretildi.\n")
         
         # 4. Trendyol Excel Şablonu İçin Satırları Hazırla
         for idx, varyant in enumerate(varyantlar):
             satir = {
                 "Barkod": varyant["Barkod"],
                 "Model Kodu": varyant["Model Kodu"],
                 "Marka": marka,
                 "Kategori": ust_kat_isim,  # Kategori ismi Trendyol'dan seçtirilebilir
                 "Ürün Adı": ai_sonuc['baslik'],
                 "Ürün Açıklaması": ai_sonuc['aciklama'],
                 "Piyasa Satış Fiyatı (KDV Dahil)": int(arayuz_ayarlari.get("piyasa_fiyati", 500)),
                 "Trendyol'da Satılacak Fiyat (KDV Dahil)": int(arayuz_ayarlari.get("satis_fiyati", 299)),
                 "Ürün Stok Adedi": 100,
                 "Stok Kodu": varyant["Tedarikçi Stok Kodu"],
                 "Kdv Oranı": "20",
                 "Desi": "1",
                 "Görsel Linki 1": gorseller_link_listesi[0],
                 "Görsel Linki 2": gorseller_link_listesi[1],
                 "Görsel Linki 3": gorseller_link_listesi[2],
                 "Görsel Linki 4": gorseller_link_listesi[3],
                 "Görsel Linki 5": gorseller_link_listesi[4],
                 "Görsel Linki 6": gorseller_link_listesi[5],
                 "Görsel Linki 7": gorseller_link_listesi[6],
                 "Görsel Linki 8": gorseller_link_listesi[7],
                 "Varyant - Ebat": varyant["Ebat"],
                 "Varyant - Renk": varyant["Renk"]
             }
             tum_excel_verisi.append(satir)
    
    
    if len(tum_excel_verisi) > 0:
        # PANDAS İLE EXCEL'E DÖKME
        df = pd.DataFrame(tum_excel_verisi)
        
        # Güncel Tarih ile Dosya Oluştur
        zaman_damgasi = datetime.now().strftime("%Y%m%d_%H%M%S")
        excel_dosyasi = CIKTI_EXCEL_DIR / f"Trendyol_Yukleme_{zaman_damgasi}.xlsx"
        
        try:
            df.to_excel(str(excel_dosyasi), index=False)
            print("═" * 60)
            print(f"🎉 BAŞARILI! TOPLAM {islenen_tasarim_sayisi} TASARIM (Görsel) İŞLENDİ.")
            print(f"📊 EXCEL DOSYASI HAZIR: {excel_dosyasi.name} ({len(tum_excel_verisi)} Satır/Varyant)")
            
            # config içindeki sayacı kalıcı olarak güncelle
            update_sayac(config, en_son_kullanilan_sayac)
            print(f"💾 Bir sonraki yükleme için Sayaç '{en_son_kullanilan_sayac}' olarak kaydedildi.")
            print("═" * 60)
            
        except Exception as e:
            print(f"❌ Excel dosyası oluşturulurken hata: {e}")
            print("   Lütfen Excel dosyasının/klasörünün açık olmadığından emin olun.")


if __name__ == "__main__":
    ana_isleyici()

