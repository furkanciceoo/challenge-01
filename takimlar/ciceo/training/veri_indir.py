"""Open Images V7 ve COCO 2017'den sınıflarımıza uyan görüntüleri indirip YOLO biçimine çevirir.

Geliştirme bilgisayarında, `ti-mmdet` conda ortamında çalışır (pandas, pycocotools, requests hazır):

    conda activate ti-mmdet
    python training/veri_indir.py --cikti ~/veri --sinir 20 --oi-bolum validation   # küçük deneme
    python training/veri_indir.py --cikti ~/veri --sinir 1500                       # asıl indirme

Çıktı (repo DIŞINDA tutulur):
    <cikti>/images/{train,val}/<ad>.jpg
    <cikti>/labels/{train,val}/<ad>.txt     YOLO: sinif_no x_merkez y_merkez genislik yukseklik (0-1)
    <cikti>/siniflar.txt                    test-seti/siniflar.txt ile aynı
    <cikti>/manifest.csv                    her görüntünün kaynağı, lisansı, yazarı ve bağlantısı
    <cikti>/_onbellek/                      indirilen etiket dosyaları (tekrar indirilmez)

Kurallar:
- Sınıf listesi tek kaynaktan, `test-seti/siniflar.txt`'den okunur; aşağıdaki eşleme sınıf adına göredir.
- Sınıf başına üst sınır (`--sinir`) her kaynak için ayrı uygulanır; bir görüntü içerdiği her sınıfa sayılır.
- Bizim sınıflardan "group-of" (toplu kutu), "depiction" (çizim/resim içinde) ya da "iscrowd" kutusu
  taşıyan görüntüler atlanır: bunlar tek tek nesne kutusu değildir.
- Open Images'ta döndürme bilgisi olan (Rotation != 0) görüntüler atlanır: kutular döndürülmüş hâle göredir.
- Kaynaklarda her nesne etiketli olmayabilir (ör. COCO'da kapı sınıfı yok); bu bilinen bir sınırlamadır.
"""
import argparse
import csv
import hashlib
import json
import os
import random
import sys
import time
import zipfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SINIF_DOSYASI = os.path.join(KOK, "test-seti", "siniflar.txt")

# Bizim sınıf -> Open Images (boxable) sınıf adları. Kontrol: oidv7-class-descriptions-boxable.csv
OI_ESLEME = {
    "door": ["Door"],
    "stairs": ["Stairs"],
    "window": ["Window"],
    "bookshelf": ["Bookcase"],
    "table": ["Table", "Desk", "Coffee table", "Kitchen & dining room table"],
    "chair": ["Chair"],
    "sofa": ["Couch", "Studio couch", "Sofa bed", "Loveseat"],
    "monitor": ["Computer monitor"],  # Television bilerek alınmadı (2026-12-04 kararı)
    "printer": ["Printer"],
    "trash_can": ["Waste container"],
    "notice_board": ["Whiteboard"],
    "painting": ["Picture frame"],
    "potted_plant": ["Houseplant", "Flowerpot"],
}

# Bizim sınıf -> COCO kategori adları ("tv" bilerek alınmadı)
COCO_ESLEME = {
    "table": ["dining table"],
    "chair": ["chair"],
    "sofa": ["couch"],
    "potted_plant": ["potted plant"],
}

OI_SINIF_URL = "https://storage.googleapis.com/openimages/v7/oidv7-class-descriptions-boxable.csv"
OI_KUTU_URL = {
    "train": "https://storage.googleapis.com/openimages/v6/oidv6-train-annotations-bbox.csv",
    "validation": "https://storage.googleapis.com/openimages/v5/validation-annotations-bbox.csv",
    "test": "https://storage.googleapis.com/openimages/v5/test-annotations-bbox.csv",
}
OI_BILGI_URL = {
    "train": "https://storage.googleapis.com/openimages/2018_04/train/train-images-boxable-with-rotation.csv",
    "validation": "https://storage.googleapis.com/openimages/2018_04/validation/validation-images-with-rotation.csv",
    "test": "https://storage.googleapis.com/openimages/2018_04/test/test-images-with-rotation.csv",
}
OI_GORUNTU_URL = "https://open-images-dataset.s3.amazonaws.com/{bolum}/{id}.jpg"

COCO_ETIKET_URL = "http://images.cocodataset.org/annotations/annotations_trainval2017.zip"
COCO_ETIKET_DOSYASI = "annotations/instances_train2017.json"

oturum = requests.Session()
oturum.headers["User-Agent"] = "veri-indirici/1.0"


def log(*a):
    print(time.strftime("[%H:%M:%S]"), *a, flush=True)


def siniflari_oku():
    with open(SINIF_DOSYASI, encoding="utf-8") as f:
        siniflar = [s.strip() for s in f if s.strip()]
    eksik = [s for s in siniflar if s not in OI_ESLEME and s not in COCO_ESLEME]
    if eksik:
        log("UYARI: şu sınıfların hiçbir kaynakta eşlemesi yok, veri gelmeyecek:", ", ".join(eksik))
    return siniflar


def dosya_indir(url, hedef):
    """Büyük dosyayı parça parça indirir; tamamı zaten varsa atlar."""
    if os.path.exists(hedef):
        return hedef
    os.makedirs(os.path.dirname(hedef), exist_ok=True)
    gecici = hedef + ".parca"
    with oturum.get(url, stream=True, timeout=60) as r:
        r.raise_for_status()
        toplam = int(r.headers.get("content-length", 0))
        inen, son = 0, 0.0
        with open(gecici, "wb") as f:
            for parca in r.iter_content(1 << 20):
                f.write(parca)
                inen += len(parca)
                if time.time() - son > 10:
                    son = time.time()
                    oran = f"{100 * inen / toplam:.0f}%" if toplam else f"{inen >> 20} MB"
                    log(f"  {os.path.basename(hedef)}: {oran}")
    os.replace(gecici, hedef)
    return hedef


def goruntu_indir(url, hedef, deneme=3):
    if os.path.exists(hedef) and os.path.getsize(hedef) > 0:
        return True
    for i in range(deneme):
        try:
            r = oturum.get(url, timeout=30)
            if r.status_code == 200 and r.content[:2] == b"\xff\xd8":  # JPEG imzası
                with open(hedef + ".parca", "wb") as f:
                    f.write(r.content)
                os.replace(hedef + ".parca", hedef)
                return True
            if r.status_code in (403, 404):
                return False
        except requests.RequestException:
            pass
        time.sleep(1 + i)
    return False


def sinirla(sinif_goruntuleri, sinir, tohum):
    """Her sınıftan en fazla `sinir` görüntü seçer; seçilenlerin birleşimini döndürür."""
    rnd = random.Random(tohum)
    secilen = set()
    for sinif in sorted(sinif_goruntuleri):
        ids = sorted(sinif_goruntuleri[sinif])
        rnd.shuffle(ids)
        secilen.update(ids[:sinir])
    return secilen


# --- Open Images --------------------------------------------------------------------
def open_images(args, siniflar, onbellek):
    import pandas as pd

    bolum = args.oi_bolum
    sinif_no = {s: i for i, s in enumerate(siniflar)}
    ad_kod = {}
    with open(dosya_indir(OI_SINIF_URL, os.path.join(onbellek, "oi_siniflar.csv")), encoding="utf-8") as f:
        for kod, ad in csv.reader(f):
            ad_kod[ad] = kod
    kod_bizim = {}
    for bizim, adlar in OI_ESLEME.items():
        if bizim not in sinif_no:
            continue
        for ad in adlar:
            if ad not in ad_kod:
                sys.exit(f"HATA: Open Images'ta '{ad}' sınıfı yok, OI_ESLEME'yi düzeltin")
            kod_bizim[ad_kod[ad]] = bizim

    log(f"Open Images ({bolum}): kutu etiketleri indiriliyor/okunuyor (train ~2.2 GB)")
    kutu_yol = dosya_indir(OI_KUTU_URL[bolum], os.path.join(onbellek, f"oi_{bolum}_kutular.csv"))
    parcalar = []
    for parca in pd.read_csv(kutu_yol, chunksize=2_000_000,
                             usecols=["ImageID", "LabelName", "XMin", "XMax", "YMin", "YMax",
                                      "IsGroupOf", "IsDepiction"]):
        parcalar.append(parca[parca.LabelName.isin(kod_bizim)])
    kutular = pd.concat(parcalar, ignore_index=True)
    kutular["sinif"] = kutular.LabelName.map(kod_bizim)

    log("Open Images: lisans/döndürme bilgisi indiriliyor/okunuyor (train ~640 MB)")
    bilgi_yol = dosya_indir(OI_BILGI_URL[bolum], os.path.join(onbellek, f"oi_{bolum}_bilgi.csv"))
    ilgili = set(kutular.ImageID.unique())
    bparcalar = []
    for parca in pd.read_csv(bilgi_yol, chunksize=1_000_000,
                             usecols=["ImageID", "OriginalURL", "OriginalLandingURL", "License",
                                      "Author", "Rotation"]):
        bparcalar.append(parca[parca.ImageID.isin(ilgili)])
    bilgi = pd.concat(bparcalar, ignore_index=True).set_index("ImageID")

    kotu = set(kutular.loc[(kutular.IsGroupOf == 1) | (kutular.IsDepiction == 1), "ImageID"])
    donuk = set(bilgi.index[bilgi.Rotation.fillna(0) != 0])
    bilgisiz = ilgili - set(bilgi.index)
    uygun = ilgili - kotu - donuk - bilgisiz
    log(f"Open Images: {len(ilgili)} aday görüntü; atılan: group-of/depiction {len(kotu)}, "
        f"döndürülmüş {len(donuk - kotu)}, bilgisi yok {len(bilgisiz)}")

    kutular = kutular[kutular.ImageID.isin(uygun)]
    sinif_goruntuleri = defaultdict(set)
    for gid, sinif in zip(kutular.ImageID, kutular.sinif):
        sinif_goruntuleri[sinif].add(gid)
    secilen = sinirla(sinif_goruntuleri, args.sinir, args.tohum)

    kayitlar = []
    for gid, grup in kutular[kutular.ImageID.isin(secilen)].groupby("ImageID"):
        satirlar = []
        for r in grup.itertuples():
            satirlar.append((sinif_no[r.sinif], (r.XMin + r.XMax) / 2, (r.YMin + r.YMax) / 2,
                             r.XMax - r.XMin, r.YMax - r.YMin))
        b = bilgi.loc[gid]
        kayitlar.append({
            "ad": f"oi_{gid.lower()}", "kaynak": "openimages", "kaynak_id": gid,
            "url": OI_GORUNTU_URL.format(bolum=bolum, id=gid), "etiketler": satirlar,
            "lisans": b.License, "yazar": b.Author, "sayfa": b.OriginalLandingURL,
        })
    return kayitlar


# --- COCO ---------------------------------------------------------------------------
def coco(args, siniflar, onbellek):
    sinif_no = {s: i for i, s in enumerate(siniflar)}
    zip_yol = dosya_indir(COCO_ETIKET_URL, os.path.join(onbellek, "coco_annotations_trainval2017.zip"))
    json_yol = os.path.join(onbellek, COCO_ETIKET_DOSYASI)
    if not os.path.exists(json_yol):
        log("COCO: etiket arşivi açılıyor")
        with zipfile.ZipFile(zip_yol) as z:
            z.extract(COCO_ETIKET_DOSYASI, onbellek)
    log("COCO: etiketler okunuyor (~450 MB JSON)")
    with open(json_yol, encoding="utf-8") as f:
        veri = json.load(f)

    kat_bizim = {}
    for k in veri["categories"]:
        for bizim, adlar in COCO_ESLEME.items():
            if bizim in sinif_no and k["name"] in adlar:
                kat_bizim[k["id"]] = bizim
    lisanslar = {l["id"]: l["name"] for l in veri["licenses"]}
    goruntuler = {g["id"]: g for g in veri["images"]}

    kutular = defaultdict(list)
    kalabalik = set()
    for a in veri["annotations"]:
        bizim = kat_bizim.get(a["category_id"])
        if bizim is None:
            continue
        if a.get("iscrowd"):
            kalabalik.add(a["image_id"])
        else:
            kutular[a["image_id"]].append((bizim, a["bbox"]))
    del veri
    uygun = set(kutular) - kalabalik
    log(f"COCO: {len(set(kutular) | kalabalik)} aday görüntü; atılan iscrowd: {len(kalabalik)}")

    sinif_goruntuleri = defaultdict(set)
    for gid in uygun:
        for bizim, _ in kutular[gid]:
            sinif_goruntuleri[bizim].add(gid)
    secilen = sinirla(sinif_goruntuleri, args.sinir, args.tohum)

    kayitlar = []
    for gid in sorted(secilen):
        g = goruntuler[gid]
        gw, gh = g["width"], g["height"]
        satirlar = []
        for bizim, (x, y, w, h) in kutular[gid]:
            satirlar.append((sinif_no[bizim], (x + w / 2) / gw, (y + h / 2) / gh, w / gw, h / gh))
        kayitlar.append({
            "ad": f"coco_{gid:012d}", "kaynak": "coco", "kaynak_id": str(gid), "url": g["coco_url"],
            "etiketler": satirlar, "lisans": lisanslar.get(g["license"], ""), "yazar": "",
            "sayfa": g.get("flickr_url", ""),
        })
    return kayitlar


# --- Yazma --------------------------------------------------------------------------
def bolum_sec(ad, val_orani):
    """Dosya adına göre kararlı train/val ayrımı (yeniden çalıştırınca değişmez)."""
    h = int(hashlib.md5(ad.encode()).hexdigest()[:8], 16) / 0xFFFFFFFF
    return "val" if h < val_orani else "train"


def kirp(v):
    return min(1.0, max(0.0, float(v)))


def yaz(kayitlar, args, siniflar):
    for b in ("train", "val"):
        os.makedirs(os.path.join(args.cikti, "images", b), exist_ok=True)
        os.makedirs(os.path.join(args.cikti, "labels", b), exist_ok=True)
    for k in kayitlar:
        k["bolum"] = bolum_sec(k["ad"], args.val_orani)

    log(f"{len(kayitlar)} görüntü indiriliyor ({args.is_parcacigi} paralel)")
    basarili = []
    with ThreadPoolExecutor(args.is_parcacigi) as havuz:
        isler = {havuz.submit(goruntu_indir, k["url"],
                              os.path.join(args.cikti, "images", k["bolum"], k["ad"] + ".jpg")): k
                 for k in kayitlar}
        for i, is_ in enumerate(as_completed(isler), 1):
            if is_.result():
                basarili.append(isler[is_])
            if i % 500 == 0 or i == len(isler):
                log(f"  {i}/{len(isler)} (başarısız: {i - len(basarili)})")

    sayac = defaultdict(int)
    for k in basarili:
        with open(os.path.join(args.cikti, "labels", k["bolum"], k["ad"] + ".txt"), "w") as f:
            for no, x, y, w, h in k["etiketler"]:
                w, h = kirp(w), kirp(h)
                if w <= 0 or h <= 0:
                    continue
                f.write(f"{no} {kirp(x):.6f} {kirp(y):.6f} {w:.6f} {h:.6f}\n")
                sayac[no] += 1

    with open(os.path.join(args.cikti, "siniflar.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(siniflar) + "\n")
    manifest = os.path.join(args.cikti, "manifest.csv")
    mevcut = {}
    if os.path.exists(manifest):  # önceki çalıştırmalardan gelen satırları koru
        with open(manifest, encoding="utf-8", newline="") as f:
            mevcut = {r["dosya"]: r for r in csv.DictReader(f)}
    for k in basarili:
        mevcut[k["ad"]] = {
            "dosya": k["ad"], "bolum": k["bolum"], "kaynak": k["kaynak"], "kaynak_id": k["kaynak_id"],
            "lisans": k["lisans"], "yazar": k["yazar"], "sayfa": k["sayfa"], "url": k["url"],
            "siniflar": " ".join(sorted({siniflar[e[0]] for e in k["etiketler"]})),
        }
    with open(manifest, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(next(iter(mevcut.values())).keys()))
        w.writeheader()
        w.writerows(mevcut.values())

    log("Bu çalıştırmada yazılan kutu sayıları:")
    for i, s in enumerate(siniflar):
        log(f"  {i:2d} {s:<14} {sayac[i]}")
    log(f"Bitti: {len(basarili)} görüntü, {len(kayitlar) - len(basarili)} başarısız. Çıktı: {args.cikti}")


def main():
    ap = argparse.ArgumentParser(description="Open Images + COCO -> YOLO")
    ap.add_argument("--cikti", default="~/veri")
    ap.add_argument("--kaynak", nargs="+", default=["openimages", "coco"], choices=["openimages", "coco"])
    ap.add_argument("--sinir", type=int, default=1500, help="kaynak başına, sınıf başına en fazla görüntü")
    ap.add_argument("--oi-bolum", default="train", choices=["train", "validation", "test"])
    ap.add_argument("--val-orani", type=float, default=0.1)
    ap.add_argument("--is-parcacigi", type=int, default=16)
    ap.add_argument("--tohum", type=int, default=0)
    args = ap.parse_args()
    args.cikti = os.path.abspath(os.path.expanduser(args.cikti))
    onbellek = os.path.join(args.cikti, "_onbellek")
    os.makedirs(onbellek, exist_ok=True)

    siniflar = siniflari_oku()
    log(f"{len(siniflar)} sınıf: {', '.join(siniflar)}")
    kayitlar = []
    if "openimages" in args.kaynak:
        kayitlar += open_images(args, siniflar, onbellek)
    if "coco" in args.kaynak:
        kayitlar += coco(args, siniflar, onbellek)
    yaz(kayitlar, args, siniflar)


if __name__ == "__main__":
    main()
