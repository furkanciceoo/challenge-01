"""TIDL betiklerinin (tidl_derle.py, onnx_dogrula.py --artifacts) ortak ortam hazırlığı.

TIDL'in onnxruntime'ı araç kütüphanelerini LD_LIBRARY_PATH'ten bulur. Bu değişken süreç başladıktan
sonra değiştirilemez; eksikse değişkenleri ayarlayıp aynı komutla süreci yeniden başlatırız.
"""
import os
import sys

TIDL_TOOLS_VARSAYILAN = os.path.expanduser("~/edgeai-tidl-tools/tools/AM67A/tidl_tools")


def ortami_hazirla():
    araclar = os.environ.get("TIDL_TOOLS_PATH", TIDL_TOOLS_VARSAYILAN)
    if not os.path.isdir(araclar):
        sys.exit(f"HATA: TIDL araçları bulunamadı: {araclar} (training/tidl_ortami_kur.sh)")
    lib = os.environ.get("LD_LIBRARY_PATH", "")
    if os.environ.get("TIDL_TOOLS_PATH") == araclar and araclar in lib.split(":"):
        return
    os.environ["TIDL_TOOLS_PATH"] = araclar
    os.environ["LD_LIBRARY_PATH"] = f"{araclar}:{lib}" if lib else araclar
    os.environ.setdefault("SOC", "am67a")
    os.execv(sys.executable, [sys.executable] + sys.argv)
