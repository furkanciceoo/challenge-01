"""ICM-20948 IMU okuyucu (T3 Gemstone O1, /dev/spidev0.3).

Kartta IMU, aygıt ağacında `invensense,icm20948-spidev` olarak tanımlı ve `spidev` sürücüsüne
bağlı; kernel IIO sürücüsü yok. Bu yüzden sensör kullanıcı alanından, Linux spidev ioctl
arayüzüyle okunur. Ek paket gerekmez (pip `spidev` derleme ister; değerlendirme ortamı
internetsizdir). Kullanıcı `spi` grubundaysa sudo gerekmez.

Yalnızca ivmeölçer ve jiroskop kullanılır; manyetometre (AK09916) kullanılmaz.

Komut satırı (kartta):
    python3 src/imu.py --sure 10 --hiz 100 --csv ~/notlar/imu.csv
"""
import argparse
import ctypes
import fcntl
import os
import struct
import time

# --- spidev ioctl ---------------------------------------------------------------
SPI_IOC_WR_MODE = 0x40016B01  # _IOW('k', 1, __u8)
SPI_IOC_MESSAGE_1 = 0x40206B00  # _IOW('k', 0, struct spi_ioc_transfer[1]) (32 bayt)

# --- ICM-20948 yazmaçları ---------------------------------------------------------
REG_BANK_SEL = 0x7F
# Kullanıcı bankası 0
WHO_AM_I = 0x00
USER_CTRL = 0x03
PWR_MGMT_1 = 0x06
PWR_MGMT_2 = 0x07
ACCEL_XOUT_H = 0x2D  # ACCEL(6) + GYRO(6) + TEMP(2) ardışık
# Kullanıcı bankası 2
GYRO_SMPLRT_DIV = 0x00
GYRO_CONFIG_1 = 0x01
ACCEL_SMPLRT_DIV_1 = 0x10
ACCEL_SMPLRT_DIV_2 = 0x11
ACCEL_CONFIG = 0x14

WHO_AM_I_DEGERI = 0xEA
OKU = 0x80

# Ölçek seçimi: ivme ±4 g, açısal hız ±500 °/s (yürüyüş için yeterli)
IVME_FS_SEL = 1  # 0:±2g 1:±4g 2:±8g 3:±16g
JIRO_FS_SEL = 1  # 0:±250 1:±500 2:±1000 3:±2000 °/s
IVME_LSB_G = {0: 16384.0, 1: 8192.0, 2: 4096.0, 3: 2048.0}[IVME_FS_SEL]
JIRO_LSB_DPS = {0: 131.0, 1: 65.5, 2: 32.8, 3: 16.4}[JIRO_FS_SEL]
DLPF_CFG = 4  # sayısal alçak geçiren süzgeç: jiro ~24 Hz, ivme ~24 Hz (3 dB)
G = 9.80665


class ICM20948:
    """ICM-20948'i SPI üzerinden okur. Değerler: ivme m/s², açısal hız °/s, sıcaklık °C."""

    def __init__(self, aygit="/dev/spidev0.3", hiz_hz=1_000_000, ornek_hz=100):
        self.hiz_hz = hiz_hz
        self.fd = os.open(aygit, os.O_RDWR)
        fcntl.ioctl(self.fd, SPI_IOC_WR_MODE, struct.pack("B", 0))
        self._banka = None
        kimlik = self.oku_yazmac(WHO_AM_I, banka=0)
        if kimlik != WHO_AM_I_DEGERI:
            self.kapat()
            raise RuntimeError(f"ICM-20948 bulunamadı: WHO_AM_I={kimlik:#04x}, beklenen 0xea")
        self._baslat(ornek_hz)

    # --- düşük seviye ---
    def _xfer(self, veri):
        tx = ctypes.create_string_buffer(bytes(veri), len(veri))
        rx = ctypes.create_string_buffer(len(veri))
        tr = struct.pack("QQIIHBBBBBB", ctypes.addressof(tx), ctypes.addressof(rx),
                         len(veri), self.hiz_hz, 0, 8, 0, 0, 0, 0, 0)
        fcntl.ioctl(self.fd, SPI_IOC_MESSAGE_1, tr)
        return rx.raw

    def _banka_sec(self, banka):
        if banka != self._banka:
            self._xfer([REG_BANK_SEL, banka << 4])
            self._banka = banka

    def yaz_yazmac(self, adres, deger, banka=0):
        self._banka_sec(banka)
        self._xfer([adres & 0x7F, deger & 0xFF])

    def oku_yazmac(self, adres, n=1, banka=0):
        self._banka_sec(banka)
        r = self._xfer([OKU | adres] + [0] * n)
        return r[1] if n == 1 else r[1:]

    # --- kurulum ---
    def _baslat(self, ornek_hz):
        self.yaz_yazmac(PWR_MGMT_1, 0x80)  # yazılımla sıfırla
        time.sleep(0.1)
        self._banka = None  # sıfırlama bankayı 0'a döndürür
        self.yaz_yazmac(USER_CTRL, 0x10)  # I2C_IF_DIS: yalnızca SPI
        self.yaz_yazmac(PWR_MGMT_1, 0x01)  # uyku kapalı, saat kaynağı otomatik
        time.sleep(0.05)
        self.yaz_yazmac(PWR_MGMT_2, 0x00)  # ivme ve jiro eksenlerinin hepsi açık

        # Çıkış hızı: jiro 1100/(1+div) Hz, ivme 1125/(1+div) Hz
        jiro_div = max(0, min(255, round(1100 / ornek_hz) - 1))
        ivme_div = max(0, min(4095, round(1125 / ornek_hz) - 1))
        self.yaz_yazmac(GYRO_SMPLRT_DIV, jiro_div, banka=2)
        self.yaz_yazmac(GYRO_CONFIG_1, (DLPF_CFG << 3) | (JIRO_FS_SEL << 1) | 1, banka=2)
        self.yaz_yazmac(ACCEL_SMPLRT_DIV_1, ivme_div >> 8, banka=2)
        self.yaz_yazmac(ACCEL_SMPLRT_DIV_2, ivme_div & 0xFF, banka=2)
        self.yaz_yazmac(ACCEL_CONFIG, (DLPF_CFG << 3) | (IVME_FS_SEL << 1) | 1, banka=2)
        self._banka_sec(0)
        time.sleep(0.05)
        self.sensor_hz = 1100 / (1 + jiro_div)

    # --- okuma ---
    def oku(self):
        """(ax, ay, az [m/s²], gx, gy, gz [°/s], sicaklik [°C]) döndürür."""
        ham = self.oku_yazmac(ACCEL_XOUT_H, n=14, banka=0)
        ax, ay, az, gx, gy, gz, t = struct.unpack(">7h", ham)
        return (ax / IVME_LSB_G * G, ay / IVME_LSB_G * G, az / IVME_LSB_G * G,
                gx / JIRO_LSB_DPS, gy / JIRO_LSB_DPS, gz / JIRO_LSB_DPS,
                (t - 21) / 333.87 + 21.0)

    def kapat(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.kapat()


def _ortalama(dizi):
    return sum(dizi) / len(dizi) if dizi else float("nan")


def main():
    ap = argparse.ArgumentParser(description="ICM-20948 okuma ve hız testi")
    ap.add_argument("--aygit", default="/dev/spidev0.3")
    ap.add_argument("--hiz", type=float, default=100.0, help="hedef örnekleme hızı (Hz)")
    ap.add_argument("--sure", type=float, default=5.0, help="kayıt süresi (sn)")
    ap.add_argument("--csv", default=None, help="örnekleri CSV'ye yaz")
    args = ap.parse_args()

    with ICM20948(args.aygit, ornek_hz=args.hiz) as imu:
        print(f"ICM-20948 hazır (WHO_AM_I=0xea), sensör çıkış hızı ~{imu.sensor_hz:.0f} Hz")

        # 1) Azami okuma hızı (beklemesiz)
        n, t0 = 0, time.perf_counter()
        while time.perf_counter() - t0 < 1.0:
            imu.oku()
            n += 1
        print(f"Azami okuma hızı (beklemesiz): {n} okuma/sn")

        # 2) Hedef hızda zamanlı kayıt
        periyot = 1.0 / args.hiz
        ornekler = []
        t0 = time.perf_counter()
        sonraki = t0
        while True:
            simdi = time.perf_counter()
            if simdi - t0 >= args.sure:
                break
            if simdi < sonraki:
                time.sleep(sonraki - simdi)
            ornekler.append((time.perf_counter() - t0,) + imu.oku())
            sonraki += periyot

    araliklar = [b[0] - a[0] for a, b in zip(ornekler, ornekler[1:])]
    gercek_hz = (len(ornekler) - 1) / (ornekler[-1][0] - ornekler[0][0])
    print(f"Hedef {args.hiz:.0f} Hz -> gerçekleşen {gercek_hz:.1f} Hz, {len(ornekler)} örnek; "
          f"aralık en az/en çok {min(araliklar) * 1000:.1f}/{max(araliklar) * 1000:.1f} ms")

    sutun = list(zip(*ornekler))
    ivme_buyukluk = [(x * x + y * y + z * z) ** 0.5 for x, y, z in zip(sutun[1], sutun[2], sutun[3])]
    print("Ortalama ivme (m/s²): x={:.2f} y={:.2f} z={:.2f} |a|={:.2f}  (durağanken |a| ≈ 9.81)".format(
        _ortalama(sutun[1]), _ortalama(sutun[2]), _ortalama(sutun[3]), _ortalama(ivme_buyukluk)))
    print("Ortalama açısal hız (°/s): x={:.2f} y={:.2f} z={:.2f}  (durağanken ≈ 0, sapma = bias)".format(
        _ortalama(sutun[4]), _ortalama(sutun[5]), _ortalama(sutun[6])))
    print(f"Sıcaklık: {_ortalama(sutun[7]):.1f} °C")

    if args.csv:
        yol = os.path.expanduser(args.csv)
        os.makedirs(os.path.dirname(yol) or ".", exist_ok=True)
        with open(yol, "w", encoding="utf-8") as f:
            f.write("t_s,ax,ay,az,gx,gy,gz,sicaklik_c\n")
            for o in ornekler:
                f.write(",".join(f"{v:.5f}" for v in o) + "\n")
        print(f"CSV yazıldı: {yol}")


if __name__ == "__main__":
    main()
