#!/usr/bin/env bash
# X-AnyLabeling'i bir çalışma klasörüyle açar (training/xal_etiket.py hazirla çıktısı).
#   - sınıf listesi klasördeki siniflar.txt'den (13 sınıf + "yuz"); listede olmayan ad yazılamaz
#   - otomatik kayıt açık, görüntü verisi JSON'a gömülmez
# Kurulum (bir kez): conda create -n xal python=3.12 && pip install "x-anylabeling-cvhub[cpu]"
#
# Kullanım:  training/xal_etiketle.sh ~/cekimler/v3_zor
set -euo pipefail

KLASOR="${1:?Kullanım: $0 <calisma_klasoru>}"
XAL="${XAL:-$HOME/miniconda3/envs/xal/bin/xanylabeling}"
[[ -x "$XAL" ]] || { echo "HATA: X-AnyLabeling yok: $XAL (conda ortamı 'xal')" >&2; exit 1; }
# Yeni GNOME'da xsettings 'antialiasing' anahtarı başka şemaya taşındı; conda Qt'si onu arayıp çöküyor
# (GLib-GIO-ERROR). Anahtarı geri ekleyen yerel şema kopyası varsa onu kullan (sistem dosyalarına dokunmaz).
[[ -f "$HOME/.local/share/xal-schemas/gschemas.compiled" ]] && export GSETTINGS_SCHEMA_DIR="$HOME/.local/share/xal-schemas"
[[ -f "$KLASOR/siniflar.txt" ]] || { echo "HATA: $KLASOR/siniflar.txt yok; önce xal_etiket.py hazirla" >&2; exit 1; }

exec "$XAL" --filename "$KLASOR" --output "$KLASOR" --labels "$KLASOR/siniflar.txt" \
    --validatelabel exact --autosave --nodata --no-auto-update-check
