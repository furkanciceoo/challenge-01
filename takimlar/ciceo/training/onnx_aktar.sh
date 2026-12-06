#!/usr/bin/env bash
# Eğitilmiş YOLOX-nano-lite checkpoint'ini TIDL için ONNX + .prototxt olarak dışa aktarır.
# Geliştirme bilgisayarında, conda ortamı ti-mmdet ile çalışır (CPU'da; GPU gerekmez).
#
# Kullanım:
#   training/onnx_aktar.sh <checkpoint.pth> [cikti_dizini]
# Örnek:
#   training/onnx_aktar.sh ~/egitim/calismalar/deneme_2epok/best_coco_bbox_mAP_50_epoch_2.pth
#
# Çıktı (varsayılan ~/egitim/aktarim/<calisma_adi>/):
#   yolox_nano_lite_ciceo.onnx      giriş 1x3x416x416, çıktılar dets (1xNx5) ve labels (1xN)
#   yolox_nano_lite_ciceo.prototxt  TIDL meta mimari dosyası: kutu çözme + NMS hızlandırıcıda yapılır
#
# Not: TI'nin tools/torch2onnx.py aracı göreli yollar kullanır (../edgeai-mmdeploy), bu yüzden
# edgeai-mmdetection klasöründen çalıştırılır.
set -euo pipefail

CKPT="$(realpath "${1:?Kullanım: $0 <checkpoint.pth> [cikti_dizini]}")"
BETIK_DIZIN="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG="$BETIK_DIZIN/configs/yolox_nano_lite_ciceo.py"

export TENSORLAB="${TENSORLAB:-$HOME/edgeai-tensorlab}"
PY="${PY:-$HOME/miniconda3/envs/ti-mmdet/bin/python}"
CALISMA_ADI="$(basename "$(dirname "$CKPT")")"
CIKTI="$(realpath -m "${2:-$HOME/egitim/aktarim/$CALISMA_ADI}")"
DEPLOY="$TENSORLAB/edgeai-mmdeploy/configs/mmdet/detection/detection_onnxruntime_static.py"
ORNEK_GORSEL="$TENSORLAB/edgeai-mmdetection/demo/demo.jpg"

for yol in "$CKPT" "$CONFIG" "$DEPLOY" "$ORNEK_GORSEL" "$PY"; do
    [[ -e "$yol" ]] || { echo "HATA: bulunamadı: $yol" >&2; exit 1; }
done
mkdir -p "$CIKTI"
echo "Checkpoint: $CKPT"
echo "Çıktı:      $CIKTI"

cd "$TENSORLAB/edgeai-mmdetection"
# --img-size verilmez: giriş boyu config'teki test_pipeline'dan (416x416, kare dolgu) gelir.
CUDA_VISIBLE_DEVICES="" "$PY" tools/torch2onnx.py "$DEPLOY" "$CONFIG" "$CKPT" "$ORNEK_GORSEL" \
    --work-dir "$CIKTI" --device cpu --simplify 2>&1 | tee "$CIKTI/aktarim.log"

# onnx 1.16 dosyayı IR 10 ile yazıyor; TIDL araçlarındaki ve karttaki onnxruntime 1.15 en çok IR 9
# okuyabiliyor ("Unsupported model IR version: 10"). Model opset 17 kullanıyor; opset 17'nin resmî
# IR sürümü 8, IR 10'un tek yeniliği (4-bit tipler) modelde yok. Yalnızca sürüm alanı indirilir.
"$PY" - "$CIKTI"/*.onnx <<'PYEOF'
import sys
import onnx
for yol in sys.argv[1:]:
    m = onnx.load(yol)
    opset = max(o.version for o in m.opset_import if o.domain in ("", "ai.onnx"))
    if opset > 17:
        sys.exit(f"HATA: {yol} opset {opset}; IR 8'e indirmek için opset <= 17 olmalı")
    if m.ir_version > 8:
        print(f"{yol}: IR {m.ir_version} -> 8 (opset {opset})")
        m.ir_version = 8
        onnx.checker.check_model(m)
        onnx.save(m, yol)
PYEOF

# Hangi checkpoint'ten üretildiğini kaydet (tekrarlanabilirlik).
sha256sum "$CKPT" "$CIKTI"/*.onnx > "$CIKTI/sha256.txt"
ls -la "$CIKTI"
