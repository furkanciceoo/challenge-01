# İç Mekân Tarif Raporu: Kamera ve IMU ile Kart Üzerinde Bina İçi Tarif

T3 Gemstone O1 üzerinde, iç mekân nesnelerini (kapı, merdiven, pencere, masa, sandalye, ekran vb.) USB kameradan gerçek zamanlı tespit eden uçta yapay zekâ (Edge AI) sistemi. Model YOLOX-nano-lite'tır, 16 bit TIDL ile derlenmiştir ve tamamı kartın C7x/MMA hızlandırıcısında çalışır.

**Şu anki aşama yalnızca nesne tespitidir.** Projenin adı nihai hedefi anlatır: sonraki aşamada bu tespitler kartın IMU'su ile izlenen yürüyüş yoluyla birleştirilip bina içi yol tarifi ve kaba kroki içeren bir **tarif raporu** üretilecektir.

**Teslimdeki durum:** 1. aşama (nesne tespiti; model, kartta canlı çıkarım ve değerlendirme) tamamlanmıştır. IMU'nun kartta SPI üzerinden erişilebildiği doğrulanmış ve okuyucusu (`src/imu.py`) yazılmıştır, ancak okuyucu kartta henüz çalıştırılmamıştır; yol izi, nesnelerin yola yerleştirilmesi ve rapor/kroki aşamaları (2–4) bu teslime yetişmemiştir.

## Problem ve kullanım senaryosu

Bir binayı (ör. kütüphane) ilk kez gezen biri için "girişten ~3 m yürü, sağa dön; sağda bir masa ve 6 sandalye, solda kitaplık var" gibi bir tarif çıkarmak hedeflenir. Hedef senaryoda kart ve kamera taşınabilir bir düzenekle tek katlı bir iç mekânda gezdirilir; sistem yürüyüş boyunca kameradan nesneleri tespit eder. Bina içinde ağ bağlantısına güvenilemeyeceği ve görüntülerin dışarı gönderilmesi gizlilik sorunu yaratacağı için tüm işlem T3 Gemstone O1 (TI AM67A, TIDL) üzerinde yerel olarak yapılır.

Proje aşamalı tasarlanmıştır; her aşama kendi başına çalışır:

1. **Nesne tespiti** (tamamlandı): 13 iç mekân sınıfı, kartta canlı çıkarım ve test seti üzerinde mAP@0.5.
2. **Yol izi (IMU):** adım sayma (ivmeölçer) ve dönüşler (jiroskop). Sensör kartta doğrulandı (WHO_AM_I) ve okuyucu kodu yazıldı; okuyucu kartta denenmedi, yol izi algoritması yapılmadı.
3. **Nesneleri yola yerleştirme:** sağ/sol/önde, kaba uzaklık ve boyut, aynı nesneyi tekrar saymamak için takip. Yapılmadı.
4. **Rapor ve kroki:** şablonla metin ve kuş bakışı çizim. Yapılmadı.

## Donanım düzeneği

- **İşlemci Kartı:** T3 Gemstone O1 (TI AM67A)
- **Görüntü Sensörü:** USB kamera, Everest SC-HD03 (1080p, UVC)
- **Hareket Sensörü:** Kart üzerindeki InvenSense ICM-20948 (ivmeölçer, jiroskop; `src/imu.py` ile SPI üzerinden okunur)
- **Güç ve bağlantı:** Kart, dizüstü bilgisayara kartın J1 USB-C girişinden bağlanır; bu tek kablo hem gücü verir hem de kart ile PC arasında yerel bir USB ağı kurar (kart 192.168.7.2). İnternet bağlantısı yoktur.

Düzenek: USB kamera karta takılıdır; kamera elde tutulup sabit bir eksen etrafında döndürülerek çevredeki nesneler gösterilir. Çıkarımın tamamı kartta yapılır. Kart, çizimli kareleri USB ağı üzerinden yayınlar (`src/cikarim.py --yayin`), PC yalnızca bu görüntüyü tarayıcıda gösterir; PC'de model çalışmaz.

![Düzenek](docs/duzenek.jpg)

## Kurulum ve çalıştırma

Referans ortam: T3 Gemstone OS Minimal v2026.1 (Ubuntu 22.04) + t3-gem-o1-edgeai 11.0.

Ek Python ya da sistem paketi gerekmez: numpy, OpenCV ve TIDL destekli onnxruntime Edge AI ortamında hazır gelir (`requirements.txt` ve `apt.txt` bu yüzden boştur; pip'ten onnxruntime kurulması TIDL'yi devre dışı bırakır). Model dosyaları `model/indir.txt`'deki adreslerden SHA256 doğrulamasıyla indirilir; `kurulum.sh` TIDL artefakt arşivini `model/artifacts/` altına açar. Kurulumdan sonra uygulama internet bağlantısı olmadan çalışır.

Canlı kamera için: Minimal imajda USB kamera (UVC) sürücüsü yoktur; bir kez `sudo apt install kernel-module-uvcvideo-6.12.24-ti` ile kurulur (`sudo modprobe uvcvideo` ya da yeniden başlatma). Kamera `/dev/videoN` olarak görünür (kartın kendi video kodlayıcısı `/dev/video0-1`'i kullandığından kamera genellikle `/dev/video2`'dir; `v4l2-ctl --list-devices`). Test seti değerlendirmesi kamerayı kullanmaz, bu paket ona gerekmez.

TIDL hızlandırıcısı `/dev/mem` erişimi istediği için çıkarım root olarak, Edge AI ortamı yüklenerek çalıştırılır.

```bash
# Kurulum (takımın klasöründen; requirements.txt ve apt.txt boş): model dosyalarını indir, SHA256 doğrula, artefaktları aç
while read -r ad url sha; do curl -fL -o "model/$ad" "$url" && echo "$sha  model/$ad" | sha256sum -c; done < model/indir.txt
bash kurulum.sh

# test-seti/ ile değerlendirme (repo kök dizininden; model indirme, kurulum.sh ve degerlendir.sh'ı çalıştırır)
sudo python3 olcum/calistir.py --takim ciceo

# Canlı çıkarım: USB kameradan tespit (takımın klasöründen, kurulumdan sonra)
sudo bash -c "source /opt/t3-edgeai-env && python3 src/cikarim.py --kaynak 0"

# Kart USB ile PC'ye bağlıyken: tespit kartta, görüntü PC tarayıcısında http://192.168.7.2:8080
sudo bash -c "source /opt/t3-edgeai-env && python3 src/cikarim.py --kaynak /dev/video2 --yayin 8080"

# Ekran yoksa (SSH): çizimli videoyu ve kare başına tespitleri dosyaya yaz
sudo bash -c "source /opt/t3-edgeai-env && python3 src/cikarim.py --kaynak 0 --kaydet cikti.mp4 --jsonl tespitler.jsonl"

# IMU testi: 10 saniye, 100 Hz okuma
python3 src/imu.py --sure 10 --hiz 100 --csv imu.csv
```

Kod yapısı: `src/tespit.py` (model yükleme, ön işleme, çıkarım; TIDL yoksa CPU), `src/degerlendir.py` (test seti üzerinde mAP@0.5, sınıf başına AP, gecikme, FPS; `sonuc.json`), `src/cikarim.py` (canlı kamera; pencere, video kaydı ya da USB ağı üzerinden MJPEG yayını, yalnızca standart kütüphane ile), `src/imu.py` (ICM-20948 okuyucu).

## Model

- **Mimari:** YOLOX-nano-lite (Texas Instruments'ın TIDL için uyarladığı YOLOX-nano: aktivasyonlar ReLU, depthwise yerine normal evrişim), giriş 416×416. Görüntü oran korunarak küçültülür, kalan alan dolgu ile tamamlanır.
- **Model biçimi:** ONNX + TIDL 11.0 derlenmiş artefaktlar (16 bit).
- **Model dosyaları:** HuggingFace: [ciceoo/ciceo-ic-mekan-yolox](https://huggingface.co/ciceoo/ciceo-ic-mekan-yolox) (`model.onnx`, `artifacts.tar.gz`); adresler ve SHA256 özetleri `model/indir.txt` içindedir.
- **Görev türü:** Nesne tespiti, 13 sınıf (liste ve sıra: `test-seti/siniflar.txt`): kapı, merdiven, pencere, kitaplık, masa, sandalye, koltuk, ekran, yazıcı, çöp kutusu, duyuru panosu, tablo, saksı bitkisi.
- **Başarım metriği ve gerekçesi:** `mAP@0.5`. Tarifin doğruluğu nesnelerin hem doğru sınıflandırılmasına hem de görüntüdeki konumlarının (sağ/sol/önde) doğru bulunmasına bağlıdır; mAP@0.5 ikisini tek metrikte ölçer. 0.5 IoU eşiği, tarif için yeterli konum hassasiyetini verir ve kutu sınırları belirsiz nesnelerde (pencere, pano) etiketleyiciler arası farkı aşırı cezalandırmaz.
- **Eğitim verisi:** Toplam 25.177 görüntü (eğitim 22.848, doğrulama 2.329), YOLO `.txt` ve COCO JSON biçiminde:
  - **Hazır veri (açık lisanslı):** [Open Images V7](https://storage.googleapis.com/openimages/web/index.html) (etiketler CC BY 4.0, görüntüler çoğunlukla CC BY 2.0) ve [COCO 2017](https://cocodataset.org) (etiketler CC BY 4.0, görüntüler Flickr lisanslarıyla; yalnızca chair, couch, dining table, potted plant) setlerinden süzülen 22.375 görüntü, yaklaşık 78 bin kutu. Kaynak sınıflar bizim 13 sınıfa eşlenmiş; toplu (group-of), çizim içi (depiction) ve kalabalık (iscrowd) kutulu görüntüler atılmıştır. Her görüntünün kaynağı, lisansı ve yazarı bir manifest dosyasında tutulur. İndirme ve dönüştürme: `training/veri_indir.py`, `training/coco_json_yap.py`.
  - **Kendi çekimlerimiz:** Kütüphane ve fakülte koridorlarında telefonla çekilmiş 783 görüntü: 417 fotoğraf (14 Aralık, 4160×3120, uzun kenarı 1280'e küçültülmüş) ve 49 videodan (1080p) seçilen 366 kare. Etiketleme yarı otomatiktir: Grounding DINO ve kendi modelimizle ön etiket, ardından sınıf ızgaralarıyla kutu kutu gözden geçirme ve düzeltme. Etiket kuralları: duyuru panosu tek kutu, afiş/poster "tablo", çok bölmeli pencerede her çerçeve ayrı "pencere", yön levhası ve beyaz tahta etiketlenmez. Tüm yüzler bulanıklaştırılmıştır (`training/kare_cikar.py`, YuNet). Kendi çekimlerimizin 673'ü eğitime (hazır verinin içinde etkisi kaybolmasın diye 4 kez çoğaltılarak), 110'u doğrulamaya ayrılmıştır. Doğrulama kümesi eğitimden farklı çekim oturumlarından (ayrı videolar ve ayrı dakikalardaki fotoğraflar) oluşur.
  - Veri seti boyutu ve kişisel veri riski nedeniyle repoya eklenmemiştir; hazır veri betiklerle yeniden üretilebilir. Kendi çekim hattı: `kare_cikar.py` → `on_etiket.py` / `on_etiket_dino.py` → elle düzeltme (`xal_etiket.py`) → `veri_birlestir.py`.
- **Test verisi:** `test-seti/` altında 167 görüntü, 1142 kutu ([Test Seti Biçimleri](https://docs.t3gemstone.org/tr/competitions/t3-gemstone-challenge/edge-ai/test-set-formats)'ne uygun: `goruntuler/*.jpg`, `etiketler/*.txt` YOLO biçimi, `siniflar.txt`). Ana kütüphanenin eğitim çekimlerinde bulunmayan bir bölümünde, 20 Aralık 2026'da telefonla çekilen 20 videodan (1080p, yatay, toplam ~5,5 dk) alınmıştır; bu görüntülerin hiçbiri eğitimde ya da doğrulamada kullanılmamıştır. Her videodan saniyede en net kare seçilmiş, bulanık ve neredeyse aynı kareler atılmış, kalan karelerin her ikincisi alınmıştır (ardışık kareler ~2 sn arayla). Etiketleme: ön etiket **yalnızca Grounding DINO** ile yapılmıştır (kendi modelimizin tahminleri test etiketlerine taraf tutmasın diye kullanılmamıştır), ardından kutular sınıf ızgaralarıyla gözden geçirilmiş ve her kare X-AnyLabeling'de elle kontrol edilip düzeltilmiştir. Etiket kuralları eğitim verisiyle aynıdır. Sınıf başına kutu: sandalye 374, masa 207, kitaplık 139, ekran 125, pencere 113, kapı 100, çöp kutusu 60, duyuru panosu 13, merdiven 7, tablo 4; bu bölümde koltuk, yazıcı ve saksı bitkisi bulunmadığı için test setinde bu üç sınıf yoktur (mAP yalnızca sette bulunan 10 sınıf üzerinden hesaplanır). Yüzler kare çıkarılırken bulanıklaştırılmış, ardından düşük eşikli ikinci bir yüz taramasıyla elle kontrol edilmiştir.
- **Eğitim süreci:** Model eğitilmiştir (ince ayar). Başlangıç noktası TI'nin COCO üzerinde eğitilmiş YOLOX-nano-lite ağırlıklarıdır. Ortam: RTX 4050 Laptop GPU, TI [edgeai-mmdetection](https://github.com/TexasInstruments/edgeai-tensorlab/tree/main/edgeai-mmdetection) (kurulum: `training/egitim_ortami_kur.sh`). Üç tur yapılmıştır:
  1. Hazır veriyle 60 epoch, lr 0.005, batch 32 (~3,8 saat).
  2. Bu modelden devamla, 417 kütüphane fotoğrafı eklenerek 20 epoch, lr 0.002 (~1,4 saat).
  3. 1. turun modelinden devamla, tüm kendi çekimlerimiz eklenerek 20 epoch, lr 0.002, son 5 epoch mozaiksiz (~4,5 saat). Teslim edilen model budur (20. epoch).

  Turlar, eğitimde kullanılmayan 110 görüntülük kütüphane doğrulama kümesinde karşılaştırılmıştır (float ONNX, mAP@0.5): 1. tur 0,483 → 2. tur 0,724 → 3. tur 0,746. Betikler: `training/egitim.sh`, ayarlar `training/configs/yolox_nano_lite_ciceo.py`.
- **Hızlandırıcıya derleme:** PyTorch modeli ONNX'e aktarılmış (`training/onnx_aktar.sh`; kart onnxruntime 1.15 ile uyum için IR 8, opset 17), ardından TI edgeai-tidl-tools 11_00_06_00 ile 25 görüntülük kalibrasyon kümesi kullanılarak **16 bit** kuantize edilip C7x/MMA için derlenmiştir (`training/tidl_derle.py`). INT8 de denenmiştir: kartta ölçümde 16 bite göre mAP@0.5'i ~0,03 düşürdüğü için 16 bit seçilmiştir (INT8 13,8 ms, 16 bit 20,7 ms model süresi; ikisi de gerçek zamanın çok üstünde).
- **Hızlandırıcıda / CPU'da çalışan kısım:** Modelin tamamı tek alt grafik olarak TIDL hızlandırıcısında (C7x DSP + MMA) çalışır; CPU'ya düşen katman yoktur. Omurga (CSPDarknet), özellik piramidi (PAFPN) ve tespit başlığına ek olarak kutu çözme ve NMS (Non-Maximum Suppression) de TIDL meta mimari dosyasıyla (`.prototxt`) hızlandırıcıda yapılır. CPU'da yalnızca görüntü ön işleme (küçültme, dolgu) ve kutuların özgün görüntü boyutuna geri ölçeklenmesi çalışır.
- **Hazır model kullanıldıysa:** TI edgeai-modelzoo'daki COCO ile eğitilmiş YOLOX-nano-lite ağırlıkları (`od-8200`, BSD-3-Clause); mimari Megvii YOLOX'a (Apache-2.0) dayanır. Bu ağırlıklar yalnızca ince ayarın başlangıç noktasıdır.

## Sonuçlar

`olcum/calistir.py` ile `test-seti/` üzerinde, T3 Gemstone O1 kartında elde edilen sonuçlar (`sonuc.json`):

| | Değer |
|---|---|
| mAP@0.5 | **0,4066** |
| FPS | **26,9** |
| Gecikme ortalama / p95 (ms) | **37,2 / 41,3** |

Ölçüm: 20 Aralık 2026, T3 Gemstone OS Minimal v2026.1 + t3-gem-o1-edgeai 11.0-3, `sudo python3 olcum/calistir.py --takim ciceo` (model HuggingFace'ten indirilip SHA256 ile doğrulandı, kurulum 4 sn, değerlendirme 26 sn, ağsız çalıştı). FPS ve gecikme uçtan ucadır: görüntünün diskten okunup çözülmesi, ön işleme, model ve kutuların geri ölçeklenmesi dahil; bunun yalnızca model kısmı ortalama **20,5 ms** (p95 21,1 ms). Gecikmenin geri kalanı CPU'da 1920×1080 JPEG çözme ve küçültmedir.

**Canlı kamerada** (SC-HD03 USB kamera, 1280×720 MJPG, `src/cikarim.py --yayin`, kutular çizilip PC'ye yayınlanırken): **~26 FPS**, kare başı 36,7 ms (model 21 ms). Kameradan kare alma ve yayın için JPEG sıkıştırma ayrı iş parçacıklarında modelle paralel yürür.

**Hızlandırıcı ile yalnız CPU karşılaştırması** (aynı kartta, aynı 167 görüntü):

| | TIDL (C7x/MMA, 16 bit) | Yalnız CPU (Cortex-A53, float) |
|---|---|---|
| mAP@0.5 | 0,4066 | 0,3983 |
| Model süresi ort. (ms) | 20,5 | 329,6 |
| Uçtan uca FPS | 26,9 | 2,9 |

Hızlandırıcı model süresini ~16 kat, uçtan uca hızı ~9 kat artırır. Doğruluk farkı (+0,008) 16 bit nicemlemenin küçük sayısal farklarından gelir; 16 bit, float modele çok yakın sonuç verir (INT8'de kayıp ~0,03 idi). CPU ile 3 FPS canlı kullanım için yetersizdir; hızlandırıcıyla gerçek zamanlı çalışılır.

**Test setinde doğruluk ayrıntısı** (kartta; TIDL'nin PC benzetimi de aynı sonucu, 0,4066, verdi): float ONNX 0,398. Skor eşiği 0,3'te kesinlik 0,70, duyarlılık 0,36. Sınıf başına AP@0.5: merdiven 0,74, çöp kutusu 0,61, pencere 0,57, sandalye 0,51, kitaplık 0,48, ekran 0,40, masa 0,40, duyuru panosu 0,17, kapı 0,15, tablo 0,03 (yalnızca 4 kutu).

Test setindeki sonuç, aşağıdaki kütüphane doğrulama kümesindekinden (0,757) belirgin biçimde düşüktür. Doğrulama kümesi eğitimle aynı günlerde ve aynı bölümlerde çekilmişti; test seti ise modelin hiç görmediği bir bölümden ve başka bir günden gelir, yani modelin yeni bir mekâna genellemesini ölçer. Hata örneklerine bakarak gördüğümüz olası nedenler: (1) bu bölümde eğitim çekimlerimizde az bulunan mobilya ve yapı öğeleri vardır (cam bölmeli çalışma masaları, kırmızı yuvarlak koltuklar, oval pencereler, ahşap kaplı kapılar); (2) kapılar sıklıkla duvarla aynı renkte ve kenardan görünür, duyuru panoları ise afişlerle karışır; (3) sahneler kalabalıktır (karede ortalama ~7 nesne, sıra sıra dizili, birbirini örten sandalye ve masalar), bu da küçük ve kısmen görünen nesnelerin kaçırılmasına yol açar (duyarlılık 0,36, kesinlik 0,70: model bulduğu nesnelerde çoğunlukla haklıdır, asıl sorun kaçırdıklarıdır). Daha fazla ve daha çeşitli mekândan kendi çekimimiz, bu farkı kapatmanın en doğrudan yoludur.

Test setinden önceki ara sonuçlar:

- **Kütüphane doğrulama kümesi** (110 görüntü, eğitimde kullanılmadı, derlenmiş 16 bit model, TIDL'nin PC benzetimiyle): **mAP@0.5 0,757**. Sınıf başına AP@0.5: ekran 0,99, çöp kutusu 0,93, kitaplık 0,90, merdiven 0,89, pencere 0,87, sandalye 0,79, masa 0,64, yazıcı 0,61, kapı 0,59, tablo 0,36 (duyuru panosu ve saksı bitkisi bu kümede yok). TIDL'nin PC benzetimi, kartla birebir aynı sonucu verir (1. tur modeliyle 500 görüntüde doğrulanmıştır).
- **Kart üzerinde hız, 1. tur modeli** (7 Aralık, 500 görüntülük doğrulama alt kümesi): yalnızca model süresi 20,7 ms; teslim edilen modelde test setinde 20,5 ms ölçüldü (yukarıda).

## Demo videosu

https://youtu.be/iDdkbbWmdUw

Videoda: kartın internete bağlı olmadığı kartın kendi terminalinde gösterilir (varsayılan rota yok, dış adrese ping başarısız), ardından `src/cikarim.py --yayin` kartta çalışırken USB kamera elde döndürülerek ana kütüphanedeki nesneler gösterilir; çizimli görüntü ve FPS PC ekranında canlı izlenir. Kayıtlı video değil, kameradan canlı görüntü işlenir; `test-seti/` görüntüleri videoda kullanılmaz, model kameranın o anda gördüğü sahneyi işler. Test seti de eğitimde kullanılmamıştır (bkz. "Test verisi"), bu yüzden modelin başarımına avantaj sağlamaz.

## Bu yarışmadaki katkı

Proje bu yarışma için geliştirilmiştir.

## Kullanılan yapay zekâ araçları

Kod yazımı (veri hattı, eğitim ve derleme betikleri, değerlendirme ve çıkarım kodu), hata ayıklama ve dokümantasyon süreçlerinde büyük dil modeli (LLM) asistanından (Claude) yararlanılmıştır. Kendi çekimlerimizin etiket kontrolünde, ön etiketlerin sınıf ızgaraları hâlinde gözden geçirilmesinde de aynı asistan kullanılmış; sonuçları kesinleşmeyen kareler eğitime alınmamıştır. Test setinde de aynı asistan ön etiketleri ızgaralarla gözden geçirip açıkça yanlış kutuları ayıklamış, emin olmadıklarını işaretlemiştir; test setinin her karesi ayrıca takım tarafından elle kontrol edilip düzeltilmiştir. Ön etiketlemede açık kaynak Grounding DINO modeli kullanılmıştır.

## Takım ve lisans

- **Takım:** ciceo
- **Takım Kaptanı:** furkanciceoo
- **Üyeler:** Yok
- **Danışman:** Yok
- **Lisans:** Bu repodaki çalışmalar referans repodaki lisans koşullarına tabidir; [LICENSE](LICENSE) dosyasına bakın. HuggingFace'teki model dosyaları MIT lisanslıdır.
- **Üçüncü taraf model, veri seti ve kütüphaneler:**
  - *YOLOX* (Megvii) — Lisans: Apache-2.0
  - *edgeai-tensorlab* (Texas Instruments; edgeai-mmdetection, edgeai-modelzoo YOLOX-nano-lite ağırlıkları) — Lisans: BSD-3-Clause; dayandığı *mmdetection* (OpenMMLab) — Lisans: Apache-2.0
  - *edgeai-tidl-tools* (Texas Instruments) — Lisans: Texas Instruments Text File License
  - *Open Images V7* (Google) — Etiketler CC BY 4.0, görüntüler CC BY 2.0
  - *COCO 2017* — Etiketler CC BY 4.0, görüntüler Flickr kullanım koşulları
  - *Grounding DINO* (IDEA Research, ön etiketleme) — Lisans: Apache-2.0
  - *YuNet* (OpenCV Zoo, yüz bulanıklaştırma) — Lisans: MIT
  - *OpenCV, NumPy, ONNX Runtime* — Lisans: Apache-2.0 / BSD-3-Clause / MIT
