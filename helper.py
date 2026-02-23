"""
Mockup Koordinat Belirleyici (Helper)
Kullanım: python helper.py
- Bir görsel seçin (sabit veya oda mockup'ınız)
- Mouse ile tasarımın geleceği alanın önce Sol-Üst köşesine tıklayın.
- Sonra Sağ-Alt köşesine tıklayın.
- Bilgiler boyutlandırmaya göre orijinal çözünürlükte hesaplanıp config.json'a kaydedilir.
"""

import json
import sys
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox

try:
    from PIL import Image, ImageTk
except ImportError:
    print("❌ Pillow kütüphanesi bulunamadı! Lütfen 'pip install Pillow' komutuyla kurun.")
    sys.exit(1)

BASE_DIR = Path(__file__).parent.resolve()
CONFIG_FILE = BASE_DIR / "config.json"

class MockupHelper:
    def __init__(self, root):
        self.root = root
        self.root.title("🎨 Mockup Koordinat Belirleyici Asistan")
        
        # Ekran boyutuna göre pencere sığdırma oranları
        self.max_width = self.root.winfo_screenwidth() - 100
        self.max_height = self.root.winfo_screenheight() - 150
        
        self.canvas = tk.Canvas(root, cursor="crosshair", bg="#333333")
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        self.image_path = None
        self.original_image = None
        self.tk_image = None
        self.scale_factor = 1.0  # Küçültme oranı (büyük resimler ekrana sığsın diye)
        
        self.points = []
        self.rect_id = None
        self.oval_id = None
        
        self.setup_ui()
        
        # Başlarken direkt dosya seçtir
        self.root.after(100, self.load_image)
        
    def setup_ui(self):
        btn_frame = tk.Frame(self.root, bg="#f0f0f0")
        btn_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=5)
        
        tk.Button(btn_frame, text="📂 Başka Görsel Seç", command=self.load_image, font=("Arial", 10, "bold")).pack(side=tk.LEFT, padx=10)
        tk.Button(btn_frame, text="🔄 Seçimi Temizle", command=self.clear_selection, font=("Arial", 10)).pack(side=tk.LEFT, padx=10)
        
        self.info_label = tk.Label(btn_frame, text="Lütfen Sol-Üst köşeye tıklayın.", font=("Arial", 12, "bold"), fg="#1565C0", bg="#f0f0f0")
        self.info_label.pack(side=tk.RIGHT, padx=20)
        
        self.canvas.bind("<Button-1>", self.on_click)

    def load_image(self):
        path = filedialog.askopenfilename(
            title="Mockup Görseli Seç",
            filetypes=[("Resim Dosyaları", "*.jpg *.jpeg *.png *.webp")],
            initialdir=str(BASE_DIR)
        )
        if not path:
            if not self.image_path:
                self.root.destroy()
            return
            
        self.image_path = Path(path)
        self.original_image = Image.open(self.image_path)
        orig_w, orig_h = self.original_image.size
        
        # Eğer resim çok büyükse ekrana sığdırmak için boyutlandırma oranı hesapla
        scale_w = self.max_width / orig_w
        scale_h = self.max_height / orig_h
        self.scale_factor = min(1.0, scale_w, scale_h) 
        
        new_w = int(orig_w * self.scale_factor)
        new_h = int(orig_h * self.scale_factor)
        
        resized_img = self.original_image.resize((new_w, new_h), Image.Resampling.LANCZOS)
        self.tk_image = ImageTk.PhotoImage(resized_img)
        
        self.root.geometry(f"{new_w}x{new_h + 50}")
        self.canvas.config(width=new_w, height=new_h)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor=tk.NW, image=self.tk_image)
        
        self.root.title(f"🎨 Mockup: {self.image_path.name} | Gerçek Çözünürlük: {orig_w}x{orig_h}")
        self.clear_selection()

    def clear_selection(self):
        self.points = []
        if self.rect_id:
            self.canvas.delete(self.rect_id)
            self.rect_id = None
        if self.oval_id:
            self.canvas.delete(self.oval_id)
            self.oval_id = None
        self.info_label.config(text="1. Adım: Sol-Üst köşeye tıklayın.", fg="#1565C0")

    def on_click(self, event):
        if not self.image_path:
            return
            
        if len(self.points) == 0:
            # İLK TIKLAMA: Sol Üst Köşe
            self.points.append((event.x, event.y))
            r = 4
            self.oval_id = self.canvas.create_oval(event.x-r, event.y-r, event.x+r, event.y+r, fill="#ef5350", outline="#b71c1c", width=2)
            self.info_label.config(text="2. Adım: Sağ-Alt köşeye tıklayın.", fg="#2E7D32")
            
        elif len(self.points) == 1:
            # İKİNCİ TIKLAMA: Sağ Alt Köşe
            x1, y1 = self.points[0]
            x2, y2 = event.x, event.y
            
            # Koordinatları matematiksel olarak düzelt (kullanıcı ters tıklamış olabilir)
            p_x1, p_x2 = min(x1, x2), max(x1, x2)
            p_y1, p_y2 = min(y1, y2), max(y1, y2)
            
            self.points.append((p_x2, p_y2)) 
            
            # Seçim alanına yeşil dikdörtgen çiz
            self.rect_id = self.canvas.create_rectangle(p_x1, p_y1, p_x2, p_y2, outline="#00ff00", width=3, dash=(5, 5))
            
            self.info_label.config(text="Hesaplanıyor...", fg="black")
            
            # Seçimin görünmesi için 0.5 saniye bekle, sonra kaydet ekranını aç
            self.root.after(500, lambda: self.ask_and_save(p_x1, p_y1, p_x2, p_y2))

    def ask_and_save(self, x1, y1, x2, y2):
        # Ekranda tıklanan ölçekli pikselleri orijinal (dev) piksel koordinatlarına çevir
        real_x = int(x1 / self.scale_factor)
        real_y = int(y1 / self.scale_factor)
        real_w = int((x2 - x1) / self.scale_factor)
        real_h = int((y2 - y1) / self.scale_factor)
        
        # Yönelim belirle (Uzun kenar hesabı)
        orientation = "portrait" if real_h > real_w else "landscape"
        
        msg = (
            f"🎯 Koordinatlar Hesaplandı!\n\n"
            f"Gerçek X: {real_x}, Gerçek Y: {real_y}\n"
            f"Genişlik: {real_w}, Yükseklik: {real_h}\n"
            f"Yönelim: {orientation}\n\n"
            f"Bu mockup hangi gruba kaydedilsin?"
        )
        
        win = tk.Toplevel(self.root)
        win.title("✅ Onay ve Kayıt")
        win.geometry("400x280")
        win.transient(self.root)
        win.grab_set()
        
        tk.Label(win, text=msg, font=("Arial", 11), justify=tk.LEFT).pack(pady=15)
        
        def save(grup):
            self.update_config_file(grup, real_x, real_y, real_w, real_h, orientation)
            win.destroy()
            
            # Kayıt sonrası diğer resmi seçmek ister mi diye sor
            cevap = messagebox.askyesno("Devam?", "Başarıyla kaydedildi!\nBaşka bir görsel ayarlamak ister misiniz?")
            if cevap:
                self.load_image()
            else:
                self.root.destroy()
            
        tk.Button(win, text="📌 Sabit Mockup Olarak Kaydet (MOCKUPLAR_SABIT)", bg="#e3f2fd", command=lambda: save("mockuplar_sabit"), height=2).pack(fill=tk.X, padx=20, pady=5)
        tk.Button(win, text="🏠 Oda Mockup Olarak Kaydet (MOCKUPLAR_ODA)", bg="#f1f8e9", command=lambda: save("mockuplar_oda"), height=2).pack(fill=tk.X, padx=20, pady=5)
        tk.Button(win, text="🔄 İptal (Yeniden Çiz)", command=lambda: [win.destroy(), self.clear_selection()]).pack(pady=10)

    def update_config_file(self, grup, x, y, w, h, orientation):
        try:
            if CONFIG_FILE.exists():
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    config = json.load(f)
            else:
                config = {"mockuplar_sabit": {}, "mockuplar_oda": {}, "ayarlar": {}}
                
            if grup not in config:
                config[grup] = {}
                
            dosya_adi = self.image_path.name
            
            config[grup][dosya_adi] = {
                "orientation": orientation,
                "x": x,
                "y": y,
                "width": w,
                "height": h
            }
            
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(config, f, indent=4, ensure_ascii=False)
                
        except Exception as e:
            messagebox.showerror("Hata", f"Config.json güncellenirken kritik hata:\n{e}")

if __name__ == "__main__":
    root = tk.Tk()
    app = MockupHelper(root)
    root.mainloop()
