# İç Mekân Tarif Raporu: Kamera ve IMU ile Kart Üzerinde Bina İçi Tarif

T3 Gemstone O1 üzerinde YOLOX-nano-lite ile iç mekân nesnelerini gerçek zamanlı tespit eden, kartın yerleşik IMU'su ile yürünen yolu izleyen ve yürüyüş sonunda yol tarifi ile kaba kroki içeren bir rapor üreten uçta yapay zekâ (Edge AI) sistemi.

## Problem ve kullanım senaryosu

Bir binayı (ör. kütüphane) ilk kez gezen biri için "girişten ~3 m yürü, sağa dön; sağda bir masa ve 6 sandalye, solda kitaplık var" gibi bir tarif çıkarmak hedeflenir. Kart, kamera ve powerbank vücuda takılı halde tek katlı bir iç mekânda yürünür. Sistem yürüyüş boyunca kameradan nesneleri tespit eder, kartın IMU'su ile adımları ve dönüşleri izler; yürüyüş bitince yol tarifi ve kuş bakışı kaba kroki içeren bir rapor üretir. Bina içinde ağ bağlantısına güvenilemeyeceği ve görüntülerin dışarı gönderilmesi gizlilik sorunu yaratacağı için tüm işlem T3 Gemstone O1 (TI AM67A - TIDL) üzerinde yerel olarak yapılır.

Proje aşamalı geliştirilir: (1) nesne tespiti, (2) IMU ile yol izi, (3) nesnelerin yola yerleştirilmesi ve kaba uzaklık/boyut, (4) rapor ve kroki. *[Tamamlanan aşamalar teslimde güncellenecek]*

## Donanım düzeneği

- **İşlemci Kartı:** T3 Gemstone O1 (TI AM67A)
- **Görüntü Sensörü:** USB kamera, Everest SC-HD03 (1080p, UVC)
- **Hareket Sensörü:** Kart üzerindeki InvenSense ICM-20948 (ivmeölçer, jiroskop, manyetometre)
- **Güç:** Powerbank *[model eklenecek]*

![Düzenek](docs/duzenek.jpg)

## Kurulum ve çalıştırma

Referans ortam: T3 Gemstone OS Minimal v2026.1 (Ubuntu 22.04) + t3-gem-o1-edgeai 11.0.

Kurulum tamamlandıktan sonra uygulama internet bağlantısı olmadan çalışmalıdır.

```bash
# Kurulum (requirements.txt, apt.txt, varsa model dosyalarının indirilmesi ve kurulum.sh)
pip install -r requirements.txt

# Uygulamayı çalıştırma
python3 src/cikarim.py

# test-seti/ ile değerlendirme (repo kök dizininden; degerlendir.sh dosyasını çalıştırır)
sudo python3 olcum/calistir.py --takim ciceo
```

## Model

- **Mimari:** YOLOX-nano-lite (Texas Instruments'ın TIDL için uyarladığı YOLOX-nano: aktivasyonlar ReLU, depthwise yerine normal evrişim), giriş boyutu 416×416 RGB
- **Model biçimi:** ONNX (TIDL 11.0 derlenmiş artefaktlar ile)
- **Model dosyaları:** `model/` klasörü altında barındırılmaktadır.
- **Görev türü:** Nesne tespiti, 13 sınıf (liste ve sıra: `test-seti/siniflar.txt`): kapı, merdiven, pencere, kitaplık, masa, sandalye, koltuk, ekran, yazıcı, çöp kutusu, duyuru panosu, tablo, saksı bitkisi
- **Başarım metriği ve gerekçesi:** `mAP@0.5`; raporun doğruluğu, nesnelerin hem doğru sınıflandırılmasına hem de konumlarının (bounding box) doğru bulunmasına bağlı olduğu için ikisini tek metrikte ölçen mAP@0.5 seçilmiştir. Yol izi için ek metrikler (`ek_metrikler`): önceden ölçülmüş bir rotada mesafe hatası (%), dönüş açısı hatası (°) ve nesne sayım doğruluğu. *[Ek metrikler ilgili aşamalar tamamlanınca eklenecek]*
- **Eğitim verisi:** Kendi çektiğimiz iç mekân videolarından ayıklanan ve elle etiketlenen kareler (YOLO `.txt`) *[çekim ve etiketleme sürüyor]*, ile açık lisanslı iki hazır veri setinden süzülen görüntüler:
  - [Open Images V7](https://storage.googleapis.com/openimages/web/index.html) (etiketler CC BY 4.0, görüntüler çoğunlukla CC BY 2.0): 16.814 görüntü.
  - [COCO 2017](https://cocodataset.org) (etiketler CC BY 4.0, görüntüler Flickr lisanslarıyla): 5.561 görüntü; yalnızca chair, couch, dining table, potted plant.
  - Toplam 22.375 görüntü (train 20.156 / val 2.219), yaklaşık 78 bin kutu. Kaynak sınıflar bizim 13 sınıfa eşlenmiştir; toplu (group-of), çizim içi (depiction) ve kalabalık (iscrowd) kutulu görüntüler atılmıştır. Her görüntünün kaynağı, lisansı ve yazarı bir manifest dosyasında tutulur. İndirme ve dönüştürme: `training/veri_indir.py` (YOLO txt) ve `training/coco_json_yap.py` (eğitim için COCO JSON). Veri seti boyutu nedeniyle repoya eklenmemiştir; betiklerle yeniden üretilebilir.
- **Test verisi:** Eğitimde hiçbir aşamada kullanılmayan, farklı bir gün/bölüm ya da mekânda çekilmiş en fazla 500 görüntü (`test-seti/` altında YOLO biçiminde).
- **Eğitim süreci:** COCO üzerinde önceden eğitilmiş YOLOX-nano-lite ağırlıkları üzerinden ince ayar (*fine-tuning*) yapılmıştır. Eğitim, GPU'lu bir geliştirme bilgisayarında TI'nin [edgeai-mmdetection](https://github.com/TexasInstruments/edgeai-tensorlab/tree/main/edgeai-mmdetection) aracıyla yapılır (ortam kurulumu: `training/egitim_ortami_kur.sh`); veri hazırlama, eğitim ve ONNX dışa aktarma betikleri `training/` klasörü altındadır.
- **Hızlandırıcıya derleme:** PyTorch modeli ONNX formatına aktarılmış, kalibrasyon alt kümesi kullanılarak TI Edge AI / TIDL 11.0 araç zinciri ile 16 bit kuantizasyon uygulanıp C7x/MMA hızlandırıcısına derlenmiştir (INT8 denenmiş, mAP@0.5'i ~0.03 düşürdüğü için 16 bit seçilmiştir).
- **Hızlandırıcıda / CPU da çalışan kısım:** Evrişimli omurga (CSPDarknet) ve özellik piramidi (PAFPN) katmanları TIDL hızlandırıcısında (C7x DSP + MMA) çalışır; kutu çözme ve NMS (Non-Maximum Suppression) de TIDL meta mimari dosyasıyla hızlandırıcıda yapılır. CPU'da yalnızca görüntü ön işleme çalışır (269 düğümün tamamı C7x'te).
- **Hazır model kullanıldıysa:** TI edgeai-modelzoo'daki COCO ile eğitilmiş YOLOX-nano-lite ağırlıkları (`od-8200`); mimari Megvii YOLOX'a dayanır.

## Sonuçlar

`olcum/calistir.py` ile `test-seti/` üzerinde elde edilen sonuçlar (`sonuc.json`).

| | Değer |
|---|---|
| mAP@0.5 | *[Eğitim ve kart ölçümü sonrası doldurulacak]* |
| FPS | *[Eğitim ve kart ölçümü sonrası doldurulacak]* |
| Gecikme ortalama / p95 (ms) | *[Eğitim ve kart ölçümü sonrası doldurulacak]* |

## Demo videosu

*[Kart ulaştığında 30–90 saniyelik kesintisiz canlı çalışma videosunun YouTube bağlantısı eklenecek]*

## Bu yarışmadaki katkı

Proje bu yarışma için geliştirilmiştir.

## Kullanılan yapay zekâ araçları

Kod iskeleti oluşturma, veri bölme betikleri ve dokümantasyon düzenleme süreçlerinde büyük dil modeli (LLM) asistanlarından yararlanılmıştır.

## Takım ve lisans

- **Takım:** ciceo
- **Takım Kaptanı:** ciceoo
- **Üyeler:** Yok
- **Danışman:** Yok
- **Lisans:** Bu repodaki çalışmalar referans repodaki lisans koşullarına tabidir; [LICENSE](LICENSE) dosyasına bakın.
- **Üçüncü taraf model, veri seti ve kütüphaneler:**
  - *YOLOX* (Megvii) — Lisans: Apache-2.0
  - *edgeai-tensorlab* (Texas Instruments; edgeai-mmdetection, edgeai-modeloptimization, YOLOX-nano-lite) — Lisans: BSD-3-Clause; dayandığı *mmdetection* (OpenMMLab) — Lisans: Apache-2.0
  - *OpenCV, NumPy, ONNX Runtime* — Lisans: Apache-2.0 / BSD-3-Clause
