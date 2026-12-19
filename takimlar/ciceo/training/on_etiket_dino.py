"""Karelere Grounding DINO ile ön etiket üretir; istenirse YOLOX ön etiketleriyle birleştirir.

Grounding DINO metinle nesne bulan açık sözlüklü bir modeldir: sınıf adlarını metin olarak verince
modelimizin hiç görmediği ya da az gördüğü sınıfları (sofa, printer, potted_plant ...) da yakalar.
Yalnızca geliştirme makinesinde, etiketlemeyi hızlandırmak için kullanılır; kartta çalışmaz.

İş akışı:
  1) YOLOX ön etiketi (tidl ortamı):
       ~/miniconda3/envs/tidl/bin/python training/on_etiket.py \\
           --model ~/egitim/aktarim/nano_v2_foto/yolox_nano_lite_ciceo.onnx \\
           --cikti ~/cekimler/etiket_v3_yolox ~/cekimler/kareler_v3
  2) DINO + birleştirme (gdino ortamı: transformers + torch):
       ~/miniconda3/envs/gdino/bin/python training/on_etiket_dino.py ~/cekimler/kareler_v3 \\
           --yolox ~/cekimler/etiket_v3_yolox/gorevler.json --cikti ~/cekimler/etiket_v3

Birleştirme: aynı sınıftan IoU >= --iou olan kutulardan skoru yüksek olan kalır; farklı sınıflardan
neredeyse aynı kutular (IoU >= --sinif-ustu-iou) için de skoru yüksek olan kalır. Ardından etiket
kurallarına göre iç içe kutular temizlenir (ic_ice_temizle: fotoğraf panosu -> notice_board,
pencere bölmeleri silinir).

Çıktılar (`--cikti`), on_etiket.py ile aynı biçim:
  labels/<kare_adı>.txt   YOLO biçimi (sınıf xc yc w h, 0-1)
  gorevler.json           Label Studio içe aktarma dosyası ("predictions"; kaynak her kutunun
                          "meta" alanında: dino / yolox)
"""
import argparse
import glob
import json
import os
import sys

import cv2
import numpy as np
import torch
from transformers import AutoModelForZeroShotObjectDetection, AutoProcessor

BURA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BURA, "..", "src"))
from degerlendir import SINIFLAR  # noqa: E402

# Sınıf -> DINO'ya verilen ifade. İngilizce, tekil, kısa ifadeler en iyi sonucu veriyor.
IFADELER = {
    "door": "door",
    "stairs": "stairs",
    "window": "window",
    "bookshelf": "bookshelf",
    "table": "table",
    "chair": "chair",
    "sofa": "sofa",
    "monitor": "computer monitor",
    "printer": "printer",
    "trash_can": "trash can",
    "notice_board": "notice board",
    "painting": "painting",
    "potted_plant": "potted plant",
}


def ifadeden_sinif(metin):
    """DINO'nun döndürdüğü (bazen kısmi) ifadeyi sınıf numarasına çevirir; bulamazsa None."""
    metin = metin.strip().lower()
    if not metin:
        return None
    for c, ad in enumerate(SINIFLAR):
        if metin == IFADELER[ad]:
            return c
    # Kısmi eşleşme: "trash" -> trash_can, "potted" -> potted_plant. En uzun örtüşen ifade seçilir.
    adaylar = [(len(IFADELER[ad]), c) for c, ad in enumerate(SINIFLAR)
               if metin in IFADELER[ad] or IFADELER[ad] in metin]
    return max(adaylar)[1] if adaylar else None


def iou(a, b):
    x1, y1 = max(a[0], b[0]), max(a[1], b[1])
    x2, y2 = min(a[2], b[2]), min(a[3], b[3])
    kesisim = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    birlesim = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - kesisim
    return kesisim / birlesim if birlesim > 0 else 0.0


def birlestir(kutular, iou_esik, sinif_ustu_iou):
    """kutular: [(x1, y1, x2, y2, skor, sinif, kaynak)]. Skora göre açgözlü bastırma."""
    kalan = []
    for k in sorted(kutular, key=lambda k: -k[4]):
        if all(iou(k, t) < (iou_esik if k[5] == t[5] else sinif_ustu_iou) for t in kalan):
            kalan.append(k)
    return kalan


def icinde_orani(kucuk, buyuk):
    """kucuk kutunun alanının ne kadarı buyuk kutunun içinde (0-1)."""
    x1, y1 = max(kucuk[0], buyuk[0]), max(kucuk[1], buyuk[1])
    x2, y2 = min(kucuk[2], buyuk[2]), min(kucuk[3], buyuk[3])
    alan = (kucuk[2] - kucuk[0]) * (kucuk[3] - kucuk[1])
    return max(0.0, x2 - x1) * max(0.0, y2 - y1) / alan if alan > 0 else 0.0


def alan(k):
    return (k[2] - k[0]) * (k[3] - k[1])


# Etiket kuralları (kullanıcı onayı, 2026-12-16):
#  - Duyuru panosu, içinde fotoğraflar olsa bile tek bir notice_board kutusudur; içindekiler etiketlenmez.
#  - Çok bölmeli pencerede her çerçeveye tek window; bölmelere ayrı kutu yok.
# Bu sınıflarda aynı sınıftan büyük bir kutunun içinde kalan küçük kutular silinir.
IC_ICE_SINIFLAR = {"window", "door", "painting", "notice_board", "bookshelf"}


def ic_ice_temizle(kutular, icerde=0.85, en_cok_oran=0.5, pano_en_az=3):
    """1) İçinde >= pano_en_az küçük painting olan painting kutusu -> notice_board (fotoğraf panosu).
    2) Aynı sınıftan (painting için notice_board da) daha büyük bir kutunun içinde kalan kutu silinir."""
    painting, pano = SINIFLAR.index("painting"), SINIFLAR.index("notice_board")
    kutular = list(kutular)

    def ic_mi(k, b):
        return alan(k) < en_cok_oran * alan(b) and icinde_orani(k, b) >= icerde

    for i, b in enumerate(kutular):
        if b[5] == painting and sum(1 for k in kutular if k[5] == painting and ic_mi(k, b)) >= pano_en_az:
            kutular[i] = b[:5] + (pano,) + b[6:]
    kalan = []
    for k in kutular:
        if SINIFLAR[k[5]] in IC_ICE_SINIFLAR and any(
                ic_mi(k, b) and (b[5] == k[5] or (k[5] == painting and b[5] == pano)) for b in kutular):
            continue
        kalan.append(k)
    return kalan


def yolox_oku(yol, esik):
    """on_etiket.py'nin gorevler.json'undan kare adı -> [(x1, y1, x2, y2, skor, sinif, 'yolox')]."""
    with open(yol, encoding="utf-8") as f:
        gorevler = json.load(f)
    sonuc = {}
    for g in gorevler:
        kutular = []
        for r in g["predictions"][0]["result"]:
            if r["score"] < esik:
                continue
            w, h, v = r["original_width"], r["original_height"], r["value"]
            x1, y1 = v["x"] * w / 100, v["y"] * h / 100
            kutular.append((x1, y1, x1 + v["width"] * w / 100, y1 + v["height"] * h / 100,
                            r["score"], SINIFLAR.index(v["rectanglelabels"][0]), "yolox"))
        sonuc[g["data"]["kare"]] = kutular
    return sonuc


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kareler", help="kare klasörü (alt klasörler dahil *.jpg)")
    ap.add_argument("--cikti", default=os.path.expanduser("~/cekimler/etiket_v3"))
    ap.add_argument("--model", default="IDEA-Research/grounding-dino-base",
                    help="HuggingFace model adı (önbellekten yüklenir, indirme yapılmaz)")
    ap.add_argument("--kutu-esik", type=float, default=0.30, help="DINO kutu skoru eşiği")
    ap.add_argument("--metin-esik", type=float, default=0.25, help="DINO metin eşleşme eşiği")
    ap.add_argument("--yolox", help="on_etiket.py'nin gorevler.json'u (verilirse birleştirilir)")
    ap.add_argument("--yolox-esik", type=float, default=0.30, help="birleştirmeye girecek en düşük YOLOX skoru")
    ap.add_argument("--iou", type=float, default=0.5, help="aynı sınıf için çakışma eşiği")
    ap.add_argument("--sinif-ustu-iou", type=float, default=0.8, help="farklı sınıflar için çakışma eşiği")
    ap.add_argument("--en-buyuk-alan", type=float, default=0.9,
                    help="kare alanının bu oranından büyük DINO kutuları atılır (tüm sahneyi saran kutu)")
    ap.add_argument("--ic-ice-birak", action="store_true",
                    help="iç içe kutu temizliğini ve pano dönüşümünü kapat (bkz. ic_ice_temizle)")
    ap.add_argument("--kok", default=os.path.expanduser("~/cekimler"), help="URL'lerin göreli olduğu kök")
    ap.add_argument("--url-kok", default="http://localhost:8081/")
    ap.add_argument("--en-cok", type=int, default=0, help="yalnızca ilk N kare (deneme için)")
    args = ap.parse_args()

    yollar = sorted(glob.glob(os.path.join(args.kareler, "**", "*.jpg"), recursive=True))
    if args.en_cok:
        yollar = yollar[:args.en_cok]
    if not yollar:
        sys.exit(f"kare yok: {args.kareler}")
    yolox = yolox_oku(args.yolox, args.yolox_esik) if args.yolox else {}
    os.makedirs(os.path.join(args.cikti, "labels"), exist_ok=True)

    cihaz = "cuda" if torch.cuda.is_available() else "cpu"
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    islemci = AutoProcessor.from_pretrained(args.model)
    model = AutoModelForZeroShotObjectDetection.from_pretrained(args.model).to(cihaz).eval()
    metin = " . ".join(IFADELER[ad] for ad in SINIFLAR) + " ."

    gorevler = []
    say = {"dino": np.zeros(len(SINIFLAR), int), "yolox": np.zeros(len(SINIFLAR), int)}
    eslesmeyen = {}
    for i, yol in enumerate(yollar):
        img = cv2.imread(yol)
        h, w = img.shape[:2]
        rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        girdi = islemci(images=rgb, text=metin, return_tensors="pt").to(cihaz)
        with torch.no_grad():
            cikti = model(**girdi)
        sonuc = islemci.post_process_grounded_object_detection(
            cikti, girdi.input_ids, threshold=args.kutu_esik, text_threshold=args.metin_esik,
            target_sizes=[(h, w)])[0]

        ad = os.path.splitext(os.path.basename(yol))[0]
        kutular = list(yolox.get(ad, []))
        for kutu, skor, etiket in zip(sonuc["boxes"].tolist(), sonuc["scores"].tolist(), sonuc["text_labels"]):
            c = ifadeden_sinif(etiket)
            if c is None:
                eslesmeyen[etiket] = eslesmeyen.get(etiket, 0) + 1
                continue
            x1, x2 = np.clip([kutu[0], kutu[2]], 0, w)
            y1, y2 = np.clip([kutu[1], kutu[3]], 0, h)
            if x2 - x1 < 4 or y2 - y1 < 4 or (x2 - x1) * (y2 - y1) > args.en_buyuk_alan * w * h:
                continue
            kutular.append((float(x1), float(y1), float(x2), float(y2), float(skor), c, "dino"))
        kutular = birlestir(kutular, args.iou, args.sinif_ustu_iou)
        if not args.ic_ice_birak:
            kutular = ic_ice_temizle(kutular)

        satirlar, sonuclar = [], []
        for x1, y1, x2, y2, s, c, kaynak in kutular:
            say[kaynak][c] += 1
            satirlar.append(f"{c} {(x1 + x2) / 2 / w:.6f} {(y1 + y2) / 2 / h:.6f} {(x2 - x1) / w:.6f} {(y2 - y1) / h:.6f}")
            sonuclar.append({
                "from_name": "kutu", "to_name": "resim", "type": "rectanglelabels",
                "original_width": w, "original_height": h, "image_rotation": 0,
                "value": {"x": 100 * x1 / w, "y": 100 * y1 / h, "width": 100 * (x2 - x1) / w,
                          "height": 100 * (y2 - y1) / h, "rotation": 0, "rectanglelabels": [SINIFLAR[c]]},
                "score": float(s), "meta": {"text": [kaynak]},
            })
        with open(os.path.join(args.cikti, "labels", ad + ".txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(satirlar) + ("\n" if satirlar else ""))
        goreli = os.path.relpath(os.path.abspath(yol), os.path.abspath(args.kok))
        gorevler.append({
            "data": {"image": args.url_kok + goreli.replace(os.sep, "/"), "kare": ad},
            "predictions": [{"model_version": "dino+yolox" if args.yolox else "dino", "result": sonuclar}],
        })
        if (i + 1) % 50 == 0:
            print(f"{i + 1}/{len(yollar)}", flush=True)

    with open(os.path.join(args.cikti, "gorevler.json"), "w", encoding="utf-8") as f:
        json.dump(gorevler, f, ensure_ascii=False)
    toplam = say["dino"] + say["yolox"]
    print(f"{len(yollar)} kare, {int(toplam.sum())} ön etiket kutusu "
          f"(DINO {int(say['dino'].sum())}, YOLOX {int(say['yolox'].sum())})")
    print(f"  {'sınıf':14s} {'toplam':>6s} {'dino':>6s} {'yolox':>6s}")
    for c, ad in enumerate(SINIFLAR):
        print(f"  {ad:14s} {toplam[c]:6d} {say['dino'][c]:6d} {say['yolox'][c]:6d}")
    if eslesmeyen:
        print("sınıfa eşlenemeyen DINO ifadeleri:", eslesmeyen)
    print(f"-> {args.cikti}")


if __name__ == "__main__":
    main()
