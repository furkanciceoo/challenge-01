"""Modeli test setinde çalıştırıp mAP@0.5, gecikme ve FPS ölçer; sonuc.json yazar.

Test seti biçimi (Test Seti Biçimleri, nesne tespiti):
  test-seti/siniflar.txt          sınıf adları, model sırasıyla (sınıf no = satır sırası, 0'dan)
  test-seti/goruntuler/<ad>.jpg   (ya da .png)
  test-seti/etiketler/<ad>.txt    YOLO: sinif_no x_merkez y_merkez genislik yukseklik (0-1); nesne yoksa boş

Süreler:
  gecikme_*   uçtan uca, görüntü başına: ön işleme + model + kutuları geri ölçekleme (diskten okuma hariç)
  ek_metrikler.model_ort_ms  yalnızca model (onnxruntime run)
Kartta TIDL root ister (/dev/mem); olcum/calistir.py zaten root olarak çalıştırır.

Kullanım:
  python3 src/degerlendir.py --test-seti test-seti --sonuc cikti/sonuc.json
  python3 src/degerlendir.py ... --model model/model.onnx --artifacts model/artifacts
"""
import argparse
import glob
import json
import os
import sys
import time

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tespit import SINIFLAR, Tespitci, siniflari_oku  # noqa: E402

IOU_ESIGI = 0.5


def load_yolo_labels(label_path, img_w, img_h):
    """YOLO etiket dosyası -> [(sınıf, x1, y1, x2, y2), ...] piksel koordinatında."""
    boxes = []
    if not os.path.exists(label_path):
        return boxes
    with open(label_path, "r", encoding="utf-8") as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) < 5:
                continue
            cls_id = int(float(parts[0]))
            xc, yc, w, h = map(float, parts[1:5])
            boxes.append((cls_id, (xc - w / 2.0) * img_w, (yc - h / 2.0) * img_h,
                          (xc + w / 2.0) * img_w, (yc + h / 2.0) * img_h))
    return boxes


def compute_iou(box_a, box_b):
    xa, ya = max(box_a[0], box_b[0]), max(box_a[1], box_b[1])
    xb, yb = min(box_a[2], box_b[2]), min(box_a[3], box_b[3])
    inter = max(0.0, xb - xa) * max(0.0, yb - ya)
    area_a = max(0.0, box_a[2] - box_a[0]) * max(0.0, box_a[3] - box_a[1])
    area_b = max(0.0, box_b[2] - box_b[0]) * max(0.0, box_b[3] - box_b[1])
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


def compute_ap_per_class(all_preds, all_gts, num_classes):
    """all_preds: [(görüntü, sınıf, skor, kutu)], all_gts: [(görüntü, sınıf, kutu)].
    Sınıf başına AP@0.5 (VOC tarzı, tüm noktalar). Test setinde örneği olmayan sınıf sözlüğe girmez."""
    aps = {}
    for cls_id in range(num_classes):
        cls_preds = sorted((p for p in all_preds if p[1] == cls_id), key=lambda x: x[2], reverse=True)
        cls_gts, npos = {}, 0
        for img_idx, gt_cls, box in all_gts:
            if gt_cls == cls_id:
                cls_gts.setdefault(img_idx, []).append([box, False])
                npos += 1
        if npos == 0:
            continue
        tp, fp = np.zeros(len(cls_preds)), np.zeros(len(cls_preds))
        for i, (img_idx, _, _, pred_box) in enumerate(cls_preds):
            gts = cls_gts.get(img_idx, [])
            best_iou, best_j = 0.0, -1
            for j, (gt_box, _) in enumerate(gts):
                iou = compute_iou(pred_box, gt_box)
                if iou > best_iou:
                    best_iou, best_j = iou, j
            if best_iou >= IOU_ESIGI and not gts[best_j][1]:
                tp[i] = 1.0
                gts[best_j][1] = True
            else:
                fp[i] = 1.0
        cum_tp, cum_fp = np.cumsum(tp), np.cumsum(fp)
        rec = cum_tp / float(npos)
        prec = cum_tp / np.maximum(cum_tp + cum_fp, 1e-9)
        mrec = np.concatenate(([0.0], rec, [1.0]))
        mpre = np.concatenate(([0.0], prec, [0.0]))
        for i in range(mpre.size - 1, 0, -1):
            mpre[i - 1] = max(mpre[i - 1], mpre[i])
        idx = np.where(mrec[1:] != mrec[:-1])[0]
        aps[cls_id] = float(np.sum((mrec[idx + 1] - mrec[idx]) * mpre[idx + 1]))
    return aps


def compute_map50(all_preds, all_gts, num_classes=len(SINIFLAR)):
    aps = compute_ap_per_class(all_preds, all_gts, num_classes)
    return float(np.mean(list(aps.values()))) if aps else 0.0


def kesinlik_duyarlilik(all_preds, all_gts, esik):
    """Verilen skor eşiğinde (canlı gösterimdeki gibi) toplam kesinlik ve duyarlılık."""
    secili = [p for p in all_preds if p[2] >= esik]
    kullanildi = set()
    tp = 0
    gts_goruntu = {}
    for k, (img_idx, c, box) in enumerate(all_gts):
        gts_goruntu.setdefault((img_idx, c), []).append((k, box))
    for img_idx, c, _, box in sorted(secili, key=lambda p: p[2], reverse=True):
        en_iyi, en_k = 0.0, -1
        for k, gbox in gts_goruntu.get((img_idx, c), []):
            if k in kullanildi:
                continue
            iou = compute_iou(box, gbox)
            if iou > en_iyi:
                en_iyi, en_k = iou, k
        if en_iyi >= IOU_ESIGI:
            tp += 1
            kullanildi.add(en_k)
    p = tp / len(secili) if secili else 0.0
    r = tp / len(all_gts) if all_gts else 0.0
    return p, r


def goruntuleri_bul(test_seti):
    kok = os.path.join(test_seti, "goruntuler")
    if not os.path.isdir(kok):
        kok = test_seti  # eski düzen: images/ + labels/ (ör. ~/veri), bilgi amaçlı
    yollar = []
    for uzanti in ("jpg", "jpeg", "png"):
        yollar += glob.glob(os.path.join(kok, "**", f"*.{uzanti}"), recursive=True)
    return sorted(yollar)


def etiket_yolu(test_seti, img_path):
    ad = os.path.splitext(os.path.basename(img_path))[0]
    yeni = os.path.join(test_seti, "etiketler", ad + ".txt")
    if os.path.exists(yeni) or os.path.isdir(os.path.join(test_seti, "etiketler")):
        return yeni
    return img_path.replace("/images/", "/labels/").rsplit(".", 1)[0] + ".txt"


def main():
    takim = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--test-seti", required=True)
    ap.add_argument("--sonuc", required=True)
    ap.add_argument("--model", default=os.path.join(takim, "model", "model.onnx"))
    ap.add_argument("--artifacts", default=os.path.join(takim, "model", "artifacts"))
    ap.add_argument("--saglayici", default="otomatik", choices=["otomatik", "tidl", "cpu"])
    ap.add_argument("--esik", type=float, default=0.05, help="mAP için en düşük skor (TIDL eşiğiyle aynı)")
    ap.add_argument("--pr-esik", type=float, default=0.3, help="kesinlik/duyarlılık için skor eşiği")
    ap.add_argument("--tahminler", help="tahminleri bu JSON'a da yaz (isteğe bağlı)")
    args = ap.parse_args()

    siniflar_yolu = os.path.join(args.test_seti, "siniflar.txt")
    if os.path.exists(siniflar_yolu):
        siniflari_oku(siniflar_yolu)
    yollar = goruntuleri_bul(args.test_seti)
    if not yollar:
        sys.exit(f"HATA: test setinde görüntü yok: {args.test_seti}")

    tespitci = Tespitci(args.model, args.artifacts, esik=args.esik, saglayici=args.saglayici)
    print(f"model: {args.model}  sağlayıcılar: {tespitci.saglayicilar}  görüntü: {len(yollar)}", flush=True)

    uctan_uca, model_ms, all_preds, all_gts, kayit = [], [], [], [], []
    for img_idx, img_path in enumerate(yollar):
        img = cv2.imread(img_path)
        if img is None:
            print(f"UYARI: okunamadı {img_path}")
            continue
        h, w = img.shape[:2]
        for cls_id, x1, y1, x2, y2 in load_yolo_labels(etiket_yolu(args.test_seti, img_path), w, h):
            all_gts.append((img_idx, cls_id, (x1, y1, x2, y2)))
        t0 = time.perf_counter()
        dets = tespitci.tespit_et(img)
        uctan_uca.append((time.perf_counter() - t0) * 1000.0)
        model_ms.append(tespitci.son_model_ms)
        for cls_id, score, box in dets:
            all_preds.append((img_idx, cls_id, score, box))
        if args.tahminler:
            kayit.append({"goruntu": os.path.basename(img_path),
                          "tespitler": [{"sinif": SINIFLAR[c], "skor": round(s, 4),
                                         "kutu": [round(v, 1) for v in b]} for c, s, b in dets]})

    aps = compute_ap_per_class(all_preds, all_gts, len(SINIFLAR))
    map50 = float(np.mean(list(aps.values()))) if aps else 0.0
    p, r = kesinlik_duyarlilik(all_preds, all_gts, args.pr_esik)
    ort_ms = float(np.mean(uctan_uca))
    ek = {
        f"precision@{args.pr_esik}": round(p, 4),
        f"recall@{args.pr_esik}": round(r, 4),
        "model_ort_ms": round(float(np.mean(model_ms)), 3),
        "model_p95_ms": round(float(np.percentile(model_ms, 95)), 3),
        "hizlandirici": 1 if tespitci.hizlandirici else 0,
        "gercek_kutu": len(all_gts),
    }
    ek.update({f"AP50_{SINIFLAR[c]}": round(v, 4) for c, v in sorted(aps.items())})
    sonuc = {
        "metrik_adi": "mAP@0.5",
        "metrik_degeri": round(map50, 4),
        "fps": round(1000.0 / ort_ms, 2) if ort_ms > 0 else 0.0,
        "gecikme_ort_ms": round(ort_ms, 3),
        "gecikme_p95_ms": round(float(np.percentile(uctan_uca, 95)), 3),
        "ornek_sayisi": len(uctan_uca),
        "ek_metrikler": ek,
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.sonuc)), exist_ok=True)
    with open(args.sonuc, "w", encoding="utf-8") as f:
        json.dump(sonuc, f, ensure_ascii=False, indent=2)
    if args.tahminler:
        with open(args.tahminler, "w", encoding="utf-8") as f:
            json.dump(kayit, f, ensure_ascii=False)
    print(json.dumps(sonuc, ensure_ascii=False, indent=2))
    print(f"Değerlendirme tamamlandı -> {args.sonuc}")


if __name__ == "__main__":
    main()
