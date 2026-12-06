#!/usr/bin/env bash
# Derlenmiş TIDL modelini ve kartta doğruluk/hız ölçmek için gerekenleri tek arşive koyar.
# Geliştirme bilgisayarında çalışır; arşiv karta kopyalanıp ~/ altında açılır (/home korunur, ≤2 GB).
#
# Kullanım:
#   training/kart_paketi.sh <aktarim_dizini> [val_goruntu_sayisi]
# Örnek:
#   training/kart_paketi.sh ~/egitim/aktarim/nano_v1 500
# Çıktı: ~/egitim/kart/<calisma_adi>.tar.gz, içinde <calisma_adi>/ klasörü:
#   model/model.onnx, model/artifacts/   derlenmiş model (tempDir hariç: karta gerekmez)
#   training/onnx_dogrula.py, training/tidl_ortak.py, src/degerlendir.py
#   veri/images/val, veri/labels/val      val setinin ilk N görüntüsü (sıralı; PC ölçümüyle aynı alt küme)
#   SHA256SUMS                            kartta "sha256sum -c" ile bütünlük kontrolü
set -euo pipefail

AKTARIM="$(realpath "${1:?Kullanım: $0 <aktarim_dizini> [val_goruntu_sayisi]}")"
ADET="${2:-500}"
VERI="${VERI:-$HOME/veri}"
BETIK_DIZIN="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TAKIM_DIZIN="$(dirname "$BETIK_DIZIN")"
AD="$(basename "$AKTARIM")"
TIDL="$AKTARIM/tidl"

for yol in "$TIDL/model.onnx" "$TIDL/artifacts/subgraph_0_tidl_net.bin" "$VERI/images/val"; do
    [[ -e "$yol" ]] || { echo "HATA: bulunamadı: $yol" >&2; exit 1; }
done

GECICI="$(mktemp -d)"
trap 'rm -rf "$GECICI"' EXIT
P="$GECICI/$AD"
mkdir -p "$P/model" "$P/training" "$P/src" "$P/veri/images/val" "$P/veri/labels/val"

cp "$TIDL/model.onnx" "$P/model/"
rsync -a --exclude tempDir "$TIDL/artifacts/" "$P/model/artifacts/"
[[ -f "$TIDL/derleme.json" ]] && cp "$TIDL/derleme.json" "$P/model/"
cp "$BETIK_DIZIN/onnx_dogrula.py" "$BETIK_DIZIN/tidl_ortak.py" "$P/training/"
cp "$TAKIM_DIZIN/src/degerlendir.py" "$P/src/"

# LC_ALL=C: onnx_dogrula.py'deki Python sorted() ile aynı sıra -> PC ve kart aynı alt kümeyi ölçer.
# (head ile boru kullanılmaz: find SIGPIPE alır, pipefail betiği sessizce durdurur.)
mapfile -t GORUNTULER < <(find "$VERI/images/val" -maxdepth 1 -name '*.jpg' | LC_ALL=C sort)
for g in "${GORUNTULER[@]:0:$ADET}"; do
    cp "$g" "$P/veri/images/val/"
    e="$VERI/labels/val/$(basename "${g%.jpg}").txt"
    if [[ -f "$e" ]]; then cp "$e" "$P/veri/labels/val/"; fi
done

(cd "$P" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS)

mkdir -p "$HOME/egitim/kart"
ARSIV="$HOME/egitim/kart/$AD.tar.gz"
tar -czf "$ARSIV" -C "$GECICI" "$AD"
echo "Görüntü: $(ls "$P/veri/images/val" | wc -l), etiket: $(ls "$P/veri/labels/val" | wc -l)"
ls -la "$ARSIV"
sha256sum "$ARSIV"
