# Otomatik Bölüm Üretici Kurulumu (`generate_episode.py`)

Bu paket `axenvoir/youtube-shorts-bot` deposunu **kuyruk hiç bitmeden** sonsuza kadar kendi kendini besleyen tam otomatik bir sisteme dönüştürür.

## Pakette Neler Var?
- `scripts/generate_episode.py`: Kuyrukta 3'ten az bekleyen bölüm kaldığında ücretsiz **Gemini API** (isteğe bağlı yedek: **Groq** ve **OpenRouter**) ile yeni *"What Happens If...?"* bölümü (`script.json`, `shots.js`, `metadata.txt`) üretir, tekrar eden konuları eler, `node --check` ile sözdizimini doğrular ve `TOPICS_QUEUE.json` dosyasına ekler. Ekstra Python paketi gerektirmez.
- `scripts/run_daily.py`: Günlük video üretiminden önce kuyruğu kontrol eder; 3'ün altına düştüyse `generate_episode.py` betiğini otomatik tetikler. API geçici hata verirse kalan kuyrukla yayına devam eder.
- `.github/workflows/daily-short.yml`: `GEMINI_API_KEY` (ve varsa `GROQ_API_KEY` / `OPENROUTER_API_KEY`) secret'larını geçirir ve yeni üretilen `episodes/` klasörlerini de repoya commit eder.

## 3 Adımda Kurulum
1. **Ücretsiz API Anahtarı Al:** [Google AI Studio (aistudio.google.com/apikey)](https://aistudio.google.com/apikey) üzerinden ücretsiz bir `GEMINI_API_KEY` oluştur. *(İsteğe bağlı yedek için Groq veya OpenRouter anahtarı da ekleyebilirsin.)*
2. **GitHub Secret Ekle:** `axenvoir/youtube-shorts-bot` deposunda **Settings → Secrets and variables → Actions → New repository secret** yolunu izle:
   - **Name:** `GEMINI_API_KEY`
   - **Secret:** Aldığın API anahtarı
3. **Dosyaları Repoya Yükle:** Bu ZIP'teki dosyaları deponun kök dizinine açıp `main` dalına push et.

## Yerelde Hızlı Test (İsteğe Bağlı)
```bash
export GEMINI_API_KEY="AIza..."
python3 scripts/generate_episode.py --count 1 --dry-run
```
