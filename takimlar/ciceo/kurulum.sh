#!/usr/bin/env bash
# Kurulum adımı (olcum/calistir.py, model/indir.txt indirildikten sonra çalıştırır).
# İndirilen TIDL artefakt arşivini src/degerlendir.py'nin beklediği model/artifacts/ altına açar.
set -euo pipefail

TAKIM_DIZINI="${TAKIM_DIZINI:-$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)}"
MODEL="$TAKIM_DIZINI/model"

[[ -f "$MODEL/model.onnx" ]] || { echo "HATA: $MODEL/model.onnx yok (indir.txt indirilmedi mi?)" >&2; exit 1; }
[[ -f "$MODEL/artifacts.tar.gz" ]] || { echo "HATA: $MODEL/artifacts.tar.gz yok" >&2; exit 1; }

rm -rf "$MODEL/artifacts"
mkdir -p "$MODEL/artifacts"
tar -xzf "$MODEL/artifacts.tar.gz" -C "$MODEL/artifacts"
# TIDL çalışırken artefakt klasöründe geçici dosya açabiliyor.
mkdir -p "$MODEL/artifacts/tempDir"
echo "artefaktlar açıldı: $(ls "$MODEL/artifacts" | tr '\n' ' ')"
