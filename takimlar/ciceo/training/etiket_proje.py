"""Label Studio'da etiketleme projesini kurar ve ön etiketli görevleri içe aktarır; bitince etiketleri
YOLO biçiminde dışa aktarır. Yalnızca standart kütüphane kullanır (urllib).

Alt komutlar:
  kur     projeyi (13 sınıf + "yuz") oluşturur, gorevler.json'u ön etiketlerle yükler
  aktar   elle düzeltilmiş (en az bir anotasyonu olan) kareleri dışa aktarır:
            <hedef>/images/<kare>.jpg   "yuz" kutuları bulanıklaştırılmış kopya
            <hedef>/labels/<kare>.txt   YOLO (sınıf xc yc w h); "yuz" kutuları etikete girmez
            <hedef>/ozet.txt            sınıf başına kutu sayısı

Kullanım (training/etiket_sunucu.sh sunucuları açtıktan sonra):
  python training/etiket_proje.py kur   --gorevler ~/cekimler/etiket/gorevler.json
  python training/etiket_proje.py aktar --hedef ~/cekimler/veri     # opencv gerekir (tidl ortamı)
  Başka bir parti için ayrı proje: her iki komuta --proje kutuphane_v3

Bağlantı: LS_URL (http://localhost:8080) ve LS_TOKEN (etiket_sunucu.sh.ın yazdığı ~/egitim/yardimci/ls_token).
"""
import argparse
import json
import os
import sys
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from degerlendir import SINIFLAR  # noqa: E402

PROJE_ADI = "kutuphane"
YUZ = "yuz"
# Okunaklı, birbirinden ayrışan renkler (sıra = SINIFLAR)
RENKLER = ["#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4", "#42d4f4", "#f032e6",
           "#bfef45", "#fabed4", "#469990", "#9a6324", "#800000", "#808000"]


def etiket_ayari():
    satirlar = [f'    <Label value="{ad}" background="{RENKLER[i % len(RENKLER)]}"/>' for i, ad in enumerate(SINIFLAR)]
    satirlar.append(f'    <Label value="{YUZ}" background="#000000"/>')
    return ("<View>\n"
            '  <Image name="resim" value="$image" zoom="true" zoomControl="true" brightnessControl="true"/>\n'
            '  <RectangleLabels name="kutu" toName="resim" strokeWidth="2">\n'
            + "\n".join(satirlar) + "\n"
            "  </RectangleLabels>\n"
            "</View>\n")


class LS:
    def __init__(self):
        self.url = os.environ.get("LS_URL", "http://localhost:8080").rstrip("/")
        token = os.environ.get("LS_TOKEN")
        if not token:
            yol = os.path.expanduser("~/egitim/yardimci/ls_token")
            if os.path.exists(yol):
                token = open(yol, encoding="utf-8").read().strip()
        if not token:
            sys.exit("LS_TOKEN yok (etiket_sunucu.sh ~/egitim/yardimci/ls_token yazar)")
        self.token = token

    def istek(self, yol, veri=None, yontem=None):
        govde = json.dumps(veri).encode() if veri is not None else None
        req = urllib.request.Request(self.url + yol, data=govde, method=yontem or ("POST" if govde else "GET"))
        req.add_header("Authorization", f"Token {self.token}")
        if govde is not None:
            req.add_header("Content-Type", "application/json")
        with urllib.request.urlopen(req, timeout=600) as r:
            ham = r.read()
        return json.loads(ham) if ham else None

    def proje(self, ad=PROJE_ADI):
        sonuc = self.istek("/api/projects?page_size=1000")
        for p in sonuc.get("results", sonuc) if isinstance(sonuc, dict) else sonuc:
            if p["title"] == ad:
                return p
        return None


def kur(args):
    ls = LS()
    p = ls.proje(args.proje)
    if p:
        print(f"proje zaten var (id {p['id']}, {p.get('task_number', '?')} görev); yeniden yüklemiyorum")
        return
    p = ls.istek("/api/projects", {
        "title": args.proje,
        "description": "Kütüphane kareleri: ön etiketleri düzelt; gözden kaçan yüze 'yuz' kutusu çiz.",
        "label_config": etiket_ayari(),
        "show_collab_predictions": True,  # ön etiketler anotasyon taslağı olarak açılsın
    })
    gorevler = json.load(open(os.path.expanduser(args.gorevler), encoding="utf-8"))
    for i in range(0, len(gorevler), 200):
        ls.istek(f"/api/projects/{p['id']}/import", gorevler[i:i + 200])
    print(f"proje {p['id']} kuruldu, {len(gorevler)} görev yüklendi -> {ls.url}/projects/{p['id']}")


def aktar(args):
    import cv2
    import numpy as np

    ls = LS()
    p = ls.proje(args.proje)
    if not p:
        sys.exit("proje yok; önce 'kur'")
    gorevler = ls.istek(f"/api/projects/{p['id']}/export?exportType=JSON&download_all_tasks=false")
    kok = os.path.expanduser(args.kok)
    hedef = os.path.expanduser(args.hedef)
    os.makedirs(os.path.join(hedef, "images"), exist_ok=True)
    os.makedirs(os.path.join(hedef, "labels"), exist_ok=True)
    say, kare_say, yuz_say, atlanan = np.zeros(len(SINIFLAR), int), 0, 0, 0
    for g in gorevler:
        anotlar = [a for a in g.get("annotations", []) if not a.get("was_cancelled")]
        if not anotlar:
            continue
        anot = max(anotlar, key=lambda a: a.get("updated_at") or "")  # en son düzeltilen
        url = g["data"]["image"]
        goreli = urllib.parse.unquote(urllib.parse.urlparse(url).path).lstrip("/")
        kaynak = os.path.join(kok, goreli)
        img = cv2.imread(kaynak)
        if img is None:
            print(f"UYARI: okunamadı {kaynak}")
            atlanan += 1
            continue
        h, w = img.shape[:2]
        satirlar = []
        for r in anot["result"]:
            if r.get("type") != "rectanglelabels":
                continue
            v = r["value"]
            ad = v["rectanglelabels"][0]
            x1, y1 = v["x"] / 100 * w, v["y"] / 100 * h
            x2, y2 = x1 + v["width"] / 100 * w, y1 + v["height"] / 100 * h
            x1, x2 = np.clip([x1, x2], 0, w)
            y1, y2 = np.clip([y1, y2], 0, h)
            if x2 - x1 < 2 or y2 - y1 < 2:
                continue
            if ad == YUZ:
                a, b, c, d = int(x1), int(y1), int(np.ceil(x2)), int(np.ceil(y2))
                bolge = img[b:d, a:c]
                kaba = cv2.resize(bolge, (max(1, (c - a) // 16), max(1, (d - b) // 16)), interpolation=cv2.INTER_AREA)
                img[b:d, a:c] = cv2.GaussianBlur(cv2.resize(kaba, (c - a, d - b)), (0, 0), 5)
                yuz_say += 1
                continue
            sinif = SINIFLAR.index(ad)
            say[sinif] += 1
            satirlar.append(f"{sinif} {(x1 + x2) / 2 / w:.6f} {(y1 + y2) / 2 / h:.6f} {(x2 - x1) / w:.6f} {(y2 - y1) / h:.6f}")
        ad = os.path.splitext(os.path.basename(kaynak))[0]
        cv2.imwrite(os.path.join(hedef, "images", ad + ".jpg"), img, [cv2.IMWRITE_JPEG_QUALITY, 95])
        with open(os.path.join(hedef, "labels", ad + ".txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(satirlar) + ("\n" if satirlar else ""))
        kare_say += 1
    ozet = [f"etiketli kare: {kare_say} (okunamayan {atlanan}), bulanıklaştırılan yüz kutusu: {yuz_say}"]
    ozet += [f"  {ad:14s} {n}" for ad, n in zip(SINIFLAR, say)]
    open(os.path.join(hedef, "ozet.txt"), "w", encoding="utf-8").write("\n".join(ozet) + "\n")
    print("\n".join(ozet) + f"\n-> {hedef}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    alt = ap.add_subparsers(dest="komut", required=True)
    k = alt.add_parser("kur")
    k.add_argument("--gorevler", default="~/cekimler/etiket/gorevler.json")
    k.add_argument("--proje", default=PROJE_ADI, help="Label Studio proje adı")
    a = alt.add_parser("aktar")
    a.add_argument("--hedef", default="~/cekimler/veri")
    a.add_argument("--proje", default=PROJE_ADI, help="Label Studio proje adı")
    a.add_argument("--kok", default="~/cekimler", help="görüntü URL yollarının göreli olduğu yerel kök")
    args = ap.parse_args()
    {"kur": kur, "aktar": aktar}[args.komut](args)


if __name__ == "__main__":
    main()
