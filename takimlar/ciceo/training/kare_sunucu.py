"""Etiketleme için kareleri yalnızca bu makineye (127.0.0.1) sunan küçük dosya sunucusu.

Label Studio (http://localhost:8080) görüntüleri tarayıcıdan bu sunucudan çeker; farklı port farklı
köken sayıldığı için CORS başlığı gerekir. Yalnızca Label Studio'nun kökenlerine izin verilir.

Kullanım:  python training/kare_sunucu.py --kok ~/cekimler --port 8081
"""
import argparse
import functools
import http.server

IZINLI = {"http://localhost:8080", "http://127.0.0.1:8080"}


class Isleyici(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        koken = self.headers.get("Origin")
        if koken in IZINLI:
            self.send_header("Access-Control-Allow-Origin", koken)
            self.send_header("Vary", "Origin")
        self.send_header("Cache-Control", "max-age=3600")
        super().end_headers()

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Methods", "GET, HEAD, OPTIONS")
        self.end_headers()

    def log_message(self, *args):
        pass  # her kare için satır basma


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kok", required=True)
    ap.add_argument("--port", type=int, default=8081)
    args = ap.parse_args()
    sunucu = http.server.ThreadingHTTPServer(("127.0.0.1", args.port),
                                             functools.partial(Isleyici, directory=args.kok))
    print(f"kare sunucusu: http://127.0.0.1:{args.port}/ (kök {args.kok})", flush=True)
    sunucu.serve_forever()


if __name__ == "__main__":
    main()
