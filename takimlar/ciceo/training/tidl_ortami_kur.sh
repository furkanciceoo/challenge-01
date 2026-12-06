#!/usr/bin/env bash
# TIDL derleme ortamını (edgeai-tidl-tools 11_00_06_00, SOC=am67a) geliştirme bilgisayarına kurar.
# Kartta çalıştırılmaz. ti-mmdet (eğitim) ortamından ayrı bir conda ortamı kullanır: TI araçları
# numpy 1.23 / onnx 1.14 / protobuf 3.20 ister, eğitim ortamının sürümleriyle çakışır.
#
# Sürüm kaynağı: forum başlığı 984 (yetkili): tidl-tools 11_00_06_00, kartın C7x firmware'i 11_00_00_00.
#
# Kullanım:  bash training/tidl_ortami_kur.sh 2>&1 | tee -a ~/egitim/loglar/tidl_kurulum.log
# Sonra:     training/tidl_derle.py bu ortamla çalışır (ortam değişkenlerini kendisi ayarlar).
#
# Kurulan yer:
#   ~/edgeai-tidl-tools                 TI deposu (etiket 11_00_06_00)
#   ~/edgeai-tidl-tools/tools/AM67A/tidl_tools   derleyici + benzetici (TIDL_TOOLS_PATH)
#   conda ortamı "tidl" (Python 3.10)
set -euo pipefail

ORTAM="tidl"
SURUM="11_00_06_00"
TIDL_DEPO="${TIDL_DEPO:-$HOME/edgeai-tidl-tools}"
CONDA="${CONDA:-$HOME/miniconda3/bin/conda}"

if [ ! -d "$TIDL_DEPO/.git" ]; then
    git clone --progress --depth 1 --branch "$SURUM" \
        https://github.com/TexasInstruments/edgeai-tidl-tools.git "$TIDL_DEPO"
fi
echo "edgeai-tidl-tools: $(git -C "$TIDL_DEPO" describe --tags 2>/dev/null || git -C "$TIDL_DEPO" rev-parse --short HEAD)"

if ! "$CONDA" env list | grep -q "^$ORTAM "; then
    "$CONDA" create -y -n "$ORTAM" python=3.10
fi
ORTAM_BIN="$("$CONDA" run -n "$ORTAM" python -c 'import sys, os; print(os.path.dirname(sys.executable))')"
export PATH="$ORTAM_BIN:$PATH"   # setup.sh içindeki pip3/python3 bu ortamı kullansın
[[ "$(command -v pip3)" == "$ORTAM_BIN/pip3" ]] || { echo "HATA: pip3 conda ortamından gelmiyor" >&2; exit 1; }

# requirements_pc.txt torch'u sürümsüz istiyor; PyPI'dan CUDA'lı (~2.5 GB) inmesin diye önce CPU sürümü.
pip3 install --no-input torch==2.4.0 --index-url https://download.pytorch.org/whl/cpu

# TI'nin kurulum betiği "source" ile çalıştırılmak üzere yazılmış (return kullanıyor).
# C++ örnek bağımlılıkları ve ARM çapraz derleyicisi Python derlemesi için gerekmez.
export SOC=am67a
cd "$TIDL_DEPO"
# Not: setup.sh'ın sonundaki graf iyileştirme aracı (osrt-model-tools) onnx-graphsurgeon'u NVIDIA'nın
# GitHub deposundan derlemeye çalışır; bağlantı yavaşsa bu adım hata verir. Derleme için gerekmez.
set +eu
source ./setup.sh --skip_cpp_deps --skip_arm_gcc_download
set -eu

# setup.sh onnx-graphsurgeon'u TensorRT deposunun tamamını klonlayarak kuruyor; yavaş bağlantıda
# kopuyor ve setup.sh hatayı yutuyor. Eksikse aynı daldan (release/8.5) yalnızca alt klasörü indir.
# --no-build-isolation: setup.py numpy/onnx'i içe aktarıyor, yalıtılmış derleme ortamında yoklar.
if ! python3 -c "import onnx_graphsurgeon" 2>/dev/null; then
    GS_GECICI="$(mktemp -d)"
    git clone --depth 1 --filter=blob:none --sparse --branch release/8.5 \
        https://github.com/NVIDIA/TensorRT.git "$GS_GECICI"
    git -C "$GS_GECICI" sparse-checkout set tools/onnx-graphsurgeon
    pip3 install --no-input --no-deps --no-build-isolation "$GS_GECICI/tools/onnx-graphsurgeon"
    rm -rf "$GS_GECICI"
fi

# TI'nin onnxruntime kütüphanesi "çalıştırılabilir yığın" (execstack) işaretiyle derlenmiş; glibc 2.41+
# bunu yüklemeyi reddediyor ("cannot enable executable stack"). İşareti kaldır.
ORT_SO="$(python3 -c 'import importlib.util, os; print(os.path.join(os.path.dirname(importlib.util.find_spec("onnxruntime").origin), "capi", "onnxruntime_pybind11_state.so"))')"
if readelf -lW "$ORT_SO" | grep -q 'GNU_STACK.*RWE'; then
    pip3 install --no-input patchelf
    cp --update=none "$ORT_SO" "$ORT_SO.execstack_yedek"
    patchelf --clear-execstack "$ORT_SO"
fi

echo
echo "Doğrulama:"
TIDL_TOOLS_PATH="$TIDL_DEPO/tools/AM67A/tidl_tools"
ls "$TIDL_TOOLS_PATH" | head -20
# glibc >= 2.41, çalıştırılabilir yığın bayraklı kütüphaneleri reddeder; TI'nin onnxruntime'ı
# (onnxruntime_pybind11_state.so) bu bayrakla geliyor: "cannot enable executable stack".
# Dosyayı değiştirmek yerine glibc ayarıyla izin verilir (2026-12-06, glibc 2.43'te doğrulandı).
GLIBC_TUNABLES=glibc.rtld.execstack=2 \
LD_LIBRARY_PATH="$TIDL_TOOLS_PATH:${LD_LIBRARY_PATH:-}" TIDL_TOOLS_PATH="$TIDL_TOOLS_PATH" python3 -c "
import onnxruntime as ort, numpy, onnx
print('onnxruntime', ort.__version__, '| numpy', numpy.__version__, '| onnx', onnx.__version__)
print('providers', ort.get_available_providers())
"
