# youtube-shorts-bot

Her gün bir Türkçe 2D animasyon bilim Short'u üretip YouTube'a **gizli** yükleyen GitHub Actions botu. Yayın kararını sen verirsin.
Konular: Uzay & Fizik, Hayvanlar & Doğa, Mühendislik & Teknoloji.

## Nasıl çalışır?

`scripts/run_daily.py` sırasıyla:

1. **Kuyruk** – Bekleyen bölüm 3'ün altındaysa `generate_episode.py` yeni bölüm yazar. Anlatı biçimi her bölümde değişir, metin ikinci bir istekle bilgi denetiminden geçer.
2. **Ses** (`voice.py`) – ElevenLabs (anahtar varsa) → Gemini TTS → Edge TTS.
3. **Zamanlama** (`words.py`) – Yerel Whisper her kelimenin saniyesini bulur.
4. **Ses miksi** (`mix.py`) – Anlatım, bölüme göre değişen müzik ve efektler; −14 LUFS.
5. **Görüntü** (`render_video.py`) – Gemini, `remotion/src/StudioKit.tsx` ile sahneyi kodlar. Kod derlenir, render edilir, boş sahneler ölçülür, kareler Gemini'ye inceletilir. Sorun varsa düzeltilir (en fazla 5 deneme).
6. **Yükleme** (`upload_youtube.py`) – Kaynaklar ve etiketlerle gizli yüklenir, `TOPIC_LOG.md` ve `TOPICS_QUEUE.json` güncellenir.

Bir bölüm üretilemezse aynı çalışmada sıradaki denenir.

## Onay

Video her zaman gizli yüklenir. Günlük çalışmanın **Summary** sayfasında Studio bağlantısı, otomatik incelemenin gideremediği kusurlar, kontrol listesi ve metin bulunur. Videoyu izle; iyiyse Studio'da görünürlüğü **Herkese açık** yap, değilse sil. Reddedilen konu yeniden üretilmez.

## Haftalık rapor

`weekly-report.yml` her pazartesi 09:23'te çalışır. Sonuç çalışmanın **Summary** sayfasındadır: gelir hedefine ilerleme, video ve konu sonuçları, onay bekleyen videolar. Depo herkese açık olduğu için bu sayfayı başkaları da görebilir.

### YouTube iznini yenileme

Rapor, yüklemeden daha geniş (yalnızca okuma) izin ister. Bir kez, kendi bilgisayarında:

1. [Google Cloud Console](https://console.cloud.google.com/)'da botun projesini seç ve **YouTube Analytics API**'yi etkinleştir.
2. **Google Auth Platform → Audience** bölümünde durum *Testing* ise **Publish app** ile *In production* yap. *Testing* durumunda izinlerin süresi 7 günde dolar.
3. Depoyu indir, klasöründe çalıştır: `pip install google-auth-oauthlib` ve `python scripts/get_youtube_token.py client_secret.json`. `client_secret.json`, aynı projenin **Clients** sayfasındaki Desktop istemcisinin dosyasıdır; elinde yoksa orada yeni bir *client secret* oluşturup indir. Tarayıcıda kanalın hesabını seç ve **tüm** izinleri işaretle.
4. Yazdırılan üç `YOUTUBE_...` değerini depodaki aynı adlı secret'ların yerine kaydet. Değerleri kimseyle paylaşma.

## Dosyalar

| Yol | İçerik |
|---|---|
| `TOPICS_QUEUE.json` | Yayın sırası ve durumlar |
| `episodes/<slug>.json` | Bölümün metni, açıklaması, kaynakları, etiketleri |
| `previews/<slug>.jpg` | Üretilen son videonun kare özeti (herkese açık) |
| `remotion/src/Art.tsx` | Hazır çizimler ve mekânlar; sahneler bunlardan kurulur |
| `TOPIC_LOG.md` | Yüklenenler; buradaki konu tekrar üretilmez |

## Kurulum

**Settings → Secrets and variables → Actions** altında:

| Secret | |
|---|---|
| `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_REFRESH_TOKEN` | Zorunlu. `python scripts/get_youtube_token.py client_secret.json` ile alınır |
| `GEMINI_API_KEY` | Zorunlu ([Google AI Studio](https://aistudio.google.com/apikey)) |
| `GROQ_API_KEY` | İsteğe bağlı, metin yazımı için yedek |
| `ELEVENLABS_API_KEY` | İsteğe bağlı. Ticari kullanım hakkı için planını kontrol et |

Günlük tetikleme cron-job.org üzerinden `daily-short.yml` iş akışına yapılır. Yüklemeden denemek için **Actions → Daily YouTube Short → Run workflow → skip_upload**; video çalışmanın *Artifacts* bölümüne düşer.

## Yerelde

Python 3.12, Node 22 ve ffmpeg gerekir.

```bash
pip install -r requirements.txt && npm ci --prefix remotion
python -m unittest discover -s tests
SKIP_UPLOAD=1 GEMINI_API_KEY=... python scripts/run_daily.py
```
