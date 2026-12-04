import argparse
import glob
import json
import os
import time
import cv2
import numpy as np

# Sınıf listesi (2026-12-04 kararı, 18 sınıf); test-seti/siniflar.txt ile aynı sırada olmalı.
SINIFLAR = [
    "door",
    "stairs",
    "elevator",
    "window",
    "bookshelf",
    "table",
    "chair",
    "sofa",
    "locker",
    "monitor",
    "printer",
    "radiator",
    "water_dispenser",
    "fire_extinguisher",
    "trash_can",
    "notice_board",
    "painting",
    "potted_plant",
]


def load_yolo_labels(label_path, img_w, img_h):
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
            x1 = (xc - w / 2.0) * img_w
            y1 = (yc - h / 2.0) * img_h
            x2 = (xc + w / 2.0) * img_w
            y2 = (yc + h / 2.0) * img_h
            boxes.append((cls_id, x1, y1, x2, y2))
    return boxes


def compute_iou(box_a, box_b):
    xa = max(box_a[0], box_b[0])
    ya = max(box_a[1], box_b[1])
    xb = min(box_a[2], box_b[2])
    yb = min(box_a[3], box_b[3])
    inter = max(0.0, xb - xa) * max(0.0, yb - ya)
    area_a = max(0.0, box_a[2] - box_a[0]) * max(0.0, box_a[3] - box_a[1])
    area_b = max(0.0, box_b[2] - box_b[0]) * max(0.0, box_b[3] - box_b[1])
    union = area_a + area_b - inter
    return inter / union if union > 0 else 0.0


def compute_map50(all_preds, all_gts, num_classes=6):
    aps = []
    for cls_id in range(num_classes):
        cls_preds = [p for p in all_preds if p[1] == cls_id]
        cls_gts = {}
        npos = 0
        for img_idx, gt_cls, box in all_gts:
            if gt_cls == cls_id:
                cls_gts.setdefault(img_idx, []).append([box, False])
                npos += 1
        if npos == 0:
            continue
        cls_preds.sort(key=lambda x: x[2], reverse=True)
        tp = np.zeros(len(cls_preds))
        fp = np.zeros(len(cls_preds))
        for i, (img_idx, _, _, pred_box) in enumerate(cls_preds):
            gts = cls_gts.get(img_idx, [])
            best_iou = 0.0
            best_j = -1
            for j, (gt_box, matched) in enumerate(gts):
                iou = compute_iou(pred_box, gt_box)
                if iou > best_iou:
                    best_iou = iou
                    best_j = j
            if best_iou >= 0.5 and best_j >= 0 and not gts[best_j][1]:
                tp[i] = 1.0
                gts[best_j][1] = True
            else:
                fp[i] = 1.0
        cum_tp = np.cumsum(tp)
        cum_fp = np.cumsum(fp)
        rec = cum_tp / float(npos)
        prec = cum_tp / np.maximum(cum_tp + cum_fp, 1e-9)
        mrec = np.concatenate(([0.0], rec, [1.0]))
        mpre = np.concatenate(([0.0], prec, [0.0]))
        for i in range(mpre.size - 1, 0, -1):
            mpre[i - 1] = np.maximum(mpre[i - 1], mpre[i])
        idx = np.where(mrec[1:] != mrec[:-1])[0]
        ap = np.sum((mrec[idx + 1] - mrec[idx]) * mpre[idx + 1])
        aps.append(float(ap))
    return float(np.mean(aps)) if aps else 0.0


def run_onnx_inference(session, input_name, img, input_size=416, conf_thr=0.25, nms_thr=0.45):
    orig_h, orig_w = img.shape[:2]
    scale = min(input_size / orig_h, input_size / orig_w)
    nh, nw = int(orig_h * scale), int(orig_w * scale)
    resized = cv2.resize(img, (nw, nh))
    padded = np.full((input_size, input_size, 3), 114, dtype=np.uint8)
    padded[:nh, :nw] = resized
    blob = padded.transpose(2, 0, 1)[None].astype(np.float32)

    outputs = session.run(None, {input_name: blob})[0]
    preds = outputs[0] if outputs.ndim == 3 else outputs

    boxes, scores, cls_ids = [], [], []
    for row in preds:
        obj_conf = row[4]
        if obj_conf < conf_thr:
            continue
        cls_scores = row[5:]
        cls_id = int(np.argmax(cls_scores))
        score = float(obj_conf * cls_scores[cls_id])
        if score < conf_thr:
            continue
        cx, cy, w, h = row[:4]
        x1 = (cx - w / 2.0) / scale
        y1 = (cy - h / 2.0) / scale
        x2 = (cx + w / 2.0) / scale
        y2 = (cy + h / 2.0) / scale
        boxes.append([x1, y1, x2 - x1, y2 - y1])
        scores.append(score)
        cls_ids.append(cls_id)

    results = []
    if boxes:
        indices = cv2.dnn.NMSBoxes(boxes, scores, conf_thr, nms_thr)
        for idx in np.array(indices).flatten():
            x, y, bw, bh = boxes[idx]
            results.append((cls_ids[idx], scores[idx], (x, y, x + bw, y + bh)))
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--test-seti", required=True)
    parser.add_argument("--sonuc", required=True)
    parser.add_argument("--model", default="model/yolox_nano_lite.onnx")
    args = parser.parse_args()

    image_paths = sorted(
        glob.glob(os.path.join(args.test_seti, "**", "*.jpg"), recursive=True)
        + glob.glob(os.path.join(args.test_seti, "**", "*.png"), recursive=True)
    )

    session = None
    input_name = None
    if os.path.exists(args.model):
        import onnxruntime as ort
        session = ort.InferenceSession(args.model, providers=["CPUExecutionProvider"])
        input_name = session.get_inputs()[0].name

    latencies_ms = []
    all_preds = []
    all_gts = []

    for img_idx, img_path in enumerate(image_paths):
        img = cv2.imread(img_path)
        if img is None:
            continue
        h, w = img.shape[:2]

        label_path = (
            img_path.replace("/images/", "/labels/")
            .rsplit(".", 1)[0] + ".txt"
        )
        for cls_id, x1, y1, x2, y2 in load_yolo_labels(label_path, w, h):
            all_gts.append((img_idx, cls_id, (x1, y1, x2, y2)))

        t0 = time.perf_counter()
        if session is not None:
            dets = run_onnx_inference(session, input_name, img)
        else:
            _ = cv2.resize(img, (416, 416))
            dets = []
        t1 = time.perf_counter()

        latencies_ms.append((t1 - t0) * 1000.0)
        for cls_id, score, box in dets:
            all_preds.append((img_idx, cls_id, score, box))

    map50 = compute_map50(all_preds, all_gts, num_classes=len(SINIFLAR))
    ort_ms = float(np.mean(latencies_ms)) if latencies_ms else 0.0
    p95_ms = float(np.percentile(latencies_ms, 95)) if latencies_ms else 0.0
    fps = 1000.0 / ort_ms if ort_ms > 0 else 0.0

    sonuc = {
        "metrik_adi": "mAP@0.5",
        "metrik_degeri": round(map50, 4),
        "fps": round(fps, 2),
        "gecikme_ort_ms": round(ort_ms, 3),
        "gecikme_p95_ms": round(p95_ms, 3),
        "ornek_sayisi": len(latencies_ms),
        "ek_metrikler": {
            "model_yuklu": session is not None,
            "sinif_sayisi": len(SINIFLAR),
        },
    }

    os.makedirs(os.path.dirname(os.path.abspath(args.sonuc)), exist_ok=True)
    with open(args.sonuc, "w", encoding="utf-8") as f:
        json.dump(sonuc, f, ensure_ascii=False, indent=2)
    print(f"Degerlendirme tamamlandi -> {args.sonuc}")


if __name__ == "__main__":
    main()
