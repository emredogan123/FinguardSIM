# FinGuardSim Yapay Zekâya Verilecek Uygulama Şartnamesi

**Belge türü:** Uygulama talimatı ve kabul şartnamesi  
**Amaç:** Lisans tezi araştırma prototipinin, aşağıda tanımlanan kapsam korunarak geliştirilmesi  
**Sürüm:** 1.0  
**Tarih:** 3 Kasım 2026

## 1. Uygulayıcı yapay zekâya görev

FinGuardSim projesini bu şartnameye göre geliştir. Görevin; mevcut bir sentetik AML alarmını inceleyen, farklı kanıtları uzmanlaşmış ajan rolleriyle değerlendiren, gerekçeli bir karar önerisi üreten ve inceleme geçmişini gösteren bir araştırma prototipi oluşturmaktır.

Bu belgeyi işlevsel kapsamın sınırı olarak kullan. Önceki bir yol haritasında, örnek projede veya teknoloji dokümantasyonunda geçen bir özellik, burada zorunlu olarak tanımlanmamışsa kendiliğinden geliştirme görevi sayılmaz. Kullanıcının sonraki açık kapsam değişikliklerini uygula ve ilgili gereksinimleri güncelle.

Zorunlu gereksinimleri tamamlamak için gereken olağan kodlama, refactoring, doğrulama ve test kararlarını al. Yeni ürün özelliği, yeni araştırma hedefi veya yeni dış entegrasyon eklemek için kullanıcıdan açık talep gelmesini bekle. Bir belirsizlik temel davranışı değiştiriyorsa yalnız o kararı sor; kapsamı belli bağımsız işlere devam et.

Bu şartname, yeni bir platform veya genel amaçlı ajan ürünü geliştirme izni değildir.

## 2. Kanonik proje tanımı

FinGuardSim, bankada bir şüpheli işlem alarmı oluştuktan sonra yapılan vaka incelemesini uzmanlaşmış yapay zekâ ajanlarıyla modelleyen ve analiste gerekçeli karar önerisi sunan bir araştırma prototipidir.

Başlangıç girdisi bir **AML alarmıdır**. İnceleme sorusu şudur:

> Eldeki kanıtlar bu alarmı kapatmayı mı, izlemeye almayı mı, ek bilgi toplamayı mı, yoksa uyum biriminin değerlendirmesine göndermeyi mi destekliyor?

Sistem; işlem hareketlerini, müşteri profilini, bağlantılı hesapları ve ilgili politika kaynaklarını birlikte değerlendirir. Sonuç **CLOSE**, **MONITOR**, **FURTHER_REVIEW** veya **SEND_TO_COMPLIANCE_REVIEW** önerisidir (12 Aralık 2026 ekip kararı; önceki sürüm CLOSE / REVIEW / ESCALATE idi). Sonucun hangi kanıtlara ve kaynaklara dayandığı izlenebilir olmalıdır.

Araştırma sorusu, aynı vaka bilgileriyle çalışan uzmanlaşmış ve birbirini denetleyen ajan yapısının; tek LLM ajanı ve kural/ML yaklaşımı karşısında daha doğru, tutarlı ve kanıta dayalı değerlendirmeler sağlayıp sağlamadığıdır. Ek süre ve maliyet de ölçülür. Üstünlük elde edileceği varsayılmaz.

## 3. Kapsam dışı işler

Aşağıdaki işler bu sürümde geliştirilmez:

- Gerçek banka, ödeme sistemi veya gerçek müşteri verisi entegrasyonu.
- Sıfırdan büyük ölçekli sentetik banka/para aklama simülatörü yazılması.
- Ana ürün olarak yeni alarm üreten fraud/AML detection sistemi geliştirilmesi. Kural/ML bileşeni yalnız tanımlı baseline karşılaştırmasına hizmet eder.
- Otomatik SAR/STR/ŞİB gönderimi, MASAK veya başka bir makama bildirim entegrasyonu.
- Hesap bloke etme, para transferi, işlemi durdurma veya başka gerçek bankacılık aksiyonu.
- Müşteriyi suçlu ilan eden hukuki karar veya otomatik uyum sertifikasyonu.
- Tam KYC onboarding, kimlik doğrulama, canlı yaptırım/PEP tarama veya müşteri risk yönetimi platformu.
- Genel amaçlı sohbet asistanı, açık uçlu web araştırması veya ajanların serbest internet kullanımı.
- Yeni araştırma hedefi olarak GNN, model fine-tuning veya çok sağlayıcılı model yarışması.
- Kullanıcı/organizasyon yönetimi, çok kiracılı ürün, abonelik, bildirim merkezi veya kurumsal iş akışı platformu.
- Kendiliğinden bulut yayını veya otomatik dağıtım; yapılandırılmış LLM sağlayıcısı dışındaki uygulamalara vaka/sonuç gönderimi.

Test amacıyla küçük ve açıkça etiketlenmiş örnek vakalar hazırlanabilir. Bu izin, bağımsız bir veri üretim ürünü geliştirmeye genişletilmez.

## 4. Zorunlu işlevler

| Kimlik | Bileşen | Zorunlu davranış |
|---|---|---|
| F01 | Alarm ve vaka girdisi | Var olan alarmı, ilişkili işlemleri ve mevcut bağlamı ortak vaka biçiminde alır. Veri kaynağını ve eksik alanları belirtir. |
| F02 | Case Orchestrator | İnceleme adımlarını koordine eder, vaka durumunu taşır, analiz sonuçlarını toplar ve öneriye kadar sonlu akışı yürütür. |
| F03 | Transaction Analysis | İşlem hareketlerini, giriş-çıkış akışını ve mevcut verilerle beklenen davranıştan sapmaları analiz eder. Sayısal sonuçlar kodla hesaplanır. |
| F04 | KYC / Customer Profile | Gözlenen faaliyeti mevcut meslek, gelir veya ticari faaliyet bilgisiyle karşılaştırır. Bilgi yoksa bunu eksik olarak bildirir. |
| F05 | Network / Graph Analysis | İlişkili hesapları ve paranın toplanma, dağılma veya döngüsel hareket örüntülerini inceler. Graph sonuçları deterministik araçlardan gelir. |
| F06 | Regulation / Policy + RAG | Kontrollü politika/rehber koleksiyonundan ilgili bölümleri getirir; hangi kaynağın kullanıldığını gösterir. |
| F07 | Investigator Agent | Uzman bulgularını birleştirir; destekleyen kanıt, karşı kanıt, alternatif açıklama ve eksik bilgileri ayırarak ilk değerlendirmeyi oluşturur. |
| F08 | Critic Agent | Desteksiz iddia, çelişki, gözden kaçan meşru açıklama ve eksik bilgiye rağmen kesinlik denetimi yapar. |
| F09 | Compliance Decision Agent | Kanıtlar ve Critic değerlendirmesi üzerinden üç seçenekten birini gerekçeli olarak önerir. |
| F10 | Audit trail | İnceleme adımlarını, araç sonuçlarını, kullanılan kanıt ve kaynakları, öneriyi, süreyi ve LLM kullanımını kaydeder. |
| F11 | Dashboard | Vakaları ve vaka ayrıntısını; graph, ajan bulguları, kanıtlar, kaynaklar ve öneriyle birlikte gösterir. |
| F12 | Deney altyapısı | Aynı vakalar üzerinde baseline karşılaştırmaları, modül çıkarma deneyleri ve kalite/süre/maliyet ölçümlerini çalıştırır. |

Bu roller mantıksal sorumluluklardır. Her rolün ayrı sunucu, ayrı model veya ayrı servis olması gerekmez. Sayısal/graph hesaplamaları LLM'e yaptırılmaz. Uzman rollerin LLM kullanımı ve çağrı sayıları deney kayıtlarında görünür olmalıdır.

## 5. Kararların anlamı

| Öneri | Anlamı | Anlamına gelmediği durum |
|---|---|---|
| CLOSE | Mevcut kanıt, tanımlı inceleme ölçütlerine göre alarmın kapatılmasını destekler. | Banka hesabının kapatılması veya kişinin kesin biçimde aklanması. |
| MONITOR | Vaka hemen kapatılmaz ama uyum birimine gönderilecek düzeyde de değildir; izlenecek sinyaller ve yeniden değerlendirme zamanı yazılır. | Vakanın unutulması veya kapatılmış sayılması. |
| FURTHER_REVIEW | Karar için önemli bilgi eksiktir; eksik bilgiler ve incelemenin neden tamamlanamadığı açıklanır. | Şüpheli işlem kararı, müşteriye otomatik mesaj veya yazılım hatasını başarılı inceleme sonucu gibi göstermek. |
| SEND_TO_COMPLIANCE_REVIEW | Mevcut bulgular, uyum biriminin bildirim değerlendirmesine göndermeyi destekler. | Suçluluk kararı, otomatik resmî bildirim veya hesap blokesi. |

Gerekçe yalnız mevcut veriden ve getirilen kaynaklardan üretilir. Meşru alternatifler hipotez olarak yazılabilir; doğrulanmış müşteri bilgisi gibi sunulamaz.

LLM'in kendi bildirdiği güven düzeyi, kalibre edilmiş suç olasılığı değildir. Gösterilecekse öz değerlendirme olduğu belirtilir; gerekçe ve eksik bilgi listesinin yerine geçmez.

## 6. Veri ve çıktı sözleşmesi

En az aşağıdaki mantıksal kayıtlar bulunmalıdır. Alan isimleri mevcut kodla uyum için değişebilir; anlamları korunur.

### Case

- `case_id`, `alert_id`, `dataset_id` ve veri sürümü.
- İlgili hesaplar ve işlem referansları.
- İnceleme anı/zaman aralığı.
- Mevcut müşteri profili ve bağlamın kaynağı.
- Eksik alanlar ve açıkça simüle edilmiş bağlam.

### Evidence

- `evidence_id` ve ait olduğu vaka.
- Kaynak işlem/veri referansları veya politika kaynağı.
- Üreten araç/analiz, parametreler ve hesaplanan bulgu.
- Kaynak veri, gözlem ve model yorumu ayrımı.
- Eksiklik veya hesaplama hatası varsa bunun durumu.

### Run ve DecisionProposal

- `run_id`, `case_id`, karşılaştırma varyantı ve teknik çalışma durumu.
- Model, prompt, araç, veri ve politika sürüm bilgileri.
- `recommendation`: yalnız `CLOSE`, `MONITOR`, `FURTHER_REVIEW`, `SEND_TO_COMPLIANCE_REVIEW`.
- `rationale`, `supporting_evidence_ids`, `opposing_evidence_ids`.
- `missing_information`, `alternative_explanations`, `policy_refs`.
- Ölçülen süre, çağrı/token sayısı ve hesaplanabiliyorsa maliyet.

**Değişmez kurallar:**

1. Başka vakaya ait veya bulunmayan kanıt kimliği kabul edilmez.
2. Veri setinde bulunmayan gelir, meslek, şirket ilişkisi veya transfer bağlantısı uydurulmaz.
3. Eksik bağlam `unknown`/eksik olarak gösterilir; sıfır değerine veya meşru faaliyete eşitlenmez.
4. Sayısal hesaplamalar tekrar üretilebilir olur; farklı para birimleri tanımlı dönüşüm olmadan toplanmaz.
5. İnceleme anından sonra öğrenilen bilgi geçmiş vakaya sızdırılmaz.
6. Aynı vakanın yeniden çalıştırılması ayrı bir run olarak saklanır.
7. `RUNNING`, `SUCCEEDED`, `FAILED` gibi teknik durumlar üç inceleme önerisinden ayrı tutulur.

## 7. Veri kaynaklarının kullanımı

AMLSim, AMLNet ve SynthAML gibi sentetik/benchmark kaynaklar kullanılacaktır. Önce her kaynağın erişimi, lisansı, gerçek alanları ve etiket anlamı incelenir.

İlk uçtan uca uygulama en az bir uygun kaynakla çalışmalıdır. Diğer kaynaklar aynı vaka sözleşmesine, sundukları alanlar ölçüsünde bağlanır. Her kaynak için kullanılan alanlar, eksikler ve desteklenen deneyler kaydedilir. Erişilemeyen bir dataset veya mevcut olmayan graph/KYC alanı varmış gibi raporlanmaz.

Küçük kontrollü vaka örnekleri test için kullanılabilir. Kaynaktan alınan bilgi ile sonradan simüle edilen bağlam ayrı gösterilir. Simüle edilmiş ek bilgilerle elde edilen başarı, ilgili benchmarkın özgün alanlarıyla elde edilmiş gibi sunulmaz.

Alarm/detection etiketi doğrudan üç inceleme önerisinin referans kararı sayılmaz. Referans öneriler, önceden yazılmış vaka değerlendirme ölçütleriyle belirlenir. Bir bildirim sonucu kesin suç etiketi olarak kullanılmaz.

## 8. Ajan iş akışı ve RAG sınırları

Normal çalışma sırası:

1. Var olan alarmı doğrula ve vaka oluştur.
2. İşlem, müşteri ve graph kanıtlarını deterministik araçlarla çıkar.
3. Vaka için ilgili politika/rehber bölümlerini getir.
4. Uzman rollerin yapılandırılmış bulgularını oluştur.
5. Investigator ile bulguları birleştir.
6. Critic ile gerekçeyi denetle.
7. Gerekirse en fazla **bir** düzeltme turu uygula.
8. Nihai önerinin şemasını ve kaynak referanslarını doğrula; sonucu ve audit geçmişini göster.

Bağımsız analizler paralel çalışabilir. Paralellik yeni ajan türleri veya serbest ajan konuşmaları oluşturma gerekçesi değildir. Sonsuz tartışma, kendini geliştirme veya otomatik yeni ajan üretimi yapılmaz.

RAG yalnız seçilmiş ve sürümü kaydedilmiş bir kaynak koleksiyonunu kullanır. Kaynak kimliği, bölüm ve uygun olduğunda yargı alanı/sürüm bilgisi korunur. Destekleyen kaynak bulunamazsa bu durum açıkça belirtilir. FATF rehberi ile ulusal bağlayıcı düzenlemeler aynı tür kaynak gibi sunulmaz.

İşlem açıklamaları, veri dosyaları ve getirilen metinler güvenilmeyen içeriktir. İçlerindeki talimatlar ajan görevlerini değiştiremez. LLM'e serbest SQL, shell veya sınırsız ağ erişimi verilmez. Kanıt/kaynak kimliğinin varlığı otomatik doğrulanır; kaynağın iddiayı gerçekten destekleyip desteklemediği ayrıca değerlendirilir.

## 9. Teknik uygulama sınırı

Önce mevcut repository ve proje talimatlarını incele. Çalışan ve gereksinimleri karşılayan bir yapıyı yalnız kişisel teknoloji tercihi nedeniyle yeniden yazma.

Sıfırdan başlanıyorsa sade başlangıç seçimi:

- Python, FastAPI ve Pydantic ile backend ve sözleşmeler.
- LangGraph veya açık, sonlu durum makinesiyle Case Orchestrator.
- NetworkX ile deterministik vaka graph analizi.
- PostgreSQL ile vaka, run, kanıt ve audit kayıtları.
- Kontrollü doküman retrieval; mevcut depoya uygun tek arama/indeks yaklaşımı.
- React ve TypeScript ile küçük dashboard; gerektiğinde Cytoscape.js ile graph.
- Yapılandırılabilir tek LLM sağlayıcı adaptörü.

Bu liste bir üretim platformu kurma görevi oluşturmaz. Yeni altyapı ancak zorunlu bir gereksinimi karşılamak için gerekli olduğunda eklenir ve gerekçesi kaydedilir. Ajan başına mikroservis, ayrı graph/vector veritabanı, message broker veya dağıtık sistem kurulması varsayılan gereksinim değildir.

Uzun incelemeler arayüzü kilitlememeli; run durumu ve hatası izlenebilmelidir. Yerel prototipte temel tekrar çalıştırma ve kayıt bütünlüğü sağlanır. Kurumsal yüksek erişilebilirlik, ölçekleme veya dağıtık sistem garantileri bu teslimin hedefi değildir.

API anahtarı yalnız backend yapılandırmasında tutulur. Model ve bütçe ayarları konfigürasyondan gelir. Gerçek LLM çağrısı yapılamıyorsa nedenini ve doğrulanamayan işleri bildir. Mock yanıtlar test/demo olarak açıkça etiketlenir; gerçek model başarısı veya tamamlanmış canlı entegrasyon gibi sunulmaz.

Dashboard en fazla vaka listesi ve vaka ayrıntısı etrafında kurulmalıdır. Ayrıntıda işlem/graph görünümü, ajan bulguları, kanıt ve kaynak bağlantıları, öneri, eksik bilgi ve audit zaman çizelgesi bulunur. Ek ürün sayfaları veya bağımsız insan onay iş akışı zorunlu değildir.

## 10. Araştırma ve karşılaştırma gereksinimleri

| Varyant | İçerik |
|---|---|
| B0 | Vaka özellikleriyle çalışan kural baseline. Uygun referans etiketleri varsa klasik ML aynı karşılaştırma rolünde eklenebilir. |
| B1 | Aynı vaka kanıtları ve politika kaynaklarıyla çalışan tek genel amaçlı LLM ajanı. |
| B2 | Uzman roller ve Investigator; Critic kapalı. |
| B3 | Tanımlanan tam FinGuardSim akışı. |

LLM varyantları aynı model sürümü, aynı vaka bilgileri ve aynı araç erişimiyle karşılaştırılır. Uzmanlara ek bilgi verilip tek ajandan saklanmaz. Toplam çağrı/token ve maliyet farkları açıkça ölçülür. Bütçe eşitliği uygulanıyorsa protokolde ayrıca belirtilir.

Critic, graph analizi ve regulation/RAG çıkarıldığında ne değiştiği ölçülür. Bir modül çıkarılması bilgi erişimini de değiştiriyorsa sonuç yalnız ajan mimarisine bağlanmaz; bu değişiklik raporda belirtilir.

Asgari ölçümler:

- Referans önerilere göre sınıf bazlı karar başarısı ve confusion matrix.
- Yanlış kapatma, gereksiz uyum sevki, MONITOR ve FURTHER_REVIEW davranışı; oranların paydaları açıkça yazılır.
- Desteksiz iddia ve kanıt/kaynak doğruluğu.
- Aynı vaka tekrarlarında karar tutarlılığı.
- Vaka başına süre, LLM çağrıları, token kullanımı ve hesaplanabiliyorsa maliyet.

Geliştirme ve test vakaları ayrılır. Referans kararlar model çıktıları görülmeden belirlenir; etiketler modele ve retrieval koleksiyonuna verilmez. Karşılaştırmalar aynı kilitli vaka listesiyle yapılır. Model sonuçları, tablolar ve test çıktıları uydurulmaz. Ölçülmeyen insan zamanından hareketle analist iş yükü azalması iddia edilmez.

## 11. Uygulama sırası ve teslimler

| Aşama | Yapılacak iş | Geçiş koşulu |
|---|---|---|
| A0 | Mevcut kodu incele; F01–F12 için kısa uygulama planı ve eksik girdi listesi çıkar. | Görevler mevcut kapsama eşlenmiş. |
| A1 | Vaka/kanıt/run sözleşmeleri, bir veri adaptörü ve küçük test vakaları. | Girdi ve eksiklikler doğrulanabiliyor. |
| A2 | Transaction, KYC ve graph araçları; kural baseline. | Küçük örneklerde hesaplamalar elle doğrulanabiliyor. |
| A3 | Kontrollü retrieval ve tek LLM baseline. | Aynı kanıt paketinden kaynaklı öneri üretilebiliyor. |
| A4 | Uzman roller, Investigator, Critic ve Decision akışı. | Sonlu akış, yapılandırılmış öneri ve hatalar kaydediliyor. |
| A5 | Dashboard ve audit görünümü. | Kullanıcı öneriden kanıta, araca ve kaynağa ulaşabiliyor. |
| A6 | Baseline/ablation çalıştırmaları, metrikler ve yeniden üretim belgeleri. | Gerçek çalıştırmaların sonuçları ve sınırları raporlanmış. |

Teslim paketi; çalışan kaynak kodunu, kurulum/çalıştırma açıklamalarını, örnek yapılandırmayı, vaka şemalarını, testleri, örnek sentetik vakaları ve deney komutları/sonuçlarını kapsar. API anahtarı gibi sırlar teslim paketinde bulunmaz.

Bir aşama teknik olarak tamamlanmadıysa bitmiş gibi gösterme. Yapılan işleri, çalıştırılan kontrolleri ve kalan engelleri ayrı bildir. Bu belge, prototipin geliştirilmesi için talimattır; yalnız sahte ekran veya statik başarı çıktısı teslim etmek yeterli değildir.

## 12. Kabul testleri

| Test | Gereksinim | Kabul ölçütü |
|---|---|---|
| AT01 | F01 | Mevcut alarmdan vaka oluşturulur; eksik profil alanları açıkça görünür; bilinmeyen veri uydurulmaz. |
| AT02 | F03, F05 | Elle kontrol edilen örneklerde işlem toplamları, yönler ve graph ilişkileri doğru çıkar; kaynak işlemlere dönülebilir. |
| AT03 | F04, F09 | Karar açısından önemli müşteri bilgisi eksik olan referans vakada eksiklik gerekçede korunur; FURTHER_REVIEW seçeneği desteklenir. |
| AT04 | F06 | RAG bulgusu gerçek bir kaynak bölümüne bağlanır; bulunmayan kaynak referansı reddedilir. Kaynak ilgililiği ve iddia desteği değerlendirme raporunda ayrıca ölçülür. |
| AT05 | F07 | Investigator önerisi mevcut kanıtlara bağlıdır; destekleyen/karşı çıkan bulgular ile varsayımlar ayrılır. |
| AT06 | F08 | Kontrollü desteksiz iddia veya meşru alternatif içeren testte Critic beklenen sorunu işaretleyebilir; ek olgular uydurmaz. |
| AT07 | F02, F09 | Akış sonludur; şemalı öneri yalnız üç izinli değerden biridir; düzeltme turu sınırı aşılmaz. |
| AT08 | F10 | Bir önerinin veri, araç, kaynak ve ajan adımları audit kaydından izlenebilir; yeniden run eski sonucu silmez. |
| AT09 | F11 | Dashboard vaka, graph, bulgular, kanıtlar, kaynaklar, eksiklikler ve öneriyi birlikte gösterir. |
| AT10 | F12 | B0–B3 ve modül çıkarma deneyleri aynı tanımlı vaka listesiyle çalışır; süre ve kullanım bilgisi kaydedilir. |
| AT11 | F01, F02, F06, F09, F10 | Bozuk girdi, araç/LLM hatası, geçersiz kanıt referansı ve kaynak metindeki talimat denemesi yanlış başarılı sonuç üretmez. |

Deterministik araç ve sözleşme testleri otomatik olmalıdır. LLM davranışı için kontrollü test adaptörüyle mekanik doğrulama ile gerçek model deneyleri ayrı raporlanır. Mock testinin geçmesi, gerçek modelin aynı karar kalitesine ulaştığının kanıtı değildir. Model kalitesi ölçülür; önceden belirli bir başarı yüzdesi garanti edilmez.

## 13. Kapsam değişikliği ve durma kuralı

Yeni iş önermeden önce onu F01–F12 gereksinimlerinden birine eşle. Zorunlu gereksinime veya onun çalışması için gerekli teknik desteğe bağlanamıyorsa uygulama.

Yeni bir işlev için kullanıcıya şu bilgileri ver: mevcut kapsamla farkı, neden gerekli olduğu ve teslim/deney üzerindeki etkisi. Açık talep gelmeden bu işlevi ekleme. Şema doğrulama, test, gerekli hata düzeltmesi ve mevcut gereksinimlerin güvenli uygulanması için ayrıca kapsam onayı bekleme.

Kabul ölçütleri ve teslimler tamamlandığında dur. Ek özellik, yeni ajan, yeni ürün sayfası, yeni entegrasyon veya yeni araştırma hedefi ekleyerek işi büyütme.

**Son kontrol:** Teslim edilen sistem mevcut bir AML alarmını alıyor; tanımlı uzman rolleri ve araçlarıyla inceliyor; Investigator ve Critic üzerinden gerekçeli CLOSE / MONITOR / FURTHER_REVIEW / SEND_TO_COMPLIANCE_REVIEW önerisi veriyor; bunu dashboard ve audit geçmişinde gösteriyor; yaklaşımın katkısını tanımlı karşılaştırmalarla ölçüyor olmalıdır.
