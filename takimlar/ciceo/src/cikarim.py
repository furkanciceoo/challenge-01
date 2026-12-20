"""Canlı nesne tespiti: USB kameradan (ya da video dosyasından) kare alır, modeli çalıştırır, kutuları çizer.

Kartta (root, Edge AI ortamı; TIDL /dev/mem ister):
  sudo bash -c "source /opt/t3-edgeai-env && python3 src/cikarim.py --kaynak 0"
  sudo bash -c "source /opt/t3-edgeai-env && python3 src/cikarim.py --kaynak rota.mp4 --kaydet cikti.mp4"
PC'de (CPU, bilgi amaçlı):
  python src/cikarim.py --kaynak ~/Videos/Camera/VID_x.mp4 --model ~/egitim/aktarim/nano_v1/yolox_nano_lite_ciceo.onnx

--kaynak: kamera numarası (0), aygıt (/dev/video2) ya da video dosyası. Ekran yoksa (SSH) pencere
açılmaz; --kaydet ile çizimli video, --jsonl ile kare başına tespitler yazılır (2-4. aşamalar için).
--yayin 8080: çizimli kareler kartın kendi HTTP sunucusundan MJPEG olarak yayınlanır; kart USB ile PC'ye
bağlıyken PC tarayıcısında http://192.168.7.2:8080 açılır. Çıkarım yine tamamen kartta yapılır; PC
yalnızca görüntüyü gösterir. Yayın USB üzerindeki yerel bağlantıdır, internet gerekmez.
Sonunda süre özeti basılır: kare alma, model, uçtan uca (alma + ön işleme + model + çizim) FPS.
"""
import argparse
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tespit import SINIFLAR, Tespitci  # noqa: E402

RENKLER = [(75, 25, 230), (75, 180, 60), (216, 99, 67), (49, 130, 245), (180, 30, 145), (244, 212, 66),
           (230, 50, 240), (69, 239, 191), (212, 190, 250), (153, 153, 70), (36, 99, 154), (0, 0, 128),
           (0, 128, 128)]


def kaynagi_ac(kaynak, genislik, yukseklik, fps):
    if kaynak.isdigit() or kaynak.startswith("/dev/video"):
        aygit = int(kaynak) if kaynak.isdigit() else kaynak
        cap = cv2.VideoCapture(aygit, cv2.CAP_V4L2)
        # USB kameralar 1080p/720p'de çoğunlukla yalnızca MJPG ile tam hız verir.
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, genislik)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, yukseklik)
        cap.set(cv2.CAP_PROP_FPS, fps)
        # Tek arabellekte sürücü kareyi doldururken okunamıyor ve her ikinci kare kaçıyor (30 -> 15 FPS).
        # KameraOkuyucu arabelleği sürekli boşalttığı için birkaç arabellek gecikme biriktirmez.
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 3)
        canli = True
    else:
        yol = os.path.expanduser(kaynak)
        if not os.path.exists(yol):
            sys.exit(f"HATA: video yok: {yol}")
        cap = cv2.VideoCapture(yol)
        if hasattr(cv2, "CAP_PROP_ORIENTATION_AUTO"):
            cap.set(cv2.CAP_PROP_ORIENTATION_AUTO, 1)  # telefonla dikey çekilen videolar
        canli = False
    if not cap.isOpened():
        sys.exit(f"HATA: kaynak açılamadı: {kaynak}")
    return cap, canli


class KameraOkuyucu:
    """Kameradan arka planda sürekli kare okur (MJPG çözme CPU'da ~35 ms); ana döngü model çalışırken
    bir sonraki kare hazırlanır. oku() hep en yeni kareyi verir, aynı kareyi iki kez vermez."""

    def __init__(self, cap):
        self.cap, self.kare, self.no, self.bitti = cap, None, 0, False
        self.kosul = threading.Condition()
        threading.Thread(target=self._dongu, daemon=True).start()

    def _dongu(self):
        while not self.bitti:
            ok, kare = self.cap.read()
            if not ok:
                time.sleep(0.01)
                continue
            with self.kosul:
                self.kare, self.no = kare, self.no + 1
                self.kosul.notify_all()

    def oku(self, son_no, zaman_asimi=2.0):
        with self.kosul:
            self.kosul.wait_for(lambda: self.no != son_no, timeout=zaman_asimi)
            if self.no == son_no:
                return False, None, son_no
            return True, self.kare, self.no

    def kapat(self):
        self.bitti = True


def ciz(img, tespitler, fps_metni):
    kalin = max(2, img.shape[1] // 640)
    yazi = max(0.5, img.shape[1] / 1600)
    for c, s, (x1, y1, x2, y2) in tespitler:
        renk = RENKLER[c % len(RENKLER)]
        p1, p2 = (int(x1), int(y1)), (int(x2), int(y2))
        cv2.rectangle(img, p1, p2, renk, kalin)
        metin = f"{SINIFLAR[c]} {s:.2f}"
        (tw, th), _ = cv2.getTextSize(metin, cv2.FONT_HERSHEY_SIMPLEX, yazi, kalin)
        y = max(th + 4, p1[1])
        cv2.rectangle(img, (p1[0], y - th - 4), (p1[0] + tw + 4, y), renk, -1)
        cv2.putText(img, metin, (p1[0] + 2, y - 3), cv2.FONT_HERSHEY_SIMPLEX, yazi, (255, 255, 255), kalin)
    cv2.putText(img, fps_metni, (10, int(30 * yazi * 2)), cv2.FONT_HERSHEY_SIMPLEX, yazi * 1.2, (0, 255, 255), kalin)
    return img


class Yayin:
    """Son çizimli kareyi MJPEG olarak yayınlar (yalnızca standart kütüphane; kartta ek paket gerekmez)."""

    SAYFA = (b"<!doctype html><html><head><meta charset='utf-8'><title>ciceo - canli tespit</title></head>"
             b"<body style='margin:0;background:#000'><img src='/akis' style='width:100vw;height:100vh;"
             b"object-fit:contain'></body></html>")

    def __init__(self, port, kalite=80):
        self.kalite, self.jpeg, self.no = kalite, None, 0
        self.kosul = threading.Condition()
        # JPEG sıkıştırma (~27 ms) ana döngüyü bekletmesin: ayrı iş parçacığında, hep en son kare.
        self.ham, self.ham_no, self.ham_kosul = None, 0, threading.Condition()
        threading.Thread(target=self._sikistir, daemon=True).start()
        yayin = self

        class Isleyici(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                if self.path != "/akis":
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.end_headers()
                    self.wfile.write(Yayin.SAYFA)
                    return
                self.send_response(200)
                self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=kare")
                self.send_header("Cache-Control", "no-cache")
                self.end_headers()
                son = -1
                try:
                    while True:
                        with yayin.kosul:
                            yayin.kosul.wait_for(lambda: yayin.no != son, timeout=5)
                            jpeg, son = yayin.jpeg, yayin.no
                        if jpeg is None:
                            continue
                        self.wfile.write(b"--kare\r\nContent-Type: image/jpeg\r\nContent-Length: "
                                         + str(len(jpeg)).encode() + b"\r\n\r\n" + jpeg + b"\r\n")
                except (BrokenPipeError, ConnectionResetError):
                    pass  # tarayıcı kapandı

        self.sunucu = ThreadingHTTPServer(("0.0.0.0", port), Isleyici)
        self.sunucu.daemon_threads = True
        threading.Thread(target=self.sunucu.serve_forever, daemon=True).start()

    def gonder(self, kare):
        with self.ham_kosul:
            self.ham, self.ham_no = kare, self.ham_no + 1
            self.ham_kosul.notify_all()

    def _sikistir(self):
        son = 0
        while True:
            with self.ham_kosul:
                self.ham_kosul.wait_for(lambda: self.ham_no != son)
                kare, son = self.ham, self.ham_no
            ok, buf = cv2.imencode(".jpg", kare, [cv2.IMWRITE_JPEG_QUALITY, self.kalite])
            if ok:
                with self.kosul:
                    self.jpeg, self.no = buf.tobytes(), self.no + 1
                    self.kosul.notify_all()

    def kapat(self):
        self.sunucu.shutdown()


def ozet(ad, dizi):
    if not dizi:
        return f"{ad}: -"
    a = np.asarray(dizi)
    return f"{ad}: ort {a.mean():.1f} ms, medyan {np.median(a):.1f} ms, p95 {np.percentile(a, 95):.1f} ms"


def main():
    takim = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kaynak", default="0", help="kamera no, /dev/videoN ya da video dosyası")
    ap.add_argument("--model", default=os.path.join(takim, "model", "model.onnx"))
    ap.add_argument("--artifacts", default=os.path.join(takim, "model", "artifacts"))
    ap.add_argument("--saglayici", default="otomatik", choices=["otomatik", "tidl", "cpu"])
    ap.add_argument("--esik", type=float, default=0.35, help="gösterilecek en düşük skor")
    ap.add_argument("--genislik", type=int, default=1280)
    ap.add_argument("--yukseklik", type=int, default=720)
    ap.add_argument("--kamera-fps", type=int, default=30)
    ap.add_argument("--goster", choices=["otomatik", "evet", "hayir"], default="otomatik",
                    help="pencere (otomatik: DISPLAY varsa)")
    ap.add_argument("--kaydet", help="çizimli çıktı videosu (.mp4)")
    ap.add_argument("--jsonl", help="kare başına tespitleri bu dosyaya yaz")
    ap.add_argument("--en-cok", type=int, default=0, help="bu kadar kareden sonra dur (0 = sonuna kadar)")
    ap.add_argument("--yayin", type=int, metavar="PORT",
                    help="çizimli kareleri bu porttan MJPEG yayınla (PC tarayıcısında http://<kart>:PORT)")
    args = ap.parse_args()

    tespitci = Tespitci(args.model, args.artifacts, esik=args.esik, saglayici=args.saglayici)
    print(f"model: {args.model}  sağlayıcılar: {tespitci.saglayicilar}", flush=True)
    cap, canli = kaynagi_ac(args.kaynak, args.genislik, args.yukseklik, args.kamera_fps)
    goster = args.goster == "evet" or (args.goster == "otomatik" and bool(os.environ.get("DISPLAY")))
    yazici = None
    yayin = Yayin(args.yayin) if args.yayin else None
    if yayin:
        print(f"yayın: http://<kart-adresi>:{args.yayin}  (USB ile bağlı PC'den: http://192.168.7.2:{args.yayin})",
              flush=True)
    jsonl = open(args.jsonl, "w", encoding="utf-8") if args.jsonl else None
    okuyucu = KameraOkuyucu(cap) if canli else None  # canlı kamerada kare alma modelle paralel
    okunan_no = 0

    alma_ms, model_ms, toplam_ms = [], [], []
    sayac = {c: 0 for c in range(len(SINIFLAR))}
    kare_no, baslangic = 0, time.perf_counter()
    kayan_fps = 0.0
    try:
        while True:
            t0 = time.perf_counter()
            if okuyucu:
                ok, kare, okunan_no = okuyucu.oku(okunan_no)  # yeni kare gelene kadar bekler
            else:
                ok, kare = cap.read()
            t1 = time.perf_counter()
            if not ok:
                if canli:
                    print("UYARI: kameradan kare alınamadı", flush=True)
                    continue
                break
            tespitler = tespitci.tespit_et(kare)
            for c, _, _ in tespitler:
                sayac[c] += 1
            if goster or args.kaydet or yayin:
                ciz(kare, tespitler, f"{kayan_fps:.1f} FPS  model {tespitci.son_model_ms:.0f} ms")
            if yayin:
                yayin.gonder(kare)
            if args.kaydet:
                if yazici is None:
                    h, w = kare.shape[:2]
                    kfps = cap.get(cv2.CAP_PROP_FPS) or 30.0
                    yazici = cv2.VideoWriter(args.kaydet, cv2.VideoWriter_fourcc(*"mp4v"), kfps, (w, h))
                yazici.write(kare)
            if jsonl:
                jsonl.write(json.dumps({
                    "kare": kare_no, "zaman": round(time.time(), 3),
                    "tespitler": [{"sinif": SINIFLAR[c], "skor": round(s, 3), "kutu": [round(v, 1) for v in b]}
                                  for c, s, b in tespitler]}, ensure_ascii=False) + "\n")
            if goster:
                cv2.imshow("ciceo - canli tespit", kare)
                if cv2.waitKey(1) & 0xFF in (27, ord("q")):
                    break
            t2 = time.perf_counter()
            alma_ms.append((t1 - t0) * 1000)
            model_ms.append(tespitci.son_model_ms)
            toplam_ms.append((t2 - t0) * 1000)
            kayan_fps = 0.9 * kayan_fps + 0.1 * (1000 / toplam_ms[-1]) if kare_no else 1000 / toplam_ms[-1]
            kare_no += 1
            if kare_no % 100 == 0:
                print(f"{kare_no} kare, ~{kayan_fps:.1f} FPS", flush=True)
            if args.en_cok and kare_no >= args.en_cok:
                break
    except KeyboardInterrupt:
        pass
    finally:
        if okuyucu:
            okuyucu.kapat()
            time.sleep(0.1)
        cap.release()
        if yayin:
            yayin.kapat()
        if yazici:
            yazici.release()
        if jsonl:
            jsonl.close()
        if goster:
            cv2.destroyAllWindows()

    gecen = time.perf_counter() - baslangic
    print(f"\n{kare_no} kare, {gecen:.1f} s -> uçtan uca {kare_no / gecen if gecen else 0:.1f} FPS "
          f"({'hızlandırıcı' if tespitci.hizlandirici else 'CPU'})")
    print(ozet("kare bekleme" if okuyucu else "kare alma", alma_ms))
    print(ozet("model", model_ms))
    print(ozet("uçtan uca (kare başı)", toplam_ms))
    print("tespit sayıları (eşik %.2f): " % args.esik
          + ", ".join(f"{SINIFLAR[c]} {n}" for c, n in sayac.items() if n))


if __name__ == "__main__":
    main()
