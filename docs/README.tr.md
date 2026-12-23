<p align="center"><img src="logo.png" width="128" alt=""></p>
<h1 align="center">CS2 Chat Translator</h1>
<p align="center"><a href="../README.md">English</a> · <a href="README.de.md">Deutsch</a> · <a href="README.pl.md">Polski</a> · <a href="README.pt.md">Português</a> · <a href="README.ru.md">Русский</a> · <b>Türkçe</b></p>
<p align="center">Takımını ve rakiplerini anla. Counter-Strike 2 sohbetini oyunun üstündeki bir overlay'de gerçek zamanlı çevirir.<br>
Tamamen kendi bilgisayarında çalışır: Google yok, yapay zekâ servisi yok, hesap yok.</p>
<p align="center"><a href="https://github.com/tibrusjer/cs2-chat-translator/releases/latest"><b>Windows için indir</b></a></p>

![Rusça, Türkçe ve Lehçe sohbet mesajları, yanında katmandaki çevirileri](demo.gif)

![Sohbet sayfası](chat.png)

## Özellikler

- Oyun sohbetini 202 dilden herhangi birine **gerçek zamanlı çevirir**.
- **Senin dilini konuşur.** Uygulama İngilizce, Almanca, Lehçe, Brezilya Portekizcesi, Rusça ve Türkçedir.
- **Çevrimdışı çalışır.** Çeviri modeli işlemcinde çalışır. Sohbetin hiçbir çeviri servisine gönderilmez.
- 17 dilde **oyuncu argosunu bilir**, Latin harfleriyle yazılan Rusça dahil. Ayrıca bölgeleri, silahları ve "B'de 2 kişi, birinin canı az" gibi cümleleri de tanır.
  İngilizce, Almanca, Lehçe, Portekizce, Rusça ve Türkçede oyuncuların söylediği gibi çıkar.
- **Onların dilinde yanıtla.** Kendi dilinde yaz, çeviri kopyalanır ve sohbete yapıştırılmaya hazır olur. Sık kullandığın cümleler tek tuş uzağında.
- **Oyuncuları sustur**: ekranında ve yayınında, tek kısayolla.
- **OBS eklentisi.** Yalnızca oyun penceresini yakalasan bile izleyicilerine çevrilmiş sohbeti gösterir.
- **İstediğin yere koy**, ekranlarından herhangi birine.
- **Sohbeti geriye dönük oku** ve yanlış çevirileri düzelt. Uygulama seninkileri hatırlar.
- **Kendine göre ayarla.** Yazı tipi, boyut, renkler, arka plan ve düzen, canlı önizlemeyle. Yayının ayrı bir görünümü olabilir.
- Oynarken çalışan, **değiştirilebilir kısayollar**.
- İstersen **CS2 ile başlar** ve onunla kapanır.
- Steam üzerinden **oyunu kendisi bulur** ya da klasörü seçmene izin verir.
- **Bilmediği cümleleri** bilgisayarındaki bir listede **toplar**. Tek tık, GitHub'ı listeyle dolu olarak açar; böylece uygulamanın gelişmesine yardım edebilirsin.

## İndirme

64 bit Windows 10 (sürüm 1809) veya 11 ve yaklaşık 1,2 GB disk alanı gerekir.

| | Yükleyici | Taşınabilir sürüm |
|---|---|---|
| Dosya | `CS2-Chat-Translator-Setup-….exe` | `CS2-Chat-Translator-Portable-….zip` |
| Kurulum | Çalıştır. Yönetici hakları gerekmez | İstediğin yere çıkar ve `CS2 Chat Translator.exe` dosyasını başlat |
| Çeviri modeli | Kurulum sırasında bir kez indirilir (800 MB) | Uygulamadaki düğmeyle bir kez indirilir (800 MB) |
| Ayarların yeri | `%LOCALAPPDATA%\CS2ChatTranslator` | Programın yanındaki `data` klasörü, modelle birlikte |
| Yeni sürümler | Uygulamanın içinden yüklenir | Uygulamanın içinden yüklenir (1.4'ten itibaren) |

İkisi de [sürümler sayfasında](https://github.com/tibrusjer/cs2-chat-translator/releases/latest).

> Program imzalı olmadığı için Windows bilinmeyen yayımcı uyarısı verebilir. Yukarıdaki sayfadan indirdiysen **Ek bilgi**'yi, ardından **Yine de çalıştır**'ı seç.

## Başlarken

1. **Sohbet günlüğünü aç.** Steam'de Counter-Strike 2'ye sağ tıkla, **Özellikler**'i seç ve **Başlatma seçenekleri**'ne `-condebug` yaz. Oyun böylece konsolunu, sohbetle birlikte, uygulamanın okuduğu bir metin dosyasına yazar.
2. CS2'nin video ayarlarında **pencereli tam ekranı kullan**. Gerçek tam ekranın üstünde hiçbir şey gösterilemez.
3. **CS2 Chat Translator'ı başlat.** İlk seferinde seni bu adımlardan geçirir ve dilini sorar. Taşınabilir sürüm ayrıca çeviri modelini indirmeni ister.
4. Nasıl göründüğünü görmek için **Test mesajı göster** düğmesine tıkla ve oyna. Adımları **Ayarlar > Hakkında** altında yeniden bulabilirsin.

Pencereyi kapatınca uygulama saatin yanında çalışmaya devam eder. Çıkmak için simgesine sağ tıkla. Bu, uygulamayı açana ya da Windows'u yeniden başlatana kadar CS2'yi bekleyen küçük yardımcıyı da durdurur. Bir ayar hakkında daha fazlasını okumak için ⓘ simgesinin üzerine gel.

## Kullanım

### Kısayollar

| Varsayılan | İşlevi |
|---|---|
| Ctrl + Alt + F7 | Ekrandaki son mesajı yazanı susturur |
| Ctrl + Alt + F8 | Yanıt yazar |
| Ctrl + Alt + F9 | Overlay'i gösterir veya gizler |
| Ctrl + Alt + F10 | Overlay'i taşır |

Değiştirmek için **Ayarlar > Kısayollar** bölümünü aç, kısayola tıkla ve yeni tuşlara bas. Backspace kapatır, Esc iptal eder.

### Overlay'i taşımak

Ctrl + Alt + F10'a bas ya da **Overlay** sayfasında **Taşı** düğmesine tıkla. Örnek mesajların olduğu kutuyu herhangi bir ekranda istediğin yere sürükle ve **Tamam** düğmesine tıkla.
Maç sırasında fare imlecinin çıkması için önce Esc ile CS2 menüsünü aç.

### Görünümü değiştirmek

**Overlay** sayfası her değişikliği hemen gösterir. Renkler, düzen ve nelerin gösterileceği **Diğer seçenekler** altındadır.

![Canlı önizlemeli Overlay sayfası](overlay.png)

### Uygulamanın dili

Uygulama, varsa Windows'un dilinde, yoksa İngilizce başlar. **Ayarlar > Uygulama dili** altında değiştirebilirsin.

Metinler [`cs2trans/ui`](../cs2trans/ui) klasöründedir: her dil için bir dosya, solda İngilizce metin. Anadili konuşanlar tarafından yazılmadılar, bu yüzden düzeltmeler çok makbule geçer:
bir issue ya da pull request aç. `{keys}` gibi süslü parantez içindeki sözcükleri olduğu gibi bırak.

### Çeviriyi düzeltmek

**Sohbet** sayfası, uygulamayı açtığından beri gelen son 200 mesajı gösterir. Bir çeviri yanlışsa yanındaki **Düzenle** bağlantısına tıkla ve daha iyisini yaz. Uygulama artık seninkini kullanır.
Hepsi **Çevirilerim** altında listelenir, oradan silebilirsin de. Sohbetin kendisi kaydedilmez: uygulamayı kapatınca silinir.

Bir mesajın ne anlama geldiğini bilmiyorsan **Emin değilim** bağlantısına tıkla. Mesaj, **Ayarlar > Çevirileri geliştirme** altındaki daha sonra çevrilecekler listesinin başına geçer. Geri almak için yeniden tıkla.

### Yanıtlamak

Ctrl + Alt + F8'e bas, kendi dilinde yaz ve Enter'a bas. Çeviri kopyalanır. Oyun sohbetini aç, Ctrl + V'ye ve Enter'a bas.
Son yabancı mesajın dili kullanılır; başka bir dil seçmek için Tab'a bas. Uygulama oyunda senin yerine asla bir şey yazmaz ya da göndermez.

Sık kullandığın cümleler için yanıt penceresini aç ve **F1** ile **F8** arasındaki tuşlara bas: cümle hemen çevrilip kopyalanır. Kendininkileri **Ayarlar > Hızlı yanıtlar** altında yazabilirsin.

### Susturmak

Yazan herkes **Sohbet** sayfasında, **Oyuncular** altındadır. Yazdıklarını gizlemek için oyuncuyu kapat.

### OBS ile yayın

1. OBS'yi kapat, **Yayın** sayfasını aç ve **OBS'ye ekle** düğmesine tıkla. OBS 28 veya daha yenisi gerekir.
2. OBS'yi başlat. Oyun veya pencere yakalama içeren her sahneye **CS2 Chat Translation** adlı bir katman eklenir.
3. Diğer kaynaklar gibi taşı, boyutlandır, gizle ya da sil. Kendin eklemek için: **Tools > Add CS2 chat translation to this scene**.

Yayınına kendi stilini vermek için, örneğin dış çizgili ve arka plansız, **Oyundakiyle aynı görünüm** ayarını kapat.
Yayın yaparken uygulamayı açık tut. Tüm ekranı yakalıyorsan normal overlay zaten görünür ve eklentiye gerek yoktur.

### Güncellemek

Yeni bir sürüm çıkınca uygulama haber verir. Kendin bakmak için **Ayarlar** sayfasını aç ve **Güncellemeleri denetle** düğmesine tıkla.

## Bilmekte fayda var

- **Diller:** Uygulama Latin olmayan alfabeleri ve Latin harfleriyle yazılan 27 dili tanır. Çok kısa mesajlarda oyuncunun daha önce hangi dillerde yazdığına bakar. Dil yine de belli değilse mesaj olduğu gibi kalır.
- **Kalite:** Bilgisayarında çalışacak küçük bir modeldir. Büyük dillerde iyidir, küçüklerde kaba kalabilir. Argo en iyi İngilizce, Almanca, Lehçe, Portekizce, Rusça ve Türkçede çalışır.
- **Kullanmak güvenli mi?** Uygulama, oyunun yazdığı bir metin dosyasını okur ve normal bir pencere çizer. Oyunun belleğini okumaz, dosyalarını değiştirmez ve oyunun içine bir şey yerleştirmez.
  Valve tarafından yapılmadı ya da onaylanmadı, bu yüzden Valve'ın buna nasıl bakacağı konusunda kimse söz veremez.
- **İnternet:** Modeli ve dil algılayıcıyı bir kez indirmek ve günde bir kez yeni sürüm aramak için kullanılır. Sonuncusunu **Ayarlar > Gelişmiş** altında kapatabilirsin. İzin verirsen uygulama anlamadığı cümleleri de gönderir; aşağıya bak.

## Bir şey çalışmazsa

| Sorun | Şunu dene |
|---|---|
| "CS2'de sohbet günlüğünü açın" | Başlatma seçeneklerine `-condebug` ekle ve CS2'yi bir kez başlat |
| Oyunda mesaj görünmüyor | **Sohbet** sayfası her mesajı ve neden ekranda olmadığını gösterir. Varsayılan olarak yalnızca diğer dillerdeki mesajlar gösterilir; bunu **Overlay** sayfasında değiştir. Ayrıca pencereli tam ekran kullan |
| Test mesajı çalışıyor ama sohbet çalışmıyor | **Ayarlar > Gelişmiş** altında oyun klasörünü kontrol et |
| Bir kısayolda "Başka program kullanıyor" yazıyor | Üzerine tıkla ve başka tuşlara bas |
| OBS katmanı boş | Bu uygulamayı başlat ve bir sohbet mesajı bekle |
| Bazı mesajlar çevrilmiyor | **Sohbet** sayfasında yanlarındaki **Düzenle** bağlantısına tıkla ve bir çeviri ekle |
| Başka bir şey | **Ayarlar > Hakkında** altında **Bildir** düğmesine tıklayın. GitHub'da uygulama sürümü ve son hatalarla doldurulmuş bir form açılır; sohbet mesajı ve isim içermez |

## Çevirileri geliştirmek

Argo listeleri [`cs2trans/slang`](../cs2trans/slang) klasöründeki düz metin dosyalarıdır, her dil için bir tane. Oyuncuların İngilizce dışındaki dillerde nasıl konuştuğu da [`cs2trans/slang/said`](../cs2trans/slang/said) içindedir. Anadili konuşanların düzeltmeleri çok makbule geçer: bir issue ya da pull request aç.

Uygulama, anlamadığı cümleleri bir güncellemeye eklenmeleri için maçtan sonra kendisi gönderebilir. Önce sorar ve sen kabul edene kadar göndermez: **Ayarlar > Çevirileri geliştirme > Her maçtan sonra otomatik gönder**.
Mesaj, diller, uygulamanın kendi çevirisi ve sürümü gönderilir. Oyuncu adları ve seninle ilgili hiçbir şey gönderilmez; bağlantı, adres ya da uzun numara içeriyor gibi görünen mesajlar atlanır.

Bunları kendin de gönderebilirsin: **Ayarlar > Çevirileri geliştirme > Gönder**. Burada, GitHub'da doldurulmuş bir issue açılır. Ücretsiz bir
hesap gerekir ve gönderdiğin şey herkese açıktır, bu yüzden önce gözden geçir. Sen onaylayana kadar hiçbir şey gönderilmez.
Listelerin nasıl çalıştığı ve uygulamayı kendin nasıl çalıştırıp derleyeceğin [DEVELOPING.md](DEVELOPING.md) dosyasında anlatılıyor (İngilizce).

## Emeği geçenler ve lisanslar

- Bu uygulamanın kodu: [MIT](../LICENSE). Kendi projelerin dahil, kullanabilir, değiştirebilir ve paylaşabilirsin. Çeviri modelinin kendine ait, daha sıkı bir lisansı var:
- Çeviri modeli: Meta AI'dan [NLLB-200](https://github.com/facebookresearch/fairseq/tree/nllb), JustFrederik tarafından [dönüştürüldü](https://huggingface.co/JustFrederik/nllb-200-distilled-600M-ct2-int8).
  [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/): **yalnızca ticari olmayan kullanım için**.
- [CTranslate2](https://github.com/OpenNMT/CTranslate2), [SentencePiece](https://github.com/google/sentencepiece) ve [Lingua](https://github.com/pemistahl/lingua-py) ile yapıldı.
- Valve tarafından yapılmadı ve Valve ile bağlantısı yok. Counter-Strike, Valve Corporation'ın ticari markasıdır. Logo özgündür ve Valve'ın hiçbir görselini kullanmaz.
- [Gizlilik politikası](PRIVACY.md) · [Kod imzalama politikası](CODE_SIGNING.md) (İngilizce)
