# V2 doğrulama — 12 Aralık 2026

Dayanak: `FinGuardSim_Guncellenmis_Sistem_ve_Dashboard_Tasarimi.md`. Uygulama eşlemesi: [architecture-v2.md](architecture-v2.md).

- Backend: `python -m pytest backend/tests -q`, **61 test geçti**. Rol sınırları, override gerekçesi, ikinci inceleme, izleme planı, yeniden açma, snapshot, eski etiketlerin okunması, revision çakışmaları, as-of geçmiş retrieval ve banka görünümü kapsandı.
- Frontend: `npm --prefix frontend run build`, TypeScript ve Vite üretim derlemesi başarılı.
- Kontrollü karşılaştırma: `artifacts/experiments-v2-demo.json` içinde dört test vakası, yedi koşul, iki tekrar; **56 başarılı run**, sıfır hata, karşılaştırma bütünlüğü kontrolü geçti. Demo adaptörü gerçek LLM çağırmaz; bu sonuç model başarısını ölçmez. V1 raporu korunur.
- Tarayıcı: FGS-008 MONITOR önerisinden analist notu + sinyal + olay koşulu kaydedildi; ikinci inceleyici notuyla onaylandı; vaka izleme kuyruğunda planıyla göründü. Sabit karar snapshot görünümü açıldı. Tarayıcı konsolunda hata/uyarı görülmedi.

Yerel doğrulama SQLite ve demo sağlayıcıyla yapıldı. PostgreSQL, gerçek OpenAI çağrısı ve üretim kimlik doğrulaması doğrulanmadı. Rol seçimi yerel demo kimliğidir. İzleme planı saklanır; banka olay aboneliği ve otomatik zamanlayıcı bu sürümde yoktur. İnsan zaman tasarrufu ve anlamsal kaynak desteği ölçülmemiş alanlarda null kalır.
