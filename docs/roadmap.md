# FinGuardSim yol haritası

Son güncelleme: 12 Aralık 2026. Projenin tek iş listesi bu dosyadır.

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
- [x] Dört karar seçeneği: CLOSE / MONITOR / FURTHER_REVIEW / SEND_TO_COMPLIANCE_REVIEW (rubrik 2.0, protokol 2.0) — `ahmet` dalında, `main`'e alınmayı bekliyor

## Sıradaki işler

### 1. Dört etiket geçişini `main`'e al
- [ ] `ahmet` dalından `main`'e PR aç; Umut ve Emre baksın, birleştir. Sahip: Ahmet
- [ ] Birleştirdikten sonra herkes yerel `artifacts/finguardsim.db` ve `artifacts/experiments.db` dosyalarını silsin (eski etiketli kayıtlar yeni şemayla açılmaz). Sahip: herkes

### 2. Analistin kararını kaydet (Tasarım §10, §15 AnalystDecision)
Şu an sistem yalnız öneri üretiyor; analistin ne karar verdiği hiçbir yerde tutulmuyor. Tasarımın MVP listesinde zorunlu (madde 13).
- [ ] `AnalystDecision` modeli: karar, sistem önerisi, öneriden farklı mı (override), override gerekçesi, not, analist, zaman. Sahip: —
- [ ] API: karar kaydetme ve okuma; her karar audit kaydına düşsün (`ANALYST_DECISION_RECORDED`, `ANALYST_OVERRIDE_RECORDED`). Sahip: —
- [ ] Arayüz: vaka sayfasında karar paneli; öneriden farklı karar verilirse gerekçe zorunlu. Sahip: —
- [ ] Testler: override gerekçesiz kaydedilemez, karar audit geçmişinde görünür. Sahip: —

### 3. İkinci kişi onayı (Tasarım §12, §15 ReviewDecision)
AS-IS modelinde analistin önerisini ikinci bir kişi dört göz ilkesiyle onaylıyor; prototipte bu adım yok.
- [ ] `ReviewDecision` modeli ve API: onayla / geri gönder, not, onaylayan, zaman. Kararı veren kişi kendi kararını onaylayamaz. Sahip: —
- [ ] Arayüz: onay bekleyen vakalar listesi. Sahip: —

### 4. Geçmiş alarmları vaka verisine ekle (Tasarım §15 Alert, Previous cases)
Tasarım, analistin aynı müşterinin önceki alarmlarını ve nasıl sonuçlandığını görmesini istiyor (MVP madde 7). Case modelinde şu an böyle bir alan yok.
- [ ] Case modeline önceki alarmlar alanı (alarm kimliği, tarih, sonuç, kısa not); şemaları yeniden üret. Sahip: —
- [ ] Kontrollü vakalara örnek geçmiş alarmlar ekle; AMLSim adaptöründe yoksa açıkça "bilinmiyor" kalsın. Sahip: —
- [ ] Geçmiş alarmlar Investigator'ın kanıtlarına ve arayüzdeki vaka özetine girsin. Sahip: —

### 5. MONITOR için kontrollü test vakaları
Kilitli deney kümesinde MONITOR referanslı hiç vaka yok; bu sınıfın başarısı ölçülemiyor.
- [ ] Bağlamı tam ama tek açıklanmamış göstergesi olan yeni kontrollü vakalar yaz (dev ve test için ayrı ayrı). Sahip: —
- [ ] Referans kararlarını model çıktısı görmeden belirle; manifesti yeni sürümle kilitle (eski kilidi silmeden, tarih ve gerekçe yazarak). Sahip: —
- [ ] Demo deneyini yeniden üret, MONITOR satırının dolduğunu kontrol et. Sahip: —

### 6. Üretilen dosyaları git'ten çıkar
Şu an derleme ve deney çıktıları git'te tutuluyor; her çalıştırmada değişip çakışma yaratıyorlar.
- [ ] `artifacts/experiments-demo.json`, `artifacts/*.jpg`, `artifacts/screenshots/`, `output/pdf/` git'ten çıkarılsın ve `.gitignore`'a eklensin; nasıl yeniden üretileceği README'de yazsın. Sahip: —
- [ ] Use case PDF'i (`scripts/build_use_cases.py`) dört etiketle yeniden üretilsin ya da kaldırılsın (süreç modelleri `docs/process/` altında). Sahip: —

## Sonraki aşama

Yukarıdakiler bitince sırayla ele alınacak. Tasarımın MVP listesinde "ikinci aşama" olarak geçenler de burada.

- [ ] İzleme kuyruğu: MONITOR'a alınan vakalar, yeniden değerlendirme tarihi, süresi gelenler (Tasarım §11)
- [ ] Vakayı yeniden açma (`CASE_REOPENED`)
- [ ] Monitor ile Further review arasındaki sınırı ekipçe netleştir ve rubriğe yaz (TO-BE açık sorusu)
- [ ] Canlı LLM ile (demo değil) tam deney: B0–B3 ve ablation'lar, tekrar tutarlılığı, maliyet ve süre tablosu
- [ ] İnsan değerlendirmesi: desteksiz iddia ve kaynak doğruluğu için örneklem üzerinde rubrikle puanlama (ekip, mümkünse danışman)
- [ ] Araştırma / değerlendirme ekranı (Tasarım §14)
- [ ] İkinci veri kaynağı: SynthAML veya AMLNet erişimi ve adaptörü (RQ5, genelleme)
- [ ] Analist–AI metrikleri: override sayısı ve nedenleri, ikinci incelemede değişen karar sayısı (Tasarım §20)

## Final

- [ ] Rapor: metodoloji, sonuçlar, sınırlılıklar
- [ ] Tekrarlanabilirlik: tek komutla kurulum ve deneyin yeniden üretilmesi, sürüm ve seed'lerin kaydı
- [ ] Demo videosu
