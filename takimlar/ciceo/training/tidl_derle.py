"""ONNX modelini (onnx_aktar.sh çıktısı) TIDL için derler: kartın C7x/MMA hızlandırıcısında çalışacak
16 bit (varsayılan) ya da INT8 artefaktlarını üretir. Geliştirme bilgisayarında, "tidl" conda ortamıyla çalışır
(kurulum: training/tidl_ortami_kur.sh). Kartta çalıştırılmaz.

Kullanım:
  ~/miniconda3/envs/tidl/bin/python training/tidl_derle.py ~/egitim/aktarim/nano_v1
Çıktı (varsayılan <aktarim_dizini>/tidl/):
  model.onnx, model.prototxt   derlemede kullanılan kopyalar (şekil çıkarımı yapılmış; .prototxt'te
                               confidence_threshold --guven-esigi ile değiştirilmiş)
  artifacts/                   kartta TIDLExecutionProvider'a verilecek klasör
  derleme.json                 kullanılan seçenekler, kaynak dosyaların SHA256'sı, süre

Ön işleme onnx_dogrula.py ile aynıdır (ham BGR 0-255, oran korunarak 416'ya, sağ/alt 114 dolgu).
Kalibrasyon görüntüleri val setinden alınır; test-seti/ asla kullanılmaz.
Derlenen modelin doğruluğu (PC'de benzetimle) onnx_dogrula.py --artifacts ile ölçülür.
"""
import argparse
import glob
import hashlib
import json
import os
import re
import shutil
import sys
import time

BETIK_DIZIN = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BETIK_DIZIN)
from tidl_ortak import ortami_hazirla  # noqa: E402

ortami_hazirla()  # TIDL_TOOLS_PATH ve LD_LIBRARY_PATH yoksa ayarlayıp süreci yeniden başlatır

import cv2  # noqa: E402
import onnx  # noqa: E402
import onnxruntime as ort  # noqa: E402

from onnx_dogrula import on_isle  # noqa: E402

# Kartın C7x firmware'i 11_00_00_00 (forum başlığı 984, yetkili cevabı). Araçlar 11_00_06_00.
C7X_FIRMWARE = "11_00_00_00"
META_ARCH_YOLOX = 6  # TIDL meta mimari tipi: YOLOX (TI model_configs.py, od-8420 ile aynı)


def sha256(yol):
    h = hashlib.sha256()
    with open(yol, "rb") as f:
        for parca in iter(lambda: f.read(1 << 20), b""):
            h.update(parca)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("aktarim", help="onnx_aktar.sh çıktı klasörü (.onnx + .prototxt)")
    ap.add_argument("--cikti", help="varsayılan: <aktarim>/tidl")
    ap.add_argument("--veri", default=os.path.expanduser("~/veri"))
    ap.add_argument("--kalibrasyon-kare", type=int, default=25, help="kalibrasyon görüntü sayısı")
    ap.add_argument("--kalibrasyon-tur", type=int, default=25, help="kalibrasyon yineleme sayısı")
    ap.add_argument("--guven-esigi", type=float, default=0.05,
                    help="TIDL'in döndüreceği en düşük kutu skoru (.prototxt confidence_threshold). "
                         "mAP için düşük tutulur; canlı gösterim kendi eşiğini ayrıca uygular.")
    ap.add_argument("--bit", type=int, choices=(8, 16), default=16,
                    help="tensor_bits. 16 (varsayılan): kartta INT8 kaybı yok, nano_v1 ~48 FPS. "
                         "8: ~1.5 kat hızlı ama nano_v1'de mAP@0.5 ~0.03 düşük.")
    ap.add_argument("--hata-ayikla", type=int, default=0, help="TIDL debug_level (0-3)")
    args = ap.parse_args()

    aktarim = os.path.abspath(os.path.expanduser(args.aktarim))
    onnx_kaynak = glob.glob(os.path.join(aktarim, "*.onnx"))
    proto_kaynak = glob.glob(os.path.join(aktarim, "*.prototxt"))
    if len(onnx_kaynak) != 1 or len(proto_kaynak) != 1:
        sys.exit(f"HATA: {aktarim} içinde tam bir .onnx ve bir .prototxt olmalı")
    onnx_kaynak, proto_kaynak = onnx_kaynak[0], proto_kaynak[0]

    cikti = os.path.abspath(os.path.expanduser(args.cikti or os.path.join(aktarim, "tidl")))
    artefakt = os.path.join(cikti, "artifacts")
    if os.path.isdir(artefakt):
        shutil.rmtree(artefakt)  # eski derlemenin kalıntısı karışmasın
    os.makedirs(artefakt)

    # Kaynağa dokunmadan kopya üzerinde şekil çıkarımı (TI örneği dosyanın üzerine yazıyor).
    model_yol = os.path.join(cikti, "model.onnx")
    proto_yol = os.path.join(cikti, "model.prototxt")
    shutil.copyfile(onnx_kaynak, model_yol)
    with open(proto_kaynak) as f:
        proto = f.read()
    # onnx_aktar.sh 0.3 yazıyor: bunun altındaki kutular hiç gelmez, mAP düşer (0.57 -> 0.44 ölçüldü).
    proto, adet = re.subn(r"confidence_threshold:\s*[0-9.eE+-]+",
                          f"confidence_threshold: {args.guven_esigi}", proto)
    if adet != 1:
        sys.exit(f"HATA: {proto_kaynak} içinde tek bir confidence_threshold bekleniyordu ({adet})")
    with open(proto_yol, "w") as f:
        f.write(proto)
    print(f"Güven eşiği (confidence_threshold): {args.guven_esigi}")
    onnx.shape_inference.infer_shapes_path(model_yol, model_yol)
    m = onnx.load(model_yol)
    giris = m.graph.input[0]
    boyut = [d.dim_value for d in giris.type.tensor_type.shape.dim]
    print(f"Model: {onnx_kaynak}\n  giriş {giris.name} {boyut}, IR {m.ir_version}, "
          f"opset {[o.version for o in m.opset_import]}")
    kare_boyu = boyut[-1]

    kalib = sorted(glob.glob(os.path.join(args.veri, "images", "val", "*.jpg")))
    if len(kalib) < args.kalibrasyon_kare:
        sys.exit(f"HATA: kalibrasyon için yeterli val görüntüsü yok ({len(kalib)})")
    # val setinin tamamına yayılmış görüntüler (yalnızca baştakiler tek kaynaktan gelmesin)
    adim = len(kalib) // args.kalibrasyon_kare
    kalib = kalib[::adim][: args.kalibrasyon_kare]

    secenekler = {
        "tidl_tools_path": os.environ["TIDL_TOOLS_PATH"],
        "artifacts_folder": artefakt,
        "platform": "J7",
        "tensor_bits": args.bit,
        "debug_level": args.hata_ayikla,
        "max_num_subgraphs": 16,
        "deny_list": "",
        "accuracy_level": 1,
        "advanced_options:calibration_frames": args.kalibrasyon_kare,
        "advanced_options:calibration_iterations": args.kalibrasyon_tur,
        "advanced_options:c7x_firmware_version": C7X_FIRMWARE,
        "object_detection:meta_arch_type": META_ARCH_YOLOX,
        "object_detection:meta_layers_names_list": proto_yol,
    }
    print("Seçenekler:", json.dumps(secenekler, ensure_ascii=False, indent=2))

    so = ort.SessionOptions()
    t0 = time.time()
    oturum = ort.InferenceSession(
        model_yol,
        providers=["TIDLCompilationProvider", "CPUExecutionProvider"],
        provider_options=[secenekler, {}],
        sess_options=so,
    )
    giris_adi = oturum.get_inputs()[0].name
    for i, yol in enumerate(kalib):
        blob, _ = on_isle(cv2.imread(yol), kare_boyu)
        oturum.run(None, {giris_adi: blob})
        print(f"  kalibrasyon görüntüsü {i + 1}/{len(kalib)}", flush=True)
    del oturum  # artefaktlar oturum kapanınca yazılır
    sure = time.time() - t0

    dosyalar = sorted(os.listdir(artefakt))
    if not any(f.endswith("_tidl_net.bin") for f in dosyalar):
        sys.exit(f"HATA: derleme artefakt üretmedi; içerik: {dosyalar}")
    with open(os.path.join(cikti, "derleme.json"), "w") as f:
        json.dump({
            "kaynak_onnx": onnx_kaynak, "kaynak_onnx_sha256": sha256(onnx_kaynak),
            "kaynak_prototxt": proto_kaynak, "kaynak_prototxt_sha256": sha256(proto_kaynak),
            "guven_esigi": args.guven_esigi,
            "tidl_tools_path": os.environ["TIDL_TOOLS_PATH"],
            "secenekler": {k: v for k, v in secenekler.items() if k != "tidl_tools_path"},
            "kalibrasyon_goruntuleri": [os.path.basename(y) for y in kalib],
            "sure_sn": round(sure, 1),
        }, f, ensure_ascii=False, indent=2)
    print(f"\nDerleme bitti ({sure:.0f} sn). Artefaktlar: {artefakt}")
    for f in dosyalar:
        print(f"  {os.path.getsize(os.path.join(artefakt, f)):>10}  {f}")


if __name__ == "__main__":
    main()
