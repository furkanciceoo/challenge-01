# Proje: T3 Gemstone Challenge · Edge AI — takım "ciceo"

İç Mekân Tarif Raporu: kart + USB kamera + powerbank bir tahtaya sabitlenip elde taşınır, tek katlı bir iç mekânda
(kütüphane) yürünür; sistem nesneleri gerçek zamanlı tespit eder, kartın IMU'su (ICM-20948) ile
yürünen yolu izler, sonunda yol tarifi ve kaba kroki içeren bir rapor üretir. Çıkarım tamamen T3
Gemstone O1 kartında yapılır; harici hızlandırıcı, uzak sunucu ya da bulut kullanılamaz.
Son teslim: **20 Aralık 2026, 23.59 (TSİ).**

## Çalışma kuralları
- **Her adımda kullanıcının onayıyla ilerlenir.**
- **Commit'i kullanıcı atar.** `git commit`/`git push` çalıştırma; değişiklikleri özetleyip Türkçe
  commit mesajı öner.
- Yalnızca `takimlar/ciceo/` altında değişiklik yap. `sablon/`, `olcum/`, `.github/` ve repo kökündeki
  dosyalara dokunma.
- Kural belgesi şartnamedir; repo ile çelişirse şartname geçerlidir. Belirsizlikte tahmin etme, sor.
- Kod yorumları, README ve kullanıcıya yazılan mesajlar Türkçe.
- Model dosyaları, veri setleri ve 100 MB üstü dosyalar repoya eklenmez. Gizli bilgi (token, şifre,
  uzak kart bağlantı bilgileri) repoya yazılmaz.
- Her günün oturum sonunda `tumNotlar.txt`'ye o gün yapılan işlerin özeti, tarih başlığıyla eklenir.
- Her değişiklikten sonra repo kökünden: `python3 olcum/kontrol.py --takim ciceo`
  (model dosyası/`model/indir.txt` olmadığı sürece "model dosyası yok" hatası beklenir).
- "Bitti" demeden önce yerelde çalıştırıp çıktıyı göster.

## Aşamalı plan
Her aşama kendi başına teslim edilebilir olmalı; zaman yetmezse son tamamlanan aşama teslim edilir.
1. **Tespit** (yarışmanın asgari şartı): veri → YOLOX-nano-lite ince ayar → TIDL derleme → kartta
   `cikarim.py` (canlı) + `degerlendir.sh` (mAP) + test seti. İlk kaba modeli erkenden uçtan uca karta
   taşı; doğruluğu sonra artır.
2. **Yol izi (IMU):** adım sayma (ivmeölçer tepe tespiti × adım boyu) + dönüş (jiroskop).
3. **Nesneleri yola yerleştirme:** sağ/sol/önde, kaba uzaklık ve boyut (pinhole + nesne boy
   tablosu), aynı nesneyi tekrar saymamak için takip.
4. **Rapor ve kroki:** şablonla metin + kuş bakışı çizim.
- Şu anki odak yalnızca 1. aşama (tespit + teslim). Fiziksel O1 kartı 2026-12-15'te geldi.
  2–4. aşamalar ve tek kameralı mesafe/harita fikri **askıda**: ancak teslim güvenceye alınınca.
- Fine-tuning yalnızca tespit modelini geliştirir; 2–4. aşamalar ayrı koddur, modeli yeniden eğitmez.
- Kapsam soruları ve cevapları: `docs/kapsam-sorulari.md` (sınıflar, mekân vb. orada kesinleşir).

## Güncel durum (2026-12-20 öğleden sonra, ~14.00) — yeni oturumda önce burayı ve tumNotlar.txt'nin sonunu oku
Teslim: **bu gece 20 Aralık 23.59**, başvuru formundan tek adımda: fork bağlantısı + demo videosu (YouTube).
Biten:
1. **Model:** nano_v3 ep20, 16 bit TIDL, HF + `model/indir.txt` (SHA256 doğrulandı). Değişmeyecek.
2. **Test seti: BİTTİ.** `test-seti/goruntuler` + `etiketler`: 167 kare, 1142 kutu (20 Ara ana kütüphane
   çekimi, 20 video; köpek videosu çıkarıldı; DINO ön etiket + Claude ızgara kontrolü + kullanıcı her kareyi
   X-AnyLabeling'de düzeltti; dosya adları küçük harf). Çalışma dosyaları `~/cekimler/2026-12-20_ana-kutuphane_test/`.
   PC TIDL benzetimi **mAP@0.5 0.407** (float 0.398; kutuphane_val 0.757). README'ye yazıldı.
3. **README:** başlık "İç Mekân Tarif Raporu" kalıyor (kullanıcı kararı), "şu an yalnızca nesne tespiti, sonraki
   aşama tarif raporu" ifadesiyle. Powerbank YOK: kart PC'ye J1 USB-C ile bağlı (güç + USB ağı), görüntü PC
   tarayıcısında. Şablonla karşılaştırıldı: kurulum komutları eklendi (curl + sha256sum + kurulum.sh, denendi),
   Takım Kaptanı GitHub adı `furkanciceoo`. `kontrol.py` uygun.
4. **`src/cikarim.py --yayin 8080`** (yeni): çizimli kareleri kartın HTTP sunucusundan MJPEG yayınlar, PC'de
   `http://192.168.7.2:8080`. Kartta USB kamerayla çalışıyor: **~26 FPS** (KameraOkuyucu + ayrı JPEG iş parçacığı + BUFFERSIZE 3).
5. Commit: d26e8ed (model + test seti + README, amend) ve 704c728 (şablon uyumu, --yayin). Sonrasındaki kart
   ölçümü/kamera değişiklikleri (README, src/cikarim.py, CLAUDE.md, tumNotlar.txt) **commit bekliyor**; öneri:
   "Kart ölçümünü ve CPU karşılaştırmasını README'ye ekle; canlı kamerayı 26 FPS'e çıkar (paralel kare okuma ve
   yayın, kamera arabelleği); kamera sürücüsü notu". Push yapılmadı (main, origin'den 24 ileride).
6. **Demo komutu (kartta):** `ssh gemstone@192.168.7.2`, `cd ~/challenge-01/takimlar/ciceo`,
   `sudo bash -c "source /opt/t3-edgeai-env && python3 src/cikarim.py --kaynak /dev/video2 --yayin 8080"` →
   ~20 sn model yükleme → PC tarayıcısında http://192.168.7.2:8080 (~26 FPS). Kartta repo `~/challenge-01`
   (git archive kopyası, git deposu değil; cikarim.py son hâli scp ile kopyalandı; model/ indirilmiş hâlde).
   Kod değişirse karta tekrar kopyala: `scp src/cikarim.py gemstone@192.168.7.2:challenge-01/takimlar/ciceo/src/`.
Kalan (sırayla):
a) **Kart kurulumu: BİTTİ (20 Ara 13.25).** 19 Ara'daki apt kurulumunda t3-gem-o1-edgeai postinst'teki pip
   (internet/DNS yoktu) yarım kalmıştı + /usr/local'da bozuk dist-info'lar (flatbuffers, mpmath, urllib3; METADATA
   yok) → silindi, `dpkg --configure -a` (internetle) → paket `ii`, ort 1.15.0 TIDLExecutionProvider, numpy 1.26.4,
   cv2 4.5.4. İlk denemede degerlendir.py TIDL'de asılı kaldı ("IPC: Unable to create TX channels for CPU [c7x_2]",
   virtio2 rpmsg_chrdev yok) → **reboot** ile düzeldi (79000000.r5f offline kalıyor, sorun değil). Kart saati
   PC'ye göre ayarlandı. Kartın interneti: PC'de kullanıcı ip_forward + iptables MASQUERADE + `ufw route allow
   in on enx02123456789a out on wlp3s0`; kartta `ip route replace default via 192.168.7.59` + `resolvectl dns usb0
   194.27.156.226 194.27.156.227` (eduroam dış DNS'i engelliyor). Kurulumdan sonra kartın rotası/DNS'i kaldırıldı
   (INTERNET_YOK). **PC'deki ufw kuralı kullanıcı tarafından geri alınmalı** (`sudo ufw route delete allow in on
   enx02123456789a out on wlp3s0`; iptables/sysctl reboot'ta gider).
   Repo karta `git archive HEAD | ssh ... tar -x` ile `~/challenge-01`'e kopyalandı (kartta git deposu değil).
b) **Kart ölçümü: BİTTİ.** calistir.py: mAP@0.5 0.4066, 26.9 FPS, gecikme 37.2/41.3 ms, model 20.5 ms. Kartta
   CPU: 0.3983, 2.9 FPS, model 329.6 ms. README sonuç tablosu + karşılaştırma tablosu dolduruldu.
c) **Kamera: BİTTİ.** Minimal imajda uvcvideo yoktu; eduroam t3gemstone.org'u engelliyor (TLS reset) → kullanıcı
   hotspot'a geçti, 3 deb (kernel-module-uvcvideo/uvc/videobuf2-vmalloc 6.12.24-ti) PC'de indirilip karta dpkg -i.
   Kamera /dev/video2. cikarim.py: KameraOkuyucu iş parçacığı + yayın JPEG ayrı iş parçacığı + BUFFERSIZE 3
   (1'de her 2. kare kaçıyordu) → 10.7 → **26 FPS** canlı, PC'ye 27 kare/sn. Kartın interneti kapalı.
   Eski not: 20 Ara: model TIDL'de
   yüklendi (269/269 düğüm) ama kamera takılı değildi; kartın /dev/video0-1'i wave5 kodlayıcı, kamera değil
   (kamera takılınca muhtemelen /dev/video2; `v4l2-ctl --list-devices` ile bak).
d) **Demo videosu**: kural "30–90 sn, kesintisiz ve kurgusuz". Kullanıcı 2–3 klip birleştirmek istedi →
   kurala aykırı olduğu söylendi, tek çekim önerildi (kartın terminalinde internetsizlik → programı başlat →
   oturduğu yerde 360° döndür → laptopla birkaç adım yürü). A4 çıktı yapıştırma önerilmedi (model basılı resmi
   painting görür, sahneleme izlenimi). Kullanıcının son kararı henüz yok. YouTube liste dışı → README + form.
e) Düzenek fotoğrafı: `docs/duzenek.jpg` 134 baytlık boş yer tutucu; README'den bağlantı kaldırıldı. Kullanıcı
   düzeneği kurunca tek fotoğraf çekerse eklenecek (şablon bölümde fotoğraf bekliyor).
f) **Kullanıcıda:** `sudo ufw route delete allow in on enx02123456789a out on wlp3s0` (kart internet paylaşımı
   kuralı; iptables/ip_forward reboot'ta gider). Ağ notu: eduroam t3gemstone.org'u (paketler + docs) engelliyor →
   gerekirse telefon hotspot'u.
g) tumNotlar.txt + bu bölüm → commit önerisi → kullanıcı push → başvuru formu. GitHub Actions'ı fork'ta
   etkinleştirme ve forum üyeliği kullanıcıya hatırlatıldı.
- Kullanıcı commit/amend'i açıkça isterse Claude yapabilir (20 Ara'da amend istendi ve yapıldı).
- X-AnyLabeling yeni GNOME'da çöküyordu (xsettings 'antialiasing'): `~/.local/share/xal-schemas` kopya şema,
  `xal_etiketle.sh` bunu kullanır.

Modeller ve sonuçlar:
- `nano_v3` (2026-12-16/19): nano_v1'den, `~/veri_v4` (hazır veri + 417 kütüphane fotoğrafı + 366
  Claude kontrollü video karesi, x4), 20 epoch, lr 0.002. 17 Ara'da epoch 16'da kesildi (oturum kapanınca
  arka plan işi ölüyor: uzun işleri oturum kapanmadan bitir ya da `setsid nohup` ile başlat), 19 Ara'da
  `--resume` ile **tamamlandı**. veri_v4 val mAP@0.5: ep5 0.525, ep10 0.560, ep15 0.583, ep20 0.583
  (mAP 0.372). Ağırlıklar `~/egitim/calismalar/nano_v3/epoch_20.pth` ve `best_..._epoch_15.pth`: ikisi
  eşit. kutuphane_val float mAP@0.5: v1 0.4825, v2_foto 0.7235, v3 ep15/ep20 0.7458 → **ep20 seçildi**,
  `~/egitim/aktarim/nano_v3_ep20/` (ONNX + `tidl/` 16 bit, tek alt grafik, CPU'ya düşen yok), TIDL
  benzetimi kutuphane_val **0.7567**. Paketlendi, HF'ye yüklendi, SHA256 doğrulandı, `model/indir.txt` hazır, `kontrol.py` uygun (2026-12-19) → madde 1 bitti.
- `~/veri_v4/kutuphane_val` (110 görüntü, test seti biçiminde; val videoları VID_20261216_144216,
  _142845, _174449 + img_20261214_2036/2051): nano_v1 TIDL 16 bit (PC benzetimi) mAP@0.5 **0.485**.
  notice_board ve potted_plant bu kümede yok. Modeller hep bu kümede karşılaştırılır.
- `nano_v2_foto`: nano_v1 + 417 fotoğraf; ONNX `~/egitim/aktarim/nano_v2_foto/` (TIDL derlenmedi).
- PC'de TIDL benzetimi için `TIDL_TOOLS_PATH` ve `LD_LIBRARY_PATH` ayarlı olmalı (yoksa segfault);
  `tidl` ortamıyla `degerlendir.sh` yerelde uçtan uca sınandı (2026-12-19).

Önceki durum:
- `nano_v1` eğitildi: 60 epoch, val mAP@0.5 **0.573** (mAP 0.361). Son epoch'ta hâlâ yavaşça
  artıyordu. Küçük nesne AP 0.017 (çok zayıf). En zayıf sınıflar: chair, door, potted_plant.
  Ağırlık: `~/egitim/calismalar/nano_v1/best_coco_bbox_mAP_50_epoch_60.pth`.
- `nano_v1` ONNX'e aktarıldı ve doğrulandı: onnxruntime ile val mAP@0.5 0.5723 (PyTorch 0.573).
  Dosyalar `~/egitim/aktarim/nano_v1/` (`.onnx`, `.prototxt`, `sha256.txt`, `dogrulama.txt`).
- `nano_v1` TIDL ile derlendi (`~/egitim/aktarim/nano_v1/tidl/`): 269 düğümün hepsi C7x'te, CPU'ya
  düşen katman yok, tek alt grafik.
- Kartta ölçüldü (2026-12-07, aynı 500 val görüntüsü, eşik 0.05; kart = PC benzetimi, birebir):
  8 bit mAP@0.5 0.4282, 13.8 ms (~72 FPS) · **16 bit 0.4598, 20.7 ms (~48 FPS)** · float ONNX 0.4544.
  Kayıp NMS'ten değil INT8 yuvarlamasından. Karar: kart modeli **16 bit** (`tidl/` = 16 bit,
  eski 8 bit `tidl_8bit/`). Bu 500'lük alt küme tüm val'den zor (float tüm val'de 0.573); karşılaştırmaları
  hep aynı alt kümede yap. Süreler yalnızca model (ön işleme/kamera hariç).
- Kartta TIDL root ister (`/dev/mem`): ölçümler `sudo bash -c "source /opt/t3-edgeai-env && ..."` ile.
- 2026-12-14: kütüphane videolarından 927 kare (`training/kare_cikar.py`, yüzler YuNet ile
  bulanık), nano_v1 ile ön etiket (`on_etiket.py`), Label Studio projesi kuruldu
  (`etiket_sunucu.sh`, `etiket_proje.py kur/aktar`); kullanıcı elle düzeltiyor.
  `src/tespit.py` (Tespitci), `src/degerlendir.py` (resmi test seti biçimi), `src/cikarim.py`
  yazıldı; `training/veri_birlestir.py` → `~/veri_v2` (+ `kutuphane_val/`).
- Telefon videoları dikey (döndürme 90°): OpenCV'de `CAP_PROP_ORIENTATION_AUTO` açıkça açılmalı.
- 2026-12-16: 49 yeni koridor/fakülte videosu (1080p yatay) → 1746 kare → 1.5 sn seyreltme 546 kare;
  ön etiket nano_v2_foto + Grounding DINO (`gdino` ortamı) birleşimi; Claude 458 kolay karedeki
  1694 kutuyu sınıf ızgaralarıyla gözden geçirdi (304 sil, 90 sınıf düzeltme) → 366 kare
  `~/cekimler/v3_otomatik`; 180 zor kare kullanıcıya. Label Studio kullanıcıya zor geldi → X-AnyLabeling
  (`xal` conda ortamı, 4.3.4). Bu çekimlerde bookshelf ve sofa yok.
- Etiket kuralları (kullanıcı onayı): duyuru panosu (içinde foto olsa da) tek **notice_board**, içi
  etiketlenmez; afiş/poster/çerçeveli resim **painting**; kat/yön levhası ve beyaz tahta etiketlenmez;
  çok bölmeli pencerede her çerçeveye bir **window**; her nesneye tek kutu, tek sınıf; kutular dik
  (döndürme yok); gözden kaçan yüze `yuz` kutusu (dışa aktarırken bulanıklaştırılır).

## Model ve veri
- YOLOX-nano-lite (TI edgeai-mmdetection), giriş 416×416, TI COCO ön-eğitimli ağırlıklardan ince ayar.
  Config: `training/configs/yolox_nano_lite_ciceo.py` (ayarlar ortam değişkenleriyle; varsayılan
  60 epoch, batch 32, lr 0.005, son 10 epoch mozaiksiz).
- Model boyu kararı (onaylı): ilk tur nano-lite 416; veri hazır olunca aynı veriyle s-lite (gerekirse
  tiny-lite) eğitilip kartta karşılaştırılır. Seçim: ≥10 FPS'yi koruyanlar arasında mAP@0.5'i en
  yüksek olan. Boy değiştirmek yalnızca config değişikliğidir (`configs_edgeailite/yolox/` altında
  femto…x hazır), ortam aynı kalır.
- Hedef: tüm model TIDL'de (16 bit; INT8 nano_v1'de ~0.03 mAP kaybettiriyordu). Kutu çözme + NMS, TIDL meta mimari dosyasıyla (`.prototxt`)
  hızlandırıcıda yapılır; CPU'da yalnızca ön işleme. CPU'ya düşen katmanları raporla.
- Sınıflar (13, sıra = sınıf no): tek kaynak `test-seti/siniflar.txt`; `src/degerlendir.py` içindeki
  `SINIFLAR` aynı sırada tutulur. Yeni sınıf eklenirse sınıf no'ları kaymasın diye listenin SONUNA.
- Veri: Open Images + COCO'dan indirilen hazır veri (`~/veri`, 22.375 görüntü, YOLO txt + COCO JSON)
  + ileride kendi kütüphane çekimlerimiz (asıl veri). printer sınıfı zayıf (206 görüntü).
- test-seti/ görüntüleri eğitimde **asla** kullanılmaz; en fazla 500 örnek; farklı gün/bölüm/mekândan.
- Metrik: mAP@0.5. `sonuc.json` biçimi `olcum/README.md`'deki gibidir.
- Repo dışındaki model dosyaları yalnızca HuggingFace/Kaggle'da; `model/indir.txt`'ye SHA256 ile yazılır.

## Geliştirme makinesi ve iş hattı
Eğitim, dışa aktarma ve derleme geliştirme makinesinde yapılır (Ubuntu, glibc 2.43, sistem Python'u
3.14, RTX 4050 Laptop 6 GB). İki ayrı conda ortamı var; sürümleri çakıştığı için birleştirilmez:
- `ti-mmdet` (Python 3.10, torch 2.4.0+cu121, mmcv 2.2.0, onnx 1.16.1): eğitim + ONNX dışa aktarma.
  TI deposu `~/edgeai-tensorlab`. Kurulum: `training/egitim_ortami_kur.sh`.
- `tidl` (Python 3.10, edgeai-tidl-tools **11_00_06_00**, SOC=am67a, onnxruntime-tidl 1.15.0,
  onnx 1.14.0, numpy 1.23.0): TIDL derleme. Depo `~/edgeai-tidl-tools`, araçlar
  `~/edgeai-tidl-tools/tools/AM67A/tidl_tools` (= `TIDL_TOOLS_PATH`, `LD_LIBRARY_PATH`'e de eklenir).
  Kurulum: `training/tidl_ortami_kur.sh` (TI setup.sh'ın iki sorununu da düzeltir: onnx-graphsurgeon
  seyrek klon, onnxruntime .so'sundaki execstack işareti).
- Derleme seçeneklerinde `advanced_options:c7x_firmware_version` = `11_00_00_00` (kartın C7x
  firmware'i; kaynak: forum başlığı 984, yetkili cevabı).

Sıra (betikler `training/` altında):
1. `veri_indir.py` → `~/veri` (YOLO biçimi) · 2. `coco_json_yap.py` → `~/veri/annotations/*.json`
3. `egitim.sh <ad>` → `~/egitim/calismalar/<ad>/`
4. `onnx_aktar.sh <ckpt.pth>` → `~/egitim/aktarim/<ad>/` (`.onnx` + `.prototxt` + `sha256.txt`)
5. `onnx_dogrula.py --model <onnx> --adet 0`: `tidl` ortamıyla çalışır (`ti-mmdet`'te onnxruntime
   yok); ONNX'in val mAP@0.5'i eğitim logundakine yakın çıkmalı
6. `tidl_derle.py <aktarim_dizini>` (`tidl` ortamı, ~9 dk) → `<aktarim>/tidl/artifacts/` (kart için)
7. `onnx_dogrula.py --model <tidl>/model.onnx --artifacts <tidl>/artifacts --adet 500`: derlenmiş model doğruluğu
   (PC benzetimi, ~1 sn/görüntü)
- TIDL betikleri `LD_LIBRARY_PATH`/`TIDL_TOOLS_PATH`'i kendileri ayarlar (`training/tidl_ortak.py`).
- Güven eşiği: `.prototxt`'teki `confidence_threshold`'un altındaki kutular TIDL'den hiç gelmez.
  `tidl_derle.py --guven-esigi` (varsayılan 0.05) mAP için düşük tutar (0.3'te mAP 0.57 → 0.44 düşüyordu);
  canlı gösterimde `cikarim.py` kendi eşiğini ayrıca uygular.
- ONNX IR sürümü: kart ve TIDL araçları onnxruntime 1.15 (en çok IR 9). `onnx_aktar.sh` IR'yi 8'e indirir;
  ONNX'i başka yoldan üretirsen IR ≤ 9 ve opset ≤ 17 olduğunu kontrol et.
- Uzun işler arka planda çalıştırılır, çıktı `~/egitim/loglar/` ya da çalışma klasörüne `tee` ile yazılır.
- İnternet bağlantısı yavaş ve zaman zaman kopuyor: büyük depoları tam klonlama (seyrek/sığ klon kullan),
  indirme adımlarını yeniden başlatılabilir yaz.

## Hedef ortam (referans, değerlendirme)
- Kart: T3 Gemstone O1 (TI AM67A / J722S), C7x DSP + MMA hızlandırıcı (TIDL).
- T3 Gemstone OS Minimal v2026.1 (Ubuntu 22.04), **Python 3.10**, t3-gem-o1-edgeai 11.0.
  Karttaki kod Python 3.10 ile uyumlu olmalı.
- `degerlendir.sh` **internetsiz**, root olarak, `/opt/t3-edgeai-env` ortamında, süre sınırıyla çalışır.
  Çalışma anında indirme yapılmaz; her şey kurulumda (requirements.txt, apt.txt, model/indir.txt,
  kurulum.sh) hazırlanır.
- Sanal ortam `--system-site-packages` ile açılır: numpy, cv2, onnxruntime gibi hazır paketleri
  requirements.txt'ye yazma. Özellikle pip'ten onnxruntime kurma; TIDL destekli onnxruntime'ın önüne geçer.
- Referans sürümler (kurulum sonrası): `t3-gem-o1-edgeai 11.0-3`, `arm-tidl-j722s 11.0.0-2`,
  `t3-onnxruntime 1.15.0-3`; ortamda numpy 1.26.4, cv2 4.5.4, onnxruntime 1.15.0.

## Kendi kartımız (O1, no 0377) — kurulum notları
- Güç/veri: kartın **J1** USB-C'si (yeşil klemens J4'ün yanı; "Güç ve Konsol"). Dizüstü USB-A'dan ve
  USB-A adaptörden güç almadı; USB-C ↔ USB-C kabloyla dizüstü USB-C'den çalışıyor. **İlk C-C kablo
  yalnızca şarj kablosuydu** (kernel "high-speed device" görüp `error -71` veriyordu); veri destekli
  kabloyla düzeldi. -71 görülürse önce kabloyu değiştir.
- Mandallar (kartın arkası, "BOOT MODE 0-15", sol SW2 = bit 0–7, sağ SW3 = bit 8–15; ON = "ON" yazısına
  doğru): **DFU** SW2 1,2,5,7 ON; **eMMC** SW2 1,2,4,7 ON; SW3 hep OFF. Mandal yalnızca güç kesikken.
- DFU'da `0451:6165 "J7AEN DFU"` görünür; ROM ~60 sn'de bir kendini yeniler (normal).
- LED: J1/J24 yanı yeşil = USB gücü normal; HDMI (J17) yanı PWR kırmızı/ACT yeşil yanıp sönme = OS açık;
  iki turuncu sürekli = boot'ta bekliyor (DFU'da beklenen). Güç düğmesi SW1 (sol kenar; 15 sn + kısa bas).
- Imager: `~/kart_kurulum/T3-Gemstone-Imager-1.2.0.AppImage --appimage-extract-and-run` (libfuse2 yok);
  `libopengl0` gerekti (kullanıcı kurdu). Imager listesinde yalnızca v2026.3 var; referans v2026.1 Minimal
  `~/kart_kurulum/gemstone-minimal-v2026.1-ubuntu-jammy-t3-gem-o1.img.xz` "Use custom" ile yazıldı.
  Özelleştirme: hostname gemstone, parola (kullanıcıda), SSH + Gadgets açık, Wi-Fi YOK, disk şifreleme YOK.
- Ağ: PC eduroam'da (`wlp3s0`, 10.203.x; kurumsal, Imager'a yazılamaz). Kart interneti PC paylaşımıyla.
- Yazılım (2026-12-20): t3-gem-o1-edgeai 11.0-3 tam kurulu (`ii`), onnxruntime-tidl 1.15.0, numpy 1.26.4, cv2 4.5.4;
  sudo şifresiz. USB kamera sürücüsü Minimal imajda yok → `kernel-module-uvcvideo-6.12.24-ti` (+uvc,
  +videobuf2-vmalloc) kuruldu; kamera `/dev/video2` (`/dev/video0-1` wave5 kodlayıcı). Kurulumdan sonra
  TIDL asılı kalırsa (IPC c7x_2 TX channel hatası) önce **reboot**. `79000000.r5f offline` normal.
- Ağ: eduroam `t3gemstone.org`'u (apt deposu + docs) TLS'de kesiyor ve dış DNS'i engelliyor. Karta internet
  gerekirse: PC'de kullanıcı `sysctl ip_forward=1` + `iptables -t nat ... MASQUERADE` + `ufw route allow`;
  kartta `ip route replace default via 192.168.7.59 dev usb0` + `resolvectl dns usb0 194.27.156.226
  194.27.156.227` + `resolvectl domain usb0 '~.'`. T3 paketleri için hotspot ya da .deb'i PC'de indirip scp.
  İş bitince kartta `ip route del default` + `resolvectl revert usb0`.
- Forum referansları: 986 (hiç LED yoksa güç/kablo), 924 (USB-C PD 9V/3A, değilse 5V/3A), 873/959 (DFU).

## Uzak erişim kartları (randevu sistemi)
- Uzak kartlara Claude bağlanmaz: kartta çalışacak adımlar için kullanıcıya komutu ver, çıktıyı iste.
  (Kendi kartımıza ise kullanıcı `ssh-copy-id` yaptıktan sonra Claude SSH ile bağlanabilir.)
  Kartta tam ölçüm (kullanıcı çalıştırır): `sudo python3 olcum/calistir.py --takim ciceo`
- Kartlar **Desktop** imajıyla gelir (Edge AI paketi yok, C7x'ler `offline`, `cv2`/`onnxruntime` yok).
  Her randevuda: `sudo apt update && sudo apt install t3-gem-o1-edgeai`, sonra `sudo reboot`
  (yetkiliye göre kural ihlali değil). Reboot sonrası kurulum kalıyor; iki C7x `running`,
  `TIDLExecutionProvider` var. Yardımcılar: `~/durum.sh`, `~/kur.sh`.
- `/boot/uEnv.txt`'ye **elle** dokunma: yasak. Paket overlay'i eklemediyse dur, kullanıcıya bildir.
- `/home` randevular arasında korunur (en fazla 2 GB); gerisi randevu sonunda silinir. Son 5 dakikada
  erişim kapanır. Haftalık kota 80 saat.
- Oturum ekranı kaydedilir: kullanıcıya kartta token/şifre yazdıracak bir adım önerme.
- Desktop imajındaki sonuçlar referans değildir; teslim öncesi son deneme Minimal v2026.1 +
  t3-gem-o1-edgeai 11.0 kurulu bir kartta.

## Sensörler
- Kamera: USB (UVC), Everest SC-HD03 (1080p). CSI yolu kullanılmaz.
- IMU ICM-20948: SPI, `/dev/spidev0.3` (≤7 MHz), kernel sürücüsü yok, WHO_AM_I = 0xEA. Okuma
  `src/imu.py` (saf Python spidev ioctl). pip `spidev` kullanma (derleme ister, değerlendirme
  internetsiz). Kullanıcı `spi` grubunda, sudo gerekmez. LPS22DF barometre (`spidev0.1`) şimdilik
  kullanılmıyor.

## Klasör yapısı
- `src/tespit.py`: `Tespitci` (model yükleme, ön işleme, çıkarım; TIDL yoksa CPU). Ortak kod.
- `src/degerlendir.py`: test-seti (`goruntuler/`, `etiketler/`, `siniflar.txt`) üzerinde mAP@0.5,
  sınıf başına AP, gecikme, FPS; sonuc.json yazar. Varsayılan model `model/model.onnx` + `model/artifacts/`.
- `src/imu.py`: ICM-20948 okuyucu (±4 g / ±500 °/s, DLPF ~24 Hz); doğrudan çalıştırılınca hız testi.
- `src/cikarim.py` (**zorunlu**: şartname en az bir çevre birimi istiyor): kameradan canlı tespit;
  `--kaynak` kamera/video, `--kaydet`, `--jsonl` (kare başı tespitler). Kartta henüz denenmedi.
- Kendi veri hattı: `kare_cikar.py` → `on_etiket.py` (YOLOX) + `on_etiket_dino.py` (Grounding DINO,
  `gdino` ortamı; birleştirme + pano/iç içe kutu kuralları) → elle düzeltme: X-AnyLabeling
  (`xal_etiket.py hazirla` → `xal_etiketle.sh` → `xal_etiket.py al`; eski yol Label Studio:
  `etiket_sunucu.sh` + `etiket_proje.py kur/aktar --proje`) → `veri_birlestir.py` → `coco_json_yap.py`
  → `egitim.sh` (yarıda kalırsa sona `--resume`).
- Teslim: `training/model_paketle.sh` (HF'ye yüklenecek `model.onnx` + `artifacts.tar.gz` + `indir.txt`
  satırları), `kurulum.sh` (arşivi `model/artifacts/` altına açar; calistir.py indirmeden sonra çalıştırır).
- `training/`: veri hazırlama, eğitim, ONNX dışa aktarma ve TIDL betikleri (yukarıdaki iş hattı).
  `egitim.py` şablondan gelen boş dosyadır.
- `degerlendir.sh`: jürinin çalıştırdığı giriş noktası.
- `tumNotlar.txt`: günlük çalışma notları.
