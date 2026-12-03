#!/usr/bin/env bash
# TI eğitim ortamını (edgeai-mmdetection + edgeai-modeloptimization + edgeai-mmdeploy) kurar.
# Geliştirme bilgisayarında (GPU'lu, Ubuntu) çalışır; kartta çalıştırılmaz.
#
# TI'nin edgeai-mmdetection/setup.sh betiğini izler; iki farkı vardır:
#   1. pyenv yerine conda ortamı kullanılır (Python 3.10, TI'nin önerdiği sürüm).
#   2. torch 2.4.0 cu124 yerine cu121 ile kurulur: OpenMMLab'ın derlenmiş mmcv 2.2.0 paketi
#      torch2.4.0 için yalnızca cu121'de var; cu124'te mmcv kaynaktan derlenmek zorunda kalır
#      (nvcc gerekir). cu121 paketleri yeni NVIDIA sürücülerinde çalışır.
#
# Kullanım:  bash egitim_ortami_kur.sh
# Ortam:     conda activate ti-mmdet
set -euo pipefail

ORTAM="ti-mmdet"
TENSORLAB="${TENSORLAB:-$HOME/edgeai-tensorlab}"
CONDA="${CONDA:-$HOME/miniconda3/bin/conda}"

# TI deposu yoksa yalnızca gereken alt klasörlerle indir.
if [ ! -d "$TENSORLAB/edgeai-mmdetection" ]; then
    git clone --depth 1 --filter=blob:none --sparse \
        https://github.com/TexasInstruments/edgeai-tensorlab.git "$TENSORLAB"
    git -C "$TENSORLAB" sparse-checkout set \
        edgeai-mmdetection edgeai-modeloptimization edgeai-mmdeploy
fi
echo "edgeai-tensorlab commit: $(git -C "$TENSORLAB" rev-parse --short HEAD)"

if ! "$CONDA" env list | grep -q "^$ORTAM "; then
    "$CONDA" create -y -n "$ORTAM" python=3.10
fi
PIP=("$CONDA" run --no-capture-output -n "$ORTAM" python -m pip)
MIM=("$CONDA" run --no-capture-output -n "$ORTAM" mim)

"${PIP[@]}" install ninja
"${PIP[@]}" install --no-input --upgrade pip==24.2 setuptools==73.0.0
"${PIP[@]}" install --no-input cython wheel numpy==1.23.0

"${PIP[@]}" install --no-input torch==2.4.0 torchvision==0.19.0 \
    --index-url https://download.pytorch.org/whl/cu121

"${PIP[@]}" install -U openmim
"${MIM[@]}" install "mmengine>=0.7.1,<1.0.0"
# mmdet/__init__.py mmcv <= 2.2.0 istiyor; derlenmiş paket doğrudan OpenMMLab'dan.
"${PIP[@]}" install "mmcv==2.2.0" \
    -f https://download.openmmlab.com/mmcv/dist/cu121/torch2.4.0/index.html

(cd "$TENSORLAB/edgeai-mmdetection" && "${PIP[@]}" install -v -e .)
"${PIP[@]}" install -e "$TENSORLAB/edgeai-modeloptimization/torchmodelopt"
# ONNX + TIDL meta (.prototxt) dışa aktarma için (TI README'si: "navigate to edgeai-mmdeploy").
(cd "$TENSORLAB/edgeai-mmdeploy" && "${PIP[@]}" install -v -e .)
# TI'nin setup.sh'ı en sonda onnx==1.14.0 kuruyor, ama bu çalışmıyor: edgeai-torchmodelopt
# onnx==1.16.1 istiyor ve requirements'ta olmayan onnxscript'i içe aktarıyor (onnxscript yoksa
# tools/train.py açılışta ModuleNotFoundError verir). onnxscript 1.14 ile hiç kurulamıyor.
# mmdeploy onnx>=1.13 istediği için 1.16.1 her ikisini de karşılar.
"${PIP[@]}" install --no-input protobuf onnx==1.16.1 onnxscript==0.5.7

echo "Kurulum bitti. Doğrulama:"
"$CONDA" run -n "$ORTAM" python -c "
import torch, mmcv, mmengine, mmdet
from mmcv.ops import nms
print('torch', torch.__version__, '| CUDA', torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else '')
print('mmcv', mmcv.__version__, '| mmengine', mmengine.__version__, '| mmdet', mmdet.__version__)
"
