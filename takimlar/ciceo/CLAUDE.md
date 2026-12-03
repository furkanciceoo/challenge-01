# Proje: T3 Gemstone Challenge · Edge AI — takım "ciceo"

Otonom kara araçları için gerçek zamanlı yol ve saha engeli tespiti. Çıkarım tamamen T3 Gemstone O1
kartında yapılır; harici hızlandırıcı, uzak sunucu ya da bulut kullanılamaz.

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
- Reboot sonrası kurulumun kalıp kalmadığı henüz doğrulanmadı (kartta `fresh_root` var). Doğrulanınca
  burayı güncelle.
- `/home` randevular arasında korunur (en fazla 2 GB); dışındaki her şey randevu sonunda silinir.
  Kalıcı betik ve notlar `~/` altına. Son 5 dakikada erişim kapanır. Haftalık kota 80 saat.
- Oturum ekranı kaydedilir: kullanıcıya kartta token/şifre yazdıracak bir adım önerme.
- Desktop imajında alınan sonuçlar referans ortam değildir; teslim öncesi son deneme Minimal
  v2026.1 + t3-gem-o1-edgeai 11.0 kurulu bir kartta (kendi kartımız ya da istenirse hazır kart).

## Model ve metrik
- YOLOX-nano-lite (TI), giriş 416×416, 6 sınıf (sıra önemli):
  `cone, delineator, jersey barrier, curve mirror, transformer box, fence`
- Veri: Kaggle AR Traffic Objects (YOLO txt etiketleri). Test seti `test_real_files`'tan ayrılır;
  test-seti/ görüntüleri eğitimde **asla** kullanılmaz.
- Metrik: mAP@0.5. `sonuc.json` biçimi `olcum/README.md`'deki gibidir.
- Eğitim: TI edgeai-tensorlab (`~/edgeai-tensorlab`, edgeai-mmdetection), conda ortamı `ti-mmdet`
  (Python 3.10, torch 2.4.0+cu121, mmcv 2.2.0). Kurulum: `training/egitim_ortami_kur.sh`.
  Config: `configs_edgeailite/yolox/yolox_nano_lite.py`. `~/YOLOX` (Megvii) kullanılmaz: lite değil.
- Hedef: omurga + PAFPN TIDL'de (INT8), ön işleme ve NMS CPU'da. CPU'ya düşen katmanları raporla.
- Repo dışındaki model dosyaları yalnızca HuggingFace/Kaggle'da; `model/indir.txt`'ye SHA256 ile yazılır.

## Klasör yapısı
- `src/degerlendir.py`: test-seti üzerinde mAP@0.5, gecikme, FPS ölçer; sonuc.json yazar.
- `src/cikarim.py` (yazılacak): kameradan canlı tespit uygulaması.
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
