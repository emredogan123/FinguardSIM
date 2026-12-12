# FinGuardSim yerel araştırma rubriği 2.0

12 Aralık 2026 tarihinde dört öneri için tanımlanmıştır. Banka politikası, suç etiketi veya yasal eşik değildir. V1 rubrik `review-rubric.md` ve eski sonuçlar `artifacts/experiments-demo.json` içinde tarihsel kayıt olarak korunur.

Tutarlar Decimal ile aynı para biriminde hesaplanır. Öz transferler dış akışa eklenmez. Giriş-çıkış oranı `min(outgoing/incoming,1)`; yüksek oran en az 0.8. Profil uyumsuzluğu gözlenen girişin `monthly_income * max(window_days,1)/30` değerinin üç katını aşmasıdır. Gelen transferler doğrulanmış kazanç değildir. Dönüşüm yoktur; karşılaştırılamayan para birimi eksik bilgi olarak korunur.

Üç farklı gönderici fan-in, üç farklı alıcı fan-out göstergesidir. Yönlü dönüş yolu döngü tanığıdır; aynı fonu, sahipliği veya suçluluğu ispatlamaz.

Öncelik sırası:

1. Yüksek giriş-çıkış + ağ göstergesi + (hem fan-in hem fan-out veya profil uyumsuzluğu): `SEND_TO_COMPLIANCE`. Eksikler korunur.
2. Karar açısından önemli eksik profil/analiz/para birimi: `FURTHER_REVIEW`.
3. Bağlam yeterli ama tekil açıklanmamış ağ/profil göstergesi: `MONITOR`. Sinyal ve yeniden değerlendirme koşulu belirtilir.
4. Diğer durumda `CLOSE`.

Referanslar yalnız değerlendirme manifestindedir; modele veya retrieval koleksiyonuna vaka etiketleri verilmez. İki kontrollü MONITOR örneği eklenmiştir. Küçük benzer dev/test vakaları genelleme kanıtı değildir. AMLSim alarm sonuçları dört önerinin referans doğrusu sayılmaz. Teknik hata karar sınıfı değildir; FAILED olur.

FATF özetleri ayrı uluslararası rehberlerdir. Yerel eşikler FATF’ye atfedilmez. Yeni rubrik available_at=2026-12-12 olduğundan daha eski as-of incelemelere getirilmez.
