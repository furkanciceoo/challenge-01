#!/usr/bin/env bash
# Kendi kütüphane karelerimizi etiketlemek için Label Studio'yu yerelde açar.
#   - 127.0.0.1:8081  kare dosya sunucusu (~/cekimler; Label Studio görüntüleri buradan çeker)
#   - 127.0.0.1:8080  Label Studio (conda ortamı "etiket"; veri ~/egitim/label-studio)
# İlk açılışta yerel bir kullanıcı ve API anahtarı üretir:
#   ~/egitim/yardimci/ls_giris.txt (e-posta / şifre), ~/egitim/yardimci/ls_token
# Bunlar yalnızca bu makinede, yalnızca 127.0.0.1'de geçerlidir; repoya yazılmaz.
#
# Kullanım:  training/etiket_sunucu.sh          (Ctrl+C ile ikisi birden kapanır)
# Sonra:     ~/miniconda3/envs/tidl/bin/python training/etiket_proje.py kur
set -euo pipefail

KOK="${KOK:-$HOME/cekimler}"
YARDIMCI="$HOME/egitim/yardimci"
LS="${LS:-$HOME/miniconda3/envs/etiket/bin/label-studio}"
PY="${PY:-$HOME/miniconda3/envs/etiket/bin/python}"
export LABEL_STUDIO_BASE_DATA_DIR="${LABEL_STUDIO_BASE_DATA_DIR:-$HOME/egitim/label-studio}"
[[ -x "$LS" ]] || { echo "HATA: Label Studio yok: $LS (conda ortamı 'etiket')" >&2; exit 1; }
mkdir -p "$YARDIMCI" "$LABEL_STUDIO_BASE_DATA_DIR"
chmod 700 "$YARDIMCI"

if [[ ! -s "$YARDIMCI/ls_token" ]]; then
    umask 077
    "$PY" -c "import secrets; print(secrets.token_hex(20))" > "$YARDIMCI/ls_token"
    printf 'e-posta: ciceo@yerel.test\nşifre: %s\n' "$("$PY" -c "import secrets; print(secrets.token_urlsafe(12))")" \
        > "$YARDIMCI/ls_giris.txt"
    umask 022
fi
SIFRE="$(sed -n 's/^şifre: //p' "$YARDIMCI/ls_giris.txt")"

# Kare sunucusu CORS başlığı ekler (Label Studio görüntüyü başka porttan çekiyor).
"$PY" "$(dirname "${BASH_SOURCE[0]}")/kare_sunucu.py" --kok "$KOK" --port 8081 &
DOSYA_PID=$!
trap 'kill $DOSYA_PID 2>/dev/null || true' EXIT
echo "Label Studio:  http://localhost:8080/  giriş bilgisi: $YARDIMCI/ls_giris.txt"
# --internal-host: dinlenen adres (varsayılanı 0.0.0.0, ağa açık); --host yalnızca URL üretimi içindir.
"$LS" start --internal-host 127.0.0.1 --host http://localhost:8080 --port 8080 --no-browser \
    --username ciceo@yerel.test --password "$SIFRE" --user-token "$(cat "$YARDIMCI/ls_token")" \
    --enable-legacy-api-token
