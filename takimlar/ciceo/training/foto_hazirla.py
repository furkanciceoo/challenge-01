"""Etiketli telefon fotoğraflarını eğitime hazırlar: küçültür, EXIF'siz kaydeder, etiketleri kopyalar.

Girdi (--kaynak): images/*.jpg + labels/*.txt (YOLO, 0-1 normalize). EXIF yönü uygulanmış,
yüzleri bulanıklaştırılmış olmalı (bu betik yön etiketli görüntüyü reddeder; döndürmez, çünkü
etiketler görüntünün kaydedildiği yöne göre çizilmiştir).
13 MP fotoğrafı her epoch'ta tam boy açmak eğitimi yavaşlatır; uzun kenar --uzun-kenar'a indirilir.
Etiketler normalize olduğu için değişmez.

Çıktı (--hedef): images/, labels/  ->  veri_birlestir.py --kendi <hedef>

Kullanım (ti-mmdet ortamı):
  python training/foto_hazirla.py --kaynak "~/Pictures/.../egitim" --hedef ~/cekimler/foto_v1
"""
import argparse
import glob
import os
import shutil

from PIL import Image


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kaynak", required=True)
    ap.add_argument("--hedef", required=True)
    ap.add_argument("--uzun-kenar", type=int, default=1280)
    args = ap.parse_args()
    kaynak, hedef = os.path.expanduser(args.kaynak), os.path.expanduser(args.hedef)
    os.makedirs(os.path.join(hedef, "images"), exist_ok=True)
    os.makedirs(os.path.join(hedef, "labels"), exist_ok=True)

    adet = kutu = 0
    for yol in sorted(glob.glob(os.path.join(kaynak, "images", "*.jpg"))):
        ad = os.path.splitext(os.path.basename(yol))[0]
        etiket = os.path.join(kaynak, "labels", ad + ".txt")
        if not os.path.exists(etiket):
            raise SystemExit(f"HATA: etiket yok: {etiket}")
        img = Image.open(yol)
        if img.getexif().get(274, 1) != 1:
            raise SystemExit(f"HATA: EXIF yön etiketi var, önce yönü uygula: {yol}")
        img = img.convert("RGB")
        o = args.uzun_kenar / max(img.size)
        if o < 1:
            img = img.resize((round(img.width * o), round(img.height * o)), Image.LANCZOS)
        img.save(os.path.join(hedef, "images", ad + ".jpg"), quality=95)  # exif verilmez -> EXIF'siz
        shutil.copy(etiket, os.path.join(hedef, "labels", ad + ".txt"))
        kutu += sum(1 for s in open(etiket, encoding="utf-8") if s.strip())
        adet += 1
    print(f"{adet} görüntü, {kutu} kutu -> {hedef}")


if __name__ == "__main__":
    main()
