#!/usr/bin/env bash
# YOLOX-nano-lite eğitimi (TI edgeai-mmdetection, conda ortamı ti-mmdet).
#
# Kullanım:
#   training/egitim.sh <calisma_adi> [ek tools/train.py argümanları]
# Örnekler:
#   EPOK=2 SON_EPOK=0 VAL_ARALIK=1 training/egitim.sh deneme_2epok
#   training/egitim.sh nano_v1                       # varsayılan: 60 epoch
#
# Ayarlar ortam değişkenleriyle (config: training/configs/yolox_nano_lite_ciceo.py):
#   VERI (~/veri), ONEGITIM, TENSORLAB (~/edgeai-tensorlab), EPOK, SON_EPOK, BATCH, LR, ISCI,
#   VAL_ARALIK, CALISMA_KOK (~/egitim/calismalar)
# Çıktı: $CALISMA_KOK/<calisma_adi>/ (log, checkpoint, en iyi model)
set -euo pipefail

AD="${1:?Kullanım: $0 <calisma_adi> [ek argümanlar]}"
shift

BETIK_DIZIN="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG="$BETIK_DIZIN/configs/yolox_nano_lite_ciceo.py"

export TENSORLAB="${TENSORLAB:-$HOME/edgeai-tensorlab}"
export VERI="${VERI:-$HOME/veri}"
export ONEGITIM="${ONEGITIM:-$HOME/egitim/onegitim/yolox_nano_lite_416x416_20220214_checkpoint.pth}"
CALISMA_KOK="${CALISMA_KOK:-$HOME/egitim/calismalar}"
CALISMA="$CALISMA_KOK/$AD"

for yol in "$TENSORLAB/edgeai-mmdetection/tools/train.py" "$VERI/annotations/instances_train.json" \
           "$VERI/annotations/instances_val.json" "$ONEGITIM"; do
    [[ -e "$yol" ]] || { echo "HATA: bulunamadı: $yol" >&2; exit 1; }
done

# Ön-eğitimli ağırlıkların doğruluğu (TI modelzoo, yolox_nano_lite_416x416_20220214_checkpoint.pth)
BEKLENEN_SHA="133eed17abe353db4da54f28b694f4d91b5c3fd3aca9a073302956466bbdc443"
if [[ "$(basename "$ONEGITIM")" == yolox_nano_lite_416x416_20220214_checkpoint.pth ]]; then
    echo "$BEKLENEN_SHA  $ONEGITIM" | sha256sum -c --quiet || { echo "HATA: ağırlık dosyası bozuk" >&2; exit 1; }
fi

PY="${PY:-$HOME/miniconda3/envs/ti-mmdet/bin/python}"
mkdir -p "$CALISMA"
echo "Çalışma: $CALISMA"
echo "EPOK=${EPOK:-60} SON_EPOK=${SON_EPOK:-10} BATCH=${BATCH:-32} LR=${LR:-0.005} VAL_ARALIK=${VAL_ARALIK:-5}"

# TI'nin train.py'si ONNX dışa aktarırken ../edgeai-mmdeploy yolunu kullanır: bu klasörden çalıştır.
cd "$TENSORLAB/edgeai-mmdetection"
"$PY" tools/train.py "$CONFIG" --work-dir "$CALISMA" "$@" 2>&1 | tee "$CALISMA/egitim_cikti.log"
