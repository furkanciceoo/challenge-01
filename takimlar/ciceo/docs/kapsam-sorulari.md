# Kapsam Soruları: İç Mekân Tarif Raporu

Projenin kapsamını, kurallarını, çıktılarını ve kısıtlarını belirlemek için cevaplanacak sorular.
Her sorunun altındaki **Cevap:** satırını doldurun. Kararsız kalınan yere "?" yazın.

- 🔍 **Araştır**: cevap internette, şartnamede ya da kartın dokümanlarında aranır.
- 🧭 **Karar**: araştırma gerekmez, ekip seçer.

---

## A. Problem ve kullanım senaryosu

**A1. 🧭 Sistemi kim, ne amaçla kullanacak?**
Örnekler: görme engelli birey, binayı ilk kez gezen ziyaretçi, envanter çıkaran görevli.
Neden önemli: Raporun dili, ayrıntı düzeyi ve hangi nesnelerin "önemli" sayılacağı buna bağlı.
Cevap:

**A2. 🧭 Rapor yürüyüş bitince mi verilecek, yürürken canlı mı?**
Yalnızca sonda, yalnızca canlı (sesli ya da ekranda) ya da ikisi birden olabilir.
Neden önemli: Canlı uyarı gerçek zamanlı çalışmayı ve hız hedefini sertleştirir.
Cevap:

**A3. 🔍 Bu fikre benzeyen mevcut çalışmalar var mı?**
Arama terimleri: "indoor scene description assistive", "pedestrian dead reckoning camera object
detection", "indoor navigation report visually impaired".
Neden önemli: Hazır yöntem, veri seti ya da hata payı bilgisi bulunabilir. README'de "neden bu yöntem"
sorusunun cevabını güçlendirir.
Cevap:

---

## B. Ortam (mekân)

**B1. 🧭 Hangi mekân?**
Kütüphane, okul koridoru, ev ya da ofis gibi.
Neden önemli: Veri toplamak için oraya defalarca gitmek gerekecek. İzin, kalabalık ve çekim kısıtı var mı?
Cevap: Kütüphane (başlangıç mekânı). (2026-12-04)

**B2. 🧭 Tek kat mı? Merdiven yalnızca tespit mi edilecek, yoksa çıkılacak mı?**
Neden önemli: Kat değiştirmek yükseklik takibi gerektirir. Kartta barometre yok.
Cevap: Tek kat. Not: kartta LPS22DF barometre VAR (`spi0.1`, `lps22df-spidev`); kat değişimi ileride eklenebilir, şimdilik kullanılmıyor. (2026-12-04)

**B3. 🧭 Mekânın yaklaşık büyüklüğü ve yürüyüşün süresi?**
Örnek: 30 m koridor ve 2 oda, 2–3 dakika.
Neden önemli: Uzun yürüyüşte jiroskop ve adım hataları birikir.
Cevap:

**B4. 🧭 Işık koşulları?**
Gündüz ya da gece, pencere kenarı, loş köşeler.
Neden önemli: Ucuz kamera loş ortamda zorlanır; veri setinin buna göre çeşitlenmesi gerekir.
Cevap:

**B5. 🧭 Mekânda insanlar olacak mı?**
Neden önemli: İnsanlar nesneleri kapatır. Ayrıca çekimde yüzlerin görünmesi gizlilik meselesidir
(bkz. J3).
Cevap:

---

## C. Kullanıcı ve yürüyüş kuralları

**C1. 🧭 Kart, kamera ve powerbank nereye takılacak?**
Göğüs askısı, çanta önü, el ya da kask gibi.
Neden önemli: Adım sinyalinin temizliği ve kameranın sabit durması buna bağlı.
Cevap:

**C2. 🧭 Yürüyüş kuralları neler olacak?**
Taslak: sabit tempo, dönüşlerde 1 sn durma, kamera ileri baksın. Ekleme ya da çıkarma var mı?
Cevap:

**C3. 🧭 Yürüyüşün başı ve sonu nasıl işaretlenecek?**
Tuş, ekran, belirli bir süre hareketsiz durma ya da sesli komut olabilir.
Cevap:

**C4. 🧭 Sistemi tek bir kişi mi kullanacak, yoksa herkes mi?**
Neden önemli: Adım boyu kişiye özeldir. Herkes kullanacaksa her kullanıcı için kısa bir kalibrasyon
adımı gerekir.
Cevap:

---

## D. Donanım ve sensörler

**D1. 🔍 ICM-20948 Linux'ta okunabiliyor mu?**
Kartta çalıştırılacak komutlar: `ls /sys/bus/iio/devices/`, `cat /sys/bus/iio/devices/*/name`,
`ls /dev/i2c-*`. Ayrıca T3 dokümanlarında "IMU", "ICM-20948" ve "iio" diye aratın.
Neden önemli: **Proje için en büyük teknik risk bu.** Sensör okunamazsa mesafe ve dönüş bilgisi olmaz.
Cevap: Evet. IMU SPI'da: aygıt ağacında `spi@4b00000/imu@3`, compatible `invensense,icm20948-spidev`, en çok 7 MHz; `spidev` sürücüsüne bağlı, `/dev/spidev0.3` (grup `spi`, kullanıcı grupta → sudo gerekmez). Kernel IIO sürücüsü yok (IIO'da yalnızca `hdc2010` sıcaklık/nem var), I²C'de görünmez. WHO_AM_I = 0xEA (SPI mode 0 ve 3). pip `spidev` derlenemedi (Python.h yok); okuma saf Python ioctl ile: `src/imu.py`. (o1-03, 2026-12-04)

**D2. 🔍 IMU'dan saniyede kaç örnek alınabiliyor?**
Adım tespiti için en az 50 Hz gerekir.
Cevap:

**D3. 🔍 Kart, kamera ve TIDL çalışırken ne kadar güç çekiyor?**
Hangi powerbank'in yeteceği (5V kaç A, USB-C PD gerekiyor mu) ve kaç dakika dayanacağı?
Kaynak: T3 O1 güç gereksinimi dokümanı.
Cevap:

**D4. 🧭 Canlı çıktı nerede gösterilecek?**
Seçenekler: karta bağlı ekran, telefona Wi-Fi ile aktarılan sayfa, sesli uyarı ya da hiçbiri.
Not: Çıkarımın kartta olması yeterli. Sonucu telefonda göstermek kurala aykırı değil, ama
doğrulayın (bkz. J1).
Cevap:

**D5. 🔍 Kameranın görüş açısı kaç derece?**
Everest SC-HD03 için resmi değer bulunamadı; gelince ölçülecek.
Neden önemli: Uzaklık hesabı ve kameranın neyi kaçıracağı buna bağlı.
Cevap:

---

## E. Ön bilgiler (başlangıçta verilecek veriler)

**E1. 🧭 Hangi ön bilgiler verilecek?**
Taslak: adım boyu, kamera kalibrasyonu, nesne boy tablosu, kamera yüksekliği, başlangıç yönü.
Ekleme ya da çıkarma var mı?
Cevap:

**E2. 🔍 Nesne boy tablosu için standart ölçüler neler?**
Kapı yüksekliği, sandalye, masa, kitaplık rafı, priz yüksekliği. Türkiye'deki standartlara ya da
mobilya kataloglarına bakılabilir.
Cevap:

**E3. 🧭 Mekânın kat planı önceden verilecek mi?**
Plan verilirse kroki çok daha doğru olur, ama "sistem binayı kendisi çıkarıyor" iddiası zayıflar.
Cevap:

**E4. 🧭 Yürüyüşte bilinen noktalara işaret konulacak mı?**
Örneğin kapıya QR ya da ArUco kodu. Sistem bu işareti görünce biriken hatayı sıfırlar.
Doğruluğu çok artırır ama ortamı değiştirmek demek.
Cevap:

---

## F. Tespit sınıfları ve veri

**F1. 🧭 Hangi sınıflar tespit edilecek? Sıralama önemli.**
Taslak: `kapi, merdiven, sandalye, masa, kitaplik, priz, tablo`. 6–8 sınıf önerilir.
Cevap: 13 sınıf, sıra = sınıf no (0'dan): door, stairs, window, bookshelf, table, chair, sofa, monitor, printer, trash_can, notice_board, painting, potted_plant. Kaynak: `test-seti/siniflar.txt`. Şimdilik çıkarılanlar: pillar, exit_sign, service_desk, clock, book (zor/hazır verisi yok); elevator, locker, radiator, water_dispenser, fire_extinguisher (Open Images ve COCO'da yok; kullanıcı ayrı veri seti bulunca geri eklenebilir). (2026-12-04)

**F2. 🔍 Bu sınıflar için hazır ve açık lisanslı veri setleri var mı?**
Kaggle, Roboflow Universe, Open Images ve COCO'ya bakılmalı (COCO'da chair ve dining table var).
Her veri setinin lisansı ve etiket biçimi not edilmeli.
Neden önemli: Hazır veri bulunursa elle etiketleme yükü ciddi azalır.
Cevap:

**F3. 🧭 Kendi çekimlerimizden kaç görüntü etiketlenecek?**
Kim etiketleyecek, hangi araçla (CVAT, Label Studio, Roboflow)?
Cevap:

**F4. 🧭 Priz gibi küçük nesneler kalsın mı?**
416×416 girişte uzaktaki priz birkaç piksele düşer, tespit edilmesi zordur.
Cevap: Hayır. Priz, exit_sign, clock ve book çıkarıldı. (2026-12-04)

**F5. 🧭 Test seti nereden çekilecek?**
Eğitimde hiç kullanılmamış bir mekândan ya da günden olmalı. En fazla 500 görüntü.
Cevap:

---

## G. Çıktılar

**G1. 🧭 Rapor hangi biçimde olacak?**
Metin (.txt / .md), HTML, PDF, kroki görseli (.png) ya da ikisi birden.
Cevap:

**G2. 🧭 Raporda hangi bilgiler olacak?**
Taslak: yol adımları (mesafe ve dönüş), her adımda sağ/sol/önde görülen nesneler ve sayıları,
kaba boyutlar, toplam nesne listesi. Ekleme ya da çıkarma var mı?
Cevap:

**G3. 🧭 Raporda örnek bir paragraf nasıl görünmeli?**
Bir örneği elle yazın; hedef çıktı bu olacak.
Cevap:

**G4. 🧭 Krokide neler olacak?**
Taslak: yürünen yol çizgisi, dönüş noktaları, yolun sağında ve solunda nesne simgeleri, ölçek çubuğu.
Cevap:

**G5. 🧭 Bir nesne tekrar görülürse ne olacak?**
Aynı sandalye iki kez sayılmamalı. Ne kadar uzaklık ya da süre "aynı nesne" sayılacak?
Cevap:

---

## H. Hedefler ve metrikler

**H1. 🧭 mAP@0.5 hedefi ne?**
Örnek: en az 0,60.
Cevap:

**H2. 🧭 Hız hedefi ne?**
Örnek: en az 10 FPS ve kare başına en fazla 100 ms gecikme. Yürüme hızında bu yeterli mi?
Cevap:

**H3. 🧭 Mesafe ve dönüş için kabul edilebilir hata ne?**
Örnek: mesafede ±%10, dönüşte ±15°.
Cevap:

**H4. 🧭 Ek metrikler nasıl ölçülecek?**
Önceden metreyle ölçülmüş bir referans rota mı kullanılacak? Kaç tekrar yapılacak?
Cevap:

---

## I. Model seçimi

**I1. 🔍 TI model zoo'da bu iş için daha uygun bir tespit modeli var mı?**
Kaynak: edgeai-modelzoo, edgeai-tensorlab. YOLOX-nano/tiny/s-lite, YOLOv5-ti-lite gibi modellerin
AM67A'daki FPS ve mAP değerlerini karşılaştırın.
Neden önemli: Daha büyük bir model (ör. YOLOX-tiny/s-lite) küçük nesnelerde daha iyi olabilir;
eğitim ortamımız aynı kalır.
Cevap:

**I2. 🔍 Tek kameradan derinlik tahmini yapan, TIDL'de çalışan bir model var mı?**
Örnek: TI model zoo'da depth estimation modelleri. Varsa AM67A'daki hızı ne?
Neden önemli: Nesne boy tablosuna gerek kalmadan uzaklık ve boyut hesaplanabilir.
Cevap:

**I3. 🔍 Kapı, duvar ve zemin gibi yapıları ayırmak için segmentasyon modeli gerekir mi?**
TI'de hazır segmentasyon modelleri var mı?
Cevap:

**I4. 🧭 Birden fazla model aynı anda çalışacaksa toplam hız hedefi tutar mı?**
Örneğin tespit ve derinlik birlikte.
Cevap:

---

## J. Şartname ve kural kısıtları

**J1. 🔍 Sonucu telefonda göstermek ya da Wi-Fi ile göndermek kurallara uygun mu?**
Çıkarım kartta olacak, telefon yalnızca ekran. Gerekirse forumda sorun.
Cevap:

**J2. 🔍 Demo videosunda kartın vücutta taşınıyor olması sorun mu?**
Videoda "kart, düzenek ve canlı çalışma açıkça görünmeli" deniyor.
Cevap:

**J3. 🔍 Kamu alanında (ör. kütüphane) çekim yapmak için izin gerekiyor mu?**
İnsan yüzleri görünecekse KVKK açısından ne yapılmalı (bulanıklaştırma gibi)?
Cevap:

**J4. 🔍 Puanlama ağırlıkları ne?**
Test sonucu, video, README ve özgünlük ne oranda değerlendiriliyor? Şartnamenin tam metnine ya da
foruma bakılacak.
Cevap:

**J5. 🔍 Test seti için ayrıca uyulması gereken kurallar var mı?**
Örneğin "kendi çekimimiz" kabul ediliyor mu, etiketlerin doğruluğu nasıl denetleniyor?
Cevap:

---

## K. Zaman ve ekip

**K1. 🧭 Ekipte kaç kişi var ve kim hangi işi alacak?**
İşler: veri toplama, etiketleme, eğitim, IMU, rapor ve kroki, video.
Cevap:

**K2. 🧭 20 Aralık'a kadar ara hedefler neler?**
Taslak: kapsam kararı 6 Ara · IMU testi 7 Ara · veri toplama 8–10 Ara · eğitim 11–13 Ara ·
entegrasyon 14–17 Ara · video ve teslim 18–20 Ara.
Cevap:

**K3. 🧭 İşler yetişmezse önce neler çıkarılacak?**
Öncelik sırası. Örnek: kroki → kaba boyut → mesafe. En son kalan şey tespit ve dönüş günlüğü olur.
Cevap:
