"""
Bulut Entegrasyon Motoru (module_cloud.py)

Görevi: Render edilen mockupları anında Coolify / S3 Storage veya FTP sunucusuna
yüklemek ve Excel için gerekli olan herkese açık CDN linklerini (URL) döndürmek.
"""

import os
from pathlib import Path

# S3 protokolü için boto3 kütüphanesi gerekir
try:
    import boto3
    from botocore.exceptions import NoCredentialsError
except ImportError:
    boto3 = None


class CloudUploader:
    def __init__(self, config_cloud: dict):
        """
        config.json içindeki 'cloud_ayarlar' objesini alır.
        """
        self.aktif = config_cloud.get("aktif", False)
        self.protokol = config_cloud.get("protokol", "s3")
        self.cdn_url = config_cloud.get("cdn_url", "").rstrip("/")
        
        # S3 Ayarları
        self.s3_endpoint = config_cloud.get("s3_endpoint")
        self.s3_bucket = config_cloud.get("s3_bucket")
        self.s3_access_key = config_cloud.get("s3_access_key")
        self.s3_secret_key = config_cloud.get("s3_secret_key")

        self.s3_client = None

        # S3 Kurulumu
        if self.aktif and self.protokol == "s3":
            if boto3 is None:
                print("❌ Cloud Motoru Hatası: S3 için 'boto3' kütüphanesi eksik!")
                print("   Lütfen komut satırında 'pip install boto3' çalıştırın.")
                self.aktif = False
            else:
                try:
                    self.s3_client = boto3.client(
                        's3',
                        endpoint_url=self.s3_endpoint,
                        aws_access_key_id=self.s3_access_key,
                        aws_secret_access_key=self.s3_secret_key
                    )
                    print("✅ S3 Bulut İstemcisi başarıyla başlatıldı.")
                except Exception as e:
                    print(f"❌ S3 Bağlantı Hatası: {e}")
                    self.aktif = False


    def upload_image(self, local_file_path: Path, hedef_klasor: str, yeni_ad: str) -> str:
        """
        Lokaldeki resmi buluta yükler ve public URL'sini döndürür.
        
        local_file_path: Yüklenmek istenen dosyanın yerel yolu (c:/.../1.jpg)
        hedef_klasor: Sunucuda kaydedileceği yer (Örn: PST-1060-9793) Model Kodu
        yeni_ad: Dosyanın yeni adı (Örn: 1.jpg)
        
        Return: https://cdn.site.com/PST-1060-9793/1.jpg
        """
        
        # Eğer bulut kapalıysa, sadece lokal bilgisayardaki konumunu (test için) Excel formatında döndürür
        if not self.aktif:
            char_backslash = '\\'
            return f"file:///{str(local_file_path).replace(char_backslash, '/')}"

        # Sunucudaki yol (Örn: PST106019793/1.jpg)
        s3_key = f"{hedef_klasor}/{yeni_ad}"

        if self.protokol == "s3":
            try:
                # Resmi AWS / MinIO (Coolify Object Storage) sistemine public-read olarak yolla
                self.s3_client.upload_file(
                    str(local_file_path),
                    self.s3_bucket,
                    s3_key,
                    ExtraArgs={'ACL': 'public-read', 'ContentType': 'image/jpeg'}
                )
                
                # Yükleme başarılıysa Trendyol'a gidecek nihai Linki oluştur
                return f"{self.cdn_url}/{s3_key}"

            except FileNotFoundError:
                print(f"   ❌ HATA: Yüklenecek dosya bulunamadı: {local_file_path.name}")
            except NoCredentialsError:
                print("   ❌ HATA: S3 Kimlik bilgileri yanlış!")
            except Exception as e:
                print(f"   ❌ Yükleme Hatası ({local_file_path.name}): {e}")
                
        # Başarısız olursa (Excel boş kalmasın diye) yerel yolu döner.
        char_backslash = '\\'
        return f"file:///{str(local_file_path).replace(char_backslash, '/')}"


# TEST BLOĞU (Doğrudan bu dosya çalıştırılırsa diye)
if __name__ == "__main__":
    test_config = {
        "aktif": False,  # Test için kapalı tutuyoruz
        "protokol": "s3",
        "cdn_url": "https://cdn.coolify.ornek.com"
    }
    uploader = CloudUploader(test_config)
    
    # Test yüklemesi (gerçekte yüklemez çünkü aktif=False)
    deneme_yolu = Path("test.jpg")
    url = uploader.upload_image(deneme_yolu, "LN3454106019793", "1.jpg")
    print(f"Dönen Excel URL'si: {url}")
