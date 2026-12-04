"""YOLO txt etiketlerini edgeai-mmdetection'ın beklediği COCO JSON biçimine çevirir.

Girdi (veri_indir.py çıktısı ya da aynı düzende kendi verimiz):
    <veri>/images/{train,val}/<ad>.jpg
    <veri>/labels/{train,val}/<ad>.txt      sinif_no x y w h (0-1)
    <veri>/siniflar.txt

Çıktı:
    <veri>/annotations/instances_train.json
    <veri>/annotations/instances_val.json

Config'te: data_root=<veri>/, ann_file='annotations/instances_train.json',
data_prefix=dict(img='images/train/'), metainfo=dict(classes=<siniflar.txt sırası>).
Kategori id'leri 1'den başlar (COCO geleneği); sınıf no = id - 1.

Kullanım (ti-mmdet ortamı):
    python training/coco_json_yap.py --veri ~/veri
"""
import argparse
import glob
import json
import os

from PIL import Image

EXIF_YON = 274  # Orientation etiketi


def bolum_cevir(veri, bolum, siniflar):
    goruntuler, etiketler = [], []
    atlanan_exif, bos, hatali_satir = [], 0, 0
    ann_id = 1
    yollar = sorted(glob.glob(os.path.join(veri, "images", bolum, "*.jpg")))
    for img_id, yol in enumerate(yollar, 1):
        ad = os.path.splitext(os.path.basename(yol))[0]
        with Image.open(yol) as im:
            w, h = im.size
            yon = im.getexif().get(EXIF_YON, 1)
        # OpenCV (mmcv) EXIF yönünü uygular; döndürülen görüntüde kutular kayar. Bunları atla.
        if yon not in (1, None):
            atlanan_exif.append(ad)
            continue
        goruntuler.append({"id": img_id, "file_name": ad + ".jpg", "width": w, "height": h})

        etiket_yol = os.path.join(veri, "labels", bolum, ad + ".txt")
        satirlar = open(etiket_yol).read().split("\n") if os.path.exists(etiket_yol) else []
        kutu_var = False
        for satir in satirlar:
            p = satir.split()
            if not p:
                continue
            if len(p) != 5 or not (0 <= int(p[0]) < len(siniflar)):
                hatali_satir += 1
                continue
            c, x, y, bw, bh = int(p[0]), *map(float, p[1:])
            kx, ky = (x - bw / 2) * w, (y - bh / 2) * h
            kw, kh = bw * w, bh * h
            if kw < 1 or kh < 1:
                hatali_satir += 1
                continue
            etiketler.append({
                "id": ann_id, "image_id": img_id, "category_id": c + 1,
                "bbox": [round(kx, 2), round(ky, 2), round(kw, 2), round(kh, 2)],
                "area": round(kw * kh, 2), "iscrowd": 0,
            })
            ann_id += 1
            kutu_var = True
        bos += not kutu_var

    coco = {
        "info": {"description": f"ciceo iç mekân veri seti ({bolum})"},
        "licenses": [],
        "images": goruntuler,
        "annotations": etiketler,
        "categories": [{"id": i + 1, "name": s, "supercategory": "ic_mekan"} for i, s in enumerate(siniflar)],
    }
    os.makedirs(os.path.join(veri, "annotations"), exist_ok=True)
    cikti = os.path.join(veri, "annotations", f"instances_{bolum}.json")
    with open(cikti, "w", encoding="utf-8") as f:
        json.dump(coco, f, ensure_ascii=False)
    print(f"{bolum}: {len(goruntuler)} görüntü, {len(etiketler)} kutu, kutusuz {bos}, "
          f"EXIF yönü yüzünden atlanan {len(atlanan_exif)}, hatalı satır {hatali_satir} -> {cikti}")
    if atlanan_exif:
        print("  atlananlardan ilk 5:", ", ".join(atlanan_exif[:5]))
    return cikti


def main():
    ap = argparse.ArgumentParser(description="YOLO txt -> COCO JSON")
    ap.add_argument("--veri", default="~/veri")
    ap.add_argument("--bolumler", nargs="+", default=["train", "val"])
    args = ap.parse_args()
    veri = os.path.abspath(os.path.expanduser(args.veri))
    with open(os.path.join(veri, "siniflar.txt"), encoding="utf-8") as f:
        siniflar = [s.strip() for s in f if s.strip()]
    print(f"{len(siniflar)} sınıf: {', '.join(siniflar)}")
    for b in args.bolumler:
        bolum_cevir(veri, b, siniflar)


if __name__ == "__main__":
    main()
