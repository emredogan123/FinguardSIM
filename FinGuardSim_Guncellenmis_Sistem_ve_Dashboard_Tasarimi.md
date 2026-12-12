# FinGuardSim — Güncellenmiş Sistem Tasarımı ve Dashboard Mimarisi

**Proje:** FinGuardSim  
**Amaç:** AML alarmı oluştuktan sonraki inceleme sürecini; dağınık bilgiyi tek vaka altında toplayan, uzman analiz araçları ve yapay zekâ ajanlarıyla kanıt üreten, analiste açıklanabilir öneriler sunan ve tüm süreci denetlenebilir biçimde kaydeden bir karar-destek araştırma prototipi olarak modellemek.

> **Temel ilke:** FinGuardSim karar veren bir “otomatik uyum görevlisi” değildir. Sistem kanıtları toplar, analiz eder, gerekçeli bir öneri hazırlar ve analistin kararını destekler. Nihai karar insanda kalır.

---

## 1. Bu sürümde değişen temel tasarım kararları

### 1.1. Güven yüzdesi kaldırıldı

Kullanıcı arayüzünde hiçbir vaka için sayısal bir güven, şüphe veya olasılık skoru gösterilmeyecektir.

Bunun yerine sistem şunları gösterecektir:

- öneriyi destekleyen kanıtlar,
- öneriye karşı olan kanıtlar,
- alternatif meşru açıklamalar,
- eksik bilgiler,
- ilgili işlem / müşteri / politika kaynakları,
- hangi sinyallerin öneriyi etkilediği.

Örnek:

```text
Öneri: İZLEMEYE AL

Destekleyen Bulgular
- Hesaba giren fonların büyük bölümü aynı gün dışarı çıkmış.
- İşlem hacmi müşterinin tanımlı profiliyle uyuşmuyor.
- Son dönemde benzer iki alarm daha oluşmuş.

Karşı Bulgular
- Karşı tarafların bir bölümü müşterinin bilinen ticari ilişkileriyle uyumlu.

Eksik Bilgiler
- Güncel faaliyet / gelir bilgisi.
- Belirli transferlerin ekonomik amacı.
```

Amaç, analistin bir “puan”a güvenmesi değil, **kanıt zincirini görerek öneriyi doğrulaması**dır.

---

## 2. FinGuardSim’in yeni ürün tanımı

FinGuardSim artık yalnızca:

> “AML alarmını inceleyen multi-agent sistem”

olarak tanımlanmamalıdır.

Daha doğru tanım:

> **FinGuardSim, AML alarmı sonrasında analistin farklı ekran ve veri kaynaklarından toplamak zorunda olduğu vaka bilgisini tek bir çalışma alanında birleştiren; işlem, müşteri profili, ilişkili hesaplar, geçmiş vakalar ve düzenleyici kaynakları analiz ederek açıklanabilir bir vaka özeti ve karar-destek önerisi hazırlayan human-in-the-loop bir AML investigation platformudur.**

Sistemin ana değer önerisi üç noktada toplanır:

1. **Bilgi toplama yükünü azaltmak**
2. **Kanıta dayalı ve açıklanabilir vaka değerlendirmesi hazırlamak**
3. **Kararın nasıl oluştuğunu eksiksiz audit trail ile kaydetmek**

---

# 3. Kullanıcı rolleri

## 3.1. AML Analisti

Bir alarmı ilk inceleyen kullanıcıdır.

Yapabilecekleri:

- alarm kuyruğunu görüntüleme,
- vaka açma,
- müşteri ve işlem bağlamını görme,
- AI tarafından hazırlanan bulguları inceleme,
- ek bilgi ihtiyacını işaretleme,
- vakayı kapatma / izlemeye alma / uyum değerlendirmesine gönderme,
- sistem önerisini kabul etme veya değiştirme,
- kendi gerekçesini yazma.

## 3.2. İkinci İnceleyici / Reviewer

Analistin kararını kontrol eder.

Yapabilecekleri:

- analistin gördüğü veri snapshot’ını görme,
- sistem önerisini görme,
- analist kararını ve gerekçesini inceleme,
- onaylama,
- yeniden inceleme isteme,
- review notu ekleme.

## 3.3. Uyum Birimi Kullanıcısı

Uyum değerlendirmesine gönderilen vakaları inceler.

FinGuardSim bu kullanıcı adına yasal bildirim kararı vermez. Sistem yalnızca vaka paketini, kanıtları, önceki değerlendirmeleri ve kaynakları sunar.

---

# 4. Güncellenmiş vaka yaşam döngüsü

```text
AML ALERT
   │
   ▼
CASE CREATED
   │
   ▼
ALERT CONTEXT + EVIDENCE COLLECTION
   │
   ├── Alarm kuralı / tetikleyici
   ├── Müşteri profili
   ├── İşlem geçmişi
   ├── Karşı taraflar
   ├── Önceki alarmlar
   └── İlgili politika / prosedürler
   │
   ▼
PARALLEL ANALYSIS
   │
   ├── Transaction Analysis Tool
   ├── KYC / Profile Agent
   ├── Network Analysis Tool
   ├── Previous Case Retrieval
   └── Regulation / Policy Agent
   │
   ▼
INVESTIGATOR AGENT
   │
   ▼
CRITIC AGENT
   │
   ├── Destekleyen kanıtlar
   ├── Karşı kanıtlar
   ├── Alternatif açıklamalar
   └── Eksik bilgiler
   │
   ▼
RECOMMENDATION AGENT
   │
   ├── CLOSE
   ├── MONITOR
   ├── FURTHER REVIEW / INFORMATION NEEDED
   └── SEND TO COMPLIANCE REVIEW
   │
   ▼
HUMAN ANALYST DECISION
   │
   ├── Accept
   └── Override + reason
   │
   ▼
SECOND REVIEW
   │
   ▼
AUDIT TRAIL / CASE HISTORY
```

---

# 5. Vaka sonuçları

Önceki `Close / Review / Escalate` modeli genişletilmelidir.

## 5.1. CLOSE — Kapat

Mevcut kanıtlar ışığında vaka ileri inceleme gerektirmiyorsa kullanılır.

Sistem şunları hazırlamalıdır:

- kapatma önerisinin gerekçesi,
- kapatmayı destekleyen kanıtlar,
- neden bazı şüpheli sinyallerin tek başına yeterli görülmediği,
- analistin nihai kararı,
- ikinci inceleme kaydı.

## 5.2. MONITOR — İzlemeye Al

Vaka hemen kapatılmayacak fakat henüz uyum birimine gönderilecek düzeyde de değilse kullanılır.

Sistem:

- izlenecek sinyalleri,
- yeniden değerlendirmeyi tetikleyecek olayları,
- sonraki inceleme tarihini / olayını,
- açık kalan soruları

kaydeder.

## 5.3. FURTHER REVIEW / INFORMATION NEEDED — Ek İnceleme / Bilgi Gerekli

Karar vermek için veri eksikse vaka bu duruma geçer.

Önemli nokta:

- Bu durum doğrudan “şüpheli işlem” anlamına gelmez.
- Müşteri bilgi güncelleme süreci ile şüphe değerlendirme süreci birbirinden ayrılmalıdır.
- FinGuardSim gerçek müşteriye otomatik mesaj göndermez.
- Sistem yalnızca hangi bilginin eksik olduğunu ve incelemenin neden tamamlanamadığını belirtir.

## 5.4. SEND TO COMPLIANCE REVIEW — Uyum Değerlendirmesine Gönder

Sistem doğrudan “bildirim yap” kararı üretmez.

Bunun yerine:

> **Uyum birimi / bildirim değerlendirmesine gönder**

önerisi üretir.

Bu vaka paketinde:

- bulgular,
- karşı bulgular,
- kaynaklar,
- işlem listesi,
- ilişki ağı,
- geçmiş vakalar,
- analist kararı,
- varsa override gerekçesi

birlikte sunulur.

---

# 6. Agent ve Tool mimarisi

Her bileşeni LLM agent yapmak yerine hibrit tasarım kullanılacaktır.

## 6.1. Case Orchestrator — Agent değil

Görevleri:

- vaka oluşturmak,
- vaka state’ini yönetmek,
- analiz adımlarını başlatmak,
- paralel görevleri koordine etmek,
- retry / timeout yönetmek,
- kullanılan veri snapshot’larını kaydetmek,
- tüm çıktıları ortak case schema altında toplamak.

Bu bileşen deterministik bir workflow / state machine olacaktır.

## 6.2. Case Evidence Aggregator — Agent değil

Analistin normalde farklı ekranlardan topladığı bilgileri tek vaka altında birleştirir.

Toplayacağı bilgiler:

- alarm kuralı,
- alarm tetikleyicisi,
- tetikleyen işlemler,
- seçilen zaman aralığındaki işlem geçmişi,
- müşteri profil bilgileri,
- müşteri risk bilgileri,
- karşı taraf bilgileri,
- önceki alarmlar,
- önceki kararlar ve gerekçeleri,
- erişilebilen ilgili belge / politika kayıtları.

Bu servis FinGuardSim’in en kritik operasyonel bileşenlerinden biridir.

## 6.3. Transaction Analysis Tool

LLM yerine deterministik analiz aracı olarak çalışmalıdır.

Örnek çıktılar:

- işlem hacmi,
- işlem sıklığı,
- para giriş / çıkış dengesi,
- hızlı giriş-çıkış davranışı,
- tekrarlanan / benzer tutarlar,
- yoğun işlem dönemleri,
- müşterinin geçmiş davranışından sapma,
- bilinen alarm sinyalleri.

Araç yalnızca ölçülebilir bulgular üretir.

## 6.4. KYC / Customer Profile Agent

Müşterinin tanımlı / beklenen profili ile gerçekleşen faaliyetini karşılaştırır.

Örnek sorular:

- Gerçekleşen işlem hacmi tanımlı müşteri profiliyle uyumlu mu?
- Faaliyet müşterinin meslek / iş modeliyle açıklanabiliyor mu?
- Müşteri bilgileri güncel mi?
- Gözlenen işlem tipi müşterinin normal davranışından farklı mı?
- Mevcut profil verisi karar vermek için yeterli mi?

Çıktı:

```text
Uyumlu Bulgular
Profil Uyuşmazlıkları
Eksik Müşteri Bilgileri
Alternatif Meşru Açıklamalar
Kanıt Referansları
```

## 6.5. Network Analysis Tool

NetworkX gibi deterministik graph araçları kullanır.

Analiz edilebilecek örüntüler:

- fan-out,
- fan-in,
- circular flow,
- kısa sürede çoklu karşı taraf,
- sık tekrarlanan ilişkiler,
- ilişkili hesap kümeleri,
- para akış yönü.

### Kısmi gözlemlenebilirlik

Sistem, bankanın her karşı hesabın tam ağını görebildiğini varsaymamalıdır.

Karşı banka için yalnız erişilebilir veri kullanılmalıdır:

- IBAN / hesap tanımlayıcı,
- alıcı / gönderici adı mevcutsa,
- açıklama metni,
- transfer mesajında bulunan banka bilgileri.

Sentetik dataset tam graph sağlasa bile araştırma deneylerinde gerekirse **bankanın görebileceği alanlarla sınırlandırılmış observable view** üretilecektir.

## 6.6. Previous Case Retrieval Service

Aynı müşteri veya ilişkili hesaplarla ilgili geçmiş alarmları getirir.

Gösterilecekler:

- tarih,
- alarm türü,
- vaka sonucu,
- kapanış / izleme gerekçesi,
- kullanılan önemli kanıtlar,
- önceki analist notları (sentetik araştırma ortamında).

Bu servis LLM agent olmak zorunda değildir.

## 6.7. Regulation / Policy Agent

RAG tabanlı çalışır.

Kaynak türleri araştırma kapsamına göre:

- MASAK rehberleri ve tebliğleri,
- FATF kaynakları,
- seçilmiş AML düzenlemeleri,
- projede tanımlanan örnek kurum içi politika dokümanları,
- ürün / işlem türü bazlı AML kuralları.

Agent:

- yalnız retrieve edilen kaynaklara dayanmalı,
- her yorumda kaynak göstermeli,
- politika uydurmamalı,
- kullanılan dokümanın versiyonunu kaydetmelidir.

Çıktı:

```text
İlgili Politika / Kaynak
İlgili Bölüm
Vakayla İlişkisi
Kaynak Kimliği
Doküman Versiyonu
```

## 6.8. Investigator Agent

Tüm uzman çıktıları birleştirir.

Görevleri:

- vaka hipotezini oluşturmak,
- destekleyen bulguları ayırmak,
- karşı bulguları ayırmak,
- eksik bilgileri belirlemek,
- birbiriyle çelişen kanıtları işaretlemek,
- karar için kullanılabilecek yapılandırılmış vaka özeti hazırlamak.

Investigator doğrudan final kararı vermez.

## 6.9. Critic Agent

Investigator çıktısını sorgular.

Kontroller:

- desteklenmeyen iddia var mı?
- her iddia evidence ID’ye bağlı mı?
- alternatif meşru açıklama değerlendirildi mi?
- önemli karşı kanıt gözden kaçmış mı?
- eksik bilgi varken gereğinden güçlü sonuç çıkarılmış mı?
- politika yanlış yorumlanmış mı?
- farklı analiz modülleri birbiriyle çelişiyor mu?

Çıktısı:

```text
Supported Claims
Unsupported / Weak Claims
Counter-Evidence
Alternative Explanations
Missing Information
Required Re-analysis
```

## 6.10. Recommendation Agent

Eski `Compliance Decision Agent` adı yerine **Recommendation Agent** kullanılması önerilir.

Görevi AI adına hukuki karar vermek değil, kanıtlara dayanarak analiste şu önerilerden birini sunmaktır:

- CLOSE
- MONITOR
- FURTHER REVIEW / INFORMATION NEEDED
- SEND TO COMPLIANCE REVIEW

Her öneri:

- hangi kanıtlara dayandığını,
- hangi karşı kanıtların bulunduğunu,
- hangi bilgilerin eksik olduğunu

göstermelidir.

---

# 7. Dashboard tasarım prensibi

## En önemli prensip

Analistin bugün farklı sistemlerde açtığı ekranları FinGuardSim içinde yeniden ayrı ayrı sayfalara bölmemeliyiz.

**Ana vaka incelemesi tek bir Case Workspace içinde yapılmalıdır.**

Ayrı sayfalar yalnız farklı görev akışları için kullanılmalıdır.

Önerilen ana navigasyon:

```text
1. Alarm Kuyruğu
2. Vaka Çalışma Alanı
3. İzleme Kuyruğu
4. İnceleme / Onay Kuyruğu
5. Vaka Arşivi ve Audit
6. Araştırma / Sistem Performansı  [yalnız araştırma ekibi]
```

---

# 8. Sayfa 1 — Alarm Kuyruğu

## Amaç

Analistin yeni ve açık vakaları hızlı şekilde görmesi.

## Üst bölüm

- açık alarm sayısı,
- yeni gelenler,
- devam eden vakalar,
- bilgi bekleyenler,
- izlemeye alınanlar,
- ikinci inceleme bekleyenler.

Bunlar **sayı olarak** gösterilir; vaka bazında güven yüzdesi kullanılmaz.

## Ana tablo

Kolonlar:

- Vaka ID
- Alarm zamanı
- Alarm türü / tetikleyen kural
- Müşteri
- Müşteri segmenti
- Tetikleyen işlem özeti
- Önceki alarm var / yok
- Durum
- Atanan analist
- Vakanın yaşı
- Son aksiyon

## Filtreler

- alarm türü,
- durum,
- müşteri segmenti,
- atanan analist,
- tarih,
- önceki vaka var / yok.

## Hızlı aksiyon

`Vakayı Aç`

Analist tek tıkla Case Workspace’e gider.

---

# 9. Sayfa 2 — Vaka Çalışma Alanı (Ana Dashboard)

FinGuardSim’in en önemli sayfasıdır.

Bu sayfa mümkün olduğunca analistin tüm incelemeyi başka ekrana gitmeden yapmasını sağlamalıdır.

## 9.1. Sticky Case Header

Sayfanın üstünde sürekli görünür.

```text
Case ID: FG-2026-00148
Durum: İnceleniyor
Alarm Türü: Pass-through
Tetikleyen Kural: PT-03
Müşteri: C-182
Atanan Analist: ...
Açılış: ...
Son Güncelleme: ...
```

Butonlar:

- Ek Bilgi Gerekli
- İzlemeye Al
- Karar Ekranına Git
- Vaka Geçmişi

## 9.2. Alarm Bağlamı

İlk gösterilecek bölüm.

Gösterilecekler:

- alarmı oluşturan kural,
- kuralın açıklaması,
- hangi işlem / işlemlerin tetiklediği,
- gözlem aralığı,
- alarmın oluşma zamanı,
- varsa daha önce aynı kuraldan oluşan alarmlar.

Amaç:

> “Bu alarm neden oluştu?”

sorusunun cevabını doğrudan vermek.

## 9.3. Müşteri Profili — Beklenen vs Gözlenen

İki sütunlu tasarım:

| Beklenen Profil | Gözlenen Faaliyet |
|---|---|
| Tanımlı gelir / faaliyet | Gerçekleşen hacim |
| Normal işlem türleri | Son dönem işlem türleri |
| Beklenen coğrafi davranış | Gözlenen karşı taraf / ülke |
| Normal aktivite düzeni | Son dönem sapmaları |

Altında:

### Profil Uyuşmazlıkları
### Eksik / Eski Bilgiler
### Meşru Açıklamalar

## 9.4. İşlem Özeti

Ham transaction tablosundan önce AI / tool tarafından hazırlanmış okunabilir özet gösterilir.

Örnek:

```text
Son dönemde hesaba 14 giriş ve 19 çıkış işlemi gerçekleşmiştir.
Giren fonların önemli bölümü kısa süre içinde farklı karşı taraflara
aktarılmıştır. Üç işlem grubunda benzer tutar yapısı gözlenmiştir.
```

Ardından:

- timeline,
- giriş / çıkış işlemleri,
- filtrelenebilir transaction tablosu,
- evidence olarak işaretlenen işlemler.

Her AI bulgusuna tıklandığında ilgili işlemler açılmalıdır.

## 9.5. Para Akışı / Network Görselleştirmesi

Cytoscape.js benzeri interaktif graph.

Node türleri:

- incelenen müşteri,
- aynı bankadaki ilişkili hesap,
- harici hesap / IBAN,
- kurum / merchant mevcutsa.

Edge:

- transfer yönü,
- işlem zamanı,
- tutar,
- işlem açıklaması.

Önemli:

- Harici bankalardaki bilinmeyen ilişkiler uydurulmamalıdır.
- Sistem yalnız elindeki görünür ilişkiyi göstermelidir.

Hızlı filtreler:

- yalnız alarm dönemi,
- yalnız doğrudan ilişkiler,
- tekrarlanan karşı taraflar,
- circular / fan-out / fan-in işaretleri.

## 9.6. Önceki Alarmlar ve Vaka Hafızası

Timeline olarak gösterilir.

Her kayıt:

```text
Tarih
Alarm türü
Sonuç
Analist gerekçesi
Önemli kanıtlar
```

Analist geçmiş vaka detayını açabilir.

Bu bölüm özellikle:

> “Bu müşteri için daha önce benzer bir durum olmuş muydu?”

sorusunu hızlı cevaplamalıdır.

## 9.7. Evidence Panel

FinGuardSim’in ana açıklanabilirlik bileşenidir.

Dört bölüm:

### A. Destekleyen Kanıtlar
### B. Karşı Kanıtlar
### C. Alternatif Meşru Açıklamalar
### D. Eksik Bilgiler

Her evidence kartında:

- evidence ID,
- kısa bulgu,
- kaynak tipi,
- tarih,
- kaynak aç bağlantısı,
- hangi agent / tool tarafından üretildiği.

Örnek:

```text
E-018
Kısa süreli hızlı para geçişi gözlendi.

Kaynak:
Transactions T-1002, T-1004, T-1011

Üreten:
Transaction Analysis Tool

[Kaynağı Aç]
```

## 9.8. Regulation / Policy Panel

Gösterilecekler:

- ilgili politika başlığı,
- kaynak doküman,
- ilgili bölüm,
- vaka ile bağlantısı,
- doküman versiyonu.

AI hiçbir zaman kaynaksız hukuki ifade göstermemelidir.

## 9.9. Investigator Özeti

Uzun serbest metin yerine yapılandırılmış format:

```text
Vaka Özeti

Ana Bulgular:
...

Karşı Bulgular:
...

Alternatif Açıklamalar:
...

Eksik Bilgiler:
...

Çözülmemiş Çelişkiler:
...
```

## 9.10. Critic Review

Ayrı görünür bölüm olmalıdır.

Örnek:

```text
Critic Review

✓ Ana bulgular evidence ile destekleniyor.

! "Structuring" ifadesi için yeterli doğrudan kanıt yok.

! Müşterinin ticari faaliyet açıklaması henüz doğrulanmamış.

→ Ek müşteri profil bilgisi öneriliyor.
```

Amaç analiste AI’ın kendi çıktısını da eleştirdiğini göstermektir.

---

# 10. Sayfa 3 — Karar ve İnsan Onayı

Bu sayfa veya Case Workspace içindeki özel bir karar modu kullanılabilir.

## Sol taraf

### Sistem Önerisi

Örneğin:

```text
Öneri:
MONITOR — İZLEMEYE AL
```

Altında:

- öneriyi destekleyen ana kanıtlar,
- karşı kanıtlar,
- eksik bilgiler,
- Regulation kaynakları.

**Güven yüzdesi yoktur.**

## Sağ taraf — Analist Kararı

Seçenekler:

```text
[ ] CLOSE
[ ] MONITOR
[ ] FURTHER REVIEW / INFORMATION NEEDED
[ ] SEND TO COMPLIANCE REVIEW
```

### Sistem önerisinden farklı seçim yapılırsa

`Override reason` alanı açılır.

Örnek:

```text
Sistem önerisi: MONITOR
Analist kararı: CLOSE

Değişiklik gerekçesi:
[................................]
```

Bu bilgi audit trail’e kaydedilir.

## Kapatma / değerlendirme notu

Sistem analiste **taslak** hazırlayabilir.

Ancak analist:

- düzenleyebilir,
- yeniden yazabilir,
- kabul edebilir.

Final metnin kimin tarafından değiştirildiği kaydedilir.

---

# 11. Sayfa 4 — İzleme Kuyruğu

MONITOR verilen vakalar için ayrı alan.

Kolonlar:

- Vaka ID
- Müşteri
- İzleme nedeni
- İzlenecek sinyal
- Son aktivite
- Yeniden değerlendirme koşulu / tarihi
- Atanan analist

Bir olay yeniden değerlendirmeyi tetiklediğinde:

```text
MONITOR
   ↓
NEW EVENT
   ↓
REOPEN CASE
```

şeklinde vaka tekrar açılır.

---

# 12. Sayfa 5 — İkinci İnceleme / Onay Kuyruğu

Reviewer rolü için.

Liste:

- analist kararı,
- sistem önerisi,
- ikisi aynı mı / farklı mı,
- analist gerekçesi,
- önemli kanıtlar,
- vaka yaşı.

Reviewer vaka içine girdiğinde:

- karar anındaki veri snapshot’ını görür,
- sonradan eklenen veriler ayrı gösterilir,
- analist gerekçesini görür,
- AI çıktısını görür,
- onay / yeniden inceleme kararı verir.

---

# 13. Sayfa 6 — Vaka Arşivi ve Audit Trail

Amaç:

> “Bu karar nasıl oluştu?”

sorusunun eksiksiz cevabını vermek.

Timeline:

```text
10:31  Alarm alındı
10:32  Vaka oluşturuldu
10:33  Müşteri profil snapshot'ı alındı
10:34  Transaction analizi tamamlandı
10:35  Network analizi tamamlandı
10:36  Policy kaynakları getirildi
10:38  Investigator değerlendirmesi üretildi
10:39  Critic review tamamlandı
10:40  Sistem önerisi üretildi
10:52  Analist MONITOR kararı verdi
10:53  Sistem önerisinden farklı karar: Hayır
11:15  Reviewer kararı onayladı
```

Her olay için:

- actor,
- timestamp,
- kullanılan veri versiyonu,
- tool / model versiyonu,
- input reference,
- output reference

saklanmalıdır.

---

# 14. Sayfa 7 — Araştırma / Evaluation Dashboard

Bu ekran gerçek banka analisti için değil, tez ekibi içindir.

Amaç farklı sistem konfigürasyonlarını karşılaştırmak.

Karşılaştırılacak sistemler:

- Rule / ML baseline
- Single LLM agent
- Multi-agent without Critic
- Full FinGuardSim

Gösterilecek metrikler:

### Karar Kalitesi
- Precision
- Recall
- F1
- false closure
- false escalation

> Bu metrikler **offline tez değerlendirmesidir**. Vaka ekranında “AI güven yüzdesi” olarak gösterilmez.

### Evidence Kalitesi
- evidence coverage
- unsupported claim sayısı
- citation / source doğruluğu

### Operasyon
- ortalama vaka işlem süresi
- bilgi toplama süresi
- rapor hazırlama süresi
- agent / tool call sayısı
- end-to-end latency

### İnsan–AI Etkileşimi
- analist override sayısı
- öneri kabul / reddetme sayısı
- yeniden inceleme sayısı

### Maliyet
- token kullanımı
- model çağrı sayısı
- deney maliyeti

---

# 15. Veri modeli

## Case

```text
case_id
alert_id
customer_id
status
assigned_analyst
created_at
updated_at
```

## Alert

```text
alert_id
rule_id
rule_name
trigger_description
trigger_transactions
created_at
```

## CustomerProfileSnapshot

```text
snapshot_id
customer_id
case_id
profile_version
captured_at
profile_fields
```

## Transaction

```text
transaction_id
case_id
timestamp
amount
direction
counterparty_id
counterparty_name
counterparty_bank
description
```

## EvidenceItem

```text
evidence_id
case_id
type
finding
source_type
source_ids
created_by
created_at
evidence_role
```

`evidence_role`:

- SUPPORTING
- COUNTER
- ALTERNATIVE_EXPLANATION
- MISSING_INFORMATION

## PolicyEvidence

```text
policy_evidence_id
case_id
document_id
document_version
section
retrieved_text
relevance_explanation
```

## Recommendation

```text
recommendation_id
case_id
recommendation
supporting_evidence_ids
counter_evidence_ids
missing_information_ids
created_at
```

**confidence_percentage alanı bulunmaz.**

## AnalystDecision

```text
decision_id
case_id
analyst_id
decision
system_recommendation
override
override_reason
decision_note
created_at
```

## ReviewDecision

```text
review_id
case_id
reviewer_id
result
review_note
created_at
```

## AuditEvent

```text
event_id
case_id
actor
action
timestamp
input_refs
output_refs
data_snapshot_version
model_or_tool_version
```

---

# 16. Event-driven yapı

Örnek eventler:

```text
ALERT_RECEIVED
CASE_CREATED
CASE_DATA_COLLECTED
TRANSACTION_ANALYSIS_COMPLETED
KYC_ANALYSIS_COMPLETED
NETWORK_ANALYSIS_COMPLETED
POLICY_RETRIEVAL_COMPLETED
INVESTIGATION_DRAFT_CREATED
CRITIC_REVIEW_COMPLETED
RECOMMENDATION_CREATED
INFORMATION_REQUIRED
ANALYST_DECISION_RECORDED
ANALYST_OVERRIDE_RECORDED
CASE_SET_TO_MONITOR
CASE_REOPENED
SECOND_REVIEW_COMPLETED
CASE_CLOSED
CASE_SENT_TO_COMPLIANCE
```

Bu yapı hem auditability hem de tekrar çalıştırılabilir deneyler için önemlidir.

---

# 17. Önerilen teknik mimari

```text
Frontend
React / Next.js
Cytoscape.js
        │
        ▼
Backend API
FastAPI
        │
        ▼
Case Orchestrator
LangGraph veya Custom State Machine
        │
        ├── Transaction Tool
        ├── Network Tool
        ├── KYC Agent
        ├── Regulation Agent
        ├── Previous Case Retrieval
        ├── Investigator Agent
        ├── Critic Agent
        └── Recommendation Agent
        │
        ▼
Data Layer
PostgreSQL
        │
        ├── Cases
        ├── Transactions
        ├── Evidence
        ├── Decisions
        └── Audit Events
        │
        ▼
RAG
FAISS / pgvector
```

---

# 18. Dashboard UX kuralları

## 18.1. Tek kaynaktan doğrulama

Her AI bulgusunun yanında:

`Kaynağı Aç`

olmalıdır.

Analist bulgunun dayandığı işlemi / belgeyi tek tıkla görebilmelidir.

## 18.2. Siyah-kutu karar yok

Sistem yalnız:

> “İzlemeye al”

dememelidir.

Her zaman:

- neden,
- neden değil,
- ne eksik,
- hangi veri

gösterilmelidir.

## 18.3. AI ve gerçek veri birbirinden görsel olarak ayrılmalı

Örneğin:

- **Kaynak Veri**
- **Tool Bulgusu**
- **AI Yorumu**
- **Analist Kararı**

farklı label / ikonlarla gösterilmelidir.

## 18.4. Veri eksikliği görünür olmalı

Sistem bilinmeyen veriyi tahmin etmemelidir.

Örnek:

```text
Karşı hesap bakiyesi:
BİLİNMİYOR / ERİŞİLEMEZ

Karşı bankadaki sonraki transferler:
ERİŞİLEMEZ
```

## 18.5. Geçmişe dönük izlenebilirlik

Bir vaka daha sonra açıldığında:

- bugün bilinen veri,
- karar anında bilinen veri

birbirinden ayrılabilmelidir.

---

# 19. Tez deney tasarımına etkisi

Yeni mimariyle araştırma yalnız “multi-agent doğru karar veriyor mu?” sorusuna indirgenmemelidir.

Daha anlamlı araştırma soruları:

### RQ1
FinGuardSim, tek ajanlı bir yaklaşıma kıyasla daha iyi yapılandırılmış ve daha izlenebilir vaka gerekçeleri üretebiliyor mu?

### RQ2
Critic Agent, desteklenmeyen iddiaları ve gözden kaçan karşı kanıtları azaltıyor mu?

### RQ3
Case Evidence Aggregation, vaka inceleme süresini azaltırken karar kalitesini koruyabiliyor mu?

### RQ4
Geçmiş vaka bilgisi ve Regulation-RAG, karar gerekçesinin completeness ve traceability özelliklerini iyileştiriyor mu?

### RQ5
Kısmi gözlemlenebilir transaction network’ünde sistem güvenilir şekilde “bilmediği şeyi bilmiyor” diyebiliyor mu?

### RQ6
Analistler sistem önerisini hangi durumlarda değiştiriyor ve bu override’lar hangi sistem zayıflıklarını gösteriyor?

---

# 20. Ölçülecek metrikler

## Offline karar metrikleri

- Precision
- Recall
- F1
- false closure sayısı
- false escalation sayısı

## Kanıt metrikleri

- evidence coverage
- unsupported claim sayısı
- yanlış kaynak kullanımı
- eksik evidence bağlantısı

## Operasyonel metrikler

- vaka başına toplam işlem süresi
- bilgi toplama süresi
- rapor hazırlama süresi
- yeniden analiz sayısı
- tool / agent çağrı sayısı

## İnsan–AI metrikleri

- analist override sayısı
- override nedenleri
- ikinci incelemede değişen karar sayısı
- yeniden açılan vaka sayısı

## Sistem metrikleri

- latency
- token kullanımı
- model çağrı sayısı
- hata / retry sayısı

---

# 21. Kullanılmaması gereken tasarım yaklaşımları

Aşağıdaki yaklaşımlar yeni FinGuardSim tasarımında kullanılmamalıdır:

- Vaka için güven yüzdesi göstermek
- Tek bir “şüpheli / değil” skoru üretmek
- AI’ın doğrudan yasal bildirim kararı vermesi
- Her hesap ilişkisinin tamamen görülebildiğini varsaymak
- Karar gerekçesini kaynaksız serbest metin olarak üretmek
- Eksik veriyi LLM ile tahmin etmek
- Analistin AI önerisini değiştirmesini engellemek
- Override edilen kararları gizlemek
- Tüm modülleri gereksiz yere LLM agent yapmak
- Analisti FinGuardSim içinde tekrar 5–8 farklı ekrana bölmek

---

# 22. MVP kapsamı

İlk çalışan sürümde aşağıdaki bileşenler yeterlidir.

## Zorunlu

1. Alert Queue
2. Case Workspace
3. Alert Context
4. Customer Profile karşılaştırması
5. Transaction summary + table
6. Network graph
7. Previous cases
8. Evidence Panel
9. Regulation RAG
10. Investigator Agent
11. Critic Agent
12. Recommendation Agent
13. Analyst Decision + Override
14. Audit Timeline

## İkinci aşama

15. Monitor Queue
16. Second Review Queue
17. Case reopening
18. Daha gelişmiş graph özellikleri
19. Offline evaluation dashboard
20. Farklı LLM / model karşılaştırmaları

---

# 23. Doğrulanması gereken stakeholder noktaları

Mevcut cevap dokümanında bazı maddelerin örnek içerik olduğu açıkça belirtilmiştir. Bu nedenle aşağıdakiler gerçek banka süreci olarak tezde doğrudan kullanılmamalıdır:

- gerçek inceleme / bildirim süreleri,
- gerçek müşteri verisinin buluta gönderilip gönderilemeyeceğine ilişkin kurum politikası,
- mevcut akış şemasının gerçek bankayla birebir uyumu.

Bu konular gerçek muhatapla ayrıca doğrulanmalıdır.

Buna rağmen araştırma prototipi için aşağıdaki güvenli tasarım ilkeleri korunabilir:

- gerçek müşteri verisi kullanmamak,
- sentetik / benchmark veri kullanmak,
- hassas verinin dış sistemlere gönderilmediği bir mimariye uyarlanabilir olmak,
- model / veri / kaynak versiyonlarını audit trail’de tutmak.

---

# 24. Son sistem özeti

FinGuardSim’in güncellenmiş mimarisi üç katmandan oluşacaktır.

## Katman 1 — Bilgiyi Topla

- Alarm bağlamı
- Müşteri profili
- İşlem geçmişi
- Karşı taraflar
- Önceki vakalar
- Policy kaynakları

## Katman 2 — Kanıtı Analiz Et

- Transaction Tool
- KYC Agent
- Network Tool
- Regulation Agent
- Investigator
- Critic

## Katman 3 — İnsanı Destekle ve Kaydet

- Recommendation Agent
- Analyst Decision
- Override
- Second Review
- Monitoring
- Audit Trail

Sistemin temel çıktısı bir “risk puanı” değildir.

Temel çıktı:

> **Kaynakları gösterilmiş, karşı kanıtları ve eksik bilgileri de içeren yapılandırılmış vaka değerlendirmesi + analiste sunulan işlem önerisi + eksiksiz karar geçmişidir.**

Bu yaklaşım FinGuardSim’i yalnızca bir AML sınıflandırma modeli veya bir LLM demo’su olmaktan çıkararak, **human-in-the-loop, evidence-driven ve auditable bir AML investigation workflow araştırma prototipine** dönüştürür.
