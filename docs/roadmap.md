# FinGuardSim yol haritası

Son güncelleme: 15 Aralık 2026. Projenin tek iş listesi bu dosyadır.

## Bu dosyayla nasıl çalışılır

- **Sıradaki iş**, "Sıradaki işler" bölümünde işaretlenmemiş ilk kutudur. Bir işin sahibi yazıyorsa o kişi yapar; yazmıyorsa işi alan adını yazar.
- Her iş kendi dalında yapılır (örnek: `ahmet`, `umut/analist-karari`). Bitince `main`'e PR açılır; en az bir ekip arkadaşı bakar, sonra birleştirilir.
- İş bittiğinde kutusu **aynı PR'da** işaretlenir (`- [x]`). Böylece `main`'deki roadmap her zaman gerçek durumu gösterir.
- Yeni iş çıkarsa uygun yere kutu olarak eklenir. Ayrı bir plan dosyası açılmaz.
- Tasarımın ayrıntısı `FinGuardSim_Guncellenmis_Sistem_ve_Dashboard_Tasarimi.md` dosyasındadır; aşağıda "Tasarım §10" gibi atıflar o dosyanın bölümleridir.

## Yapılmış olanlar

Kasım başındaki ilk planın şu kısımları repoda çalışıyor:

- [x] Repo, monorepo iskeleti (`backend/`, `frontend/`, `data/`, `docs/`, `scripts/`), `compose.yaml`
- [x] Ortak Case / Evidence / Run / DecisionProposal şeması (Pydantic) ve JSON şemaları (`docs/schemas/`)
- [x] IBM AMLSim örnek çıktısı için adaptör (`AMLSIM-0`, `AMLSIM-1`) ve altı kontrollü test vakası
- [x] Deterministik araçlar: işlem toplamları, giriş/çıkış dengesi, profil–gelir karşılaştırması, NetworkX ile fan-in / fan-out / döngü
- [x] Politika koleksiyonu ve tarih filtreli retrieval (vakanın inceleme tarihinden sonraki kaynak kullanılmaz)
- [x] Uzman roller, Investigator ve Critic (en fazla 1 yeniden analiz turu)
- [x] Baseline'lar B0 (kural), B1 (tek LLM), B2, B3 ve ablation'lar (no_critic, no_graph, no_rag)
- [x] Append-only audit kaydı (her adım, prompt/model sürümü, süre, token)
- [x] Dashboard: vaka listesi, vaka çalışma alanı (özet, kanıt, işlem grafı, etkinlik, geçmiş)
- [x] Deney altyapısı: kilitli dev/test listesi, confusion matrix, yanlış kapatma, tekrar tutarlılığı, maliyet
- [x] Süreç modelleri: AS-IS, TO-BE, use case'ler (`docs/process/`)
- [x] Mimari v2 (Emre, 12 Aralık 2026; `docs/architecture-v2.md`, `docs/validation-v2.md`):
  - Dört karar seçeneği `CLOSE` / `MONITOR` / `FURTHER_REVIEW` / `SEND_TO_COMPLIANCE`, rubrik 2.0, protokol 2.0. Eski REVIEW/ESCALATE kayıtları okunurken çevriliyor, v1 deney raporu korunuyor.
  - Analist kararı ve override (gerekçe zorunlu), ikinci kişi onayı, izleme planı ve izleme kuyruğu, vakayı yeniden açma; karar anının snapshot'ı saklanıyor.
  - Vaka verisinde geçmiş kararlar (müşteri kimliği açıkça eşleşirse ve inceleme anından önceyse).
  - MONITOR referanslı iki kontrollü vaka: FGS-007 (dev), FGS-008 (test).
  - Kuyruklar ve araştırmacı ekranı; rol seçimi yerel demo kimliği. 61 test geçiyor.
- [x] Gemini sağlayıcısı (Emre, 12 Aralık 2026; `docs/gemini-setup.md`): agent'lar ücretsiz kotalı `gemini-2.5-flash-lite` ile çalışabiliyor. Bağlantı yalnız sahte yanıtlarla test edildi, gerçek anahtarla denenmedi.
- [x] IBM AMLSim 20K ana veri seti (Emre, 12 Aralık 2026; `docs/amlsim-integration.md`): 20.000 hesap ve 120.558 işlemden kuralla seçilmiş 100 pilot vaka (`A20-001`–`A20-100`), 50 dev / 50 test. Doğru cevap listesi boş (`data/amlsim_evaluation_manifest.json`, "awaiting_independent_annotation"). 77 test geçiyor.

## Sıradaki işler

### 1. Süreç belgelerini ve bu yol haritasını `main`'e al
- [ ] `ahmet` dalının PR'ı: `docs/process/` (AS-IS, TO-BE, use case), `docs/proje-esasi.md`, bu dosya. Umut ve Emre baksın, birleştir. Sahip: Ahmet

### 2. Üretilen dosyaları git'ten çıkar
Derleme ve deney çıktıları git'te tutuluyor; her çalıştırmada değişip çakışma yaratıyorlar.
- [ ] `artifacts/*.json`, `artifacts/*.jpg`, `output/pdf/` git'ten çıkarılsın ve `.gitignore`'a eklensin; nasıl yeniden üretileceği README'de yazsın. Raporda atıf yapılacak bir deney çıktısı varsa ayrı ve sabit bir yerde tutulsun. Sahip: —
- [ ] Use case PDF'i (`scripts/build_use_cases.py`) dört etiketle yeniden üretilsin ya da kaldırılsın (güncel use case'ler `docs/process/use-cases.html`). Sahip: —

### 3. Monitor ile Further review sınırını ekipçe onayla
Rubrik 2.0 sınırı şöyle çiziyor: karar için önemli bilgi eksikse FURTHER_REVIEW, bilgi tam ama tek açıklanmamış gösterge varsa MONITOR. TO-BE'de bu açık soru olarak duruyor.
- [ ] Ekip bu kuralı kabul ediyor mu? Kabulse TO-BE'deki açık soru kapatılsın. Sahip: —

### 4. Değerlendirme kümesini kur
Karar doğruluğu şu an ölçülemiyor. Kontrollü kümede her sınıftan çok az vaka var (MONITOR için dev ve testte birer tane). AMLSim'in 100 pilot vakasının ise doğru cevabı yok. AMLSim'de müşteri profili (meslek, gelir) bulunmadığı için kural sistemi 100 vakanın 88'ine FURTHER_REVIEW, 12'sine SEND_TO_COMPLIANCE diyor; CLOSE ve MONITOR hiç çıkmıyor (`artifacts/amlsim-validation.json`). İnsan etiketleyiciler de aynı eksikliği göreceği için yalnız AMLSim'le dört sınıflı karşılaştırma anlamlı olmaz: "her vakaya FURTHER_REVIEW de" bile %88 tutar. Bu yüzden iki küme birlikte kurulur ve raporda ayrı ayrı verilir.

**4a. AMLSim pilotunu etiketle** (gerçekçi ağ yapısı; SEND_TO_COMPLIANCE / FURTHER_REVIEW ayrımı)
- [ ] Etiketleme yönergesi: rubrik 2.0'a göre hangi durumda hangi karar, etiketleyicinin neye bakacağı, emin olunamayan vaka için not. Etiketleyiciler model ve kural çıktısını görmez. Sahip: Ahmet
- [ ] İki kişi 100 vakayı birbirinden bağımsız etiketler; uyum oranı (Cohen's kappa) hesaplanır, anlaşmazlıklar tartışılıp tek cevaba bağlanır. Kuralları Emre yazdığı için etiketlemeye katılmaz. Sahip: Ahmet + ikinci etiketleyici — (öneri: Umut)
- [ ] Cevaplar `data/amlsim_evaluation_manifest.json` içine yazılır, durum ve tarih güncellenip kilitlenir. Sahip: Ahmet
- [ ] Emre'ye sorulacak: AMLSim vakalarına ileride profil eklemek gibi bir plan var mı? Varsa etiketleme ondan sonra yapılmalı. Sahip: Ahmet

**4b. Kontrollü vakaları çoğalt** (profili tam; CLOSE ve MONITOR'u ölçebilmek için)
- [ ] Her sınıf için dev ve testte birden fazla kontrollü vaka yaz, özellikle CLOSE ve MONITOR; referansları model çıktısı görmeden belirle; manifesti yeni sürümle kilitle (eski kilidi silmeden, tarih ve gerekçe yazarak). Sahip: Ahmet (dal: `ahmet-test-vakalari`)

### 5. Agent'ları gerçekten uzmanlaştır
Şu an ayrı agent tanımı yok: KYC, Policy, Investigator, Critic ve Recommendation aynı LLM çağrısını (`llm.py`, `Provider.complete`) ortak bir talimat metni ve tek cümlelik rol talimatıyla kullanıyor (`orchestrator.py`, 120–180. satırlar). Her rol vakanın ve kanıtların tamamını görüyor. Transaction ve Network bilerek LLM'siz araç (hesap hatası riskine karşı). Böyle kalırsa B1 (tek agent) ile B2/B3 (çok agent) arasındaki fark bir cümlelik talimat farkına iner ve "uzmanlaşmış agent'lar daha iyi mi?" sorusu gerçekten ölçülmüş olmaz. Canlı LLM deneyinden önce yapılmalı.
- [ ] Ekip kararı: hangi roller LLM olacak, Transaction ve Network çıktısını yorumlayan LLM rolleri eklenecek mi (hesap yine kodda kalır). Kod tarafı Emre'nin alanı olduğu için birlikte karar verilsin. Sahip: —
- [ ] Her rol için ayrı prompt dosyası (ör. `backend/finguardsim/prompts/kyc.md`): görev, neye bakacağı, neyi yapmayacağı, çıktı biçimi, örnek. Prompt sürümü audit kaydında kalsın. Sahip: —
- [ ] Her rol yalnız kendi kanıtını görsün (KYC: profil ve işlem kanıtı; Policy: getirilen kaynaklar; Investigator: rol bulguları ve kanıtlar). B1 tam paketi görmeye devam eder; fark deney protokolüne yazılsın. Sahip: —
- [ ] Testler: her rolün aldığı paket ve prompt sürümü kontrol edilsin; demo modu bozulmasın. Sahip: —

## Sonraki aşama

- [ ] Gemini'yi gerçek anahtarla dene: tek vakada B1, sonra B3; hata, kota ve token kayıtları doğru mu? Ücretsiz katmanda yalnız sentetik veri kullanılır.
- [ ] Canlı LLM ile (demo değil) tam deney (4. ve 5. maddeler bitince; Gemini ücretsiz kotası ya da OpenAI): B0–B3 ve ablation'lar, tekrar tutarlılığı, maliyet ve süre tablosu
- [ ] İnsan değerlendirmesi: desteksiz iddia ve kaynak doğruluğu için örneklem üzerinde rubrikle puanlama (ekip, mümkünse danışman)
- [ ] Analist–AI metrikleri için gerçek kullanım: birkaç vakayı ekip analist ve onaylayıcı rolünde baştan sona geçirsin, override ve geri gönderme sayıları kayda girsin
- [ ] PostgreSQL ile çalıştırmayı doğrula (yerel doğrulamalar şu an SQLite üzerinde)
- [ ] İkinci veri kaynağı: SynthAML veya AMLNet erişimi ve adaptörü (RQ5, genelleme)

## Final

- [ ] Rapor: metodoloji, sonuçlar, sınırlılıklar
- [ ] Tekrarlanabilirlik: tek komutla kurulum ve deneyin yeniden üretilmesi, sürüm ve seed'lerin kaydı
- [ ] Demo videosu
