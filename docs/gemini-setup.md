# Ücretsiz kotayla Gemini denemesi

12 Aralık 2026: Google'ın [fiyatlandırma sayfası](https://ai.google.dev/gemini-api/docs/pricing#gemini-2.5-flash-lite), `gemini-2.5-flash-lite` metin giriş/çıkışı için Free Tier sunuyor. Gerçek erişim ve hız sınırı hesap/projeye bağlıdır. Ücretsiz deneme için faturalandırması etkin olmayan, ücretsiz katmana uygun bir proje kullanın; uygulama ücretli hesabı ücretsiz hesaba dönüştürmez ve faturalandırma durumunu kontrol edemez.

1. [Google AI Studio API Keys](https://aistudio.google.com/api-keys) sayfasında kendi hesabınızla anahtar oluşturun. Anahtarı sohbete veya GitHub'a yazmayın.
2. Proje kökündeki `.env` dosyasını düzenleyin; yoksa `.env.example` dosyasından kopyalayın:

   ```dotenv
   LLM_PROVIDER=gemini
   GEMINI_API_KEY=buraya_kendi_anahtariniz
   GEMINI_MODEL=gemini-2.5-flash-lite
   ```

3. Backend'i yeniden başlatın: `scripts/start.ps1`. Dashboardu yenileyin. Anahtar/model mevcutsa Google Gemini seçeneği açılır; varsayılan sağlayıcı kullanılabilir durumdaysa otomatik seçilir. Anahtar tarayıcıya gönderilmez.
4. İlk bağlantı için açık bir sentetik vakada **Analiz ayarları → Yöntem B1 → Sağlayıcı Google Gemini → Analizi çalıştır** kullanın. B1 tek çağrıdır. Sonra **B3** ile Transaction, KYC, Network, Policy, Investigator, Critic ve Recommendation rollerini deneyin; düzeltmesiz akış yedi çağrıdır, bir düzeltmeyle sekize çıkar. Sayısal/graph araçları LLM çağırmaz; Transaction/Network ajanları bu araçların sonuçlarını yorumlar. `LLM_MAX_PARALLEL_AGENTS=1` ile ücretsiz kotada eşzamanlılığı azaltabilirsiniz.

HTTP 429 kota/hız sınırıdır. Uygulama hatayı gösterir; demo sağlayıcıya veya ücretli modele otomatik geçmez ve otomatik tekrar yapmaz. HTTP 403 anahtar/proje/bölge izniyle; 404 model erişimiyle ilgili olabilir. Tam hata gövdeleri veya anahtarlar audit'e yazılmaz. Eksik, bloklanan veya şemayı geçmeyen yanıt başarılı karar olarak sunulmaz.

İstekler [generateContent REST API](https://ai.google.dev/api/generate-content) üzerinden JSON Schema ile gider; aynı Pydantic ve kanıt referansı kontrolleri uygulanır. Prompt, dönen model sürümü, token kullanımı ve rol adımı audit'e kaydedilir. Gemini düşünme tokenları çıkış tüketimine dahil edilir. Maliyet fiyatları ayrı `GEMINI_INPUT_USD_PER_MILLION` ve `GEMINI_OUTPUT_USD_PER_MILLION` alanlarından gelir; boşsa maliyet bilinmiyor/null kalır. Hesabınızın gerçekten Free Tier olduğunu doğruladığınızda ikisini `0` yapabilirsiniz.

Google, ücretsiz katman içeriğinin ürün geliştirmede kullanılabileceğini belirtiyor; bu projedeki sentetik vakalarla deneyin. Kaynak: [Gemini fiyatlandırması](https://ai.google.dev/gemini-api/docs/pricing). Gerçek banka verisiyle deneme kapsamı yoktur.

Bağlantı denetimleri sahte HTTP yanıtlarıyla test edilmiştir; gerçek hesaba bağlantı anahtar eklenince ayrıca doğrulanmalıdır. Tam deney CLI'si de `--provider gemini` kabul eder; ücretsiz kota üzerinde ilk bağlantı için 48 koşulu birden başlatmayın.
