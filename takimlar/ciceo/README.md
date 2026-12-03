# Otonom Kara Aracı İçin Gerçek Zamanlı Yol ve Saha Engeli Tespiti

T3 Gemstone O1 üzerinde YOLOX-nano-lite modeli kullanarak otonom kara araçları ve mobil robotlar için gerçek zamanlı yol ve saha engeli tespiti yapan uçta yapay zekâ (Edge AI) sistemi.

## Problem ve kullanım senaryosu

Otonom kara araçları (İKA) ve mobil robotların saha operasyonlarında trafik konisi, yol dubası, bariyer ve çit gibi statik engelleri milisaniyeler içinde algılaması gerekir. Saha ortamlarında ağ bağlantısının kesintili olması ve yüksek çözünürlüklü kamera görüntülerinin buluta aktarılmasının yaratacağı ağ gecikmesi (latency) çarpışma riskini artırır. Bu nedenle görüntü işleme ve çıkarım süreci harici sunuculara ihtiyaç duymadan, düşük güç tüketimi ve yüksek hız sunan T3 Gemstone O1 (TI AM67A - TIDL) üzerinde tamamen yerel olarak çalıştırılmaktadır.

## Donanım düzeneği

- **İşlemci Kartı:** T3 Gemstone O1 (TI AM67A)
- **Görüntü Sensörü:** USB Kamera (UVC uyumlu, USB bağlantısı) — *[Kart ulaştığında kullanılan tam kamera modeli eklenecek]*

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
- **Görev türü:** Nesne tespiti (6 sınıf: `cone`, `delineator`, `jersey barrier`, `curve mirror`, `transformer box`, `fence`)
- **Başarım metriği ve gerekçesi:** `mAP@0.5`; otonom araç navigasyonunda engellerin hem doğru sınıflandırılmasını hem de konumlarının (bounding box) yüksek örtüşme oranıyla tespit edilmesini tek metrikte ölçtüğü için tercih edilmiştir.
- **Eğitim verisi:** Kaggle *AR Traffic Objects* veri seti (toplam ~2.83 GB, YOLO `.txt` etiket biçimi, lisans: `CDLA-Sharing-1.0` — `[https://cdla.io/sharing-1-0/](https://cdla.io/sharing-1-0/)`). Eğitim ve doğrulama alt kümeleri kullanılmıştır.
- **Test verisi:** *AR Traffic Objects* veri setinin gerçek saha görüntülerinden (`test_real_files`) ayrılan ve model eğitiminde hiçbir aşamada kullanılmayan izole alt küme (`test-seti/` klasörü altında YOLO formatında).
- **Eğitim süreci:** COCO üzerinde önceden eğitilmiş YOLOX-nano-lite ağırlıkları üzerinden ince ayar (*fine-tuning*) yapılmıştır. Eğitim, GPU'lu bir geliştirme bilgisayarında TI'nin [edgeai-mmdetection](https://github.com/TexasInstruments/edgeai-tensorlab/tree/main/edgeai-mmdetection) aracıyla yapılır (ortam kurulumu: `training/egitim_ortami_kur.sh`); veri hazırlama, eğitim ve ONNX dışa aktarma betikleri `training/` klasörü altındadır.
- **Hızlandırıcıya derleme:** PyTorch modeli ONNX formatına aktarılmış, kalibrasyon alt kümesi kullanılarak TI Edge AI / TIDL 11.0 araç zinciri ile INT8 kuantizasyon uygulanıp C7x/MMA hızlandırıcısına derlenmiştir.
- **Hızlandırıcıda / CPU da çalışan kısım:** Evrişimli omurga (CSPDarknet) ve özellik piramidi (PAFPN) katmanları TIDL hızlandırıcısında (C7x DSP + MMA), görüntü ön işleme ve NMS (Non-Maximum Suppression) son işlemleri CPU üzerinde çalışmaktadır.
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
  - *AR Traffic Objects* Veri Seti (Kaggle) — Lisans: CDLA-Sharing-1.0
  - *YOLOX* (Megvii) — Lisans: Apache-2.0
  - *edgeai-tensorlab* (Texas Instruments; edgeai-mmdetection, edgeai-modeloptimization, YOLOX-nano-lite) — Lisans: BSD-3-Clause; dayandığı *mmdetection* (OpenMMLab) — Lisans: Apache-2.0
  - *OpenCV, NumPy, ONNX Runtime* — Lisans: Apache-2.0 / BSD-3-Clause
