"""Nesne tespit modeli: yükleme, ön işleme ve çıkarım (kart ve PC için ortak).

Model: YOLOX-nano-lite, ONNX. Kutu çözme + NMS modelin içinde (TIDL meta mimari, .prototxt), çıktı:
  dets   1xNx5  x1 y1 x2 y2 skor (416x416 giriş koordinatında)
  labels 1xN    sınıf no
Giriş: 1x3x416x416, ham BGR 0-255 (normalizasyon yok); oran korunarak küçültülür, sağ/alt 114 ile
doldurulur (eğitimdeki Resize(keep_ratio) + Pad ile aynı).

Kartta `artifacts` klasörü verilirse model TIDLExecutionProvider ile C7x/MMA'da çalışır (root ister:
/dev/mem). Artefakt yoksa ya da TIDL sağlayıcısı yoksa (PC) CPU'da çalışır.

Kullanım:
    t = Tespitci("model/model.onnx", "model/artifacts")
    for sinif, skor, (x1, y1, x2, y2) in t.tespit_et(bgr): ...
"""
import os
import time

import cv2
import numpy as np

GIRIS = 416

# Sınıf listesi (2026-12-04 kararı, 13 sınıf); test-seti/siniflar.txt ile aynı sırada olmalı.
SINIFLAR = [
    "door", "stairs", "window", "bookshelf", "table", "chair", "sofa", "monitor",
    "printer", "trash_can", "notice_board", "painting", "potted_plant",
]


def siniflari_oku(yol):
    """siniflar.txt'yi okur; model sırasıyla aynı değilse hata verir (sınıf no'ları kayar)."""
    with open(yol, encoding="utf-8") as f:
        adlar = [s.strip() for s in f if s.strip()]
    if adlar != SINIFLAR[: len(adlar)]:
        raise ValueError(f"{yol} model sınıf sırasıyla uyuşmuyor: {adlar} != {SINIFLAR}")
    return adlar


def on_isle(img, boyut=GIRIS):
    """BGR görüntü -> (1x3xSxS float32, ölçek). Ölçek: giriş koordinatı = orijinal * ölçek."""
    h, w = img.shape[:2]
    olcek = min(boyut / h, boyut / w)
    nh, nw = int(round(h * olcek)), int(round(w * olcek))
    tuval = np.full((boyut, boyut, 3), 114, dtype=np.uint8)
    tuval[:nh, :nw] = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_LINEAR)
    return tuval.transpose(2, 0, 1)[None].astype(np.float32), olcek


class Tespitci:
    def __init__(self, model, artifacts=None, esik=0.05, saglayici="otomatik"):
        """model: .onnx yolu; artifacts: TIDL artefakt klasörü (yoksa CPU);
        esik: bunun altındaki kutular döndürülmez; saglayici: otomatik | tidl | cpu."""
        import onnxruntime as ort

        self.esik = esik
        model = os.path.expanduser(model)
        if not os.path.exists(model):
            raise FileNotFoundError(f"model yok: {model}")
        var = ort.get_available_providers()
        tidl_olur = artifacts and os.path.isdir(os.path.expanduser(artifacts)) and "TIDLExecutionProvider" in var
        if saglayici == "tidl" and not tidl_olur:
            raise RuntimeError(f"TIDL istenmiş ama kullanılamıyor (artefakt: {artifacts}, sağlayıcılar: {var})")
        if tidl_olur and saglayici != "cpu":
            secenek = {"artifacts_folder": os.path.abspath(os.path.expanduser(artifacts))}
            self.oturum = ort.InferenceSession(model, providers=["TIDLExecutionProvider", "CPUExecutionProvider"],
                                               provider_options=[secenek, {}])
        else:
            self.oturum = ort.InferenceSession(model, providers=["CPUExecutionProvider"])
        self.saglayicilar = self.oturum.get_providers()
        self.giris = self.oturum.get_inputs()[0].name
        self.son_model_ms = 0.0
        # Isınma: ilk çağrılar hızlandırıcının açılışını içerir; ölçümlere girmesin.
        bos = np.full((1, 3, GIRIS, GIRIS), 114, dtype=np.float32)
        for _ in range(3):
            self.oturum.run(None, {self.giris: bos})

    @property
    def hizlandirici(self):
        return self.saglayicilar[0] == "TIDLExecutionProvider"

    def tespit_et(self, img):
        """BGR görüntü -> [(sınıf_no, skor, (x1, y1, x2, y2)), ...] orijinal piksel koordinatında."""
        h, w = img.shape[:2]
        blob, olcek = on_isle(img)
        t0 = time.perf_counter()
        dets, labels = self.oturum.run(None, {self.giris: blob})[:2]
        self.son_model_ms = (time.perf_counter() - t0) * 1000.0
        sonuc = []
        for (x1, y1, x2, y2, s), c in zip(dets.reshape(-1, 5), labels.reshape(-1)):
            if s < self.esik:
                continue
            x1, x2 = float(np.clip(x1 / olcek, 0, w)), float(np.clip(x2 / olcek, 0, w))
            y1, y2 = float(np.clip(y1 / olcek, 0, h)), float(np.clip(y2 / olcek, 0, h))
            if x2 - x1 < 1 or y2 - y1 < 1:
                continue
            sonuc.append((int(c), float(s), (x1, y1, x2, y2)))
        return sonuc
