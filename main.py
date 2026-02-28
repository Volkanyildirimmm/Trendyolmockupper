"""
╔══════════════════════════════════════════════════════════════╗
║              ETSY MOCKUP OTOMASYONU v1.0                    ║
║                                                              ║
║  Tasarımları sabit ve rastgele oda mockup'larına             ║
║  otomatik olarak yerleştirir.                                ║
╚══════════════════════════════════════════════════════════════╝

Kullanım:
    python main.py

Klasör Yapısı:
    GIRDI_TASARIMLAR/   → Tasarım dosyaları (.png, .jpg)
    MOCKUPLAR_SABIT/    → 3 sabit mockup dosyası
    MOCKUPLAR_ODA/      → Minimalist oda görselleri havuzu
    CIKTI/              → Sonuç dosyaları (ürün adıyla klasörlenir)
    config.json         → Koordinat ve ayar yapılandırması
"""

import os
import sys
import json
import random
import shutil
from pathlib import Path
from datetime import datetime

try:
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
except ImportError:
    print("❌ Pillow kütüphanesi bulunamadı!")
    print("   Kurulum: pip install Pillow")
    sys.exit(1)


# ─────────────────────────────────────────────
# YAPILANDIRMA
# ─────────────────────────────────────────────
BASE_DIR = Path(__file__).parent.resolve()
GIRDI_DIR = BASE_DIR / "GIRDI_TASARIMLAR"
SABIT_DIR = BASE_DIR / "MOCKUPLAR_SABIT"
ODA_DIR = BASE_DIR / "MOCKUPLAR_ODA"
CIKTI_DIR = BASE_DIR / "CIKTI"
CONFIG_FILE = BASE_DIR / "config.json"

DESTEKLENEN_UZANTILAR = {".png", ".jpg", ".jpeg", ".webp"}


def banner():
    """Başlangıç bannerı yazdırır."""
    print()
    print("╔══════════════════════════════════════════════════════════╗")
    print("║           🎨 ETSY MOCKUP OTOMASYONU v1.0               ║")
    print("╠══════════════════════════════════════════════════════════╣")
    print(f"║  📅 Tarih : {datetime.now().strftime('%Y-%m-%d %H:%M:%S'):<42} ║")
    print(f"║  📂 Dizin : {str(BASE_DIR)[-42:]:<42} ║")
    print("╚══════════════════════════════════════════════════════════╝")
    print()


def config_yukle() -> dict:
    """config.json dosyasını okur ve döndürür."""
    if not CONFIG_FILE.exists():
        print(f"❌ Yapılandırma dosyası bulunamadı: {CONFIG_FILE}")
        sys.exit(1)

    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        config = json.load(f)

    print(f"✅ Yapılandırma yüklendi: {CONFIG_FILE.name}")
    sabit_sayisi = len(config.get("mockuplar_sabit", {}))
    oda_sayisi = len(config.get("mockuplar_oda", {}))
    print(f"   ├── Sabit mockup tanımı : {sabit_sayisi}")
    print(f"   ├── Oda mockup tanımı   : {oda_sayisi}")
    print(f"   └── Rastgele seçim      : {config.get('ayarlar', {}).get('rastgele_oda_sayisi', 5)} adet")
    return config


def tasarim_yonelimi(img: Image.Image) -> str:
    """Tasarımın yönelimini belirler: 'portrait' veya 'landscape'."""
    w, h = img.size
    if h > w:
        return "portrait"
    elif w > h:
        return "landscape"
    else:
        return "portrait"  # Kare görseller dikey olarak kabul edilir


def tasarimlari_listele() -> list[Path]:
    """GIRDI_TASARIMLAR klasöründeki uygun dosyaları listeler."""
    if not GIRDI_DIR.exists():
        print(f"❌ Giriş klasörü bulunamadı: {GIRDI_DIR}")
        sys.exit(1)

    dosyalar = [
        f for f in GIRDI_DIR.iterdir()
        if f.is_file() and f.suffix.lower() in DESTEKLENEN_UZANTILAR
    ]

    if not dosyalar:
        print("⚠️  GIRDI_TASARIMLAR klasöründe uygun tasarım dosyası bulunamadı.")
        print(f"   Desteklenen formatlar: {', '.join(DESTEKLENEN_UZANTILAR)}")
        sys.exit(0)

    dosyalar.sort(key=lambda x: x.name.lower())
    print(f"📁 {len(dosyalar)} tasarım dosyası bulundu:")
    for d in dosyalar:
        print(f"   ├── {d.name}")
    print()
    return dosyalar


def mockup_dosyalarini_al(klasor: Path, config_bolum: dict) -> list[tuple[Path, dict]]:
    """
    Belirtilen klasördeki mockup dosyalarını config bilgileriyle eşleştirir.
    Döndürür: [(dosya_yolu, koordinat_bilgisi), ...]
    """
    sonuc = []
    for dosya_adi, koordinatlar in config_bolum.items():
        dosya_yolu = klasor / dosya_adi
        if dosya_yolu.exists():
            sonuc.append((dosya_yolu, koordinatlar))
        else:
            print(f"   ⚠️  Mockup bulunamadı (atlanıyor): {dosya_adi}")
    return sonuc


def yonelime_gore_filtrele(
    mockup_listesi: list[tuple[Path, dict]],
    tasarim_yonelim: str
) -> list[tuple[Path, dict]]:
    """Tasarımın yönelimine uygun mockup'ları filtreler."""
    uygun = [
        (yol, koord) for yol, koord in mockup_listesi
        if koord.get("orientation", "portrait") == tasarim_yonelim
    ]

    if not uygun:
        # Uygun yönelimde mockup yoksa hepsini döndür
        print(f"   ℹ️  '{tasarim_yonelim}' yöneliminde mockup bulunamadı, tümü kullanılacak.")
        return mockup_listesi

    return uygun


def find_perspective_coeffs(dst_pts, src_pts):
    import numpy as np
    matrix = []
    for p1, p2 in zip(dst_pts, src_pts):
        matrix.append([p1[0], p1[1], 1, 0, 0, 0, -p2[0]*p1[0], -p2[0]*p1[1]])
        matrix.append([0, 0, 0, p1[0], p1[1], 1, -p2[1]*p1[0], -p2[1]*p1[1]])
    A = np.array(matrix, dtype=float)
    B = np.array(src_pts).reshape(8)
    res = np.linalg.solve(A, B)
    return res.reshape(8)

def tasarim_yerlestir(
    mockup_img: Image.Image,
    tasarim_img: Image.Image,
    koordinatlar: dict
) -> Image.Image:
    """
    Tasarımı mockup görselinin belirtilen koordinatlarına yerleştirir.
    Perspektif (4 köşe) ve harmanlama (Multiply) desteklidir.
    """
    sonuc = mockup_img.copy().convert("RGBA")

    if "points" in koordinatlar:
        import numpy as np
        from PIL import ImageChops
        
        points = koordinatlar["points"]
        w_dist = int(np.hypot(points[1][0] - points[0][0], points[1][1] - points[0][1]))
        h_dist = int(np.hypot(points[3][0] - points[0][0], points[3][1] - points[0][1]))
        
        fit_mode = koordinatlar.get("fit_mode", "contain")
        tasarim_kopyasi = tasarim_boyutlandir(tasarim_img, w_dist, h_dist, fit_mode)
        tw, th = tasarim_kopyasi.size
        
        src_pts = [(0, 0), (tw, 0), (tw, th), (0, th)]
        coeffs = find_perspective_coeffs(points, src_pts)
        
        transformed_tasarim = tasarim_kopyasi.transform(
            sonuc.size,
            Image.PERSPECTIVE,
            coeffs,
            resample=Image.BICUBIC
        )
        
        mask = transformed_tasarim.split()[3]
        
        if koordinatlar.get("blend_mode") == "multiply":
            bg_rgb = sonuc.convert("RGB")
            fg_rgb = transformed_tasarim.convert("RGB")
            multiplied = ImageChops.multiply(bg_rgb, fg_rgb)
            sonuc.paste(multiplied, (0, 0), mask)
        else:
            sonuc.paste(transformed_tasarim, (0, 0), transformed_tasarim)
            
        return sonuc

    # Eski Sistem (Geriye Dönük Uyumluluk için X, Y, W, H)
    x = koordinatlar["x"]
    y = koordinatlar["y"]
    w = koordinatlar["width"]
    h = koordinatlar["height"]

    fit_mode = koordinatlar.get("fit_mode", "contain")
    tasarim_kopyasi = tasarim_boyutlandir(tasarim_img, w, h, fit_mode)
    golge = golge_olustur(tasarim_kopyasi, offset=4, blur_radius=8)

    golge_x = x + 2
    golge_y = y + 2
    if golge.mode == "RGBA":
        sonuc.paste(golge, (golge_x, golge_y), golge)
    else:
        sonuc.paste(golge, (golge_x, golge_y))

    if tasarim_kopyasi.mode == "RGBA":
        sonuc.paste(tasarim_kopyasi, (x, y), tasarim_kopyasi)
    else:
        sonuc.paste(tasarim_kopyasi, (x, y))

    return sonuc


def tasarim_boyutlandir(tasarim: Image.Image, hedef_w: int, hedef_h: int, fit_mode: str = "contain") -> Image.Image:
    """
    Tasarımı hedef alana sığdırır.
    fit_mode = "contain": En-boy orantılı sığdırır (boşluk kalabilir).
    fit_mode = "cover": En-boy orantılı doldurur (taşıp ortadan kesilir).
    """
    tasarim_kopyasi = tasarim.copy()
    orijinal_w, orijinal_h = tasarim_kopyasi.size

    oran_w = hedef_w / orijinal_w
    oran_h = hedef_h / orijinal_h
    
    if fit_mode == "cover":
        oran = max(oran_w, oran_h)
    else: # contain
        oran = min(oran_w, oran_h)

    yeni_w = int(orijinal_w * oran)
    yeni_h = int(orijinal_h * oran)

    tasarim_kopyasi = tasarim_kopyasi.resize(
        (yeni_w, yeni_h),
        Image.Resampling.LANCZOS
    )
    
    if fit_mode == "cover":
        # Ortadan kırp
        left = (yeni_w - hedef_w) // 2
        top = (yeni_h - hedef_h) // 2
        right = left + hedef_w
        bottom = top + hedef_h
        return tasarim_kopyasi.crop((left, top, right, bottom))
    else: # contain
        # Hedef alana ortalamak için boş bir RGBA görsel oluştur
        if yeni_w != hedef_w or yeni_h != hedef_h:
            tuval = Image.new("RGBA", (hedef_w, hedef_h), (0, 0, 0, 0))
            offset_x = (hedef_w - yeni_w) // 2
            offset_y = (hedef_h - yeni_h) // 2
            if tasarim_kopyasi.mode == "RGBA":
                tuval.paste(tasarim_kopyasi, (offset_x, offset_y), tasarim_kopyasi)
            else:
                tuval.paste(tasarim_kopyasi, (offset_x, offset_y))
            return tuval

    return tasarim_kopyasi


def golge_olustur(
    tasarim: Image.Image,
    offset: int = 4,
    blur_radius: int = 8,
    golge_renk: tuple = (0, 0, 0, 80)
) -> Image.Image:
    """Tasarım için hafif bir düşme gölgesi oluşturur."""
    w, h = tasarim.size
    golge = Image.new("RGBA", (w + offset * 2, h + offset * 2), (0, 0, 0, 0))

    # Tasarımın şeklini gölge olarak kullan
    if tasarim.mode == "RGBA":
        maske = tasarim.split()[3]  # Alpha kanalı
        golge_katman = Image.new("RGBA", tasarim.size, golge_renk)
        golge.paste(golge_katman, (offset, offset), maske)
    else:
        golge_katman = Image.new("RGBA", tasarim.size, golge_renk)
        golge.paste(golge_katman, (offset, offset))

    golge = golge.filter(ImageFilter.GaussianBlur(blur_radius))

    # Gölgeyi orijinal boyuta kırp
    golge = golge.crop((0, 0, w, h))
    return golge


def urun_adi_olustur(dosya: Path) -> str:
    """Dosya adından ürün klasör adı oluşturur."""
    ad = dosya.stem
    # Boşlukları ve özel karakterleri alt çizgiyle değiştir
    guvenli_ad = "".join(c if c.isalnum() or c in ("_", "-") else "_" for c in ad)
    # Birden fazla ardışık alt çizgiyi teke indir
    while "__" in guvenli_ad:
        guvenli_ad = guvenli_ad.replace("__", "_")
    return guvenli_ad.strip("_")


def kaydet(img: Image.Image, cikti_yolu: Path, kalite: int = 95):
    """Görseli belirtilen yola kaydeder."""
    cikti_yolu.parent.mkdir(parents=True, exist_ok=True)

    # RGBA ise JPEG için RGB'ye dönüştür
    if img.mode == "RGBA" and cikti_yolu.suffix.lower() in (".jpg", ".jpeg"):
        # Beyaz arka plan üzerine birleştir
        arka_plan = Image.new("RGB", img.size, (255, 255, 255))
        arka_plan.paste(img, mask=img.split()[3])
        img = arka_plan

    img.save(str(cikti_yolu), quality=kalite, optimize=True)


def ana_islem():
    """Ana işlem döngüsü."""
    banner()

    # Yapılandırmayı yükle
    config = config_yukle()
    ayarlar = config.get("ayarlar", {})
    rastgele_oda_sayisi = ayarlar.get("rastgele_oda_sayisi", 5)
    cikti_kalite = ayarlar.get("cikti_kalite", 95)
    print()

    # Tasarımları listele
    tasarimlar = tasarimlari_listele()

    # Sabit mockup'ları al
    sabit_config = config.get("mockuplar_sabit", {})
    sabit_mockuplar = mockup_dosyalarini_al(SABIT_DIR, sabit_config)
    print(f"📌 Sabit mockup: {len(sabit_mockuplar)} adet yüklendi")

    # Oda mockup'larını al
    oda_config = config.get("mockuplar_oda", {})
    tum_oda_mockuplari = mockup_dosyalarini_al(ODA_DIR, oda_config)
    print(f"🏠 Oda mockup havuzu: {len(tum_oda_mockuplari)} adet yüklendi")
    print()

    if not sabit_mockuplar and not tum_oda_mockuplari:
        print("❌ Hiçbir mockup dosyası bulunamadı! Lütfen mockup klasörlerini kontrol edin.")
        sys.exit(1)

    # İstatistikler
    toplam_islem = 0
    basarili = 0
    hatali = 0

    print("═" * 58)
    print("  🚀 İŞLEM BAŞLIYOR")
    print("═" * 58)
    print()

    for tasarim_idx, tasarim_dosyasi in enumerate(tasarimlar, 1):
        urun_cikti_dir = CIKTI_DIR / str(tasarim_idx)

        print(f"┌─ [{tasarim_idx}/{len(tasarimlar)}] 🎨 {tasarim_dosyasi.name}")
        print(f"│  📂 Çıktı: {tasarim_idx}/")

        try:
            # Tasarımı yükle
            tasarim_img = Image.open(str(tasarim_dosyasi)).convert("RGBA")
            yonelim = tasarim_yonelimi(tasarim_img)
            print(f"│  📐 Boyut: {tasarim_img.size[0]}x{tasarim_img.size[1]} ({yonelim})")

        except Exception as e:
            print(f"│  ❌ Tasarım yüklenemedi: {e}")
            hatali += 1
            print(f"└─ ❌ Atlandı")
            print()
            continue

        dosya_sayaci = 0

        # ─── 1.JPG: ANA ÜRÜN FOTOĞRAFI ───
        print(f"│")
        print(f"│  🖼️  Ana Ürün Fotoğrafı:")
        dosya_sayaci += 1
        toplam_islem += 1
        cikti_dosya = urun_cikti_dir / f"{dosya_sayaci}.jpg"
        try:
            kaydet(tasarim_img, cikti_dosya, cikti_kalite)
            basarili += 1
            print(f"│     ✅ {dosya_sayaci}.jpg ← {tasarim_dosyasi.name} (orijinal)")
        except Exception as e:
            hatali += 1
            print(f"│     ❌ {dosya_sayaci}.jpg ← {tasarim_dosyasi.name}: {e}")

        # ─── 2.JPG, 3.JPG, 4.JPG: SABİT MOCKUP'LAR ───
        print(f"│")
        print(f"│  📌 Sabit Mockup'lar:")

        # Sabit mockup'ları yönelime göre filtrele
        uygun_sabit = yonelime_gore_filtrele(sabit_mockuplar, yonelim)

        for mockup_yolu, koordinatlar in uygun_sabit:
            toplam_islem += 1
            dosya_sayaci += 1
            cikti_dosya = urun_cikti_dir / f"{dosya_sayaci}.jpg"

            try:
                mockup_img = Image.open(str(mockup_yolu)).convert("RGBA")
                sonuc = tasarim_yerlestir(mockup_img, tasarim_img, koordinatlar)
                kaydet(sonuc, cikti_dosya, cikti_kalite)
                basarili += 1
                print(f"│     ✅ {dosya_sayaci}.jpg ← {mockup_yolu.name}")

            except Exception as e:
                hatali += 1
                print(f"│     ❌ {dosya_sayaci}.jpg ← {mockup_yolu.name}: {e}")

        # ─── 5.JPG+: ODA MOCKUP'LARI ───
        print(f"│")
        print(f"│  🏠 Oda Mockup'ları:")

        # Oda mockup'larını yönelime göre filtrele
        uygun_odalar = yonelime_gore_filtrele(tum_oda_mockuplari, yonelim)

        # Rastgele seçim yap
        secilecek_sayi = min(rastgele_oda_sayisi, len(uygun_odalar))
        if secilecek_sayi == 0:
            print(f"│     ⚠️  Uygun oda mockup'u bulunamadı")
        else:
            secilen_odalar = random.sample(uygun_odalar, secilecek_sayi)

            for mockup_yolu, koordinatlar in secilen_odalar:
                toplam_islem += 1
                dosya_sayaci += 1
                cikti_dosya = urun_cikti_dir / f"{dosya_sayaci}.jpg"

                try:
                    mockup_img = Image.open(str(mockup_yolu)).convert("RGBA")
                    sonuc = tasarim_yerlestir(mockup_img, tasarim_img, koordinatlar)
                    kaydet(sonuc, cikti_dosya, cikti_kalite)
                    basarili += 1
                    print(f"│     ✅ {dosya_sayaci}.jpg ← {mockup_yolu.name}")

                except Exception as e:
                    hatali += 1
                    print(f"│     ❌ {dosya_sayaci}.jpg ← {mockup_yolu.name}: {e}")

        print(f"└─ ✨ {dosya_sayaci} dosya oluşturuldu")
        print()

    # ─── ÖZET ───
    print("═" * 58)
    print("  📊 İŞLEM ÖZETİ")
    print("═" * 58)
    print(f"  📁 İşlenen tasarım  : {len(tasarimlar)}")
    print(f"  🖼️  Toplam mockup    : {toplam_islem}")
    print(f"  ✅ Başarılı          : {basarili}")
    print(f"  ❌ Hatalı            : {hatali}")
    print(f"  📂 Çıktı klasörü    : {CIKTI_DIR}")
    print("═" * 58)

    if basarili > 0:
        print()
        print("  🎉 İşlem tamamlandı! Çıktıları kontrol edebilirsiniz.")
    elif toplam_islem == 0:
        print()
        print("  ⚠️  Hiçbir mockup oluşturulamadı. Klasörleri kontrol edin.")

    print()


if __name__ == "__main__":
    ana_islem()
