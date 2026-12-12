# FinGuardSim yerel inceleme rubriği 2.0

**2.0 (12 Aralık 2026):** Ekip dört karar seçeneğinde karar kıldı. Eşikler ve göstergeler 1.0 ile aynıdır; yalnız öneri etiketleri değişti. 1.0'daki `REVIEW` iki koşulu birleştiriyordu; 2.0'da bu koşullar ayrıldı: önemli bilgi eksikse `FURTHER_REVIEW`, bağlam tam ama tekil açıklanmamış gösterge varsa `MONITOR`. `ESCALATE` adı `SEND_TO_COMPLIANCE_REVIEW` oldu. Kilitli referanslar bu kurala göre yeniden adlandırıldı (`FGS-002` ve `FGS-005`: `REVIEW` → `FURTHER_REVIEW`); hiçbir referans yeniden değerlendirilmedi. Kilitli kümede `MONITOR` referanslı vaka yoktur.

Bu metin 3 Kasım 2026 tarihinde deneylerden önce dondurulmuş yerel araştırma ölçütüdür. FATF, MASAK veya bir bankanın bağlayıcı düzenlemesi değildir. Eşikler yasal bildirim eşiği değildir.

İncelenen hesabın pencere içindeki girişleri ve çıkışları para birimi bazında ayrı hesaplanır. Öz transferler akış toplamına eklenmez. Giriş-çıkış oranı `min(çıkış / giriş, 1)` olarak tanımlanır; işlem sırası boyunca fon takibi iddiası taşımaz. En az 0.8 oranı bir inceleme göstergesidir. Gelir karşılaştırması `aylık gelir * max(pencere gün sayısı, 1) / 30` ile normalize edilir. Gelen transferlerin beklenen gelirin üç katını aşması bir uyumsuzluk göstergesidir; transferler doğrulanmış kazanç değildir. Eksik gelir sıfır sayılamaz. Farklı para birimleri dönüştürülmez.

Graph için üç veya daha fazla farklı gönderici toplama, üç veya daha fazla farklı alıcı dağıtma göstergesidir. Yönlü dönüş yolu özneyi içeren döngüyü gösterir. Bağlantı, ortak sahiplik veya aynı fonun geri dönüşü iddiasına dönüştürülmez.

- `CLOSE` (kapat): Karar açısından önemli bağlam yeterliyse ve aşağıdaki tekil/birleşik göstergeler oluşmamışsa mevcut alarmın kapatılması desteklenir.
- `FURTHER_REVIEW` (ek inceleme / bilgi gerekli): Önemli profil/analiz/para birimi bağlamı eksikse inceleme tamamlanamaz; eksik bilgiler listelenir. Müşteriye otomatik mesaj değildir, tek başına şüphe anlamına gelmez.
- `MONITOR` (izlemeye al): Bağlam yeterli ama açıklanmamış graph/gelir uyumsuzluğu tekil olarak bulunuyorsa vaka izlemeye alınır ve belirli süre sonra yeniden değerlendirilir.
- `SEND_TO_COMPLIANCE_REVIEW` (uyum değerlendirmesine gönder): Giriş-çıkış oranı en az 0.8, en az bir graph göstergesi ve ayrıca hem toplama hem dağıtma veya normalize gelir uyumsuzluğu birlikte varsa uyum biriminin değerlendirmesi desteklenir. Bildirim kararı değildir. Güçlü göstergeler eksik profile rağmen bu öneriyi destekleyebilir; eksik bilgi gerekçede korunur.

Her öneri destekleyen kanıtı, karşı kanıtı, eksik bilgiyi ve varsa meşru açıklama hipotezini ayırır. Hiçbir öneri kişinin suçluluğu, kesin aklanması, otomatik bildirim veya hesap aksiyonu anlamına gelmez. Teknik hata bu sınıflardan biriyle temsil edilmez; run `FAILED` olur.

Referans öneriler `data/evaluation_manifest.json` içinde yalnız değerlendirme aracına açıktır. Orchestrator ve retrieval bu dosyayı okumaz. `FGS-001`–`FGS-003` geliştirme, `FGS-004`–`FGS-006` kilitli test kümesidir. Model sonuçları görülmeden her vaka yukarıdaki ölçütlerle elle etiketlenmiştir. Küçük geliştirme ve test vakaları aynı yapıları paylaşır: ayrım yalnız protokol doğrulaması sağlar, genelleme veya gerçek banka kalitesi kanıtı değildir. Özgün AMLSim alarm/detection/escalation alanları bu dört sınıfın doğrusu olarak kullanılamaz.

FATF kaynakları kontrollü koleksiyonda ayrı uluslararası rehber özetleridir. Kaynakta yalnız ay bilgisi bulunan 2014 yayın için `available_at` ihtiyatlı biçimde 31 Ekim 2014 ay sonu olarak kaydedilir. Türkçe metinler kısa araştırmacı özetleridir; resmî çeviri değildir. Yerel rubrik 2026'da yazılmıştır ve geçmiş vakaya biliniyormuş gibi uygulanmaz; 2026 retrospektif incelemede kullanılır.
