# Agent mimarisi v3: yedi agent ve LangGraph

Durum: **ekip kararı, uygulanmadı** (15 Aralık 2026). Uygulama işleri `docs/roadmap.md` 5. (5a: v3, 5b: Model C) ve 6. maddelerde. Kabul edilen kısımlar `docs/architecture-v2.md`'deki "Transaction ve Network LLM çağırmaz" kararının yerini alır; v2'nin geri kalanı (insan kararı, ikinci onay, izleme, audit, snapshot) aynen geçerlidir.

## Alınan kararlar

1. **Yedi agent.** Transaction ve Network de LLM agent'ı olur. Hesap yine kodda kalır: agent, deterministik aracın çıktısını yorumlar, yeni sayı üretmez ve yeniden hesap yapmaz (gereksinim: "Sayısal/graph hesaplamaları LLM'e yaptırılmaz").
2. **Gerçek RAG.** Regulation agent'ı yüklenen rehberlerden (MASAK, FATF vb.) getirilen pasajlarla ayrıntılı analiz yapar. Ayrıntı: aşağıda "Kaynak korpusu ve RAG".
3. **Critic döngüsü** akışın parçasıdır: Critic itiraz ederse Investigator en fazla bir kez düzeltir.
4. **Deney koşulları** LangGraph'ta tek bir grafın varyantları olarak kurulur (aşağıda). Protokol 3.0 olur.
5. **Korunanlar:** audit kaydı, `validate_references`, demo modu ve çağrı bütçesi her düğümde aynen çalışır. Grafın işi önerinin doğrulanmasıyla biter; analist kararı, ikinci onay ve izleme `workflow.py`'de kalır.

## Model C ile ilişkisi (öneri, 16 Aralık 2026; ekip onayı bekliyor)

Umut'un Model C belgesi (`docs/FinGuardSim_Model_C_Agent_Mimarisi.md`, şimdilik `feat/model-c-agents` dalında) aynı yedi agent için dinamik bir iş birliği tasarlıyor: uzmanlar birbirinden ek analiz isteyebilir, Investigator inceleme lideridir, deterministik orkestratör her isteği denetler. v3 ayrı bir sistem değil, Model C'nin ilk aşamasıdır.

- **Aşama 1, v3 (bu belge):** yedi agent, prompt'lar, araçlar, RAG, Critic ve Recommendation sabit bir akışla çalışır. Bu, Model C belgesinin 14. bölümündeki "sabit multi-agent workflow"dur; deneyde **B3** koşuludur.
- **Aşama 2, Model C:** aynı düğümlere agent'lar arası mesajlar (`REQUEST_ANALYSIS`, `CHALLENGE_FINDING` vb.), görev kuyruğu ve orkestratör denetimleri (yetki, tekrar engeli, bütçe, bitiş koşulları) eklenir; deneyde **B4** koşuludur.
- İki aşama aynı koddan üretilir: `build_graph` B3 için sabit kenarları, B4 için mesaj katmanını kurar. Ayrı dal ya da ayrı sistem olmaz.
- **Önce aşama 1 bitirilir.** Gerekçeler: Model C'nin katkısı ancak aynı agent'larla sabit akışa karşı ölçülebilir; sabit akış çalışırken çıkan bir hata yeni katmana daraltılabilir; Model C yetişmezse elde çalışan ve ölçülmüş bir sistem kalır.
- Aşama 2'de Regulation'a sonradan gelen istekler aynı pasaj havuzunda cevaplanır. Yeni arama gerekirse, tarih filtresini kendisi uygulayan arama aracından geçer ve audit'e yazılır.

## Agent'lar

Her agent'ın ayrı prompt dosyası olur: `backend/finguardsim/prompts/<agent>.md` (görev, neye bakacağı, neyi yapmayacağı, çıktı biçimi, bir örnek). Prompt dosyasının hash'i her çağrıda audit'e yazılır.

| # | Agent | Ne yapar | Gördüğü bilgi | Çıktı |
|---|---|---|---|---|
| 1 | Transaction Analyst | İşlem davranışını yorumlar: giriş-çıkış dengesi, hız, tekrar eden tutarlar, 24 saat içinde gelip giden para | İşlem aracının çıktısı, alarm bağlamı | `Finding` |
| 2 | KYC / Customer Profile | Beklenen profil ile gerçekleşen faaliyeti karşılaştırır; eksik profil alanlarını korur | Profil aracının çıktısı, işlem aracının özet toplamları, eksik alanlar | `Finding` |
| 3 | Network Analyst | Hesaplar arası para akışını yorumlar: fan-in, fan-out, döngü, görünmeyen kısımların sınırı | Graf aracının çıktısı, alt graf | `Finding` |
| 4 | Regulation / Policy | Getirilen rehber pasajlarının bu vakaya nasıl uygulandığını ve sınırlarını yazar | Getirilen pasajlar, araçların bulduğu göstergelerin listesi | `Finding` (pasaj kimlikleriyle) |
| 5 | Investigator | Dört uzmanın bulgularını birleştirir: destekleyen ve karşı kanıt, eksik bilgi, meşru alternatifler | Dört bulgu, tüm kanıt kimlikleri | `Finding` |
| 6 | Critic | Investigator'a karşı argüman üretir: desteksiz iddia, çelişki, atlanan alternatif, eksik bilgiye rağmen fazla kesin sonuç | Investigator bulgusu, uzman bulguları, tüm kanıtlar | `Critique` |
| 7 | Recommendation | Dört seçenekten birini önerir: `CLOSE`, `MONITOR`, `FURTHER_REVIEW`, `SEND_TO_COMPLIANCE` (ekranda "Send to compliance review") | Investigator'ın son bulgusu, Critic, kanıt kimlikleri, rubrik 2.0 | `DecisionProposal` |

Kurallar:
- Her iddia var olan bir kanıt veya pasaj kimliğine bağlanır; `validate_references` bunu kontrol eder.
- Rubrik 2.0 (`FGS-RUBRIC-2`) karar tanımıdır, mevzuat değildir. Bu yüzden RAG korpusundan çıkarılır ve her zaman doğrudan Recommendation'a (ve B1'e) verilir. `no_rag` koşulunda yalnız dış rehberler kalkar, rubrik kalır.
- Uzman bulgularının sırası rol adına göre sabittir; paralel çalışmanın bitiş sırası sonucu etkilemez.

## LangGraph akışı

```
BAŞLA
 → vakayı yükle
 → araçlar (paralel, LLM yok): işlem · profil · graf
 → kaynak getirme (deterministik; tarih filtreli)
 → uzmanlar (paralel): Transaction · KYC · Network · Regulation
 → Investigator
 → Critic
     ├─ itiraz var ve henüz düzeltme yapılmadıysa → Investigator düzeltmesi → Recommendation
     └─ değilse → Recommendation
 → kanıt/pasaj kimliği doğrulaması (validate_references)
BİTİR
```

Uygulama notları:
- Yalnız `langgraph` paketi kullanılır (`StateGraph`). Model çağrıları mevcut `Provider` (OpenAI, Gemini, demo) üzerinden yapılır; audit, bütçe ve hata gizleme denetimleri orada kalır. LangChain'in model sarmalayıcıları kullanılmaz.
- LangSmith kullanılmaz; izleme ortam değişkenleri kapalı tutulur, veri dışarı gitmez.
- Durum (state): vaka, kanıtlar, getirilen pasajlar, uzman bulguları, Investigator bulgusu, Critic, düzeltme sayısı, karar. Kalıcı kayıt yine bizim `Store` ve audit tablolarımızdadır; LangGraph checkpoint'i yalnız testte gerekirse kullanılır.
- `build_graph(variant, ablation)` tek fonksiyondur; aşağıdaki tüm koşullar bundan üretilir.
- Kaynak getirme agent'ın kendi araması değildir: grafta sabit bir düğümdür. Böylece B1 ile çok-agent koşulları **aynı pasajları** görür ve karşılaştırma adil kalır. Agent'ın ek arama yapması Model C aşamasında gelir (yukarıda "Model C ile ilişkisi").
- Kütüphane sürümü kilit dosyasında sabitlenir. 15 Aralık 2026'da `langgraph` mevcut kilit dosyasıyla (pydantic 2.14.2) çakışmasız çözüldü.

## Deney koşulları (protokol 3.0)

| Koşul | Grafta olanlar | LLM çağrısı |
|---|---|---|
| **B0** kural tabanlı | araçlar → kaynak getirme → kural kararı | 0 |
| **B1** tek agent | araçlar → kaynak getirme → tek agent (tüm araç çıktıları + aynı pasajlar + rubrik) | 1 |
| **B2** çok agent, Critic yok | araçlar → kaynak getirme → 4 uzman → Investigator → Recommendation | 6 |
| **B3** tam sistem | B2 + Critic + en fazla 1 düzeltme | 7–8 |
| **B3/no_graph** | B3, ama graf aracı ve Network agent'ı yok | 6–7 |
| **B3/no_rag** | B3, ama kaynak getirme ve Regulation agent'ı yok (rubrik kalır) | 6–7 |
| **B4** Model C (aşama 2) | B3'ün agent'ları + agent'lar arası ek analiz istekleri, orkestratör denetimli | değişken; vaka başına üst sınır önceden yazılır |

Kararlar ve gerekçeler:
- **B3/no_critic kaldırıldı:** tanımı B2 ile aynıdır (çok agent, Critic yok). İkisini ayrı koşmak yalnız maliyeti artırır; B2 "Critic'siz" sonuç olarak raporlanır. Protokol 2.0'da da bu iki koşul aynı akışı çalıştırıyordu.
- **Bilgi eşitliği:** B1, uzmanların gördüğü her şeyi tek pakette görür. Koşullar arasındaki fark bilgi değil, işin nasıl bölündüğüdür. `no_graph` ve `no_rag` bilgi erişimini de değiştirdiği için raporda bu ayrıca yazılır.
- **Bütçe:** Toplam çağrı sayısı eşitlenmez; her çağrının token üst sınırı tüm koşullarda aynıdır. Çağrı, token, süre ve maliyet koşul başına raporlanır.
- **B3 ile B4:** aynı vakalar, model, veri erişimi ve Critic kullanılır; fark yalnız iş birliği biçimi olur (Model C belgesi, 14. bölüm). B4'ün vaka başına çağrı üst sınırı deneyden önce yazılır; gerçekleşen çağrı, token, süre ve tekrar istekleri B3 ile yan yana raporlanır.
- **Karşılaştırılabilirlik:** Protokol 3.0 sonuçları 2.0 raporlarıyla sayısal olarak karşılaştırılmaz; eski raporlar silinmez.

## Kaynak korpusu ve RAG

Amaç: Regulation agent'ının "bu vakaya hangi rehber maddesi uygulanır, neden, sınırı ne" sorusuna, gerçek pasajlara atıf yaparak ayrıntılı cevap vermesi.

1. **Kaynak listesi:** MASAK'ın yayımladığı rehberler ve ilgili düzenlemeler, FATF Tavsiyeleri ve risk temelli yaklaşım rehberleri, FATF'ın gösterge (red flag) raporları. Her kaynak için: kimlik, başlık, yayımlayan, sürüm/tarih, `available_at`, URL, dil, kullanım koşulu.
2. **Telif:** Repo herkese açık. Kullanım koşulu yeniden yayıma izin vermeyen belge repoya konmaz; repoda yalnız kaynak kimliği, URL, hash ve indirme betiği tutulur, metin yerelde indirilir.
3. **Parçalama:** Bölüm/madde sınırlarına göre; her pasajın kimliği kaynak + bölüm + sıra numarasıdır (ör. `MASAK-xxx:4.2:3`). Atıf bu kimlikle yapılır.
4. **Arama:** Hibrit (anahtar kelime + gömme/embedding), Türkçe ve İngilizce destekli bir gömme modeliyle. Vakanın inceleme tarihinden sonra yayımlanan kaynak getirilmez. Korpus birkaç bin pasajı geçmedikçe ayrı vektör veritabanı kurulmaz; gömmeler dosyada tutulur (PostgreSQL'e geçilirse pgvector).
5. **Değerlendirme:** 20–30 soruluk küçük bir set (soru → doğru pasajlar) ile recall@5 ölçülür; mevcut anahtar kelime aramasıyla karşılaştırılır.
6. **Doğrulama:** `validate_references` pasaj kimliklerini de kontrol eder; var olmayan pasaja atıf reddedilir. Pasajın iddiayı gerçekten destekleyip desteklemediği insan değerlendirmesinde ayrıca ölçülür.

## Açık sorular

- Gömme modeli: API (ör. Gemini embedding; kaynaklar kamuya açık olduğu için veri riski düşük) mi, yerel model mi (ek bağımlılık)?
- Transaction ve Network agent'larının bulguları, araç bulgularının yerine mi geçecek, yanına mı eklenecek? Öneri: yanına; ekranda araç bulgusu (gözlem) ile agent yorumu ayrı gösterilir.
