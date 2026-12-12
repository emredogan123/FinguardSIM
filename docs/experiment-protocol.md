# Güncel protokol v2

Bu protokol kontrollü fixture karşılaştırmasına aittir. Ana dashboard kaynağı [AMLSim 20K](amlsim-integration.md) için ayrı `data/amlsim_evaluation_manifest.json` etiketleme taslağı vardır; bağımsız kararlar girilmeden doğruluk raporu üretilmez. `artifacts/amlsim-validation.json` yalnız mekanik entegrasyon sonuçlarını içerir.

Dört sınıf: CLOSE, MONITOR, FURTHER_REVIEW, SEND_TO_COMPLIANCE. Ayrık dev/test kümelerine birer MONITOR fixture eklenmiştir. Kilitli testte 4 vaka x 7 koşul x 2 tekrar = 56 run. V1 raporu tarihsel `artifacts/experiments-demo.json` içinde korunur; yeni rapor `artifacts/experiments-v2-demo.json` olur. Transaction/Network deterministik araçtır; bu roller için LLM çağrısı eklenmez. Tüm koşullar aynı aggregator paketiyle başlar.

# FinGuardSim deney protokolü

`python -m finguardsim.experiments --provider demo --split test --repeats 2 --output artifacts/experiments-v2-demo.json` kilitli test listesi üzerinde B0, B1, B2, B3 ve B3/no_critic, B3/no_graph, B3/no_rag koşullarını çalıştırır. Komutun `finguardsim` paketini bulabilmesi için kurulum belgesindeki backend ortamını kullanın. `--provider openai` canlı koşudur; backend API anahtarı ve model adı yoksa başlamaz. Model sürümünü sabit bir model kimliğiyle yapılandırın. Tüm LLM koşulları aynı ayarı kullanır; dönen model kimlikleri değişirse karşılaştırma bütünlüğü geçmez.

CLI, dashboardun `DATABASE_URL` ayarından ayrı olarak varsayılan `artifacts/experiments.db` veritabanını kullanır. `--database-url` veya `EXPERIMENT_DATABASE_URL` ile deney deposu değiştirilebilir; PostgreSQL için ayrı bir deney veritabanı verilebilir. Yerel API tek worker ile çalıştırılmalıdır. API başlangıç kurtarması kendi deposundaki yarım kalan RUNNING kayıtlarını FAILED yapar; bu nedenle deney ve API süreçlerine aynı veritabanını verip biri çalışırken diğerini başlatmayın. Mevcut raporun `--evaluate-report` ile anotasyon değerlendirmesi hiçbir veritabanını veya modeli çağırmaz.

Deney, `data/evaluation_manifest.json` içindeki dev/test ayrımını ve referans önerileri okur. İki bölümün kesişimi reddedilir. Referans dosyası Case, retrieval, Orchestrator ve sağlayıcıya verilmez. Referanslar karar kalitesi değerlendirmesi içindir; AML detection etiketleri otomatik olarak CLOSE/MONITOR/FURTHER_REVIEW/SEND_TO_COMPLIANCE etiketine dönüştürülmez. Referansların belirlenme yöntemi ve sınırlamaları veri kaynakları belgesinde tutulur. Kontrollü vaka sonuçları benchmarkın özgün verileriyle elde edilmiş başarı olarak yorumlanamaz.

Başlangıçta vaka listesi, vakaların içerikleri, politika koleksiyonu ve referans dosyası hashlenir. Referans dosyasının çalışma sırasında değişmesi reddedilir. Her koşul aynı kilitli vaka listesine ve tekrar sayısına sahiptir. Sıra, vaka ve tekrar indeksine göre sabit biçimde döndürülür. Normal B0–B3 koşullarının fiilen ürettiği kanıt paketleri hash ile karşılaştırılır. Etiketler bu paketlere eklenmez. Graph ve RAG çıkarılması bilgi erişimini de değiştirir; bu fark yalnız ajan mimarisinin etkisi olarak yorumlanamaz. no_critic koşulu, B2 ile aynı sorumlulukları taşır ve açık ablation kontrolü olarak ayrıca kaydedilir.

Toplam token/çağrı bütçesi eşitlenmez. Her çağrının üst sınırı ve toplam çağrı sınırı tüm koşullarda aynı backend konfigürasyonundan gelir. B1'in bir çağrısı ile uzman rollerin birden çok çağrısı arasında süre ve kullanım farkı raporlanır. B0 hiçbir LLM çağrısı yapmaz. Demo adaptörü de LLM çağırmaz; sıfır gerçek çağrı/token ve sıfır çağrı maliyeti raporlanır. Demo varyantları aynı deterministik araştırma ölçütünden beslendiği için bunlardan gerçek model kalitesi veya çok ajanlı yaklaşım üstünlüğü çıkarılamaz.

Her çalışma ayrı run olarak veritabanına yazılır. JSON teslimi çalıştırma kimliklerini, kararları, kanıtları, audit adımlarını ve sürüm/kullanım bilgilerini içerir. Hata durumu FAILED kalır ve REVIEW kararı gibi gösterilmez. Başarısız koşular karar kalitesi paydalarına dahil edilmez; attempted, succeeded ve failed sayıları ayrı verilir. Süre istatistikleri başarısız koşuların da ölçülen sürelerini kapsar.

Ölçüm tanımları:

- Confusion matrix: satır referans, sütun önerilen karar; yalnız başarılı koşular.
- Sınıf precision: doğru sınıf önerisi / o sınıfın tüm önerileri. Recall: doğru sınıf önerisi / o sınıfın tüm referansları. Payda sıfırsa değer null olur. F1 aynı sayımlardan hesaplanır.
- Yanlış kapatma: referansı MONITOR, FURTHER_REVIEW veya SEND_TO_COMPLIANCE iken CLOSE verilen başarılı koşu / referansı MONITOR, FURTHER_REVIEW veya SEND_TO_COMPLIANCE olan başarılı koşu.
- Gereksiz uyum yönlendirmesi: referansı CLOSE iken SEND_TO_COMPLIANCE verilen başarılı koşu / referansı CLOSE olan başarılı koşu.
- Ek inceleme oranı: FURTHER_REVIEW önerilen başarılı koşu / tüm başarılı koşular.
- Tekrar tutarlılığı: tüm tekrarları başarıyla tamamlanmış ve her tekrarında aynı kararı üretmiş vaka / tüm kilitli vakalar. Eksik veya başarısız tekrar tutarlı sayılmaz. Tek tekrar varsa tutarlılık ölçülmemiştir.
- Maliyet: yapılandırılan giriş/çıkış token fiyatlarıyla tahmin edilir. Fiyat veya yanıt kullanım kaydı yoksa toplam tahmin null kalır; gözlenen tokenlar ve bilinen maliyet alt toplamı ayrıca gösterilir. Böylece eksik kullanım sıfır maliyet sayılmaz.

Kanıt/kaynak kimliğinin varlığı mekanik bir kontroldür. Gerçek iddia desteği, kanıt doğruluğu, kaynak ilgililiği ve kaynağın iddiayı desteklemesi için ayrı insan değerlendirmesi gerekir. Henüz değerlendirilmemiş alanlar null olarak raporlanır. `mechanical_reference_checks` bağımsız kimlik doğrulama sonuçlarını; `semantic` yalnız sağlanan insan anotasyonlarını içerir.

İnsan değerlendirmesi için mevcut rapordaki run kimliklerine göre aşağıdaki biçimde bir JSON listesi hazırlayın. Her `claims` elemanı değerlendirilen bir iddiayı temsil eder; metin/kimlik gibi ek açıklamalar eklenebilir. Bilinmeyen alanı atlayın veya null kullanın. Sonra mevcut raporu yeniden puanlayın; yeni model çağrısı yapılmaz:

```powershell
python -m finguardsim.experiments --evaluate-report artifacts/experiments-v2-demo.json --annotations artifacts/manual-annotations.json --output artifacts/experiments-annotated.json
```

```json
[
  {
    "run_id": "rapordaki-gercek-run-kimligi",
    "claims": [
      {
        "claim_text": "İncelenen iddia metni",
        "supported": true,
        "evidence_correct": true,
        "policy_relevant": null,
        "policy_supports_claim": null
      }
    ]
  }
]
```

`supported` değerlendirmelerinin false oranı desteksiz iddia oranıdır. Diğer alanların true oranları kendi ölçülmüş iddia sayıları üzerinden raporlanır; hiçbir anotasyonu olmayan metrikler ölçülmüş gibi sunulmaz. Anotasyon örneği yalnız biçim açıklamasıdır, araştırma sonucu değildir. Tekrarlarda tutarlılık, doğruluk veya kalibre edilmiş suç olasılığı anlamına gelmez. İnsan çalışma süresi ölçülmediğinden analist iş yükü azalması iddiası yapılmaz.
