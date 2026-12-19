#!/usr/bin/env bash
# Derlenmiş TIDL modelini teslim için paketler: HuggingFace'e yüklenecek iki dosya + indir.txt satırları.
#
#   <cikti>/model.onnx           tidl_derle.py'nin kullandığı (meta mimarili) ONNX
#   <cikti>/artifacts.tar.gz     TIDL artefaktları (tempDir hariç); kurulum.sh model/artifacts/ altına açar
#   <cikti>/indir.txt            model/indir.txt'ye konacak satırlar (SHA256'lı)
#
# Kullanım:
#   training/model_paketle.sh <tidl_dizini> <hf_kullanici/depo> [cikti_dizini]
# Örnek:
#   training/model_paketle.sh ~/egitim/aktarim/nano_v3/tidl ciceo/ic-mekan-yolox ~/egitim/teslim
set -euo pipefail

TIDL="${1:?Kullanım: $0 <tidl_dizini> <hf_kullanici/depo> [cikti_dizini]}"
DEPO="${2:?HuggingFace depo adı gerekli (kullanici/depo)}"
CIKTI="${3:-$HOME/egitim/teslim}"
[[ -f "$TIDL/model.onnx" && -d "$TIDL/artifacts" ]] || { echo "HATA: $TIDL/model.onnx ya da artifacts/ yok" >&2; exit 1; }

mkdir -p "$CIKTI"
cp "$TIDL/model.onnx" "$CIKTI/model.onnx"
# Sıralı ve zaman damgası sabit arşiv: aynı artefakt her seferinde aynı SHA256'yı verir.
tar --sort=name --mtime='2026-01-01 00:00Z' --owner=0 --group=0 --numeric-owner \
    --exclude=tempDir -C "$TIDL/artifacts" -cf - . | gzip -n > "$CIKTI/artifacts.tar.gz"

: > "$CIKTI/indir.txt"
for ad in model.onnx artifacts.tar.gz; do
    ozet="$(sha256sum "$CIKTI/$ad" | cut -d' ' -f1)"
    echo "$ad https://huggingface.co/$DEPO/resolve/main/$ad $ozet" >> "$CIKTI/indir.txt"
done
ls -l "$CIKTI"
echo "--- indir.txt ---"
cat "$CIKTI/indir.txt"
