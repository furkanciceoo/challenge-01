# Proje: T3 Gemstone Challenge · Edge AI — takım "ciceo"

İç Mekân Tarif Raporu: kart + USB kamera + powerbank vücuda takılı, tek katlı bir iç mekânda
(ör. kütüphane) yürünür; sistem nesneleri gerçek zamanlı tespit eder, kartın IMU'su (ICM-20948) ile
yürünen yolu izler, sonunda yol tarifi ve kaba kroki içeren bir rapor üretir. Çıkarım tamamen T3
Gemstone O1 kartında yapılır; harici hızlandırıcı, uzak sunucu ya da bulut kullanılamaz.
(Önceki fikir "yol ve saha engeli tespiti" 2026-12-04'te bırakıldı.)

## Aşamalı plan (2026-12-04, güncel)
Her aşama kendi başına teslim edilebilir olmalı; zaman yetmezse son tamamlanan aşama teslim edilir.
1. **Tespit** (yarışmanın asgari şartı): kütüphane videolarından veri → etiketleme → YOLOX-nano-lite
   ince ayar → TIDL derleme → kartta `cikarim.py` (canlı) + `degerlendir.sh` (mAP) + test seti.
   İlk kaba modeli erkenden uçtan uca karta taşı; doğruluğu sonra artır.
2. **Yol izi (IMU):** adım sayma (ivmeölçer tepe tespiti × adım boyu) + dönüş (jiroskop).
3. **Nesneleri yola yerleştirme:** sağ/sol/önde, kaba uzaklık ve boyut (pinhole + nesne boy
   tablosu), aynı nesneyi tekrar saymamak için takip.
4. **Rapor ve kroki:** şablonla metin + kuş bakışı çizim.
- Şu anki odak yalnızca 1. aşama (2026-12-04). Fiziksel kart henüz elimizde değil; IMU ve sensör
  işleri kart gelince ele alınır, o zamana kadar uzak kartta IMU testi önerme.
- Fine-tuning yalnızca tespit modelini geliştirir; 2–4. aşamalar modelin yanında ayrı koddur,
  modeli yeniden eğitmez.
- Ezber riskine dikkat: test seti farklı gün/bölüm/mekândan; eğitime açık veri setleri de katılabilir.
- Kapsam soruları ve cevapları: `docs/kapsam-sorulari.md` (sınıflar, mekân vb. orada kesinleşir).

## Kapsam
- Yalnızca `takimlar/ciceo/` altında değişiklik yap. `sablon/`, `olcum/`, `.github/` ve repo kökündeki
  dosyalara dokunma (kontrol.py dışarıya dokunan değişiklikleri uyarır).
- Kural belgesi şartnamedir; repo ile çelişirse şartname geçerlidir. Belirsizlikte tahmin etme, sor.
- Son teslim: 20 Aralık 2026, 23.59 (TSİ).

## Hedef ortam (referans)
- Kart: T3 Gemstone O1 (TI AM67A / J722S), C7x DSP + MMA hızlandırıcı (TIDL).
- T3 Gemstone OS Minimal v2026.1 (Ubuntu 22.04), **Python 3.10**, t3-gem-o1-edgeai 11.0.
- Kod Python 3.10 ile uyumlu olmalı (geliştirme makinesindeki Python daha yeni olabilir).
- `degerlendir.sh` **internetsiz**, root olarak, `/opt/t3-edgeai-env` ortamında, süre sınırıyla çalışır.
  Çalışma anında indirme yapılmaz; her şey kurulumda (requirements.txt, apt.txt, model/indir.txt,
  kurulum.sh) hazırlanır.
- Sanal ortam `--system-site-packages` ile açılır: numpy, cv2, onnxruntime gibi referans ortamda
  hazır paketleri requirements.txt'ye yazma. Özellikle pip'ten onnxruntime kurma; TIDL destekli
  onnxruntime'ın önüne geçer.
- TIDL derlemesi: `edgeai-tidl-tools 11_00_06_00`, derleme seçeneklerinde
  `advanced_options:c7x_firmware_version` = `11_00_00_00` (kartın C7x firmware'i bu sürüm).
  Kaynak: forum başlığı 984, yetkili cevabı.

## Uzak erişim kartları (randevu sistemi)
Bağlantı bilgileri (adres, port, kullanıcı adı) şartname gereği repoya yazılmaz.
- Kartlar **Desktop** imajıyla gelir (referans Minimal değil): Edge AI paketi, `/opt/t3-edgeai-env`,
  `edgeai-apps` overlay'i yok; C7x DSP'ler `offline`. Python 3.10.12, git ve pip3 var; `cv2` ve
  `onnxruntime` yok. ~3.7 GB RAM. (o1-03, 2026-12-03)
- Her randevuda kurulum yeniden yapılır: `sudo apt update && sudo apt install t3-gem-o1-edgeai`,
  sonra `sudo reboot`. Yetkiliye göre (forum 984) bu kural ihlali değildir; overlay'i paket ekler.
- `/boot/uEnv.txt`'ye **elle** dokunma: yasak. Paket overlay'i eklemediyse dur, kullanıcıya bildir.
- Reboot sonrası kurulum **kalıyor** (o1-01, 2026-12-04): paketler, `/opt/t3-edgeai-env` ve `~/`
  yerinde; iki C7x DSP (`7e000000.dsp`, `7e200000.dsp`) `running`, `TIDLExecutionProvider` var.
  `t3-lab.conf`'taki `fresh_root=yes` randevu içi reboot'ta kökü sıfırlamadı. `/boot` ayrı vfat bölüm
  (`mmcblk0p1`), kök btrfs `/@t3/active`. Yardımcılar: `~/durum.sh` (durum dökümü), `~/kur.sh` (kurulum).
- Kurulum sonrası referans sürümler: `t3-gem-o1-edgeai 11.0-3`, `arm-tidl-j722s 11.0.0-2`,
  `t3-onnxruntime 1.15.0-3`; ortamda numpy 1.26.4, cv2 4.5.4, onnxruntime 1.15.0.
- `/home` randevular arasında korunur (en fazla 2 GB); dışındaki her şey randevu sonunda silinir.
  Kalıcı betik ve notlar `~/` altına. Son 5 dakikada erişim kapanır. Haftalık kota 80 saat.
- Oturum ekranı kaydedilir: kullanıcıya kartta token/şifre yazdıracak bir adım önerme.
- Desktop imajında alınan sonuçlar referans ortam değildir; teslim öncesi son deneme Minimal
  v2026.1 + t3-gem-o1-edgeai 11.0 kurulu bir kartta (kendi kartımız ya da istenirse hazır kart).

## Model ve metrik
- YOLOX-nano-lite (TI), giriş 416×416. Daha uygun bir TI modeli bulunursa değişebilir
  (`docs/kapsam-sorulari.md` I1).
- `configs_edgeailite/yolox/` altında tüm lite boylar hazır (femto, pico, nano, tiny, s, m, l, x);
  boy değiştirmek yalnızca config değişikliği, `ti-mmdet` ortamı aynı kalır.
- Geliştirme GPU'su: RTX 4050 Laptop, 6 GB (s-lite 640 küçük batch ile sığar).
- Model boyu kararı (2026-12-04, onaylandı): ilk uçtan uca tur nano-lite 416; veri hazır olunca aynı
  veriyle s-lite (gerekirse tiny-lite) eğitilip kartta karşılaştırılır. Seçim: ≥10 FPS'yi koruyanlar
  arasında mAP@0.5'i en yüksek olan.
- Sınıflar (2026-12-04 kararı, 13 sınıf, sıra = sınıf no): tek kaynak `test-seti/siniflar.txt`;
  `src/degerlendir.py` içindeki `SINIFLAR` aynı sırada tutulur. Mekân: kütüphane. Şimdilik çıkarılanlar
  (zor ya da hazır verisi yok): pillar, exit_sign, service_desk, clock, book; Open Images/COCO'da
  olmayanlar: elevator, locker, radiator, water_dispenser, fire_extinguisher (kullanıcı ayrı veri seti
  bulunca eklenebilir; sınıf no'ları kaymasın diye listenin SONUNA eklenir).
- Veri: kendi kütüphane çekimlerimiz (videodan kare) + varsa açık lisanslı veri setleri; YOLO txt
  etiket. test-seti/ görüntüleri eğitimde **asla** kullanılmaz; en fazla 500 örnek.
- Sensörler: USB kamera (Everest SC-HD03) + kart üstü ICM-20948 IMU.
- IMU (o1-03, 2026-12-04 doğrulandı): SPI, `/dev/spidev0.3` (DT `invensense,icm20948-spidev`, ≤7 MHz),
  kernel IIO sürücüsü yok, I²C'de görünmez; WHO_AM_I = 0xEA. Okuma `src/imu.py` (saf Python spidev
  ioctl). pip `spidev` kullanma: derleme ister (Python.h yok), değerlendirme internetsiz. Kullanıcı
  `spi` grubunda, sudo gerekmez. Kartta LPS22DF barometre de var (`spidev0.1`), şimdilik kullanılmıyor.
- Metrik: mAP@0.5. `sonuc.json` biçimi `olcum/README.md`'deki gibidir.
- Eğitim: TI edgeai-tensorlab (`~/edgeai-tensorlab`, edgeai-mmdetection), conda ortamı `ti-mmdet`
  (Python 3.10, torch 2.4.0+cu121, mmcv 2.2.0). Kurulum: `training/egitim_ortami_kur.sh`.
  Config: `configs_edgeailite/yolox/yolox_nano_lite.py`. `~/YOLOX` (Megvii) kullanılmaz: lite değil.
- Hedef: omurga + PAFPN TIDL'de (INT8), ön işleme ve NMS CPU'da. CPU'ya düşen katmanları raporla.
- Repo dışındaki model dosyaları yalnızca HuggingFace/Kaggle'da; `model/indir.txt`'ye SHA256 ile yazılır.

## Klasör yapısı
- `src/degerlendir.py`: test-seti üzerinde mAP@0.5, gecikme, FPS ölçer; sonuc.json yazar.
- `src/imu.py`: ICM-20948 okuyucu (ivme m/s², jiro °/s, ±4 g / ±500 °/s, DLPF ~24 Hz); doğrudan
  çalıştırılınca okuma hızı testi yapar ve isteğe bağlı CSV yazar.
- `src/cikarim.py` (yazılacak, **zorunlu**: şartname en az bir çevre birimi istiyor): kameradan
  canlı tespit. Girdi `--kaynak` ile video dosyası ya da kamera (cv2.VideoCapture); kart gelene kadar
  kendi çektiğimiz H.264 videolarla test edilir, sonra USB kamera bağlanır.
  Kamera: USB (UVC), büyük olasılıkla Everest SC-HD03 (1080p). CSI yolu kullanılmaz.
- `training/`: veri hazırlama, eğitim, ONNX dışa aktarma ve TIDL derleme betikleri.
- `degerlendir.sh`: jürinin çalıştırdığı giriş noktası.

## Doğrulama
- Her değişiklikten sonra, repo kökünden: `python3 olcum/kontrol.py --takim ciceo`
- Kartta tam ölçüm (kullanıcı çalıştırır): `sudo python3 olcum/calistir.py --takim ciceo`
- Claude'un karta erişimi yok: kartta çalışacak adımlar için kullanıcıya çalıştırılacak komutu ver,
  log/çıktıyı iste. "Bitti" demeden önce yerelde çalıştırıp çıktıyı göster.

## Çalışma kuralları
- **Commit'i kullanıcı atar.** `git commit`/`git push` çalıştırma; değişiklikleri özetleyip Türkçe
  commit mesajı öner.
- Kod yorumları, README ve kullanıcıya yazılan mesajlar Türkçe.
- Model dosyaları, veri setleri ve 100 MB üstü dosyalar repoya eklenmez.
- Gizli bilgi (token, şifre) repoya yazılmaz.
- her gunun oturum sonunda kaynak dosyasında bulunan tumNotlar.txt belgesinin icine o gun yapılan isleri ozet olacak sekilde not alırız ve bir tarih etiketi basarız.
- her adımda kullanıcınin onayıyla islemlere devam edilir.