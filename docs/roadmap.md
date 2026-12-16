# FinGuardSim yol haritası

Son güncelleme: 16 Aralık 2026. Projenin tek iş listesi bu dosyadır.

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
- [ ] `ahmet` dalının PR'ı: `docs/process/` (AS-IS, TO-BE, use case), `docs/proje-esasi.md`, `docs/architecture-v3-langgraph.md`, bu dosya. Umut ve Emre baksın, birleştir. Sahip: Ahmet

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
- [ ] Her sınıf için dev ve testte birden fazla kontrollü vaka yaz, özellikle CLOSE ve MONITOR; referansları model çıktısı görmeden belirle; manifesti yeni sürümle kilitle (eski kilidi silmeden, tarih ve gerekçe yazarak). Sahip: Ahmet

### 5. Agent mimarisi: önce v3 (sabit akış), sonra Model C
Tasarım ve gerekçeler: [`docs/architecture-v3-langgraph.md`](architecture-v3-langgraph.md). Model C: Umut'un belgesi (`docs/FinGuardSim_Model_C_Agent_Mimarisi.md`, şimdilik `feat/model-c-agents` dalında). İkisi aynı kodda iki aşamadır: v3 yedi agent'ı sabit akışla çalıştırır (deneyde B3); Model C aynı agent'lara dinamik iş birliği ekler (B4). Bugün kodda 5 LLM rolü var (KYC, Policy, Investigator, Critic, Recommendation); Transaction ve Network LLM'siz araç; roller tek cümlelik talimatla ayrılıyor ve hepsi bütün paketi görüyor. Orkestratör Emre'nin kodu olduğu için geçiş onunla birlikte yapılmalı.
- [ ] Ekip onayı: önce 5a (v3, B3) bitirilir, sonra 5b (Model C, B4) aynı grafın üstüne kurulur. Gerekçe tasarım belgesinde "Model C ile ilişkisi". Sahip: Ahmet, Umut, Emre

**5a. Aşama 1: v3, sabit akış (B3).** Canlı LLM deneyinden önce bitmeli.
- [x] Ekip kararı (15 Aralık 2026): yedi agent (Transaction, KYC, Network, Regulation, Investigator, Critic, Recommendation); Transaction ve Network LLM agent'ı ama hesap kodda kalır; Critic sonrası en fazla bir Investigator düzeltmesi; akış LangGraph ile; audit, `validate_references`, demo modu ve bütçe korunur; insan kararı `workflow.py`'de kalır.
- [ ] LangGraph iskeleti: `build_graph(variant, ablation)`. İlk adımda yalnız mevcut akış taşınır; demo modda bütün testler ve demo deney sonuçları değişmeden kalmalı. `langgraph` kilit dosyasına sabit sürümle eklenir; LangSmith kullanılmaz. Sahip: — (öneri: Emre)
- [ ] Transaction ve Network agent'ları: araç çıktısını yorumlar, sayı üretmez; araç bulgusu ile agent yorumu ayrı saklanır ve ekranda ayrı gösterilir. Sahip: —
- [ ] Yedi agent ve B1 için ayrı prompt dosyaları (`backend/finguardsim/prompts/<agent>.md`): görev, neye bakacağı, neyi yapmayacağı, çıktı biçimi, örnek; prompt hash'i audit'e yazılır. Sahip: —
- [ ] Rol başına bilgi paketi (tasarım belgesindeki "Gördüğü bilgi" sütunu). B1 hepsini tek pakette görür. Rubrik 2.0 RAG korpusundan çıkarılıp doğrudan Recommendation'a ve B1'e verilir. Sahip: —
- [ ] Deney koşulları protokol 3.0: B0, B1, B2, B3, B3/no_graph, B3/no_rag; B3/no_critic B2 ile aynı olduğu için kaldırılır. `docs/experiment-protocol.md` güncellenir; 2.0 raporları silinmez. Sahip: —
- [ ] Testler: her koşulun düğüm listesi ve beklenen çağrı sayısı, Critic döngüsünün en fazla bir tur olması, paralel uzmanların sabit sıralı birleşmesi, demo modu, kanıt/pasaj kimliği doğrulaması. Sahip: —
- [ ] `docs/architecture-v2.md`'deki "Transaction/Network LLM çağırmaz" kısmı v3'e göre güncellenir; süreç sayfaları (TO-BE, use case) yedi agent'a göre düzeltilir. Sahip: —

**5b. Aşama 2: Model C, dinamik iş birliği (B4).** 5a bittikten sonra başlar. Her adımda B3 testleri değişmeden geçmeli.
- [ ] Model C belgesi `main`'e alınır; belgedeki açık kararlar (15. bölüm: Investigator yetkisi, Critic bağımsızlığı, bütçe ve tur sınırları, görev öncelikleri) netleşir. Sahip: — (öneri: Umut)
- [ ] Mesaj ve görev sözleşmeleri (Pydantic) ve ortak vaka durumu: `REQUEST_ANALYSIS`, `SHARE_FINDING`, `CHALLENGE_FINDING` vb. Gönderen kimliği modelin beyanından değil, yürütme bağlamından alınır. Sahip: — (öneri: Umut)
- [ ] Orkestratör denetimleri: yetki, aynı veri üzerinde aynı isteğin tekrarını engelleme, vaka başına çağrı/token/süre üst sınırı, bitiş koşulları. Bütçe biterse sonuç başarılı analiz gibi gösterilmez. Sahip: —
- [ ] İlk dinamik adım: yalnız Transaction, KYC ve Network birbirinden ek analiz isteyebilir. Bu çalışınca Investigator ve Critic istekleri eklenir. Sahip: —
- [ ] Regulation'a sonradan gelen istekler aynı pasaj havuzunda cevaplanır; yeni arama gerekirse tarih filtreli arama aracından geçer ve audit'e yazılır. Sahip: —
- [ ] B4 koşulu protokol 3.0'a eklenir: B3 ile aynı vakalar, model, veri erişimi ve Critic; çağrı üst sınırı deneyden önce yazılır; çağrı, token, süre ve tekrar istekleri B3 ile yan yana raporlanır. Sahip: —
- [ ] Testler: tur ve bütçe sınırı, tekrar engeli, yetkisiz isteğin reddi, bitiş, demo modu. Sahip: —
- [ ] Dashboard: açılır "Agent iş birliği" paneli (kim kimden ne istedi, görev durumu, itirazlar); analist konuşmaların tamamını okumak zorunda kalmaz. Sahip: — (öneri: Umut)

### 6. Rehber korpusu ve RAG (Regulation agent'ı için)
Şu an korpusta iki kısa FATF özeti ve rubrik var; arama anahtar kelimeyle yapılıyor. Regulation agent'ının ayrıntılı analiz yapabilmesi için gerçek rehberler yüklenecek. Ayrıntı: tasarım belgesinde "Kaynak korpusu ve RAG".
- [x] Kaynak listesi: MASAK rehberleri ve ilgili düzenlemeler, FATF Tavsiyeleri ve risk temelli yaklaşım rehberleri, FATF gösterge raporları. Her kaynak için yayımlayan, tarih, `available_at`, URL, dil ve kullanım koşulu. Liste: [rag-kaynak-listesi.md](rag-kaynak-listesi.md). Öncelik 1 (4 MASAK rehberi, 2 mevzuat metni, 3 FATF yayını) 16 Aralık'ta kabul edildi. Liste kapalı değil; yeni kaynak belgedeki "Sonradan kaynak ekleme" adımlarıyla eklenir. Sahip: Ahmet
- [x] Telif kontrolü: yeniden yayıma izin vermeyen belge repoya konmaz; repoda kimlik, URL, hash ve indirme betiği tutulur. Sonuç kaynak listesi belgesinde:
  - Mevzuat metinleri serbest (FSEK md. 31).
  - FATF yayınları CC BY 4.0; atıfla repoya konabilir.
  - MASAK rehberlerinin metni repoya konmaz.

  Sahip: Ahmet
- [ ] **Ekip sorusu (isteğe bağlı):** MASAK'tan rehber metinlerini repoda tutmak için yazılı izin isteyelim mi? Şart değil; korpus izin olmadan da çalışır (metin yerelde indirilir). İzin gelirse pasaj metinleri de repoya konur ve deneyi başkaları daha kolay tekrarlar. Sahip: —
- [ ] Mevcut iki FATF özetine (`data/policies.json`) FATF'ın atıf biçimi ve uyarlama uyarısı eklenir (CC BY 4.0 şartı). Sahip: —
- [ ] Hazırlama betiği: indirme, hash doğrulama, bölüm/madde bazlı parçalama, pasaj kimlikleri. Sahip: Ahmet (dal: `ahmet-rag-korpus`)
- [ ] Hibrit arama (anahtar kelime + gömme), Türkçe/İngilizce; tarih filtresi korunur. Gömme modeli seçimi (API mi yerel mi) ekipçe yapılır. Sahip: —
- [ ] Retrieval değerlendirmesi: 20–30 soruluk set, recall@5; mevcut anahtar kelime aramasıyla karşılaştırma. Sahip: —
- [ ] Regulation agent'ı pasaj kimlikleriyle atıf yapar; `validate_references` pasaj kimliklerini de kontrol eder. Sahip: —

## Sonraki aşama

- [ ] Gemini'yi gerçek anahtarla dene: tek vakada B1, sonra B3; hata, kota ve token kayıtları doğru mu? Ücretsiz katmanda yalnız sentetik veri kullanılır.
- [ ] Canlı LLM ile (demo değil) tam deney (4., 5a ve 6. maddeler bitince; 5b bitince B4 de eklenir; Gemini ücretsiz kotası ya da OpenAI): protokol 3.0 koşulları, tekrar tutarlılığı, maliyet ve süre tablosu
- [ ] İnsan değerlendirmesi: desteksiz iddia ve kaynak doğruluğu için örneklem üzerinde rubrikle puanlama (ekip, mümkünse danışman)
- [ ] Analist–AI metrikleri için gerçek kullanım: birkaç vakayı ekip analist ve onaylayıcı rolünde baştan sona geçirsin, override ve geri gönderme sayıları kayda girsin
- [ ] PostgreSQL ile çalıştırmayı doğrula (yerel doğrulamalar şu an SQLite üzerinde)
- [ ] İkinci veri kaynağı: SynthAML veya AMLNet erişimi ve adaptörü (RQ5, genelleme)

## Final

- [ ] Rapor: metodoloji, sonuçlar, sınırlılıklar
- [ ] Tekrarlanabilirlik: tek komutla kurulum ve deneyin yeniden üretilmesi, sürüm ve seed'lerin kaydı
- [ ] Demo videosu
