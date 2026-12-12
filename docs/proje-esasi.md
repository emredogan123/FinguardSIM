# FinGuardSim: Proje Esası

> Event-Driven Multi-Agent AML Investigation and Compliance Decision Support
> CENG 415 Senior Design Project & Seminar I · Danışman: Prof. Dr. Onur Demirörs
> Ekip: Umut Yılmaz, Ahmet Yiğit Korkut, Emre Doğan

Bu dosya projenin tek giriş noktası. Ne yapıyoruz, şu ana kadar ne yaptık, sıradaki iş ne, hangi kararlar açık: hepsi burada. NOSYON AI ile ilgisi yok.

Son güncelleme: 3 Aralık 2026

---

## 1. Proje tek paragrafta

Bankalarda AML sistemleri çok sayıda alarm üretir; asıl yük alarmdan **sonra** başlar. Analist işlemleri, müşteri profilini, hesaplar arası ilişkileri ve mevzuatı birlikte değerlendirip alarmı **Close / Monitor / Further review / Send to compliance review** diye sonuçlandırır. FinGuardSim bu **alarm-sonrası soruşturma** sürecini uzmanlaşmış yapay zekâ ajanlarıyla modelleyen bir araştırma prototipidir. Soru şu: uzman ajanlar (işlem, KYC, graf, mevzuat) + Investigator + Critic + Compliance Decision zinciri, tek bir genel LLM'e veya klasik kural/ML yaklaşımına göre daha tutarlı, açıklanabilir ve izlenebilir vaka kararları üretiyor mu? Sistem gerçek banka kararı vermez, resmi bildirim göndermez; sentetik veri üzerinde çalışan bir karar-destek araştırmasıdır.

**Yenilik iddiası:** AMLSim / AMLNet / SynthAML işlem ve alarm *üretir*. Biz onların alarmlarını *girdi* alıp alarm-sonrası soruşturmayı ajanlar + deterministik araçlar + regulation-RAG + critic + audit trail ile modelliyor ve bunu baseline'lara karşı ölçüyoruz.

---

## 2. Şu ana kadar ne yaptık (Kasım 2026 başı)

| Tarih | Ne | Nerede |
|---|---|---|
| 3 Kas 2026 | Alan araştırması: bankalarda AML iş akışı (KYC → izleme → alarm → soruşturma → karar → ŞİB), terimler, Türkiye/MASAK süreci, AI'ın yeri | ChatGPT sohbeti (paylaşım linki) |
| 3 Kas 2026 | Literatür taraması: Google Scholar arama terimleri; Oztas vd. (2024) uzman görüşmesi çalışmasının özeti (yanlış pozitif, KYC eskimesi, geri bildirim eksikliği, gereksinim puanları); Bi vd. (2024) ML makalesinin eleştirisi (sayısal tutarsızlıklar, dayanak olarak kullanılmamalı) | ChatGPT sohbeti (ikinci paylaşım linki) |
| 3 Kas 2026 | Türkçe kapsam ve tasarım raporu: araştırma soruları, mimari, ajanlar, veri, deney tasarımı, teknoloji, yol haritası, riskler | `Downloads/FinGuardSim_Lisans_Tezi_Proje_Kapsam_Raporu.docx` |
| 3 Kas 2026 | CENG 415 İngilizce proje tanımı (özet + GenAI beyanı) | `Downloads/FinGuardSim_CENG415_Project_Description_EN.pdf` |
| 3 Ara 2026 | AS-IS süreç modeli v0.2: alarmdan ŞİB'e mevcut süreç, onay ve örneklem QA ayrı, eşik ayarı döngüsü, 8 darboğaz, iki sohbetin kıyası | `docs/as-is.html` · https://claude.ai/artifact/51od9erzfJzypL4UtocDY6 |
| 3 Ara 2026 | TO-BE süreç modeli v0.2: FinGuardSim ile akış, sektör gereksinimleri→TO-BE, AS-IS→TO-BE değişim tablosu, ajan sorumlulukları, darboğaz→metrik, kapsam uyarısı | `docs/to-be.html` · https://claude.ai/artifact/SGuw89WfUPEF5Qh4HjT3CE |
| 3 Ara 2026 | Use case kataloğu v0.1 (tartışma taslağı): 8 aktör, tıklanabilir use case diyagramı, 22 use case (15 mutlaka), her biri sade açıklama ve örnekle; 5 açık soru | `docs/use-cases.html` · https://claude.ai/artifact/3zDpV8TbGjRAcaFvUHwrds |
| 7 Ara 2026 | Bankacıya yazılı soru formu (röportaj değil, cevaplar yazılı istenecek; Google Docs'a aktarılıp gönderilecek): ilk taslaktaki 12 soru sadeleştirildi; 19 ana soru, 12 isteğe bağlı ek soru; telefonda doldurmak için her sorunun altında "Cevabınız:" satırı | ilk taslak PDF (`Downloads/`) · https://claude.ai/artifact/UQWChaK69pxtq6ywoJPDT4 |
| 7 Ara 2026 | Soru formu açıklama notları (ekip için): göndermeden önce yapılacaklar, terimler, her soru için "ne demek / örnek cevap / ne öğrenmek istiyoruz", sorular → açık kararlar eşlemesi | https://claude.ai/artifact/GoxT9cF1M74Y7bUd4w1AkG |
| 12 Ara 2026 | Bankacının yazılı cevapları geldi (kaynak etiketi **G1**; adı izin alınmadığı için yazılmıyor). Modelin çoğunu doğruladı, dört noktayı düzeltti: L1'in kapattığı alarmları da ikinci kişi kontrol ediyor; "izlemeye al" ayrı bir sonuç; müşteriden bilgi rutin bilgi güncellemesi gibi isteniyor; müşteri ilişkisini sınırlama ŞİB'den ayrı bir karar olabiliyor. 9. sorudaki süreler ve 17. sorudaki altyapı cevabı cevaplayanın kendi notuna göre örnek içerik; kullanılmadı. Şema henüz gösterilmedi (E12 boş). | `docs/bankaci-gorusmesi-G1-cevaplar-2026-12.docx` |
| 12 Ara 2026 | AS-IS v0.3: G1 cevapları işlendi; şemaya izleme döngüsü ve kapatmalarda ikinci kişi kontrolü; yeni bölüm "Bir bankacıyla doğrulama" | `docs/as-is.html` · https://claude.ai/artifact/51od9erzfJzypL4UtocDY6 |
| 12 Ara 2026 | TO-BE v0.3: sorun sayılmayan işaretler, sinyaller + düşük güven işareti, karar anı kaydı, baskısız düzeltme kaydı, geçmiş alarmlar, izleme döngüsü, yeni ölçütler (kaçırılan vaka, reddetme oranı). v0.4: dört karar seçeneği (Close / Monitor / Further review / Send to compliance review) işlendi | `docs/to-be.html` · https://claude.ai/artifact/SGuw89WfUPEF5Qh4HjT3CE |
| 12 Ara 2026 | Use case kataloğu v0.2: G1 cevapları UC-02, 03, 05, 06, 09, 10, 11, 13, 14, 18'e işlendi; 2 yeni tartışma sorusu. v0.3: dört karar seçeneği işlendi | `docs/use-cases.html` · https://claude.ai/artifact/3zDpV8TbGjRAcaFvUHwrds |

**Özetle:** Problem, kapsam, mimari ve deney planı yazılı olarak hazır. **12 Ara 2026 güncellemesi:** ekip reposu açıldı (https://github.com/emredogan123/FinguardSIM). Çalışan bir prototip var: FastAPI backend, React dashboard, demo LLM adaptörü, B0–B3 deney altyapısı. Emre'nin mimari v2'siyle (12 Ara) dört karar seçeneği, analist kararı ve override, ikinci kişi onayı, izleme kuyruğu ve geçmiş kararlar da eklendi; 61 test geçiyor. Kalan işler: [`docs/roadmap.md`](roadmap.md). Bu belge ve süreç sayfaları repoda `ahmet` dalında `docs/proje-esasi.md` ve `docs/process/` altında.

Kapsam raporunda düzeltilmesi gereken küçük şeyler:
- Kapak sayfasında `[İsim Soyisim]` ve `[Danışman Adı]` yer tutucuları doldurulmamış.

---

## 3. Alan bilgisi: projeyi anlamak için gereken minimum

AML süreci (bankada):

```
Müşteri kabulü (KYC/CDD) → İşlem izleme (kural + ML) → Alarm (Alert)
   → Vaka (Case) soruşturması → Karar: Close / Monitor / Further review / Send to compliance review
   → (gerekirse) resmi bildirim: Türkiye'de MASAK'a ŞİB, ABD'de FinCEN'e SAR
```

**FinGuardSim'in modellediği kısım:** "Alarm" ile "Karar" arası. Alarmı üretmek (detection) bizim katkımız değil; hazır veri setlerinden alıyoruz.

Analistin yaptığı dört inceleme = bizim dört uzman ajanımız:

| Analistin işi | Bizdeki karşılığı |
|---|---|
| Transaction Analysis: tutar, hız, zamanlama, structuring, rapid movement | Transaction Analysis Agent / Tool |
| Customer Profile: expected activity vs gerçekleşen, profile mismatch | KYC / Customer Profile Agent |
| Network Analysis: counterparty'ler, fan-in/fan-out, circular flow | Network / Graph Agent (NetworkX) |
| Regulation & Evidence Review: hangi kural/tipoloji ilgili | Regulation Agent + RAG |

Sonra: **Investigator** bulguları birleştirir → **Critic** karşı hipotez üretir, desteksiz iddiaları işaretler → **Compliance Decision** Close / Monitor / Further review / Send to compliance review + güven + kanıt listesi verir → **Audit trail** her adımı kaydeder.

Bilinmesi gereken terimler: Alert, Case, Triage, L1/L2 analyst, Escalation, Case Disposition, False Positive/Negative, Red Flag, Typology, KYC/CDD/EDD, UBO, PEP, SoF/SoW, Expected Activity, Profile Mismatch, Counterparty, SAR/STR/ŞİB, Tipping-off, Audit Trail, Model Drift, Explainability.

---

## 4. Mimari (kapsam raporundaki tasarım)

```
Veri katmanı (AMLSim · SynthAML · AMLNet · kendi senaryolarımız)
        │  alarm
        ▼
Alert Ingestion + Case Orchestrator  (LangGraph veya kendi state machine'imiz)
        │  paralel
   ┌────┼────────────┬────────────────┐
   ▼    ▼            ▼                ▼
Transaction   KYC/Profile   Network/Graph    Regulation + RAG
 (araç+LLM)   (araç+LLM)    (NetworkX+LLM)   (pgvector/FAISS+LLM)
   └────┴────────────┴────────────────┘
        ▼  yapılandırılmış kanıtlar (evidence ID'li)
   Investigator Agent  ⇄  Critic Agent  (gerekirse yeniden analiz)
        ▼
   Compliance Decision Agent → CLOSE / MONITOR / FURTHER_REVIEW / SEND_TO_COMPLIANCE_REVIEW + confidence + kanıtlar
        ▼
   Audit Trail (PostgreSQL, append-only)  →  Dashboard (Next.js + Cytoscape.js)
```

İlke: **tool-first, hibrit.** Sayısal ve graf hesaplarını deterministik kod yapar; LLM yorumlar, birleştirir, eleştirir, açıklar. "Her şeyi LLM'e yaptırma" yok.

Teknoloji: Python + FastAPI · LangGraph (veya custom state machine) · NetworkX · scikit-learn/XGBoost · PostgreSQL + pgvector (veya FAISS) · React/Next.js + Cytoscape.js · Docker Compose · CSV/Parquet + opsiyonel MLflow.

---

## 5. Araştırma soruları ve deney planı

- **RQ0:** Multi-agent sistem, single-agent ve klasik baseline'a göre doğruluk, açıklanabilirlik, tutarlılık ve verimlilikte daha iyi mi?
- **RQ1:** Kanıtları ayrı uzman modüllerde analiz etmek karar kalitesine katkı sağlıyor mu?
- **RQ2:** Critic, yanlış escalation'ı ve desteksiz gerekçeleri azaltıyor mu?
- **RQ3:** Regulation-RAG kararın dayanağını daha doğru ve izlenebilir yapıyor mu?
- **RQ4:** Ek latency ve token maliyeti, kalite artışına değiyor mu?
- **RQ5:** Sistem farklı sentetik veri paradigmalarına genelleniyor mu?

Karşılaştırma: **B0** kural/ML · **B1** tek LLM ajanı · **B2** multi-agent (critic yok) · **B3** tam FinGuardSim.
Ablation: graf modülü yok / RAG yok / critic yok / daha az ajan.
Metrikler: Precision/Recall/F1, false escalation/closure · evidence coverage, unsupported-claim rate, citation accuracy · tekrarlarda karar tutarlılığı · latency, araç/ajan çağrı sayısı · token maliyeti · insan rubric'i (completeness, relevance, clarity, traceability).

---

## 6. Henüz verilmemiş kararlar (önce bunlar netleşmeli)

Bunlar kapsam raporunda açık kalmış, kod yazmadan önce karara bağlanması gereken noktalar. En kritik olan **#1**.

1. **Etiket (ground truth) nereden gelecek?** Veri setleri Close / Monitor / Further review / Send to compliance review etiketi vermiyor. AMLSim "SAR/laundering" bayrağı, SynthAML "alarm raporlandı mı" sonucu veriyor; ikisi de ikili. Dört sınıfa (bkz. #11) nasıl çevrileceği (örn. açık laundering → Send to compliance review, belirsiz/kısmi sinyal → Monitor, temiz → Close) yazılı bir kurala bağlanmalı. Further review (bilgi eksik) ikili etiketten türetilemez; büyük olasılıkla yalnız kendi kontrollü senaryolarımızda tanımlanabilir. Kendi senaryolarımızda dört sınıfı doğrudan tanımlayabiliriz. Bu karar bütün metrikleri belirler. *G1 bu kaygıyı doğruluyor:* alarmların %90–97'si "sorun yok" ile kapanıyor, yanlış kapatılıp yakalanmayanların sayısı bilinmiyor, MASAK bildirimlere rutin geri dönüş yapmıyor. Geçmiş kararlar kesin etiket sayılamaz.
2. **Hangi LLM(ler)?** API modeli mi, yerel model mi? Bütçe ne kadar? Tutarlılık deneyleri için aynı vakayı N kez koşacağız; maliyet hesabı buna göre yapılmalı. *G1:* gerçek bankada bulut mümkün değil, model bankanın kendi sunucusunda çalışmalı. Bu cevap örnek içerik olarak işaretlendi; başka bir muhataptan doğrulanmalı. Doğrulanırsa yerel model en azından bir karşılaştırma kolu olarak deneye girmeli.
3. **LangGraph mı, kendi state machine'imiz mi?** Öneri: LangGraph. Paralel dallar, state ve retry hazır geliyor; tez süresi kısa.
4. **FAISS mi, pgvector mı?** Öneri: pgvector. PostgreSQL zaten var, tek veritabanı yeter.
5. **Regulation korpusu:** Hangi belgeler indekslenecek? Aday: FATF Recommendations, EU 2024/1624, FFIEC SAR bölümü, Wolfsberg rehberleri, MASAK ŞİB rehberleri. Belge sürümü ve erişim tarihi kaydedilmeli. *G1'in analistlerin baktığı kaynak listesi:* MASAK rehberleri ve tebliğleri, yükümlülük genelgeleri, bankanın kendi prosedürü, ürün notları, yaygın red flag listeleri. Banka içi belgeler bizde olmayacağı için korpus kamuya açık olanlarla sınırlı kalır.
6. **Kapsanacak tipolojiler:** Hepsi değil, 4-6 tane seçilmeli. Aday: structuring, fan-out → fan-in, circular transactions, rapid movement / pass-through, dormant account activity, profile mismatch. *G1'in en sık gördükleri:* nakit yoğun işlemler, structuring, pass-through (hızlı giriş-çıkış), profilden sapma, riskli ülke / yaptırım listesi bağlantısı; daha seyrek: yeni hesapta ani hacim, döngüsel akış. AMLSim'in fan-in, cycle ve scatter-gather örüntüleri bunların bir kısmını karşılar; profilden sapma için sentetik KYC profili gerekir.
7. **AMLNet erişilebilir mi?** Kodu ya da verisi açık değilse RQ5 AMLSim + SynthAML + kendi senaryolarımızla sınırlanır.
8. **İş bölümü:** 3 kişi arasında (öneri aşağıda).
9. **Ders takvimi:** CENG 415'in teslim tarihleri (ara rapor, sunum, demo) bu dosyaya eklenmeli. Elimde bu bilgi yok.
10. **Kapsam: tespit mi, soruşturma mı?** Literatür sohbetinin sonunda önerilen tasarım (simülatör + kural motoru + XGBoost + Isolation Forest + LSTM + SHAP) alarm *üretmeye* odaklanıyor; kapsam raporu ve CENG 415 tanımı alarm *sonrasına*. Öneri: soruşturma odağı korunsun, tespit bileşenleri B0 baseline ve alarm kaynağı olarak kullanılsın (ayrıntı: TO-BE sayfası, "Kapsam uyarısı").
11. **Karar seçenekleri: KARARA BAĞLANDI (12 Ara 2026), dört seçenek** (Umut'un güncellenmiş sistem tasarımı): **CLOSE** (kapat), **MONITOR** (izlemeye al, süre dolunca yeniden değerlendir), **FURTHER REVIEW / INFORMATION NEEDED** (ek inceleme / bilgi gerekli), **SEND TO COMPLIANCE REVIEW** (uyum değerlendirmesine gönder; sistem doğrudan "bildirim yap" demez). G1'in saydığı "müşteri ilişkisini sınırla" sonucu seçeneklere alınmadı, bankanın ayrı sürecinde kalır. Açık kalan: Monitor ile Further review'un sınırı (öneri: bilgi eksikse Further review, bilgi tam ama şüphe zayıfsa Monitor). Kodda uygulandı (mimari v2, rubrik 2.0): `CLOSE`, `MONITOR`, `FURTHER_REVIEW`, `SEND_TO_COMPLIANCE`. Rubrik 2.0 sınırı: bilgi eksikse FURTHER_REVIEW, bilgi tam ama tekil gösterge varsa MONITOR.
12. **Hangi metrikler raporlanacak?** G1'e göre yalnız hıza bakmak tehlikeli. Önerilen üçlü: vaka başına süre, kaçırılan vaka (Close önerilip gerçekte şüpheli olan), analistin öneriyi reddetme/değiştirme oranı. Süre bu ikisi olmadan raporlanmamalı. Güven de çıplak yüzde olarak değil, öneriyi belirleyen sinyaller ve düşük güven işaretiyle gösterilmeli.

---

## 7. Sıradaki iş: yol haritası

> **12 Aralık 2026:** Bu bölüm Kasım başındaki ilk plandır ve artık güncel değildir. Güncel iş listesi: [`docs/roadmap.md`](roadmap.md).

Bir ay geçti ve uygulama başlamadı. Öncelik **uçtan uca çalışan en ince dilim**: tek bir alarm sistemden geçip karar ve audit kaydı üretsin. Gerisi bunun üstüne eklenir. Her aşamanın sonunda bir çıktı olmalı.

### Aşama 0: Kurulum (hemen, ~1 hafta)
- [ ] GitHub reposu aç (`finguardsim`), 3 kişiyi ekle, branch/PR kuralını belirle
- [ ] Monorepo iskeleti: `backend/` (FastAPI), `agents/`, `tools/`, `data/`, `experiments/`, `frontend/`, `docs/`
- [ ] `docker-compose.yml`: PostgreSQL + pgvector + backend
- [ ] Bölüm 6'daki kararları (özellikle #1, #2, #6, #8, #11) bir toplantıda kapat, sonuçları bu dosyaya yaz
- [ ] CENG 415 teslim tarihlerini Bölüm 8'e ekle
- [ ] Bankacıya (G1) AS-IS şemasını gönder, E12'yi (şemada eksik/yanlış ne var?) sor
- [ ] 9. soru (süreler) ve 17. soru (altyapı, bulut/yerel) için başka bir muhataptan cevap al
- [ ] İkinci tur görüşme, G1'in önerdiği üç rolle ayrı ayrı: alarmları ilk inceleyen analist, bildirimi onaylayan uyum görevlisi, alarm kurallarını ayarlayan kişi

### Aşama 1: Veri ve vaka şeması (~2 hafta)
- [ ] SynthAML'ı Figshare'den indir, alarm ve işlem tablolarını incele
- [ ] AMLSim'i küçük bir konfigürasyonla çalıştır (birkaç bin hesap), çıktıyı al
- [ ] Ortak **Case / Transaction / Party / Evidence / Decision** şemasını Pydantic + SQL olarak yaz
- [ ] Her kaynak için loader: hepsini aynı Case formatına normalize et
- [ ] Etiket eşleme kuralını (Bölüm 6 #1) koda dök, 4 sınıflı (Close / Monitor / Further review / Send to compliance review) test seti üret
- [ ] Kendi küçük kontrollü senaryoların (seed'li, her tipolojiden birkaç vaka)

### Aşama 2: Deterministik araçlar (~2 hafta)
- [ ] Transaction özellikleri: hız, tutar dağılımı, tekrar eden tutarlar, giriş/çıkış dengesi, geçmişten sapma
- [ ] Graf araçları (NetworkX): fan-in/fan-out, döngü tespiti, k-hop alt graf, merkezilik
- [ ] Profil karşılaştırma: expected vs actual activity
- [ ] Her araç için unit test (kontrollü senaryolarla doğrulanmış)

### Aşama 3: Baseline'lar (~1-2 hafta)
- [ ] **B0:** Aşama 2 özellikleri üzerinde XGBoost/kural tabanlı sınıflandırıcı
- [ ] **B1:** Tek LLM ajanı. Bütün bağlamı alır, yapılandırılmış JSON karar döner
- [ ] Değerlendirme betiği: aynı vaka seti, aynı metrikler, sonuçlar CSV'ye

> Bu noktada ilk karşılaştırma tablosu çıkar. Ara rapor ya da sunum gelirse gösterilecek somut sonuç bu.

### Aşama 4: Multi-agent MVP (~3 hafta)
- [ ] LangGraph akışı: Orchestrator → 4 uzman ajan (paralel) → Investigator → Decision
- [ ] Regulation-RAG: korpusu parçala, pgvector'e göm, kaynak atıflı retrieve
- [ ] Ajanlar serbest metin yerine **evidence ID** ile konuşsun (halüsinasyon kontrolü)
- [ ] **B2** sonuçlarını üret

### Aşama 5: Critic + Audit (~2 hafta)
- [ ] Critic ajanı: karşı hipotez, desteksiz iddia, çelişki tespiti, gerekirse yeniden analiz döngüsü (maks. tur sınırı)
- [ ] Append-only audit log: her ajan/araç çağrısı, prompt + model sürümü, girdi/çıktı, süre, token
- [ ] **B3** sonuçlarını üret

### Aşama 6: Dashboard (~2 hafta, Aşama 4'ten itibaren paralel yürüyebilir)
- [ ] Vaka listesi + vaka detayı: zaman çizelgesi, ajan çıktıları, karar gerekçesi
- [ ] Cytoscape.js ile işlem grafı
- [ ] Canlı event akışı (SSE/WebSocket)

### Aşama 7: Değerlendirme (~3 hafta)
- [ ] B0-B3 tam karşılaştırma + ablation'lar
- [ ] Tutarlılık: aynı vakayı N kez koş, karar değişim oranı
- [ ] Maliyet/latency tablosu
- [ ] İnsan rubric değerlendirmesi (ekip + mümkünse danışman, örneklem üzerinde)
- [ ] RQ5: farklı veri kaynakları arasında genelleme

### Aşama 8: Tez / final
- [ ] Metodoloji, sonuçlar, sınırlılıklar
- [ ] Tekrarlanabilir repo (seed'ler, konfigürasyonlar, `make reproduce`)
- [ ] Demo videosu

### Önerilen iş bölümü (3 kişi)
| Kişi | Sorumluluk |
|---|---|
| A | Veri katmanı, şema, loader'lar, deterministik araçlar, B0 |
| B | Ajanlar, LangGraph orkestrasyonu, RAG, Critic, B1-B3 |
| C | Backend API, audit trail, dashboard, deney altyapısı |

Değerlendirme (Aşama 7) üçünün ortak işi.

---

## 8. Ders takvimi

| Teslim | Tarih | Durum |
|---|---|---|
| Proje tanımı (CENG 415) | Kasım 2026 başı | Hazırlandı |
| _(diğer teslimler buraya)_ | | |

---

## 9. Riskler ve önlemler

| Risk | Önlem |
|---|---|
| LLM halüsinasyonu | Evidence ID'li yapılandırılmış çıktı; regulation ajanı yalnız retrieve edilen kaynakla konuşur; unsupported-claim metriği |
| Sentetik ↔ gerçek dünya farkı | Birden fazla veri paradigması; sonuçları "banka performansı" diye genellememek |
| Gereksiz ajan şişmesi | Her ajanın ölçülebilir katkısı; ablation ile ele |
| Prompt/model bağımlılığı | Prompt + model sürümünü kaydet; tekrarlı koşum; mümkünse ikinci modelde küçük test |
| Maliyet/latency | Tool-first; küçük model uygun yerde; paralel ajan; token bütçesi |
| **Zaman** (en somut risk) | Aşama 3 sonunda çalışan karşılaştırma tablosu olsun; dashboard ve ablation'lar kısılabilir, çekirdek akış kısılamaz |

---

## 10. Kaynaklar

- Oztas, B. vd. (2024). Transaction monitoring in anti-money laundering: A qualitative analysis and points of view from industry. *Future Generation Computer Systems*, 159, 161–171. https://www.sciencedirect.com/science/article/pii/S0167739X24002607 (8 uzmanla görüşme; problem tanımı ve gereksinimler için ana kaynak)
- Bi, W., Trinh, T. K., Fan, S. (2024). Machine Learning-Based Pattern Recognition for AML in Banking Systems. Okundu; sayısal tutarsızlıklar nedeniyle benchmark olarak kullanılmayacak.
- IBM AMLSim: https://github.com/IBM/AMLSim
- AMLNet (Huda vd., 2025): https://arxiv.org/abs/2509.11595
- SynthAML (Jensen vd., 2023, Scientific Data): https://doi.org/10.1038/s41597-023-02569-2 · veri: https://doi.org/10.6084/m9.figshare.c.6504421.v1
- FATF Recommendations: https://www.fatf-gafi.org/en/publications/Fatfrecommendations/Fatf-recommendations.html
- EU Regulation 2024/1624: https://eur-lex.europa.eu/eli/reg/2024/1624/oj
- FFIEC BSA/AML Manual: Suspicious Activity Reporting bölümü
- Wolfsberg Group: Effective Monitoring for Suspicious Activity
- BIS Innovation Hub: Project Aurora, Project Hertha
- MASAK: Sektörel ŞİB Rehberleri, 5549 sayılı Kanun, Kiralık Hesaplarla Mücadele ŞİB Rehberi (Ekim 2026)
