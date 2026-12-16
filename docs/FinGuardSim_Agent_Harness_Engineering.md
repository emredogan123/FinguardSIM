# FinGuardSim — Agent Engineering Rehberi

**Model C: Hybrid Investigation Lead | LangChain + LangGraph**

Bu belge, yedi agent'ımızı nasıl geliştireceğimizi açıklayan kısa bir ekip içi tasarım önerisidir. Amaç yalnızca yedi farklı prompt yazmak değil; birbirleriyle iş birliği yapabilen, kanıta dayalı ve kontrollü çalışan agent'lar oluşturmaktır.

## 1. Engineering kavramları

| Kavram | Ne işe yarar? | FinGuardSim örneği |
|---|---|---|
| **Harness Engineering** | Agent'ın çalışma ortamını, yetkilerini ve kontrol mekanizmalarını tasarlar. | Transaction Agent ek analiz istediğinde sistem yetkiyi, kanıt referanslarını ve çağrı bütçesini kontrol eder. |
| **Context Engineering** | Agent'a doğru zamanda gerekli bilgileri sunar. | KYC Agent müşteri profilini ve ilgili işlem özetini alır; tüm ham veriyi görmesi gerekmez. |
| **Prompt Engineering** | Agent'ın rolünü, görevini ve beklenen çıktı biçimini tanımlar. | Critic Agent'a desteklenmeyen iddiaları ve gözden kaçan karşı kanıtları sorgulama görevi verilir. |
| **Loop Engineering** | Agent'ın tekrar analiz etme, araç kullanma ve durma koşullarını belirler. | Network Agent yeni bir analiz talebi üzerine değerlendirmesini günceller; aynı görev sonsuza kadar tekrarlanmaz. |
| **Graph Engineering** | Agent'lar arasındaki çalışma yollarını ve koşullu geçişleri tasarlar. | Critic ek kanıt isterse ilgili uzmana dönülür; inceleme yeterliyse Recommendation Agent çalışır. |
| **Tool Engineering** | Agent'ların kullandığı araçları güvenilir ve test edilebilir hâle getirir. | NetworkX hesap ilişkilerini hesaplar; Network Agent sonucu yorumlar. |
| **Memory Engineering** | Vaka bilgilerini, geçmiş bulguları ve agent çalışma bağlamını yönetir. | Yeni bir bulgu önceki değerlendirmeyi silmez; yeni sürüm olarak kaydedilir. |
| **Guardrail Engineering** | Yetki ihlallerini, geçersiz çıktıları ve kontrolsüz işlemleri önler. | Hiçbir agent vakayı doğrudan kapatamaz veya resmî bildirim yapamaz. |
| **Evaluation Engineering** | Agent ve sistem davranışlarının nasıl ölçüleceğini belirler. | Critic kullanılan ve kullanılmayan deneylerde desteklenmeyen iddia sayısı karşılaştırılır. |

Bu kavramların sınırları örtüşebilir. Harness, bunların önemli bir bölümünü bir araya getiren çalışma altyapısıdır; terimlerin evrensel ve kesin bir hiyerarşisi yoktur. Her kavram için ayrı bir framework veya mikroservis kurmak gerekmez.

## 2. Hepsi birlikte nasıl çalışır?

```mermaid
flowchart TD
    A[AML vakası] --> H[Agent Harness ve Orchestrator]
    H --> C[Context: gerekli vaka bilgileri]
    C --> P[Agent: rol ve prompt]
    P --> T[Yetkili araç veya ek analiz talebi]
    T --> V[Sonuç ve kanıt doğrulama]
    V --> Q{Görev tamamlandı mı?}
    Q -->|Hayır, bütçe uygunsa| C
    Q -->|Evet| F[Doğrulanmış yapılandırılmış bulgu]
    Q -->|Sınır aşıldı veya bilgi eksik| U[Çözülmemiş soruyu kaydet]
    F --> M[Ortak vaka hafızası]
    U --> M
```

**Örnek:** Transaction Agent işlem davranışında açıklanması gereken bir değişim bulur. KYC Agent'dan ek değerlendirme ister. Harness talebi doğrular, LangGraph görevi yönlendirir, Context Manager gerekli bilgileri hazırlar. KYC Agent kendi araçları ve prompt'u ile çalışır. Bulgular kaynaklarıyla kaydedilir. Investigator sonuçları birleştirir, Critic sorgular ve Recommendation Agent analiste gerekçeli öneri sunar.

## 3. Model C ile bağlantısı

- **Dört uzman:** Transaction, KYC, Network, Regulation.
- **Investigator:** İnceleme lideri; ek analiz isteyebilir fakat uzmanların orijinal bulgularını değiştiremez.
- **Critic:** Bağımsız kontrol; gerekirse uzmanlardan da yeniden analiz ister.
- **Recommendation:** Kanıta dayalı, bağlayıcı olmayan öneri hazırlar.
- **Orchestrator:** AI agent değildir; çalışma, yetki, görev ve bütçe kurallarını uygular.

Agent'lar birbirlerinden analiz isteyebilir. Ortak vaka hafızası ve yapılandırılmış mesajlar iletişimi destekler. Her talep ve sonuç audit trail'e kaydedilir. Güven yüzdesi kullanılmaz; nihai karar insanda kalır.

## 4. Önerilen geliştirme sırası

Doğrudan yedi agent'ın prompt'unu yazmak yerine aşağıdaki sırayla ilerleyelim. Her aşamada testleri de geliştirelim.

| Aşama | Yapılacak iş | Beklenen çıktı |
|---|---|---|
| 1. Agent Contracts & Harness | Roller, veri ve tool yetkileri, mesaj kuralları, hata ve bütçe sınırları. | Agent sözleşmeleri ve kod seviyesinde yetki kontrolü. |
| 2. Context & Memory | Her agent'ın göreceği veri, ortak vaka hafızası, kanıt ve geçmiş bulgu sürümleri. | Agent bazlı context hazırlama mekanizması. |
| 3. Tool Engineering | Mevcut Python, NetworkX ve retrieval fonksiyonlarını kontrollü araçlara dönüştürme. | Test edilmiş, kaynak referanslı tool çıktıları. |
| 4. Prompt Engineering | Her agent için rol, amaç, talimat ve yapılandırılmış çıktı şeması. | Sürümlenmiş prompt'lar ve Pydantic sözleşmeleri. |
| 5. Individual Agent Loops | Agent'ları tek tek çalıştırma, araç kullanımı, hata ve durma koşulları. | Bağımsız test edilebilen agent'lar. |
| 6. Communication & Graph | Dinamik analiz talepleri, Model C koordinasyonu, Investigator–Critic döngüsü. | LangGraph tabanlı kontrollü iş birliği. |
| 7. Integration & Evaluation | Mevcut vaka ekranı, audit ve insan onayıyla entegrasyon; karşılaştırmalı deneyler. | Çalışan sistem ve ölçülebilir deney sonuçları. |

```mermaid
flowchart TD
    A[1. Contracts ve Harness] --> B[2. Context ve Memory]
    B --> C[3. Tools]
    C --> D[4. Prompts]
    D --> E[5. Individual Agent Loops]
    E --> F[6. Communication ve Graph]
    F --> G[7. Integration ve Evaluation]
```

**Geliştirme prensibi:** İlk olarak Transaction Agent ile uçtan uca küçük bir örnek doğrulanabilir; ardından aynı altyapı diğer agent'lara genişletilir. Mevcut çalışan repo, veri modelleri, deterministik hesaplamalar ve audit altyapısı korunmalıdır. Çağrı ve döngü sınırlarının kesin değerleri deneylerle belirlenmeli, ancak ilk çalıştırmadan önce sonlu güvenli sınırlar tanımlanmalıdır.

## 5. Teknoloji eşlemesi

| Teknoloji | Görevi |
|---|---|
| LangChain | Agent'lar, model çağrıları, kontrollü tool kullanımı |
| LangGraph | Dinamik görev yönlendirme, state ve döngü kontrolü |
| Python / NetworkX | Deterministik hesaplama ve graph analizi |
| Pydantic | Mesaj, bulgu ve öneri şemalarının doğrulanması |
| Mevcut veri tabanı ve audit altyapısı | Kalıcı vaka, kanıt, görev ve karar kayıtları |

> **Özet:** Prompt agent'a görevini anlatır; context gerekli bilgiyi verir; tool hesaplar; loop çalışma tekrarını yönetir; graph agent'ları koordine eder; harness bütün bunları kontrol altında tutar. Evaluation ise sistemin gerçekten işe yarayıp yaramadığını ölçer.

**Durum:** Bu belge ekip değerlendirmesine sunulan teknik öneridir; uygulanmış veya test edilmiş özelliklerin listesi değildir. Akademik metodoloji ve tasarım kararları ekip tarafından değerlendirilip doğrulanmalıdır.
