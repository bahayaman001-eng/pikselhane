# Pikselhane: günlük video rutini

Her gün 3 video üretilir ve YouTube Shorts + Instagram Reels'e Buffer ile paylaşılır.
Sahibinin isteği: onay sorulmaz, başlık ve açıklamalar tamamen otomatik yazılır.

## Sabitler

| Şey | Değer |
| --- | --- |
| Buffer organizasyonu | `6b131fdfcf7bf9a1a9413dea` (My organization) |
| YouTube kanalı (Pikselhane) | `6b13226b8541f09ecb49706d` |
| Instagram (pikselhanetr, business) | `6b13225a8541f09ecb496fc0` |
| Saat dilimi | Europe/Istanbul (+03:00) |
| Paylaşım saatleri | `videos/DATE.json` içindeki her videonun `slot` alanı: 12:00, 17:00, 21:00 |
| Hangi kanal | `youtube: true` olanlar YouTube'a da gider (12:00 ve 21:00). 17:00 videosu sadece Instagram |
| Video linki | `https://raw.githubusercontent.com/bahayaman001-eng/pikselhane/main/<file>` |

Buffer ücretsiz plan: kanal başına aynı anda en fazla 10 planlı paylaşım ve YouTube'a günde en fazla 2 paylaşım.
Bu yüzden YouTube'a günde sadece 2 video gider; sahibi böyle istedi.

## Adımlar

1. `pip install --break-system-packages -q skia-python numpy` (ffmpeg zaten kurulu olmalı).
2. Bugünün tarihi `DATE` (İstanbul saatiyle, YYYY-MM-DD).
3. Buffer `list_posts` ile iki kanalda `dueAt` bugün olan planlı/gönderilmiş paylaşımlara bak. Bir video
   o kanalda zaten varsa onu tekrar paylaşma (rutin iki kez çalışırsa çift paylaşım olmasın).
4. `videos/DATE.json` ve videolar yoksa: `python3 gen/make.py DATE`. Çıktı her video için JSON verir
   (format, slot, tohum, kazanan, çember sayısı, süre...). Başlıkları bu bilgilere göre yaz.
   Hangi 3 formatın üretileceğini tarih belirler (12 günlük döngü), elle seçme.
5. 3 günden eski `videos/*` dosyalarını `git rm` ile sil, yeni videoları ekle, `main`'e commit + push.
6. Her video için Instagram'a bir `create_post`; `youtube: true` olan videolar için ayrıca YouTube'a bir `create_post`, `mode: customScheduled`, `dueAt` = bugün + videonun `slot` saati
   (geçmişte kaldıysa şu andan 10 dakika sonrası), `schedulingType: automatic`.
   - YouTube: `metadata.youtube = {type: "short", title, categoryId: "24", madeForKids: false, privacy: "public"}`,
     `text` = açıklama (2-3 cümle + "Sesi aç, kafanı dinle. Her gün yeni video: Pikselhane" + 4-6 hashtag, `#shorts` dahil).
   - Instagram: `metadata.instagram = {type: "reel", shouldShareToFeed: true}`, `text` = kısa, samimi açıklama +
     yorum çağrısı + 6-8 hashtag (`#keşfet #reels #satisfying` gibi).
   - `assets = [{video: {url: <raw link>}}]`.
7. Hata olursa (Buffer reddi, push hatası) o adımı bir kez dene; yine olmazsa diğerlerine devam et ve sonunda raporla.

## Başlık kuralları

- Türkçe, merak uyandıran, 60 karakteri geçmeyen; YouTube başlığının sonunda `#shorts`.
- Her gün farklı cümle kur; önceki günlerin başlıklarını tekrarlama (`list_posts` ile son başlıklara bakılabilir).
- Sonucu olan videolarda (yarış, arena, bilye tahtası) kazananı başlıkta veya açıklamada söyleme.
- Bulmacada cevabı verme. Top videosunda çember sayısını, sıralamada algoritma adını kullanabilirsin.
- Emojiyi az kullan (en fazla 1-2).

## Video kuralları

- Toplarda arkada iz (takip/trail) efekti YOK. Üreticide yok; yeni format eklenirse de ekleme.
- Dikey 1080x1920, 30 fps, sesli, 15-35 saniye.
- Formatlar ve günlük döngü (`gen/make.py`):
  - 12:00: `ball` (top dönen çemberlerden kaçar) | `arena` (kılıçlı toplar savaşır, son kalan kazanır)
  - 17:00 (sadece Instagram): `race` (mermer yarışı) | `galton` (yüzlerce bilye numaralı kutulara düşer, en çok dolanı tahmin et)
  - 21:00: `puzzle` (farklı rengi bul, 3 seviye) | `sort` (renk çubukları sesli sıralanır) | `loop` (hipnotik, kusursuz döngü)
