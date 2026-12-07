"""Dışa aktarılan ONNX modelini val setinde onnxruntime (CPU) ile çalıştırıp mAP@0.5 ölçer.

Amaç: ONNX'in eğitimdeki PyTorch modeliyle aynı sonucu verdiğini görmek (eğitim logundaki
val mAP@0.5'e yakın çıkmalı). onnxruntime ve opencv kurulu herhangi bir ortamda çalışır.

Kullanım:
  python training/onnx_dogrula.py --model ~/egitim/aktarim/deneme_2epok/yolox_nano_lite_ciceo.onnx \
      --veri ~/veri --adet 500

Derlenmiş TIDL modelini PC'de benzetimle (derlendiği bit sayısıyla) ölçmek için, tidl ortamıyla:
  ~/miniconda3/envs/tidl/bin/python training/onnx_dogrula.py \
      --model ~/egitim/aktarim/nano_v1/tidl/model.onnx --artifacts ~/egitim/aktarim/nano_v1/tidl/artifacts
Benzetim yavaştır; --adet ile sınırlayın. TIDL çıktısında güven eşiği .prototxt'teki
confidence_threshold'dur, bunun altındaki kutular hiç gelmez (mAP'ı biraz düşürür).

Model girişi: 1x3x416x416, ham BGR 0-255 (normalizasyon yok), oran korunarak küçültülür,
sağ/alt 114 ile doldurulur. Çıktı: dets (1xNx5: x1 y1 x2 y2 skor, giriş koordinatı), labels (1xN).
"""
import argparse
import glob
import os
import platform
import sys
import time

import cv2
import numpy as np
import onnxruntime as ort

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from degerlendir import SINIFLAR, compute_map50, load_yolo_labels  # noqa: E402


def on_isle(img, boyut=416):
    h, w = img.shape[:2]
    olcek = min(boyut / h, boyut / w)
    nh, nw = int(round(h * olcek)), int(round(w * olcek))
    tuval = np.full((boyut, boyut, 3), 114, dtype=np.uint8)
    tuval[:nh, :nw] = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LINEAR)
    return tuval.transpose(2, 0, 1)[None].astype(np.float32), olcek


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--veri", default=os.path.expanduser("~/veri"))
    ap.add_argument("--adet", type=int, default=500, help="kaç val görüntüsü (0 = hepsi)")
    ap.add_argument("--esik", type=float, default=0.01, help="mAP için en düşük skor")
    ap.add_argument("--artifacts", help="TIDL artefakt klasörü: verilirse TIDL benzetimiyle çalışır (PC); kartta C7x'te")
    args = ap.parse_args()
    kartta = platform.machine() == "aarch64"  # kartta gerçek C7x; PC'de TIDL benzetimi
    if args.artifacts and not kartta:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from tidl_ortak import ortami_hazirla
        ortami_hazirla()  # gerekirse ortam değişkenlerini ayarlayıp süreci yeniden başlatır

    yollar = sorted(glob.glob(os.path.join(args.veri, "images", "val", "*.jpg")))
    if args.adet:
        yollar = yollar[: args.adet]
    if args.artifacts:
        secenekler = {"artifacts_folder": os.path.abspath(os.path.expanduser(args.artifacts))}
        if not kartta:
            secenekler["tidl_tools_path"] = os.environ["TIDL_TOOLS_PATH"]
        oturum = ort.InferenceSession(os.path.expanduser(args.model),
                                      providers=["TIDLExecutionProvider", "CPUExecutionProvider"],
                                      provider_options=[secenekler, {}])
    else:
        oturum = ort.InferenceSession(os.path.expanduser(args.model), providers=["CPUExecutionProvider"])
    print("sağlayıcılar:", oturum.get_providers())
    giris = oturum.get_inputs()[0].name
    # Isınma: ilk çalıştırmalar hızlandırıcının açılışını da içerir, gecikmeye katılmaz.
    bos = np.full((1, 3, 416, 416), 114, dtype=np.float32)
    for _ in range(5):
        oturum.run(None, {giris: bos})

    tahminler, gercekler, sureler = [], [], []
    for i, yol in enumerate(yollar):
        img = cv2.imread(yol)
        h, w = img.shape[:2]
        etiket = os.path.join(args.veri, "labels", "val", os.path.splitext(os.path.basename(yol))[0] + ".txt")
        for c, x1, y1, x2, y2 in load_yolo_labels(etiket, w, h):
            gercekler.append((i, c, (x1, y1, x2, y2)))
        blob, olcek = on_isle(img)
        t0 = time.perf_counter()
        dets, labels = oturum.run(None, {giris: blob})
        sureler.append((time.perf_counter() - t0) * 1000)
        for (x1, y1, x2, y2, s), c in zip(dets[0], labels[0]):
            if s >= args.esik:
                tahminler.append((i, int(c), float(s), (x1 / olcek, y1 / olcek, x2 / olcek, y2 / olcek)))

    print(f"görüntü: {len(yollar)}  gerçek kutu: {len(gercekler)}  tahmin: {len(tahminler)}")
    print(f"mAP@0.5: {compute_map50(tahminler, gercekler, num_classes=len(SINIFLAR)):.4f}")
    yer = "kart" if kartta else "PC (bilgi amaçlı, kart değil)"
    print(f"model gecikmesi ({yer}): ort {np.mean(sureler):.1f} ms, medyan {np.median(sureler):.1f} ms, "
          f"en çok {np.max(sureler):.1f} ms -> ~{1000 / np.mean(sureler):.0f} FPS (yalnızca model; ön işleme hariç)")


if __name__ == "__main__":
    main()
