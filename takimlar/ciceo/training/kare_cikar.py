"""Kendi çekim videolarımızdan etiketlenecek kareleri çıkarır.

Her video için:
  - Her `--aralik` saniyelik pencereden en net (Laplace varyansı en yüksek) kare seçilir.
  - Çok bulanık kareler atılır (`--netlik` altı).
  - Son tutulan kareye çok benzeyen kareler atılır (`--fark`: 48x48 gri küçük resimde ortalama
    mutlak fark, 0-255). Yerinde durulan anlar böylece tek kareye iner.
  - Yüzler OpenCV YuNet ile bulunup kare yazılmadan ÖNCE bulanıklaştırılır (şartname md. 8).
    YuNet arkası dönük ve çok yandan görünen başları kaçırabilir: etiketlerken yine bakılmalı.
    Model (~230 KB, opencv_zoo): face_detection_yunet_2023mar.onnx, `--yuz-modeli` ile verilir.

Çıktı (`--cikti`, varsayılan ~/cekimler/kareler):
  <video_adı>/<video_adı>_f<kare_no>.jpg   tam çözünürlük, JPEG kalite 95
  liste.csv                                video, kare no, zaman, netlik, bulanıklaştırılan yüz sayısı
  yuz_adaylari.txt                         yüz bulanıklaştırılan karelerin yolları (elle kontrol için)

Kullanım (opencv kurulu herhangi bir ortam):
  python training/kare_cikar.py ~/Videos/Camera/*.mp4
  python training/kare_cikar.py --aralik 1 video.mp4        # saniyede en çok 1 kare

Dikey çekilmiş telefon videoları döndürme bilgisine göre düzeltilir (kare dikey kaydedilir).

Ham videolar ve kareler depoya konmaz (gizlilik, şartname md. 8).
"""
import argparse
import csv
import os

import cv2
import numpy as np


def netlik(gri):
    return float(cv2.Laplacian(gri, cv2.CV_64F).var())


def kucuk(gri):
    # Dikey/yatay fark etmesin diye kare küçük resim (karşılaştırma yalnızca aynı videoda).
    return cv2.resize(gri, (48, 48), interpolation=cv2.INTER_AREA).astype(np.float32)


class YuzBulucu:
    """YuNet ile yüz bulur; bulunan bölgeyi (genişletilmiş) kalın blokla bulanıklaştırır."""

    def __init__(self, model, esik):
        self.model, self.esik, self.det, self.boyut = model, esik, None, None

    def __call__(self, kare):
        h, w = kare.shape[:2]
        o = 960 / max(h, w)
        boyut = (int(round(w * o)), int(round(h * o)))
        if self.det is None or self.boyut != boyut:
            self.det = cv2.FaceDetectorYN.create(self.model, "", boyut, self.esik)
            self.boyut = boyut
        _, sonuc = self.det.detect(cv2.resize(kare, boyut, interpolation=cv2.INTER_AREA))
        if sonuc is None:
            return 0
        for x, y, bw, bh in (r[:4] / o for r in sonuc):
            p = 0.4 * max(bw, bh)  # saç/çene de kapansın
            x1, y1 = max(0, int(x - p)), max(0, int(y - p))
            x2, y2 = min(w, int(x + bw + p)), min(h, int(y + bh + p))
            if x2 <= x1 or y2 <= y1:
                continue
            bolge = kare[y1:y2, x1:x2]
            kaba = cv2.resize(bolge, (max(1, (x2 - x1) // 16), max(1, (y2 - y1) // 16)), interpolation=cv2.INTER_AREA)
            kare[y1:y2, x1:x2] = cv2.GaussianBlur(cv2.resize(kaba, (x2 - x1, y2 - y1)), (0, 0), 5)
        return len(sonuc)


def video_isle(yol, args, yuz, yazici, yuz_listesi):
    ad = os.path.splitext(os.path.basename(yol))[0]
    hedef = os.path.join(args.cikti, ad)
    os.makedirs(hedef, exist_ok=True)
    cap = cv2.VideoCapture(yol)
    # Telefon videoları dikey çekilince kare yatay saklanıp döndürme bilgisi (ör. 90°) eklenir.
    # Bu OpenCV derlemesinde otomatik döndürme kapalı geliyor; açıkça iste.
    cap.set(cv2.CAP_PROP_ORIENTATION_AUTO, 1)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    pencere = max(1, int(round(fps * args.aralik)))
    adim = max(1, args.adim)  # pencere içinde her kareyi değil her `adim`. kareyi değerlendir

    son_kucuk = None
    aday = None  # (netlik, kare_no, kare)
    say = dict(okunan=0, pencere=0, bulanik=0, benzer=0, tutulan=0, yuz=0)
    kare_no = -1

    def pencereyi_kapat():
        nonlocal aday, son_kucuk
        if aday is None:
            return
        say["pencere"] += 1
        n, no, kare = aday
        aday = None
        if n < args.netlik:
            say["bulanik"] += 1
            return
        gri = cv2.cvtColor(kare, cv2.COLOR_BGR2GRAY)
        k = kucuk(gri)
        if son_kucuk is not None and float(np.abs(k - son_kucuk).mean()) < args.fark:
            say["benzer"] += 1
            return
        son_kucuk = k
        yuz_sayisi = yuz(kare)  # kareyi yerinde bulanıklaştırır
        dosya = os.path.join(hedef, f"{ad}_f{no:05d}.jpg")
        cv2.imwrite(dosya, kare, [cv2.IMWRITE_JPEG_QUALITY, 95])
        say["tutulan"] += 1
        if yuz_sayisi:
            say["yuz"] += 1
            yuz_listesi.append(dosya)
        yazici.writerow([ad, no, f"{no / fps:.2f}", f"{n:.1f}", yuz_sayisi, dosya])

    while True:
        ok = cap.grab()
        if not ok:
            break
        kare_no += 1
        say["okunan"] += 1
        if kare_no % pencere == 0:
            pencereyi_kapat()
        if kare_no % adim:
            continue
        ok, kare = cap.retrieve()
        if not ok:
            continue
        h, w = kare.shape[:2]
        o = 640 / max(h, w)  # uzun kenar 640: netlik eşiği yönden bağımsız aynı ölçekte
        kucuk_kare = cv2.resize(kare, (int(round(w * o)), int(round(h * o))), interpolation=cv2.INTER_AREA)
        gri = cv2.cvtColor(kucuk_kare, cv2.COLOR_BGR2GRAY)
        n = netlik(gri)
        if aday is None or n > aday[0]:
            aday = (n, kare_no, kare)
    pencereyi_kapat()
    cap.release()
    print(f"{ad}: {say['okunan']} kare, {say['pencere']} pencere -> tutulan {say['tutulan']} "
          f"(bulanık {say['bulanik']}, benzer {say['benzer']}, yüzü bulanıklaştırılan {say['yuz']})", flush=True)
    return say


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("videolar", nargs="+")
    ap.add_argument("--cikti", default=os.path.expanduser("~/cekimler/kareler"))
    ap.add_argument("--aralik", type=float, default=0.5, help="pencere uzunluğu (s); her pencereden en çok 1 kare")
    ap.add_argument("--adim", type=int, default=3, help="pencere içinde her kaçıncı kare değerlendirilsin")
    ap.add_argument("--netlik", type=float, default=30.0, help="bu Laplace varyansının altı bulanık sayılır")
    ap.add_argument("--fark", type=float, default=6.0, help="son tutulana ortalama fark bunun altıysa atılır")
    ap.add_argument("--yuz-modeli", default=os.path.expanduser("~/egitim/yardimci/face_detection_yunet_2023mar.onnx"))
    ap.add_argument("--yuz-esik", type=float, default=0.5, help="YuNet skor eşiği (düşük = daha çok bulanıklaştırır)")
    args = ap.parse_args()
    if not os.path.exists(args.yuz_modeli):
        ap.error(f"yüz modeli yok: {args.yuz_modeli} (opencv_zoo/models/face_detection_yunet)")

    os.makedirs(args.cikti, exist_ok=True)
    yuz = YuzBulucu(args.yuz_modeli, args.yuz_esik)
    yuz_listesi = []
    toplam = 0
    with open(os.path.join(args.cikti, "liste.csv"), "w", newline="", encoding="utf-8") as f:
        yazici = csv.writer(f)
        yazici.writerow(["video", "kare_no", "zaman_s", "netlik", "yuz_sayisi", "dosya"])
        for yol in sorted(args.videolar):
            toplam += video_isle(yol, args, yuz, yazici, yuz_listesi)["tutulan"]
    with open(os.path.join(args.cikti, "yuz_adaylari.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(yuz_listesi) + ("\n" if yuz_listesi else ""))
    print(f"toplam tutulan kare: {toplam}, yüzü bulanıklaştırılan: {len(yuz_listesi)} -> {args.cikti}")


if __name__ == "__main__":
    main()
