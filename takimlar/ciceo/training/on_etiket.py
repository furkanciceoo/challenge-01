"""Çıkarılan karelere mevcut modelle otomatik ön etiket üretir (elle düzeltilmek üzere).

Çıktılar (`--cikti`, varsayılan ~/cekimler/etiket):
  labels/<kare_adı>.txt   YOLO biçimi (sınıf xc yc w h, 0-1), skor eşiğinin üstündeki kutular
  gorevler.json           Label Studio içe aktarma dosyası: her kare bir görev, ön etiketler
                          "predictions" olarak gelir (kabul et / düzelt / sil)

Görüntü adresleri `--url-kok` + `--kok`'e göreli yol olur: Label Studio görüntüleri tarayıcıdan bu
adresten çeker (training/etiket_sunucu.sh küçük bir yerel dosya sunucusu açar).

Kullanım (tidl ortamı: onnxruntime + opencv):
  ~/miniconda3/envs/tidl/bin/python training/on_etiket.py \\
      --model ~/egitim/aktarim/nano_v1/yolox_nano_lite_ciceo.onnx ~/cekimler/kareler
"""
import argparse
import glob
import json
import os
import sys

import cv2
import numpy as np
import onnxruntime as ort

BURA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BURA, "..", "src"))
sys.path.insert(0, BURA)
from degerlendir import SINIFLAR  # noqa: E402
from onnx_dogrula import on_isle  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kareler", help="kare klasörü (alt klasörler dahil *.jpg)")
    ap.add_argument("--model", default=os.path.expanduser("~/egitim/aktarim/nano_v1/yolox_nano_lite_ciceo.onnx"))
    ap.add_argument("--cikti", default=os.path.expanduser("~/cekimler/etiket"))
    ap.add_argument("--esik", type=float, default=0.2, help="ön etikete girecek en düşük skor")
    ap.add_argument("--kok", default=os.path.expanduser("~/cekimler"), help="URL'lerin göreli olduğu kök")
    ap.add_argument("--url-kok", default="http://localhost:8081/")
    args = ap.parse_args()

    yollar = sorted(glob.glob(os.path.join(args.kareler, "**", "*.jpg"), recursive=True))
    if not yollar:
        sys.exit(f"kare yok: {args.kareler}")
    os.makedirs(os.path.join(args.cikti, "labels"), exist_ok=True)
    oturum = ort.InferenceSession(os.path.expanduser(args.model), providers=["CPUExecutionProvider"])
    giris = oturum.get_inputs()[0].name

    gorevler, sinif_say = [], np.zeros(len(SINIFLAR), int)
    for i, yol in enumerate(yollar):
        img = cv2.imread(yol)
        h, w = img.shape[:2]
        blob, olcek = on_isle(img)
        dets, labels = oturum.run(None, {giris: blob})
        satirlar, sonuclar = [], []
        for (x1, y1, x2, y2, s), c in zip(dets[0], labels[0]):
            if s < args.esik:
                continue
            c = int(c)
            x1, x2 = np.clip([x1 / olcek, x2 / olcek], 0, w)
            y1, y2 = np.clip([y1 / olcek, y2 / olcek], 0, h)
            if x2 - x1 < 2 or y2 - y1 < 2:
                continue
            sinif_say[c] += 1
            satirlar.append(f"{c} {(x1 + x2) / 2 / w:.6f} {(y1 + y2) / 2 / h:.6f} {(x2 - x1) / w:.6f} {(y2 - y1) / h:.6f}")
            sonuclar.append({
                "from_name": "kutu", "to_name": "resim", "type": "rectanglelabels",
                "original_width": w, "original_height": h, "image_rotation": 0,
                "value": {"x": 100 * x1 / w, "y": 100 * y1 / h, "width": 100 * (x2 - x1) / w,
                          "height": 100 * (y2 - y1) / h, "rotation": 0, "rectanglelabels": [SINIFLAR[c]]},
                "score": float(s),
            })
        ad = os.path.splitext(os.path.basename(yol))[0]
        with open(os.path.join(args.cikti, "labels", ad + ".txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(satirlar) + ("\n" if satirlar else ""))
        goreli = os.path.relpath(os.path.abspath(yol), os.path.abspath(args.kok))
        gorevler.append({
            "data": {"image": args.url_kok + goreli.replace(os.sep, "/"), "kare": ad},
            "predictions": [{"model_version": os.path.basename(os.path.dirname(args.model)) or "model",
                             "result": sonuclar}],
        })
        if (i + 1) % 100 == 0:
            print(f"{i + 1}/{len(yollar)}", flush=True)

    with open(os.path.join(args.cikti, "gorevler.json"), "w", encoding="utf-8") as f:
        json.dump(gorevler, f, ensure_ascii=False)
    print(f"{len(yollar)} kare, {int(sinif_say.sum())} ön etiket kutusu (eşik {args.esik})")
    for ad, n in zip(SINIFLAR, sinif_say):
        print(f"  {ad:14s} {n}")
    print(f"-> {args.cikti}")


if __name__ == "__main__":
    main()
