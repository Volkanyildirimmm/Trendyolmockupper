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
        self.polygon_id = None
        self.oval_ids = []
        
        self.setup_ui()
        
        # Başlarken direkt dosya seçtir
        self.root.after(100, self.load_image)
        
    def setup_ui(self):
        btn_frame = tk.Frame(self.root, bg="#f0f0f0")
        btn_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=5)
        
        tk.Button(btn_frame, text="📂 Başka Görsel Seç", command=self.load_image, font=("Arial", 10, "bold")).pack(side=tk.LEFT, padx=10)
        tk.Button(btn_frame, text="🔄 Seçimi Temizle", command=self.clear_selection, font=("Arial", 10)).pack(side=tk.LEFT, padx=10)
        
        self.info_label = tk.Label(btn_frame, text="1. Adım: Sol-Üst köşeye tıklayın.", font=("Arial", 12, "bold"), fg="#1565C0", bg="#f0f0f0")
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
        if self.polygon_id:
            self.canvas.delete(self.polygon_id)
            self.polygon_id = None
        for oval_id in self.oval_ids:
            self.canvas.delete(oval_id)
        self.oval_ids = []
        self.info_label.config(text="1. Adım: Sol-Üst köşeye tıklayın.", fg="#1565C0")

    def on_click(self, event):
        if not self.image_path:
            return
            
        r = 4
        self.points.append((event.x, event.y))
        o_id = self.canvas.create_oval(event.x-r, event.y-r, event.x+r, event.y+r, fill="#ef5350", outline="#b71c1c", width=2)
        self.oval_ids.append(o_id)
            
        if len(self.points) == 1:
            self.info_label.config(text="2. Adım: Sağ-Üst köşeye tıklayın.", fg="#1976D2")
        elif len(self.points) == 2:
            self.info_label.config(text="3. Adım: Sağ-Alt köşeye tıklayın.", fg="#FBC02D")
            # Çizgi çiz
            self.canvas.create_line(self.points[0][0], self.points[0][1], self.points[1][0], self.points[1][1], fill="#00ff00", width=2, dash=(4,2), tags="temp_line")
        elif len(self.points) == 3:
            self.info_label.config(text="4. Adım: Sol-Alt köşeye tıklayın.", fg="#D32F2F")
            self.canvas.create_line(self.points[1][0], self.points[1][1], self.points[2][0], self.points[2][1], fill="#00ff00", width=2, dash=(4,2), tags="temp_line")
        elif len(self.points) == 4:
            self.canvas.delete("temp_line")
            flat_points = [coord for pt in self.points for coord in pt]
            self.polygon_id = self.canvas.create_polygon(flat_points, outline="#00ff00", fill="", width=3, dash=(5, 5))
            
            self.info_label.config(text="Hesaplanıyor...", fg="black")
            
            # Seçimin görünmesi için 0.5 saniye bekle, sonra kaydet ekranını aç
            self.root.after(500, lambda: self.ask_and_save(self.points))

    def ask_and_save(self, points):
        import math
        
        # Ekranda tıklanan ölçekli pikselleri orijinal (dev) piksel koordinatlarına çevir
        real_points = [(int(x / self.scale_factor), int(y / self.scale_factor)) for x, y in points]
        
        # Yönelim belirle (Uzun kenar hesabı: Sol-Üst ile Sol-Alt vs Sol-Üst ile Sağ-Üst)
        w_dist = math.hypot(real_points[1][0] - real_points[0][0], real_points[1][1] - real_points[0][1])
        h_dist = math.hypot(real_points[3][0] - real_points[0][0], real_points[3][1] - real_points[0][1])
        
        orientation = "portrait" if h_dist > w_dist else "landscape"
        
        msg = (
            f"🎯 Koordinatlar Hesaplandı (Perspektif)!\n\n"
            f"Yönelim: {orientation} (Gövde Genişliği: {int(w_dist)}, Yüksekliği: {int(h_dist)}\n\n"
            f"Harmanlama Türü Özelliği 'Multiply' olarak eklenecek.\n\n"
            f"Bu mockup hangi gruba kaydedilsin?"
        )
        
        win = tk.Toplevel(self.root)
        win.title("✅ Onay ve Kayıt")
        win.geometry("400x280")
        win.transient(self.root)
        win.grab_set()
        
        tk.Label(win, text=msg, font=("Arial", 11), justify=tk.LEFT).pack(pady=15)
        
        def save(grup):
            self.update_config_file(grup, real_points, orientation)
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

    def update_config_file(self, grup, real_points, orientation):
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
                "points": real_points,
                "blend_mode": "multiply"  # Varsayılan maskeleme/harmanlama türü
            }
            
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(config, f, indent=4, ensure_ascii=False)
                
        except Exception as e:
            messagebox.showerror("Hata", f"Config.json güncellenirken kritik hata:\n{e}")

if __name__ == "__main__":
    root = tk.Tk()
    app = MockupHelper(root)
    root.mainloop()
