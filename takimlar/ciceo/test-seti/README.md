# test-seti/

Jüri Heyeti'nin modeli test etmesi için test verisi ([Test Seti Biçimleri](https://docs.t3gemstone.org/tr/competitions/t3-gemstone-challenge/edge-ai/test-set-formats), nesne tespiti):

- `goruntuler/<ad>.jpg`: 167 görüntü, 1920×1080
- `etiketler/<ad>.txt`: YOLO biçimi, satır başına `sinif_no x_merkez y_merkez genislik yukseklik` (0–1); nesne yoksa dosya boş (3 görüntü)
- `siniflar.txt`: 13 sınıf, satır sırası = sınıf numarası

Kaynak: ana kütüphanenin eğitim çekimlerinde bulunmayan bir bölümü, 20 Aralık 2026'da çekilen 20 video. Bu görüntüler eğitimde ve doğrulamada kullanılmamıştır (şartname md. 5). Yüzler bulanıklaştırılmıştır; kişisel veri içermez (şartname md. 8).

Kutu sayıları: chair 374, table 207, bookshelf 139, monitor 125, window 113, door 100, trash_can 60, notice_board 13, stairs 7, painting 4. sofa, printer ve potted_plant bu bölümde bulunmadığı için sette yoktur; mAP yalnızca sette bulunan sınıflar üzerinden hesaplanır.

Hazırlanışı ve sonuçlar için takımın README'sindeki "Test verisi" ve "Sonuçlar" bölümlerine bakın.
