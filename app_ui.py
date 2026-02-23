"""
Trendyol & Mockup Otomasyonu Masaüstü Uygulaması
Kullanım: py app_ui.py
"""

import sys
import json
import shutil
import threading
from pathlib import Path

try:
    import customtkinter as ctk
    from tkinter import filedialog, messagebox
except ImportError:
    print("❌ Lütfen 'pip install customtkinter' çalıştırın.")
    sys.exit(1)

# Bizim Yazdığımız Modüller
import main_trendyol

# Ayarlar ve Tema
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

BASE_DIR = Path(__file__).parent.resolve()
CONFIG_FILE = BASE_DIR / "config.json"
GIRDI_DIR = BASE_DIR / "GIRDI_TASARIMLAR"


class PrintRedirector:
    """ Konsoldaki 'print' çıktılarını alıp arayüzdeki yazı kutusuna basan sistem. """
    def __init__(self, textbox):
        self.textbox = textbox

    def write(self, string):
        self.textbox.insert(ctk.END, string)
        self.textbox.see(ctk.END)
        self.textbox.update()

    def flush(self):
        pass


class TrendyolApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("🚀 VogoLabs | E-Ticaret & Trendyol Ürün Otomasyonu")
        self.geometry("900x700")
        self.minsize(800, 600)

        # Seçilen Dosyalar
        self.secili_dosyalar = []
        self.config_data = self.config_yukle()

        # GUI Bileşenlerini Oluştur
        self.arayuzu_kur()

    def config_yukle(self):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            messagebox.showerror("Hata", f"config.json bulunamadı!\n{e}")
            sys.exit(1)

    def arayuzu_kur(self):
        # Sol Panel (Girdi Alanları)
        self.sol_panel = ctk.CTkFrame(self, width=320, corner_radius=0)
        self.sol_panel.pack(side=ctk.LEFT, fill=ctk.Y, padx=0, pady=0)

        ctk.CTkLabel(self.sol_panel, text="KONTROL PANELİ", font=ctk.CTkFont(size=20, weight="bold")).pack(pady=(30, 20))

        # --- TASARIM SEÇİMİ ---
        self.btn_dosya_sec = ctk.CTkButton(self.sol_panel, text="📁 Tasarımları Seç", command=self.dosyalari_sec)
        self.btn_dosya_sec.pack(pady=10, padx=20, fill=ctk.X)

        self.lbl_dosya_bilgi = ctk.CTkLabel(self.sol_panel, text="Hiç dosya seçilmedi.", text_color="gray")
        self.lbl_dosya_bilgi.pack(pady=(0, 20), padx=20)

        # --- ÜRÜN TİPİ (Tekli, 2'li vb) ---
        ctk.CTkLabel(self.sol_panel, text="Ürün (Set) Tipi:", anchor="w").pack(padx=20, fill=ctk.X)
        
        tipler = list(self.config_data.get("trendyol_ayarlar", {}).get("urun_tipleri", {}).keys())
        if not tipler:
            tipler = ["1_TEKLI_AFIS"]
            
        self.var_urun_tipi = ctk.StringVar(value=tipler[0])
        self.cmb_urun_tipi = ctk.CTkOptionMenu(self.sol_panel, values=tipler, variable=self.var_urun_tipi)
        self.cmb_urun_tipi.pack(pady=5, padx=20, fill=ctk.X)

        # --- KATEGORİ ---
        ctk.CTkLabel(self.sol_panel, text="Kategori / Tema:", anchor="w").pack(pady=(15, 0), padx=20, fill=ctk.X)
        
        kategoriler_dict = self.config_data.get("trendyol_ayarlar", {}).get("kategoriler", {})
        kategori_isimleri = [f"{kod}_{isim}" for kod, isim in kategoriler_dict.items()]
        if not kategori_isimleri:
            kategori_isimleri = ["1060_Doga"]
            
        self.var_kategori = ctk.StringVar(value=kategori_isimleri[0])
        self.cmb_kategori = ctk.CTkOptionMenu(self.sol_panel, values=kategori_isimleri, variable=self.var_kategori)
        self.cmb_kategori.pack(pady=5, padx=20, fill=ctk.X)

        # --- BAŞLAT BUTONU ---
        self.btn_baslat = ctk.CTkButton(
            self.sol_panel, 
            text="🚀 ÜRETİME BAŞLA", 
            font=ctk.CTkFont(size=16, weight="bold"),
            fg_color="#00C853", 
            hover_color="#00A040",
            height=50,
            command=self.isleyiciyi_baslat
        )
        self.btn_baslat.pack(side=ctk.BOTTOM, pady=30, padx=20, fill=ctk.X)

        # Sağ Panel (Konsol / Log Alanı)
        self.sag_panel = ctk.CTkFrame(self)
        self.sag_panel.pack(side=ctk.RIGHT, fill=ctk.BOTH, expand=True, padx=20, pady=20)
        
        ctk.CTkLabel(self.sag_panel, text="⚙️ İşlem Terminali", font=ctk.CTkFont(size=14, weight="bold")).pack(pady=10, anchor="w", padx=10)
        
        self.konsol = ctk.CTkTextbox(self.sag_panel, font=ctk.CTkFont(family="Consolas", size=13))
        self.konsol.pack(fill=ctk.BOTH, expand=True, padx=10, pady=(0, 10))
        
        # İlk mesajı bas
        self.konsol.insert("0.0", "Trendyol Otomasyon Sistemine Hoş Geldiniz!\n\n")
        self.konsol.insert("end", "Bu ekrandan tüm işlemlerinizi tek tıklama ile yönetebilirsiniz.\n")
        self.konsol.insert("end", ">> 1. Sol taraftan Tasarım görsellerinizi seçin.\n")
        self.konsol.insert("end", ">> 2. Ürün türünüzü ve kategorinizi ilgili menülerden seçin.\n")
        self.konsol.insert("end", ">> 3. Üretime Başla butonuna tıklayın ve gerisini AI motorlarına bırakın!\n\n")

    def dosyalari_sec(self):
        dosya_yollari = filedialog.askopenfilenames(
            title="Tasarımları Seç (Png, Jpg)", 
            filetypes=[("Resim İmajları", "*.jpg *.jpeg *.png *.webp")]
        )
        if dosya_yollari:
            self.secili_dosyalar = dosya_yollari
            self.lbl_dosya_bilgi.configure(text=f"✅ {len(self.secili_dosyalar)} Dosya Seçildi.")
            
    def klasorleri_temizle_ve_hazirla(self, secilen_tip, secilen_kat):
        """ GIRDI_TASARIMLAR içini tamamen temizler, seçili dosyaları hedef klasöre kopyalar. """
        if GIRDI_DIR.exists():
            shutil.rmtree(GIRDI_DIR, ignore_errors=True)
            
        hedef_klasor = GIRDI_DIR / secilen_tip / secilen_kat
        hedef_klasor.mkdir(parents=True, exist_ok=True)
        
        for p in self.secili_dosyalar:
            shutil.copy(p, hedef_klasor / Path(p).name)
            
        return hedef_klasor

    def isleme_arka_plani(self):
        """ İşlemler çalışırken UI donmaması için Thread içinde çağrılır. """
        tip = self.var_urun_tipi.get()
        kat = self.var_kategori.get()
        
        print(f"\n--- YENİ İŞLEM BAŞLATILDI ---")
        print(f"Bölüm: {tip}")
        print(f"Kategori: {kat}")
        print(f"Seçilen Görev Sayısı: {len(self.secili_dosyalar)}\n")
        
        try:
            # 1. Klasör düzenini yarat
            print("⏳ Dosyalar çalışma alanına hazırlanıyor...")
            self.klasorleri_temizle_ve_hazirla(tip, kat)
            
            # 2. Asıl sistemin Terminal Çıktılarını (sys.stdout) bizim Arayüzdeki Kutuya (konsola) yönlendir
            orj_stdout = sys.stdout
            sys.stdout = PrintRedirector(self.konsol)
            
            # 3. YAZDIĞIMIZ DEV ÇEKİRDEĞİ ÇALIŞTIR (main_trendyol.py içindeki her şeyi)
            main_trendyol.ana_isleyici()
            
            # Çıktıları geri bağla
            sys.stdout = orj_stdout
            
            print("\n✅ TÜM İŞLEMLER BİTTİ! Dosyalarınızı CIKTI_EXCEL klasöründen alabilirsiniz.")
            messagebox.showinfo("Başarılı", "Otomasyon başarıyla tamamlandı!\nExcel dosyanız CIKTI_EXCEL klasöründe sizi bekliyor.")
            
        except Exception as e:
            sys.stdout = sys.__stdout__
            print(f"\n❌ Kritik Hata Oluştu: {e}")
            messagebox.showerror("Hata", f"İşlem sırasında beklenmeyen bir hata oldu:\n{e}")
            
        finally:
            self.btn_baslat.configure(state="normal", text="🚀 ÜRETİME BAŞLA")

    def isleyiciyi_baslat(self):
        if not self.secili_dosyalar:
            messagebox.showwarning("Uyarı", "Lütfen önce tasarım dosyaları (Göz At) seçin.")
            return
            
        # Butonu devre dışı bırak (spam engellemek için)
        self.btn_baslat.configure(state="disabled", text="⏳ İŞLENİYOR...")
        
        # Donmayı önlemek için Arka Plan kanalında (Thread) çalıştır
        t = threading.Thread(target=self.isleme_arka_plani)
        t.start()


if __name__ == "__main__":
    app = TrendyolApp()
    app.mainloop()
