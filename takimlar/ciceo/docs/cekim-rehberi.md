# Kütüphane çekim rehberi

Kendi kütüphane çekimlerimiz iki iş için kullanılacak:
- **İnce ayar verisi:** model şu ana kadar yalnızca internetten toplanmış görüntülerle eğitildi.
- **Test seti:** jüri bu setle ölçecek. Şartname md. 5'e göre en fazla 500 görüntü olabilir ve eğitimde kullanılamaz.

**Kamera planı:** Şimdilik telefonla çekiyoruz (TCL K33 5G). Asıl veri ve test seti telefondan gelecek. Everest USB kamera
gelince ~200–400 karelik kısa bir ek çekim yapılıp ikinci bir ince ayar turu denenecek. Test seti telefonla çekilir;
böylece bütün modeller aynı ölçütle karşılaştırılabilir.

**Hedef:** eğitim için ~1000–1500 kare, test için ~400–500 kare; eğitim verisinde her sınıftan en az ~100 nesne.
Kareler videodan çıkarılıp ayıklanır, etiketler mevcut modelle otomatik üretilip elle düzeltilir.

## Çekimden önce
1. Kütüphane görevlisinden çekim izni al.
2. Sakin bir saat seç: açılış saati ya da öğle arası. Ne kadar az insan, o kadar iyi.
3. Telefonun şarjı ve depolama alanı yeterli olsun. 1080p videonun dakikası ~100–150 MB tutar.
4. Lensi sil.
5. Kamera ayarları:
   - **Video modu, 1080p, 30 fps**
   - **Ana lens (1x).** Geniş açı ve zoom yok.
   - **HDR, yapay zekâ sahne modu, güzelleştirme ve filtreler kapalı**
   - Görüntü sabitleme açık kalabilir.

## Oturum planı
6. **İki ayrı oturum yap:**
   - **Oturum A (eğitim):** ~20–30 dakika video
   - **Oturum B (test):** ~10–15 dakika video, **başka gün ve/veya kütüphanenin başka bir bölümünde** (başka kat, başka salon)
7. Oturum B'de çektiğin yerleri Oturum A'da çekme, A'da çektiklerini de B'de tekrar çekme.
8. Kütüphane akşam açıksa bir oturuma (ya da ayrı kısa bir tura) **~%20–30 akşam çekimi** ekle. Özellikle
   pencereler görünsün.

## Çekerken
9. **Telefonu yatay tut**, göğüs hizasında ve **15–20° aşağı eğik** (düzenekteki kamera açısı).
10. **Yavaş yürü, yavaş dön.** Ani hareket yapma.
11. Her nesneye **üç uzaklıktan** bak: yakın (~1 m), orta (2–3 m), uzak (5–8 m). **Uzak nesneleri atlama**,
    modelin en zayıf yanı küçük nesneler.
12. Her nesneye **farklı açılardan** bak: karşıdan, çaprazdan, yandan.
13. Kısmen görünen nesneleri ve birden fazla nesnenin bulunduğu kalabalık sahneleri çekmekten kaçınma, bunlar faydalı.
14. Toplamın ~%5–10'u kadar **boş sahne** çek: boş koridor, düz duvar.
15. Yerinde durup kısa tutuşlar da ekleyebilirsin, ama çekimin çoğu yürüyüş olsun.

## Sınıflara özel
16. **printer** (zayıf sınıf): Her yazıcının çevresinde dolaş; 4–5 açıdan ve 3 uzaklıktan çek. Fotokopi
    makinelerini de çek, etiketlerken karar verilecek.
17. **door** (zayıf sınıf): Açık, kapalı, cam kapı; iki yönden de yaklaş.
18. **chair** (zayıf sınıf): Farklı modeller, masaya itilmiş, boş, üst üste dizilmiş.
19. **stairs:** Hem aşağıdan hem yukarıdan.
20. **potted_plant** (zayıf sınıf): Büyük yer saksıları ve masa üstündeki küçük bitkiler.
21. **sofa, painting, notice_board:** Bulduğun her örneği birkaç açıdan çek. Posterleri de çek, etiketlerken
    karar verilecek.
22. **monitor:** Açık ve kapalı ekranlar.
23. **trash_can:** Küçük ve yerde durur; uzaktaki örnekleri kaçırma.
24. **window:** Gündüz parlak, akşam karanlık hâli; ters ışıkta kararan sahneler de faydalı.
25. **table, bookshelf:** Normal yürüyüşte yeterince çıkar. Raf dizilerine bir de uçtan, koridor boyunca bak.

## Gizlilik (zorunlu, şartname md. 8)
26. **Yüz görünmesin.** Biri kameraya dönükse bekle ya da kamerayı başka yöne çevir. Sırtı dönük, uzaktaki biri
    sorun değil.
27. Duyuru panolarını ve açık ekranları, üstlerindeki yazılar okunacak kadar yakından çekme.

## Rota videoları (etiketlenmeyecek)
28. Her oturumda **2–3 tane, 1–2 dakikalık kesintisiz yürüyüş** çek: bir noktadan başla, dönüşleri yaparak bir
    rota yürü. Bu videolar `src/cikarim.py`'yi sınamak, uçtan uca FPS ölçmek ve haritalama için kullanılır;
    eğitim verisine katılmaz.

## Çekimden sonra
29. Videoları bilgisayara aktar ve tarih, bölüm ve amaçla adlandırılmış klasörlere ayır:
    - `~/cekimler/2026-12-09_kat1_egitim/`
    - `~/cekimler/2026-12-10_kat2_test/`
    - `~/cekimler/rota/`
30. Hangi videonun gündüz, hangisinin akşam çekildiğini klasör adına ya da kısa bir nota yaz.
31. Sonraki adımlar: kareleri çıkar ve ayıkla → otomatik ön etiket → elle düzelt → ince ayar.

Ham videolar ve kareler depoya konmaz; depoya yalnızca anonimleştirilmiş test seti girer.
