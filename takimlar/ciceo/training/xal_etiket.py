"""X-AnyLabeling ile elle düzeltme: ön etiketleri programın JSON biçimine çevirir ve geri alır.

Alt komutlar:
  hazirla  Label Studio görev dosyasındaki (on_etiket*.py / gorevler.json) kareleri bir çalışma
           klasörüne kopyalar, ön etiketleri her görüntünün yanına X-AnyLabeling JSON'u olarak yazar,
           sınıf listesini (13 sınıf + "yuz") siniflar.txt'ye yazar.
  al       Çalışma klasöründeki JSON'ları YOLO biçimine çevirir:
             <hedef>/images/<kare>.jpg   "yuz" kutuları bulanıklaştırılmış kopya
             <hedef>/labels/<kare>.txt   YOLO (sınıf xc yc w h); "yuz" kutuları etikete girmez
             <hedef>/ozet.txt            sınıf başına kutu sayısı
           Varsayılan olarak yalnızca programda "işaretli" (checked) kareler alınır; --hepsi ile tümü.

Programı açmak için: training/xal_etiketle.sh <calisma_klasoru>

Kullanım (opencv olan herhangi bir ortam, ör. tidl):
  python training/xal_etiket.py hazirla --gorevler ~/cekimler/v3_secim/zor_gorevler.json \\
      --calisma ~/cekimler/v3_zor
  python training/xal_etiket.py al --calisma ~/cekimler/v3_zor --hedef ~/cekimler/v3_zor_yolo
"""
import argparse
import glob
import json
import os
import shutil
import sys
import urllib.parse

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from degerlendir import SINIFLAR  # noqa: E402

YUZ = "yuz"
SURUM = "4.3.4"  # kurulu X-AnyLabeling sürümü (JSON "version" alanı)


def dortgen(x1, y1, x2, y2):
    """X-AnyLabeling dikdörtgeni: dört köşe, saat yönünde."""
    return [[x1, y1], [x2, y1], [x2, y2], [x1, y2]]


def hazirla(args):
    import cv2

    kok = os.path.expanduser(args.kok)
    calisma = os.path.expanduser(args.calisma)
    os.makedirs(calisma, exist_ok=True)
    gorevler = json.load(open(os.path.expanduser(args.gorevler), encoding="utf-8"))
    yeni = atlanan = 0
    for g in gorevler:
        goreli = urllib.parse.unquote(urllib.parse.urlparse(g["data"]["image"]).path).lstrip("/")
        kaynak = os.path.join(kok, goreli)
        ad = os.path.basename(kaynak)
        hedef_img = os.path.join(calisma, ad)
        hedef_json = os.path.splitext(hedef_img)[0] + ".json"
        if os.path.exists(hedef_json) and not args.uzerine_yaz:
            atlanan += 1  # elle düzeltilmiş olabilir: dokunma
            continue
        shutil.copy2(kaynak, hedef_img)
        h, w = cv2.imread(hedef_img).shape[:2]
        sekiller = []
        for r in g["predictions"][0]["result"]:
            v = r["value"]
            x1, y1 = v["x"] * w / 100, v["y"] * h / 100
            x2, y2 = x1 + v["width"] * w / 100, y1 + v["height"] * h / 100
            sekiller.append({
                "label": v["rectanglelabels"][0], "score": r.get("score"), "points": dortgen(x1, y1, x2, y2),
                "group_id": None, "description": "", "difficult": False, "shape_type": "rectangle",
                "flags": {}, "attributes": {},
            })
        veri = {"version": SURUM, "flags": {}, "checked": False, "shapes": sekiller, "imagePath": ad,
                "imageData": None, "imageHeight": h, "imageWidth": w, "description": ""}
        with open(hedef_json, "w", encoding="utf-8") as f:
            json.dump(veri, f, ensure_ascii=False, indent=1)
        yeni += 1
    with open(os.path.join(calisma, "siniflar.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(SINIFLAR + [YUZ]) + "\n")
    print(f"{yeni} kare hazırlandı, {atlanan} kare zaten vardı (dokunulmadı) -> {calisma}")


def al(args):
    import cv2
    import numpy as np

    calisma = os.path.expanduser(args.calisma)
    hedef = os.path.expanduser(args.hedef)
    os.makedirs(os.path.join(hedef, "images"), exist_ok=True)
    os.makedirs(os.path.join(hedef, "labels"), exist_ok=True)
    say, kare_say, yuz_say, isaretsiz = np.zeros(len(SINIFLAR), int), 0, 0, 0
    bilinmeyen = {}
    for yol in sorted(glob.glob(os.path.join(calisma, "*.json"))):
        veri = json.load(open(yol, encoding="utf-8"))
        if veri.get("checked") is not True and not args.hepsi:
            isaretsiz += 1
            continue
        img = cv2.imread(os.path.join(calisma, os.path.basename(veri["imagePath"])))
        h, w = img.shape[:2]
        satirlar = []
        for s in veri["shapes"]:
            if s.get("shape_type") != "rectangle":
                bilinmeyen[s.get("shape_type")] = bilinmeyen.get(s.get("shape_type"), 0) + 1
                continue
            p = np.array(s["points"], float)
            x1, y1 = np.clip(p.min(0), 0, [w, h])
            x2, y2 = np.clip(p.max(0), 0, [w, h])
            if x2 - x1 < 2 or y2 - y1 < 2:
                continue
            ad = s["label"]
            if ad == YUZ:
                a, b, c, d = int(x1), int(y1), int(np.ceil(x2)), int(np.ceil(y2))
                bolge = img[b:d, a:c]
                kaba = cv2.resize(bolge, (max(1, (c - a) // 16), max(1, (d - b) // 16)), interpolation=cv2.INTER_AREA)
                img[b:d, a:c] = cv2.GaussianBlur(cv2.resize(kaba, (c - a, d - b)), (0, 0), 5)
                yuz_say += 1
                continue
            if ad not in SINIFLAR:
                bilinmeyen[ad] = bilinmeyen.get(ad, 0) + 1
                continue
            c = SINIFLAR.index(ad)
            say[c] += 1
            satirlar.append(f"{c} {(x1 + x2) / 2 / w:.6f} {(y1 + y2) / 2 / h:.6f} {(x2 - x1) / w:.6f} {(y2 - y1) / h:.6f}")
        ad = os.path.splitext(os.path.basename(yol))[0]
        cv2.imwrite(os.path.join(hedef, "images", ad + ".jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 95])
        with open(os.path.join(hedef, "labels", ad + ".txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(satirlar) + ("\n" if satirlar else ""))
        kare_say += 1
    ozet = [f"alınan kare: {kare_say} (işaretsiz, alınmayan: {isaretsiz}), bulanıklaştırılan yüz kutusu: {yuz_say}"]
    ozet += [f"  {ad:14s} {n}" for ad, n in zip(SINIFLAR, say)]
    if bilinmeyen:
        ozet.append(f"UYARI: atlanan bilinmeyen etiket/şekil: {bilinmeyen}")
    open(os.path.join(hedef, "ozet.txt"), "w", encoding="utf-8").write("\n".join(ozet) + "\n")
    print("\n".join(ozet) + f"\n-> {hedef}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    alt = ap.add_subparsers(dest="komut", required=True)
    h = alt.add_parser("hazirla")
    h.add_argument("--gorevler", required=True)
    h.add_argument("--calisma", required=True)
    h.add_argument("--kok", default="~/cekimler", help="görev URL yollarının göreli olduğu yerel kök")
    h.add_argument("--uzerine-yaz", action="store_true", help="var olan JSON'ları da yeniden yaz (düzeltmeler gider!)")
    a = alt.add_parser("al")
    a.add_argument("--calisma", required=True)
    a.add_argument("--hedef", required=True)
    a.add_argument("--hepsi", action="store_true", help="işaretlenmemiş kareleri de al")
    args = ap.parse_args()
    {"hazirla": hazirla, "al": al}[args.komut](args)


if __name__ == "__main__":
    main()
