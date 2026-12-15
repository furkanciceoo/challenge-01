"""Hazır veriyi (~/veri) kendi kütüphane karelerimizle (etiket_proje.py aktar çıktısı) birleştirir.

Kütüphane kareleri video bazında ayrılır: --val-videolar'daki videoların kareleri doğrulamaya,
diğerleri eğitime gider (aynı videonun komşu kareleri iki tarafa düşmesin). Eğitimde kütüphane
kareleri --tekrar kez çoğaltılır; yoksa ~20 bin hazır görüntünün içinde etkisi kaybolur.
Dosyalar kopyalanmaz, sembolik bağ kurulur.

Çıktı (--hedef, varsayılan ~/veri_v2):
  images/{train,val}/, labels/{train,val}/, siniflar.txt   (coco_json_yap.py girdisi)
  kutuphane_val/{goruntuler,etiketler}/, siniflar.txt       yalnızca kütüphane doğrulaması, test seti
                                                            biçiminde (src/degerlendir.py ile ölçülür)
Sonra (ti-mmdet ortamı):  python training/coco_json_yap.py --veri ~/veri_v2

Kullanım:
  python training/veri_birlestir.py --kendi ~/cekimler/veri
  python training/veri_birlestir.py --val-videolar VID_20261208_212207 VID_20261211_154333 --tekrar 4
"""
import argparse
import glob
import os
import shutil
from collections import Counter


def bagla(kaynak, hedef):
    if os.path.lexists(hedef):
        os.remove(hedef)
    os.symlink(os.path.abspath(kaynak), hedef)


def video_adi(kare_adi):
    """Ayırma grubu. Video karesi: VID_20261208_212207_f00123 -> VID_20261208_212207.
    Fotoğraf: img_20261214_203612345 -> img_20261214_2036 (aynı dakikada çekilenler aynı sahne)."""
    if "_f" in kare_adi:
        return kare_adi.rsplit("_f", 1)[0]
    p = kare_adi.split("_")
    if len(p) >= 3 and p[1].isdigit() and len(p[2]) >= 4:
        return f"{p[0]}_{p[1]}_{p[2][:4]}"
    return kare_adi


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--taban", default="~/veri")
    ap.add_argument("--kendi", default="~/cekimler/veri", help="etiket_proje.py aktar çıktısı (images/, labels/)")
    ap.add_argument("--hedef", default="~/veri_v2")
    ap.add_argument("--val-videolar", nargs="*", default=["VID_20261208_212207", "VID_20261211_154333"],
                    help="doğrulamaya ayrılacak gruplar: video adı ya da fotoğrafta img_YYYYMMDD_HHMM (dakika)")
    ap.add_argument("--tekrar", type=int, default=3, help="kütüphane eğitim karelerinin çoğaltma sayısı")
    args = ap.parse_args()
    taban, kendi, hedef = (os.path.expanduser(p) for p in (args.taban, args.kendi, args.hedef))

    if os.path.exists(hedef):
        for alt in ("images", "labels", "kutuphane_val", "annotations"):
            shutil.rmtree(os.path.join(hedef, alt), ignore_errors=True)
    for b in ("train", "val"):
        os.makedirs(os.path.join(hedef, "images", b), exist_ok=True)
        os.makedirs(os.path.join(hedef, "labels", b), exist_ok=True)
    kv = os.path.join(hedef, "kutuphane_val")
    os.makedirs(os.path.join(kv, "goruntuler"))
    os.makedirs(os.path.join(kv, "etiketler"))
    shutil.copy(os.path.join(taban, "siniflar.txt"), os.path.join(hedef, "siniflar.txt"))
    shutil.copy(os.path.join(taban, "siniflar.txt"), os.path.join(kv, "siniflar.txt"))

    say = Counter()
    for b in ("train", "val"):
        for yol in glob.glob(os.path.join(taban, "images", b, "*.jpg")):
            ad = os.path.splitext(os.path.basename(yol))[0]
            bagla(yol, os.path.join(hedef, "images", b, ad + ".jpg"))
            etiket = os.path.join(taban, "labels", b, ad + ".txt")
            if os.path.exists(etiket):
                bagla(etiket, os.path.join(hedef, "labels", b, ad + ".txt"))
            say[f"taban_{b}"] += 1

    kareler = sorted(glob.glob(os.path.join(kendi, "images", "*.jpg")))
    if not kareler:
        print(f"UYARI: kendi veri yok ({kendi}); yalnızca taban veri bağlandı")
    val_set = set(args.val_videolar)
    sinif_say = {"train": Counter(), "val": Counter()}
    for yol in kareler:
        ad = os.path.splitext(os.path.basename(yol))[0]
        etiket = os.path.join(kendi, "labels", ad + ".txt")
        satirlar = open(etiket, encoding="utf-8").read().split("\n") if os.path.exists(etiket) else []
        bolum = "val" if video_adi(ad) in val_set else "train"
        for s in satirlar:
            if s.strip():
                sinif_say[bolum][int(s.split()[0])] += 1
        if bolum == "val":
            bagla(yol, os.path.join(hedef, "images", "val", "kut_" + ad + ".jpg"))
            bagla(etiket, os.path.join(hedef, "labels", "val", "kut_" + ad + ".txt"))
            bagla(yol, os.path.join(kv, "goruntuler", ad.lower() + ".jpg"))
            bagla(etiket, os.path.join(kv, "etiketler", ad.lower() + ".txt"))
            say["kutuphane_val"] += 1
        else:
            for i in range(args.tekrar):
                bagla(yol, os.path.join(hedef, "images", "train", f"kut{i}_{ad}.jpg"))
                bagla(etiket, os.path.join(hedef, "labels", "train", f"kut{i}_{ad}.txt"))
            say["kutuphane_train"] += 1

    siniflar = [s.strip() for s in open(os.path.join(taban, "siniflar.txt"), encoding="utf-8") if s.strip()]
    print(f"taban: train {say['taban_train']}, val {say['taban_val']}")
    print(f"kütüphane: train {say['kutuphane_train']} kare (x{args.tekrar}), val {say['kutuphane_val']} kare "
          f"(videolar: {', '.join(sorted(val_set))})")
    print(f"{'sınıf':14s} {'kut_train':>9s} {'kut_val':>8s}")
    for i, ad in enumerate(siniflar):
        print(f"{ad:14s} {sinif_say['train'][i]:9d} {sinif_say['val'][i]:8d}")
    print(f"-> {hedef}\nSonra: python training/coco_json_yap.py --veri {args.hedef}")


if __name__ == "__main__":
    main()
