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

## Model ve metrik
- YOLOX-nano, giriş 416×416, 6 sınıf (sıra önemli):
  `cone, delineator, jersey barrier, curve mirror, transformer box, fence`
- Veri: Kaggle AR Traffic Objects (YOLO txt etiketleri). Test seti `test_real_files`'tan ayrılır;
  test-seti/ görüntüleri eğitimde **asla** kullanılmaz.
- Metrik: mAP@0.5. `sonuc.json` biçimi `olcum/README.md`'deki gibidir.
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
