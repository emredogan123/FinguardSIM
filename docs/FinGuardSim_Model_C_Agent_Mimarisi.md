# FinGuardSim — Model C: Collaborative Multi-Agent Architecture

**Ekip içi mimari tasarım belgesi**  
**Yaklaşım:** Hybrid Investigation Lead  
**Teknoloji tercihi:** LangChain + LangGraph  
**Geliştirme deposu:** [emredogan123/FinguardSIM](https://github.com/emredogan123/FinguardSIM)  
**Durum:** Ekip değerlendirmesine sunulan hedef mimari; mevcut uygulamanın tamamlanmış özelliklerinin listesi değildir.

## 1. Ne geliştirmek istiyoruz?

FinGuardSim, bankalarda AML (Anti-Money Laundering) alarmı oluştuktan sonra başlayan vaka incelemesini destekleyen bir araştırma prototipidir. Amaç yeni alarm üretmekten ziyade mevcut alarmı anlamlandırmak, dağınık bilgileri bir araya getirmek, kanıtları incelemek ve insan analiste gerekçeli bir öneri sunmaktır.

Sistemimizde yedi uzmanlaşmış AI agent bulunur. Bu agent'lar yalnızca kendilerine verilen işi tamamlayan sabit işlem adımları değildir. Kendi uzmanlık alanlarında değerlendirme yapabilir, başka bir agent'tan ek analiz isteyebilir, bulgulara itiraz edebilir ve yeni kanıt geldikçe değerlendirmelerini güncelleyebilirler.

**Temel prensip:** Agent'lar düşünür ve iş birliği yapar; deterministik yazılım araçları hesaplar ve kuralları uygular; insan nihai kararı verir.

- Gerçek müşteri verisi yerine sentetik/benchmark vakalar kullanılır.
- AI doğrudan vaka kapatmaz veya resmî şüpheli işlem bildirimi yapmaz.
- Vaka güven yüzdesi, suç olasılığı veya yapay risk puanı gösterilmez.
- Her önemli bulgu erişilebilir kanıta bağlanır; eksik bilgi ve karşı kanıt saklanır.

## 2. Neden Model C?

Investigator Agent'ın diğer dört uzmanla ilişkisini üç farklı şekilde kurabiliriz.

| Model | Çalışma biçimi | Avantaj | Dezavantaj |
|---|---|---|---|
| A — Supervisor | Investigator uzmanlara görev dağıtan merkezi yöneticidir. | Hedefli koordinasyon ve görev kontrolü | Merkezi hata noktası, ilk hipoteze aşırı bağlılık ve darboğaz riski |
| B — Equal Peer | Uzmanlar eşit seviyede iş birliği yapar; Investigator sentezden sorumludur. | Uzman bağımsızlığı ve dağıtık problem çözme | Görev tekrarı ve sonlandırma karmaşıklığı |
| **C — Hybrid Investigation Lead** | Uzmanlar bağımsız iş birliği yapar; Investigator inceleme bütünlüğünü takip eder. | Uzman otonomisi ile vaka koordinasyonunu birleştirir. | Açık yetki, mesaj ve görev kuralları gerektirir. |

Bu karşılaştırma teorik tasarım değerlendirmesidir; ölçülmüş performans sonucu değildir.

### Model C'nin farkı

Investigator bir **inceleme lideridir**, mutlak yönetici değildir. Dört uzman agent, kendi çalışmalarını başlatmak veya birbirlerinden analiz istemek için Investigator'ın onayını beklemez. Investigator çözülmemiş soruları takip eder, gerekli ek çalışmaları talep eder ve genel vaka değerlendirmesini hazırlar. Critic ise Investigator'dan bağımsız olarak kalite kontrolü yapar.

```mermaid
flowchart TB
    A[Model A: Supervisor] --> S[Investigator yönetir]
    S --> U1[Uzman ekip]
    B[Model B: Equal Peer] --> P[Uzmanlar ve Investigator iş birliği]
    C[Model C: Hybrid Lead] --> H[Bağımsız uzman ekip]
    C --> L[Investigator: inceleme lideri]
    H <--> L
```

## 3. Genel sistem mimarisi

```mermaid
flowchart TB
    ALERT[AML alarmı] --> ORCH[Deterministik Case Orchestrator]
    ORCH --> AGG[Case Evidence Aggregator]
    AGG --> T[Transaction Agent]
    AGG --> K[KYC Agent]
    AGG --> N[Network Agent]
    AGG --> R[Regulation Agent]
    subgraph TEAM[Bağımsız uzman ekip]
        T <--> COMM[Agent Communication Layer]
        K <--> COMM
        N <--> COMM
        R <--> COMM
    end
    COMM <--> I[Investigator Agent - Investigation Lead]
    COMM <--> C[Critic Agent - Bağımsız kontrol]
    I <--> C
    I --> G[Orchestrator: tamamlanma kontrolü]
    C --> G
    G --> REC[Recommendation Agent]
    REC -. Ek analiz talebi .-> COMM
    REC --> HUMAN[Human Analyst]
    HUMAN --> REVIEW[İkinci inceleme / Uyum değerlendirmesi]
    COMM <--> M[(Ortak vaka hafızası)]
    ORCH <--> M
    ORCH --> AUDIT[(Audit Trail)]
    REVIEW --> AUDIT
```

Şema mantıksal iletişim ilişkilerini gösterir. Agent'lar birbirlerini doğrudan ve sınırsız biçimde çalıştırmaz; bütün talepler Orchestrator'ın yetki, kaynak ve görev kontrollerinden geçer. Audit yalnız son adımda değil, tüm süreç boyunca tutulur.

| Katman | Görev |
|---|---|
| Veri ve kanıt | Alarm bağlamı, işlemler, müşteri profili, görünür ağ, geçmiş vakalar ve politika kaynakları |
| Uzman analiz | Transaction, KYC, Network, Regulation |
| İnceleme liderliği | Investigator |
| Bağımsız kontrol | Critic |
| Karar desteği | Recommendation |
| İnsan kontrolü | Analist, ikinci inceleyici ve gerektiğinde uyum birimi |
| Teknik kontrol | Orchestrator, iletişim katmanı, görev kuyruğu, kalıcı kayıtlar ve audit |

## 4. Yedi agent ve sorumlulukları

### 4.1 Transaction Analyst Agent

**Temel soru:** İşlem davranışında açıklanması gereken ne var?

- İşlem geçmişini, alarmı tetikleyen işlemleri ve deterministik analiz sonuçlarını inceler.
- İşlem hacmi, sıklığı, para giriş-çıkışı ve geçmiş davranışla karşılaştırma gibi bulguları yorumlar.
- KYC'den müşteri bağlamı, Network'ten karşı taraf analizi, gerektiğinde Regulation'dan politika bağlamı isteyebilir.
- Çıktı: işlem bulguları, kaynak işlem kimlikleri, karşı kanıtlar ve eksik bilgiler.
- Sınır: LLM'e aritmetik yaptırılmaz; müşteri profili değiştirilemez; nihai vaka önerisi verilemez.

### 4.2 KYC / Customer Profile Agent

**Temel soru:** Gözlenen faaliyet müşterinin bilinen profiliyle açıklanabiliyor mu?

- Beklenen ve gerçekleşen faaliyetleri karşılaştırır.
- Meşru açıklama hipotezleri ve eski/eksik müşteri bilgilerini belirler.
- Transaction ve Network'ten hipotezlerini destekleyecek veya çürütecek analiz isteyebilir.
- Çıktı: profil uyumu/uyumsuzluğu, eksik bilgiler, doğrulanmış bulgular ve doğrulanmamış açıklamalar.
- Sınır: bilinmeyen gelir, meslek veya ticari ilişki uydurulamaz; gerçek müşteriye mesaj gönderilemez.

### 4.3 Network Analyst Agent

**Temel soru:** Gözlemlenebilir hesap ilişkileri ve para akışı ne ifade ediyor?

- NetworkX gibi araçların oluşturduğu graph ve ilişki analizlerini yorumlar.
- Görünür hesap kümelerini, karşı taraf ilişkilerini ve ağ örüntülerini vaka bağlamında değerlendirir.
- Transaction ve KYC'den ek işlem veya profil bilgisi isteyebilir.
- Çıktı: kaynak işlemlerle bağlı ağ bulguları, alternatif açıklamalar ve gözlemlenebilirlik sınırları.
- Sınır: karşı bankanın görünmeyen bakiyeleri, hesap hareketleri veya ilişkileri tahmin edilerek gerçekmiş gibi sunulamaz. Ağ örüntüsü tek başına suç kanıtı değildir.

### 4.4 Regulation / Policy Agent

**Temel soru:** Hangi politika ve düzenleyici kaynaklar bu vakayla ilişkili?

- Kontrollü doküman koleksiyonundan retrieval/RAG ile ilgili kaynakları getirir.
- Kaynakların vaka bulgularına uygulanabilirliğini ve sınırlarını değerlendirir.
- Uzmanlardan bir bulgunun bağlamını açıklamalarını isteyebilir.
- Çıktı: kaynak kimliği, bölüm, versiyon, geçerlilik tarihi ve vaka ile bağlantısı.
- Sınır: kaynak uyduramaz; hukuki bildirim kararı veremez; simüle edilmiş kurum politikası gerçek mevzuat gibi sunulamaz.

### 4.5 Investigator Agent — Investigation Lead

**Temel soru:** Tüm kanıtlar birlikte değerlendirildiğinde vaka nasıl açıklanabilir?

- Dört uzman agent'ın bulgularını birleştirir; vaka hipotezlerini ve çelişkileri değerlendirir.
- Eksik analizleri belirler, hedefli ek görevler talep eder ve inceleme kapsamını takip eder.
- Bulguların yeterli olup olmadığını değerlendirir; hazır olduğunda tamamlanma kontrolü talep eder.
- Critic'in itirazları ve yeni kanıtlar doğrultusunda kendi sentezini günceller.
- Çıktı: bütünsel vaka değerlendirmesi, destek/karşı kanıtlar, alternatif açıklamalar ve çözülmemiş sorular.
- Sınır: uzmanların orijinal bulgularını değiştiremez, itirazları gizleyemez, Critic'i devre dışı bırakamaz, teknik sınırları aşamaz ve insan kararını veremez.

### 4.6 Critic Agent — Independent Review

**Temel soru:** İnceleme sonuçları gerçekten eldeki kanıtlarla destekleniyor mu?

- Investigator sentezini ve gerektiğinde uzman agent bulgularını sorgular.
- Desteklenmeyen iddiaları, gözden kaçan karşı kanıtları, veri eksiklerini ve aşırı kesin yorumları tespit eder.
- Investigator'dan revizyon veya uzmanlardan doğrudan ek analiz isteyebilir.
- Çıktı: itirazlar, kaynak referansları, gerekli düzeltmeler ve çözülmemiş sorunlar.
- Sınır: orijinal bulguları değiştiremez, kanıt uyduramaz, nihai öneriyi tek başına belirleyemez. Investigator'a bağlı bir alt agent değildir.

### 4.7 Recommendation Agent

**Temel soru:** Mevcut inceleme sonucunda analiste hangi aksiyon önerilmeli?

- Son uzman bulgularını, Investigator değerlendirmesini ve Critic itirazlarını birlikte okur.
- Gerekçeli ve kanıta bağlı dört öneriden birini hazırlar.
- Eksik veya çelişkili bilgi varsa kontrollü ek inceleme talebi açabilir; yeni bulgu gelirse kalite kontrolü yeniden uygulanır.
- Çıktı: öneri, gerekçe, destekleyen ve karşı kanıtlar, eksik bilgiler, gerekiyorsa izleme planı.
- Sınır: vakayı kapatamaz, resmî bildirim yapamaz, analistin kararını değiştiremez.

## 5. Yetki matrisi

| Agent | Alan analizi | Ek analiz talebi | Bulgulara itiraz | Vaka sentezi | Aksiyon önerisi | Nihai karar |
|---|---|---|---|---|---|---|
| Transaction | Evet | Evet | Evet | Hayır | Hayır | Hayır |
| KYC | Evet | Evet | Evet | Hayır | Hayır | Hayır |
| Network | Evet | Evet | Evet | Hayır | Hayır | Hayır |
| Regulation | Evet | Evet | Evet | Hayır | Hayır | Hayır |
| Investigator | Genel | Evet | Evet | Evet | Hayır | Hayır |
| Critic | Kalite kontrol | Evet | Evet | Hayır | Hayır | Hayır |
| Recommendation | Sonuç değerlendirmesi | Evet | Evet | Hayır | Evet | Hayır |
| Human Analyst / Reviewer | İnsan incelemesi | Evet | Evet | Evet | Evet | Rolü kapsamında evet |

Her agent'a yalnız göreviyle ilgili veri ve araçlar verilir. Hiçbir agent başka bir agent'ın geçmiş bulgusunu silemez. Revizyonlar yeni sürüm olarak kaydedilir. Bu sınırlar yalnız prompt ile değil, backend doğrulaması ve araç erişim kuralları ile uygulanmalıdır.

## 6. Orchestrator neden ayrı bir AI agent değil?

Investigator **neye ihtiyaç olduğunu değerlendirir**. Orchestrator **talebin kurallara uygun biçimde nasıl yürütüleceğini kontrol eder**.

| İş | Investigator | Orchestrator |
|---|---|---|
| Ek inceleme ihtiyacını fark etmek | Evet | Hayır |
| Analiz isteği oluşturmak | Evet | Teknik yönlendirme |
| Talebi ve veri erişimini doğrulamak | Hayır | Evet |
| Agent çalıştırmak, retry ve timeout yönetmek | Hayır | Evet |
| Kanıtları yorumlamak | Evet | Hayır |
| Tekrarları, çağrı/token/süre bütçesini kontrol etmek | Hayır | Evet |
| İncelemenin içerik açısından yeterliliğini değerlendirmek | Evet | Hayır |
| Tamamlanma koşullarını uygulamak | Hayır | Evet |

Orchestrator sekizinci bir LLM agent değildir. Deterministik bir kontrol bileşenidir. Agent'ın karar verdiği analiz talebi çalışma anında oluşabilir; bu, yürütme ve yetki kontrolünün deterministik olmasına engel değildir.

## 7. Agent iletişimi ve ortak vaka hafızası

Önerilen yaklaşım **Shared State + Message Passing** birleşimidir.

- **CaseState / ortak vaka hafızası:** vaka kimliği, veri snapshot referansları, geçerli kanıtlar, agent bulguları, açık görevler ve öneri gibi çalışma bilgileri.
- **Agent çalışma bağlamı:** her agent'a yalnız ihtiyaç duyduğu veri, ilgili mesajlar ve kendi önceki bulguları sağlanır.
- **Communication Layer:** agent'ların analiz isteklerini ve cevaplarını yapılandırır.
- **Task Manager:** bekleyen, çalışan, tamamlanan, reddedilen veya çözülemeyen görevleri izler.
- **Veritabanı ve audit:** kalıcı vaka verisini, bulgu sürümlerini, mesajları ve insan kararlarını saklar. CaseState veritabanının alternatifi değildir.

### Örnek mesaj türleri

| Mesaj | Amaç |
|---|---|
| `REQUEST_ANALYSIS` | Başka bir uzmandan ek analiz istemek |
| `REQUEST_INFORMATION` | Eksik bilgiyi belirtmek veya erişilebilir kaynağı talep etmek |
| `SHARE_FINDING` | Kanıta bağlı yeni bulgu paylaşmak |
| `CHALLENGE_FINDING` | Mevcut bulguya gerekçeli itiraz etmek |
| `REQUEST_REVISION` | Bir değerlendirmeyi güncellemeyi istemek |
| `ANALYSIS_COMPLETED` | Görev sonucunu bildirmek |
| `INSUFFICIENT_DATA` | Mevcut veriyle yanıt verilemediğini bildirmek |

Örnek (sentetik):

```json
{
  "case_id": "FG-001",
  "run_id": "RUN-001",
  "request_id": "REQ-008",
  "sender": "transaction_agent",
  "receiver": "kyc_agent",
  "type": "REQUEST_ANALYSIS",
  "question": "Gözlenen faaliyet müşterinin bilinen profiliyle açıklanabiliyor mu?",
  "evidence_ids": ["E-012", "E-015"],
  "snapshot_version": "v1"
}
```

Gönderen kimliği modelin beyanından değil yürütme bağlamından alınmalıdır. Talepler aynı vaka/run kapsamıyla sınırlı olmalıdır. Yanıtlar ilgili request ID ile eşleştirilir. Bir bulguya ait kanıt referansının bulunması, iddianın anlamsal doğruluğunu tek başına ispatlamaz.

### Bir talep nasıl yürütülür?

```mermaid
flowchart TD
    A[Agent ek analiz ister] --> B{Yetki, kanıt, tekrar ve bütçe kontrolü}
    B -->|Geçerli| Q[Görev kuyruğu]
    B -->|Geçersiz| X[Red gerekçesi kaydedilir]
    Q --> T[Hedef agent analizi yapar]
    T --> V[Çıktı şeması ve kaynak doğrulaması]
    V --> M[Bulgu ve cevap kaydedilir]
    M --> R[Talep sahibi ve ilgili agent bilgilendirilir]
    X --> L[Audit]
    M --> L
```

## 8. Örnek vaka: sistem nasıl iş birliği yapar?

Tamamen sentetik bir vakada müşterinin işlem faaliyetindeki değişim nedeniyle alarm oluştuğunu varsayalım.

```mermaid
sequenceDiagram
    participant O as Orchestrator
    participant T as Transaction
    participant K as KYC
    participant N as Network
    participant R as Regulation
    participant I as Investigator
    participant C as Critic
    participant P as Recommendation
    participant H as Human Analyst
    Note over O,R: Dört uzman başlangıç analizlerini yapar
    O->>T: Vaka verisi
    O->>K: Profil verisi
    O->>N: Görünür ağ
    O->>R: Politika kaynakları
    T->>K: Faaliyet profil ile açıklanabilir mi?
    K->>N: Karşı tarafların geçmiş ilişkisi var mı?
    N-->>K: Gözlenen ilişkiler ve veri sınırları
    K-->>T: Olası açıklama, belge eksik
    Note over T,I: Uzman bulguları ortak hafızaya kaydedilir
    I->>R: Eksik bilgiye ilişkin kaynakları değerlendir
    R-->>I: Kaynak ve uygulanabilirlik sınırı
    I->>C: Vaka değerlendirmesi
    C-->>I: Doğrulanmamış açıklamaya itiraz
    I->>C: Güncellenmiş değerlendirme
    C-->>O: Kontrol sonucu
    O->>P: Doğrulanmış inceleme paketi
    P->>H: FURTHER_REVIEW önerisi ve gerekçesi
```

Şema okunabilirlik için mantıksal mesajları doğrudan gösterir; uygulamada tüm mesajlar kontrollü iletişim katmanından geçer.

1. Dört uzman başlangıç incelemelerini yapar.
2. Transaction, gözlenen faaliyeti açıklar; KYC'den ek değerlendirme ister.
3. KYC olası ticari açıklama bulur, fakat belge eksikliğini belirtir; Network'ten bağlamsal analiz ister.
4. Network gözlemlenen ilişkileri açıklar, görünmeyen harici verileri uydurmaz.
5. Investigator bulguları birleştirir ve Regulation'dan hedefli politika değerlendirmesi ister.
6. Critic doğrulanmamış açıklamanın kesin karşı kanıt gibi kullanılmasına itiraz eder.
7. Investigator değerlendirmesini düzeltir. Tamamlanma kontrolü ardından Recommendation, ek bilgi gerektiren `FURTHER_REVIEW` önerisini hazırlar.
8. İnsan analist kanıtları kontrol ederek öneriyi kabul eder veya kendi gerekçesiyle değiştirir.

Her vaka bu örnekteki mesaj sırasını takip etmek zorunda değildir. Ek görevlerin seçimi vaka özelinde oluşur.

## 9. İnceleme ne zaman biter?

Dinamik iş birliğinin sonsuz iletişim döngüsüne dönüşmesini engellemek gerekir.

Önerilen kontroller:

- Dört uzman için zorunlu başlangıç analizi veya açık bir veri-yetersizliği/uygulanamazlık kaydı.
- Vaka/run bazında maksimum çağrı, süre, token ve revizyon sınırları; sınırların sayısal değerleri deneylerle ekip tarafından belirlenir.
- Aynı veri sürümü üzerinde aynı analiz talebinin tekrarının engellenmesi; yeni kanıt varsa gerekçeli tekrar mümkün.
- Açık görevlerin tamamlanması veya çözülemediğinin kaydedilmesi.
- Investigator'ın en güncel kanıta bağlı sentezi ve bağımsız Critic kontrolü.
- Yeni bulgu geldiyse eski sentez ve Critic sonucunun yeniden doğrulanması.
- Recommendation çıktısının şema, kanıt referansı ve karar kuralları açısından doğrulanması.

Kritik veri eksikliği nedeniyle tamamlanamayan değerlendirme insana açıkça aktarılır; uygun olduğunda `FURTHER_REVIEW` önerilir. Teknik çalışma hatası ayrı `FAILED` durumudur ve bir AML önerisi gibi gösterilmez. Bütçe bitişi başarılmış analiz olarak gizlenmez.

## 10. Öneriler ve insan onayı

| Öneri | Anlamı | Ek gereklilik |
|---|---|---|
| `CLOSE` | Vakanın kapatılmasının değerlendirilmesi | Kanıta dayalı gerekçe, insan onayı |
| `MONITOR` | İzlemeye alınmasının değerlendirilmesi | İzlenecek sinyal ve yeniden değerlendirme tarihi/koşulu |
| `FURTHER_REVIEW` | Ek inceleme veya bilgi gerekli | Eksik bilgi ve açık sorular listesi |
| `SEND_TO_COMPLIANCE` | Uyum birimi değerlendirmesine sevk önerisi | Kaynakları ve itirazları içeren vaka paketi |

```mermaid
flowchart LR
    R[AI önerisi] --> H[İnsan analist]
    H -->|Kabul| D[Analist kararı]
    H -->|Override ve gerekçe| D
    D --> V[Bağımsız ikinci inceleme]
    V -->|Onay| S[Karara uygun vaka durumu]
    V -->|Geri gönder| H
    S -->|MONITOR: yeni olay| X[Yeniden inceleme]
```

Uyum değerlendirmesine sevk, resmî bildirim kararı anlamına gelmez. İnsan kararının ve onayının hangi veri snapshot'ına dayandığı saklanır. AI önerisine uymamak tek başına olumsuz performans göstergesi değildir.

## 11. Dashboard'a nasıl yansır?

Mevcut tek Case Workspace yaklaşımı korunmalıdır. Analist agent'ların bütün konuşmalarını okumak zorunda kalmamalıdır.

| Ekran / panel | İçerik |
|---|---|
| Alarm kuyruğu | Açık vakalar, alarm türü, atama ve işlem durumu |
| Case Workspace | Alarm bağlamı, profil karşılaştırması, işlem özeti/tablosu, görünür network, geçmiş vakalar |
| Evidence Panel | Destekleyen/karşı kanıtlar, alternatif açıklamalar, eksik bilgiler, kaynak bağlantıları |
| Agent Collaboration (açılır panel) | Hangi agent kime hangi analizi istedi, görev durumu, çıktı referansı ve itirazlar |
| Investigator & Critic | Genel değerlendirme, çözülmemiş sorunlar, revizyonlar |
| Karar alanı | Dört öneriden biri, gerekçe, analist kararı ve override |
| İzleme / ikinci inceleme / uyum kuyrukları | İlgili insan iş akışları ve yeniden inceleme |
| Audit & araştırma | Vaka geçmişi, mesaj/görev kayıtları, deney sonuçları ve sistem kaynak kullanımı |

Örnek Collaboration Timeline:

| Sıra | Gönderen → Alıcı | Olay |
|---|---|---|
| 1 | Transaction → KYC | Ek profil değerlendirmesi istendi |
| 2 | KYC → Network | Karşı taraf analizi istendi |
| 3 | Network → KYC | Bulgular ve veri sınırları paylaşıldı |
| 4 | Investigator → Regulation | İlgili kaynak değerlendirmesi istendi |
| 5 | Critic → Investigator | Desteklenmeyen yorum sorgulandı |
| 6 | Investigator | Revize değerlendirme kaydedildi |
| 7 | Recommendation | Gerekçeli öneri hazırlandı |

Bu tablo örnektir, gerçek sistem çalıştırma sonucu değildir. Arayüzde güven yüzdesi kullanılmaz; bunun yerine kanıt, veri sınırı ve çözülmemiş sorunlar gösterilir.

## 12. LangChain ve LangGraph'ın rolü

| Teknoloji / bileşen | Kullanım amacı |
|---|---|
| LangChain | Rol bazlı LLM bileşenleri, kontrollü tool erişimi, yapılandırılmış çıktılar |
| LangGraph | Dinamik görev yönlendirme, çalışma state'i, koşullu geçişler ve yürütme sınırları |
| Python / Decimal / NetworkX | Deterministik işlem ve ağ analizleri |
| Pydantic | Mesaj, görev, kanıt, bulgu, öneri ve çıktı doğrulaması |
| Mevcut FastAPI / SQLAlchemy / React | API, kalıcı veri, insan iş akışı ve dashboard |

Her rolün mutlaka sınırsız tool-calling döngüsü olması gerekmez. Rolün ihtiyaçlarına göre kontrollü model çağrısı veya tool kullanan agent tercih edilebilir. Model sağlayıcısı ve paket sürümleri uyumluluk testinden sonra seçilmelidir.

### Mevcut repo ile ilişki

Önceki repo incelemesinde mevcut v2 uygulamasında `analysis.py`, `orchestrator.py`, `llm.py`, `retrieval.py`, `aggregation.py`, `models.py`, `workflow.py` ve `store.py` gibi bileşenler bulunuyordu. Transaction ve Network deterministik araç olarak çalışıyor, dinamik uzman iletişimi ve LangChain/LangGraph bağımlılıkları henüz mevcut değildi.

Model C hedef tasarımı bu altyapının üzerine eklenebilir. Çalışan veri akışını, doğrulama kurallarını, insan kararlarını ve audit geçmişini korumak önemlidir. Bu belge hazırlanırken repo yeniden denetlenmemiş ve hiçbir değişiklik yapılmamıştır.

## 13. Uygulama için önerilen sıra

1. Mevcut çalışan sürümü referans olarak koruyun; ekipçe yeni tasarım kararlarını netleştirin.
2. Yedi agent için rol sözleşmeleri, veri erişimi ve izinli araçları tanımlayın.
3. Transaction ve Network araçlarını koruyarak iki uzman LLM yorum katmanını ekleyin.
4. Yapılandırılmış mesaj/görev sözleşmelerini ve ortak vaka hafızasını oluşturun.
5. İlk olarak Transaction–KYC–Network arasında kontrollü ek analiz taleplerini çalıştırın.
6. Investigator liderliğini ve bağımsız Critic geri beslemesini bağlayın.
7. LangGraph tabanlı yönlendirme ve tamamlanma kontrollerini, mevcut insan karar iş akışıyla bütünleştirin.
8. Dashboard'da Collaboration Timeline ve audit kayıtlarını gösterin.
9. Önce deterministik/demo testleriyle yetki, görev döngüsü, veri sızıntısı, hata ve referans kontrollerini doğrulayın; gerçek LLM deneylerini ayrı yürütün.

Bu sıra öneridir; ekip iş bölümü ve teknik keşif sonucunda değişebilir.

## 14. Araştırma açısından neyi ölçebiliriz?

Mevcut tek ajan, kural ve çok ajan baseline'larını kaybetmeden ayrı bir deneyde şu iki yapıyı karşılaştırmak faydalı olabilir:

- Sabit multi-agent workflow: aynı uzmanlar, önceden belirlenmiş analiz ve sentez akışı.
- Model C: aynı uzmanlar, dinamik ek analiz ve iş birliği, Investigator liderliği.

Gerekirse merkezi Supervisor ve Equal Peer alternatifleri de daha sonra ayrı deney olarak eklenebilir. Karşılaştırmada aynı vaka seti, model, veri erişimi, Critic koşulu ve karşılaştırılabilir bütçe kullanılmalıdır; aksi halde fark yalnız iş birliğine atfedilemez.

Ölçümler: kanıt kapsama düzeyi, desteklenmeyen iddialar, yanlış kapatma/uyum sevki önerileri, kaynak doğruluğu, tekrar görevleri, agent çağrıları, token ve gecikme. İnsan inceleme süresi ve override davranışı ancak insan katılımlı değerlendirme varsa ölçülmüş kabul edilir. Sentetik AML etiketi tek başına dört seçenekli uzman referans kararının karşılığı değildir. Demo çıktıları gerçek LLM başarısının veya bankadaki zaman tasarrufunun kanıtı değildir.

## 15. Ekipçe netleştirilecek kararlar

| Konu | Başlangıç önerisi |
|---|---|
| Investigator yetkisi | İnceleme lideri; uzmanları sansürleyemez, ek görev talep edebilir. |
| Critic bağımsızlığı | Investigator ve uzman bulgularına doğrudan itiraz edebilir. |
| Görev öncelikleri | Orchestrator kuralları uygular; kritik açık itirazlar kaybolmaz. |
| Bütçe ve revizyon sınırları | Pilot testlerle belirlenir. |
| Model / sağlayıcı ve paket versiyonları | Teknik uyumluluk ve deney maliyeti incelendikten sonra seçilir. |
| RAG kapsamı | Doğrulanmış, sürümlenmiş dokümanlar; kurum içi örnekler açıkça sentetik işaretlenir. |
| Kalıcılık | Mevcut vaka/audit veritabanı ile checkpoint ve mesaj kayıtlarının sorumlulukları ayrılır. |
| Deney kapsamı | Önce sabit akış ve Model C karşılaştırması; ek mimariler isteğe bağlı. |

## 16. Sonuç

Model C'de dört uzman agent birbirleriyle bağımsız iş birliği yapar. Investigator incelemeyi bütünleştiren liderdir; Critic bağımsız kontrol sağlar; Recommendation kanıta bağlı aksiyon önerir. Orchestrator bütün yürütmeyi kontrollü tutar. İnsan analist nihai kararını verir ve süreç denetlenebilir biçimde saklanır.

> **7 AI agent + deterministik orkestrasyon + dinamik iş birliği + ortak kanıt hafızası + insan denetimi.**

---

**Belge notu:** Bu belge ekip içi tasarım tartışması için AI desteğiyle hazırlanmıştır. CENG 415 AI Use Policy kapsamında teslim edilecek akademik raporun yerine geçmez; ekip mimari, metodoloji ve katkı kararlarını kendisi değerlendirmeli, doğrulamalı ve AI kullanımını doğru şekilde beyan etmelidir. Bankacılık geri bildirimlerinde örnek olduğu belirtilen süre ve bulut politikası maddeleri doğrulanmış kurum gereksinimi olarak kullanılmamıştır. Mermaid şemaları GitHub'ın Markdown önizlemesinde görüntülenebilir; desteklemeyen editörlerde kaynak kodu olarak görünür.
