<p align="center"><img src="logo.png" width="128" alt=""></p>
<h1 align="center">CS2 Chat Translator</h1>
<p align="center"><a href="../README.md">English</a> · <a href="README.de.md">Deutsch</a> · <a href="README.pl.md">Polski</a> · <a href="README.pt.md">Português</a> · <a href="README.ru.md">Русский</a> · <b>Türkçe</b></p>
<p align="center">Takımını ve rakiplerini anla. Counter-Strike 2 sohbetini oyunun üstündeki bir overlay'de gerçek zamanlı çevirir.<br>
Tamamen kendi bilgisayarında çalışır: Google yok, yapay zekâ servisi yok, hesap yok.</p>
<p align="center"><a href="https://github.com/tibrusjer/cs2-chat-translator/releases/latest"><b>Windows için indir</b></a></p>

![Rusça, Türkçe ve Lehçe sohbet mesajları, yanında katmandaki çevirileri](demo.gif)

![Metin sayfası](chat.png)

## Özellikler

- Oyun sohbetini 202 dilden herhangi birine **gerçek zamanlı çevirir**.
- **Senin dilini konuşur.** Uygulama İngilizce, Almanca, Lehçe, Brezilya Portekizcesi, Rusça ve Türkçedir.
- **Çevrimdışı çalışır.** Çeviri modeli işlemcinde çalışır. Sohbetin hiçbir çeviri servisine gönderilmez.
- 58 dilde **oyuncu argosunu bilir**, Latin harfleriyle yazılan Rusça dahil. Ayrıca bölgeleri, silahları ve "B'de 2 kişi, birinin canı az" gibi cümleleri de tanır.
- **Ağızları ve deyimleri anlar.** "Ka gjør du" (Norveççe), "ich ha kei Gäld" (İsviçre Almancası) ya da "вешаешь лапшу" (Rusça "yalan söylüyorsun") kelime kelime değil, anlamına göre çevrilir. Listelerde yaygın kelimeler var, her yöresel kelime yok.
  İngilizce, Almanca, Lehçe, Portekizce, Rusça ve Türkçede oyuncuların söylediği gibi çıkar.
- **Onların dilinde yanıtla.** Kendi dilinde yaz, çeviri kopyalanır ve sohbete yapıştırılmaya hazır olur. Sık kullandığın cümleler tek tuş uzağında.
- **Oyuncuları sustur**: ekranında ve yayınında, tek kısayolla.
- **Sesli sohbet de var (deneme).** Takım arkadaşlarının söyledikleri kendi bilgisayarında çevrilmiş metne dönüşür. Konuşma modelini sen seçersin; uygulama istersen Discord'u da dinler.
- **OBS eklentisi.** Yalnızca oyun penceresini yakalasan bile izleyicilerine çevrilmiş sohbeti gösterir. Yazı ve ses ayrı ayrı kapatılabilir ya da kendi katmanlarında gösterilebilir.
- **İstediğin yere koy**, ekranlarından herhangi birine.
- Oyunun üstünde hiçbir şey istemiyorsan **ikinci ekranın için bir sohbet penceresi**.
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
| Kurulum | Çalıştır ve bir klasör seç. Yönetici hakları gerekmez | İstediğin yere çıkar ve `CS2 Chat Translator.exe` dosyasını başlat |
| Çeviri modeli | Kurulum sırasında bir kez indirilir (800 MB) | Uygulamadaki düğmeyle bir kez indirilir (800 MB) |
| Ayarların yeri | `%LOCALAPPDATA%\CS2ChatTranslator` | Programın yanındaki `data` klasörü, modelle birlikte |
| Yeni sürümler | Uygulamanın içinden yüklenir | Uygulamanın içinden yüklenir (1.4'ten itibaren) |

İkisi de [sürümler sayfasında](https://github.com/tibrusjer/cs2-chat-translator/releases/latest).

> Program imzalı olmadığı için Windows bilinmeyen yayımcı uyarısı verebilir. Yukarıdaki sayfadan indirdiysen **Ek bilgi**'yi, ardından **Yine de çalıştır**'ı seç.

## Başlarken

1. **CS2 Chat Translator'ı başlat.** İlk seferinde tek bir sayfa her şeyi ayarlar: dilin, adın (Steam'den alınır), sohbet günlüğü, çeviri modeli ve overlay'in yeri.
2. **Sohbet günlüğünü aç.** O sayfada **Kopyala ve Steam'i aç** düğmesine tıkla ve `-condebug` ifadesini **Başlatma seçenekleri**'ne yapıştır. Ya da kendin yap: Steam'de Counter-Strike 2'ye sağ tıkla ve **Özellikler**'i seç. Oyun böylece konsolunu, sohbetle birlikte, uygulamanın okuduğu bir metin dosyasına yazar.
3. CS2'nin video ayarlarında **pencereli tam ekranı kullan**. Gerçek tam ekranın üstünde hiçbir şey gösterilemez.
4. Nasıl göründüğünü görmek için **Test mesajı göster** düğmesine tıkla ve oyna. Adımları **Ayarlar > Hakkında** altında yeniden bulabilirsin.

Pencereyi kapattığında uygulamanın saatin yanında çalışmaya devam etmesini istiyorsan **Ayarlar > Pencereyi kapatınca çalışmaya devam et** seçeneğini aç. Çıkmak için simgesine sağ tıkla. Bu, uygulamayı açana ya da Windows'u yeniden başlatana kadar CS2'yi bekleyen küçük yardımcıyı da durdurur. Bir ayar hakkında daha fazlasını okumak için ⓘ simgesinin üzerine gel.
Bir şey mi arıyorsun? Menünün üstündeki arama alanına yaz ya da Ctrl + F tuşlarına bas: her ayarı bulur ve seni oraya götürür.
Menünün üstündeki anahtar tüm uygulamayı açar veya kapatır, rengi de ne yaptığını gösterir: yeşil çeviriyor, mavi yalnızca veri topluyor, turuncu henüz hazır değil, kırmızı kapalı.
Overlay'i, sesli sohbeti ve **Yalnızca veri topla** seçeneğini hızlıca açıp kapatmak için saatin yanındaki simgeye sağ tıkla. Kendi mesajların da herkesinki gibi gösterilir. Göstermemek için **Ayarlar > Sohbet > Kendi mesajlarımı göster** ayarını kapat.

## Kullanım

### Kısayollar

| Varsayılan | İşlevi |
|---|---|
| Ctrl + Alt + F7 | Ekrandaki son mesajı yazanı susturur |
| Ctrl + Alt + F8 | Yanıt yazar |
| Ctrl + Alt + F9 | Overlay'i gösterir veya gizler |
| Ctrl + Alt + F10 | Overlay'i taşır |
| Ctrl + Alt + F11 | Sohbeti yayından gizle |

Değiştirmek için **Ayarlar > Kısayollar** bölümünü aç, kısayola tıkla ve yeni tuşlara bas. Backspace kapatır, Esc iptal eder.

### Overlay'i taşımak

Ctrl + Alt + F10'a bas ya da **Overlay** sayfasında **Taşı** düğmesine tıkla. Örnek mesajların olduğu kutuyu herhangi bir ekranda istediğin yere sürükle ve **Tamam** düğmesine tıkla.
Maç sırasında fare imlecinin çıkması için önce Esc ile CS2 menüsünü aç.

### Görünümü değiştirmek

**Overlay** sayfası her değişikliği hemen gösterir. Ayarlar dört kısa sayfadadır: **Konum**, **Görünüm**, **Mesajlar** ve **Renkler**.

![Canlı önizlemeli Overlay sayfası](overlay.png)

### İkinci ekranda sohbet

1. **Ayarlar > Sohbet** sayfasını aç ve **Sohbet kendi penceresinde** ayarını aç.
2. Pencereyi diğer ekranına sürükle ve istediğin boyuta getir. Bir dahaki sefere aynı yerde açılır.
3. Overlay'i artık istemiyorsan Ctrl + Alt + F9 tuşlarına bas.

Pencere tüm sohbeti ve söylenenleri gösterir, en yenisi üsttedir. Harfler overlay'deki kadar büyüktür: **Overlay** sayfasında **Görünüm** altında değiştirebilirsin.

### Uygulamanın dili

Uygulama, varsa Windows'un dilinde, yoksa İngilizce başlar. **Ayarlar > Uygulama dili** altında değiştirebilirsin.

Metinler [`cs2trans/ui`](../cs2trans/ui) klasöründedir: her dil için bir dosya, solda İngilizce metin. Anadili konuşanlar tarafından yazılmadılar, bu yüzden düzeltmeler çok makbule geçer:
bir issue ya da pull request aç. `{keys}` gibi süslü parantez içindeki sözcükleri olduğu gibi bırak.

### Çeviriyi düzeltmek

**Metin** sayfası, uygulamayı açtığından beri gelen son 200 mesajı gösterir. Bir çeviri yanlışsa yanındaki **Yanlış mı?** bağlantısına tıkla ve daha iyisini yaz. Uygulama artık seninkini kullanır.
Hepsi **Çevirilerim** altında listelenir, oradan silebilirsin de. Sohbetin kendisi kaydedilmez: uygulamayı kapatınca silinir.

Bir mesajın ne anlama geldiğini bilmiyorsan **Emin değilim** bağlantısına tıkla. Mesaj, **Ayarlar > Çevirileri geliştirme** altındaki daha sonra çevrilecekler listesinin başına geçer. Geri almak için yeniden tıkla.

Uygulama kısa bir mesajın dilini yanlış anladıysa:

1. **Ayarlar > Sohbet** sayfasını aç ve **Başka bir dille yeniden dene** ayarını aç.
2. **Metin** sayfasında mesajın yanındaki **Yeniden dene** bağlantısına tıkla ve doğru dili seç. Mesaj yeniden çevrilir.

Uygulama, kapatana kadar bu mesajın dilini hatırlar.

### Yanıtlamak

Ctrl + Alt + F8'e bas, kendi dilinde yaz ve Enter'a bas. Çeviri kopyalanır. Oyun sohbetini aç, Ctrl + V'ye ve Enter'a bas.
Son yabancı mesajın dili kullanılır; başka bir dil seçmek için Tab'a bas. Uygulama oyunda senin yerine asla bir şey yazmaz ya da göndermez.

Sık kullandığın cümleler için yanıt penceresini aç ve **F1** ile **F8** arasındaki tuşlara bas: cümle hemen çevrilip kopyalanır. Kendininkileri **Ayarlar > Hızlı yanıtlar** altında yazabilirsin.

### Susturmak

Yazan herkes **Metin** sayfasında, **Oyuncular** altındadır. Yazdıklarını gizlemek için oyuncuyu kapat.

### Nefret ve hakaretleri gizle

Çeviride, asıl metinde ve oyuncu adlarında bu kelimelerin yerine *** koyar. Sen açana kadar kapalıdır; senin için ve izleyicilerin için ayrı ayrı açılır:

- **Oyunda:** **Overlay** sayfasını, sonra **Mesajlar** bölümünü aç ve **Nefret ve hakaretleri gizle** yanında **Nefret sözleri** ya da **Nefret, hakaret, küfür** seç.
- **Yayında:** aynı seçim **Yayın** sayfasındadır.

Filtre, rakam veya yıldızla yazılanlar dahil birçok dildeki yaygın kelimeleri tanır, ama hiçbir filtre her şeyi yakalayamaz. **Metin** ve **Ses** sayfaları her şeyi göstermeye devam eder.

Vazgeçmeyen oyuncuları susturmak için **Overlay** sayfasında, **Mesajlar** altında **Otomatik sustur** yanında bir sayı seç. Bir maç için sayılır; **Metin** sayfasında **Oyuncular** altında geri alabilirsin.

### Sesli sohbet (deneme)

Uygulama, takım arkadaşlarının başka dillerde söylediklerini de gösterebilir. Sen açana kadar kapalıdır:

1. **Ses** sayfasını aç ve bir konuşma modeli seç. Çoğu kişi için en iyisi **Parakeet**, en çok Ruslarla karşılaşıyorsan **GigaAM**.
2. **İndir** düğmesine tıkla ve **Kullanımda** yazana kadar bekle.
3. **Sesli sohbeti çevir** seçeneğini aç.
4. Oyna. Başka bir dilde söylenenler, başında [VOICE] ile overlay'de ve **Ses** sayfasında görünür.

Oyun yavaşlayabilir: biri konuşurken işlemci çalışır ve modele göre 400 MB ile 2 GB arası bellek kullanılır. Bunu fark edersen yeniden kapat.
Uygulama bu yüzden büyümez: sen istemeden hiçbir şey indirilmez. Yalnızca CS2'nin sesini ve istersen Discord'u, senin bilgisayarında dinler ve hiçbir şey kaydetmez. Kimin konuştuğunu bilmez.

| Model | İndirme | 100'de yanlış kelime | Gecikme | Bellek | Bilmekte fayda var |
|---|---|---|---|---|---|
| Parakeet v3 | 694 MB | 10 | 0,3 sn | 1000 MB | Çoğu kişi için en iyisi. 25 Avrupa dili, Türkçe yok |
| Parakeet Ultra | 692 MB | 11 | 0,6 sn | 1050 MB | Rusçada daha iyi, Lehçe ve Almancada daha zayıf |
| GigaAM | 269 MB | 6 (Rusça) | 0,2 sn | 400 MB | Rusça için en iyisi. Yalnızca Rusça ve İngilizce |
| Whisper tiny | 126 MB | 70'ten fazla | 0,5 sn | 400 MB | Cümlelerin çoğu yanlış çıkar |
| Whisper base | 183 MB | 40 | 0,8 sn | 650 MB | 99 dil. Lehçe ve Türkçede zayıf |
| Whisper small | 397 MB | 24 | 3 sn | 1300 MB | 99 dil. Geç gelir ve işlemciyi çok yorar |
| Whisper turbo | 1059 MB | 9 | 4 sn | 2000 MB | En doğrusu ve Türkçe için en iyisi. Geç gelir ve işlemciyi en çok yorar |
| Omnilingual | 314 MB | 34 | 0,8 sn | 700 MB | 1600 dil. Her üç kelimeden biri yanlış |
| Vosk | 68–180 MB | 23–46 | 0,3 sn | 650 MB | 23 dil, aynı anda yalnızca biri. İşlemciyi az yorar |

Arkada oyun sesi varken okunan cümlelerle ölçüldü. Gerçek sesli sohbet daha zordur.
Birden fazla sürümü olan modellerde açılır liste vardır. **Kendi modelin** ile zaten sahip olduğun bir modeli kullanabilirsin: sherpa-onnx veya Vosk için bir modelin arşivden çıkarılmış dosyalarının olduğu klasörü seç.
Sesli sohbetin overlay'de kendi yeri ve görünümü olan ayrı bir kutusu olabilir: overlay sayfasını aç ve **Sesli sohbet kendi kutusunda** seçeneğini aç.

**Dilleri gizle:** **Ses** sayfasında **Gösterilmeyecek diller** yanındaki **Dilleri seç** düğmesine tıkla ve istediğin kadarını işaretle, örneğin kendi dilini. Bu dillerde söylenenler hiçbir yerde çevrilmez ve gösterilmez. Yazılı sohbet aynı kalır.

**Yanlış mı duyuldu?** **Ses** sayfasında satırın yanındaki **Yanlış duyuldu** bağlantısına tıkla ve gerçekte ne söylendiğini yaz. Satır yeniden çevrilir ve uygulama bundan sonra aynı kelimeleri düzeltir. Bu, bilgisayarında kalır.

**Discord:** CS2 açıkken bir Discord görüşmesini de çevirmek için **Ses** sayfasında **Discord'u da dinle** ayarını aç. Uygulama Discord'un çaldığı her şeyi, orada izlediğin yayını da duyar, ama seni duymaz. İkisinde birden konuşulduğunda işlemcinin işi artar.
Uygulama Discord'u ve Vesktop'u kendisi bulur. Başka bir şey kullanıyorsan onu aç ve anahtarın yanından seç.

### OBS ile yayın

1. OBS'yi kapat, **Yayın** sayfasını aç ve **OBS'ye ekle** düğmesine tıkla. OBS 28 veya daha yenisi gerekir.
2. OBS'yi başlat. Oyun veya pencere yakalama içeren her sahneye **CS2 Chat Translation** adlı bir katman eklenir.
3. Diğer kaynaklar gibi taşı, boyutlandır, gizle ya da sil. Kendin eklemek için: **Tools > Add CS2 chat translation to this scene**.

**İzleyicilerinin ne göreceğini seç.** **Yayın** sayfasında **Yayında göster** yanındaki **Yazılı sohbet** veya **Sesli sohbet** düğmesine tıklayarak kaldır ya da geri getir. Yayındayken de çalışır.

**Ekranda kötü bir şey mi var?** Ctrl + Alt + F11 tuşlarına bas ya da **Yayın** sayfasında **Sohbeti şimdi gizle** yanındaki **Gizle** düğmesine tıkla. Yeniden basana kadar her şey yayınından hemen kalkar.

**Yazıyı ve sesi ayır.** **Sesli sohbet kendi katmanında** ayarını aç. Birkaç saniye içinde OBS, sohbet katmanı olan her sahneye **CS2 Voice Translation** adlı ikinci bir katman ekler. Her birini OBS'de taşı, boyutlandır ya da gizle.
**Oyundakiyle aynı görünüm** kapalıyken her birinin kendi stili olur: **Ayarları düzenlenen** yanında **Yazılı sohbet** veya **Sesli sohbet** seç.

Eklentiyi önceki bir sürümle eklediysen OBS'yi kapat, bu uygulamayı başlat, sonra OBS'yi yeniden başlat.

Yayınına kendi stilini vermek için, örneğin dış çizgili ve arka plansız, **Oyundakiyle aynı görünüm** ayarını kapat.
Yayın yaparken uygulamayı açık tut. Tüm ekranı yakalıyorsan normal overlay zaten görünür ve eklentiye gerek yoktur.

### Güncellemek

Yeni bir sürüm çıkınca uygulama haber verir. Kendin bakmak için **Ayarlar** sayfasını aç ve **Güncellemeleri denetle** düğmesine tıkla.

## Bilmekte fayda var

- **Diller:** Uygulama, çeviri modelindeki 202 dilin hepsini tanır. En iyi yaygın dilleri tanır; nadir diller için birkaç kelime gerekir. Çok kısa mesajlarda oyuncunun daha önce hangi dillerde yazdığına bakar. Dil yine de belli değilse mesaj olduğu gibi kalır.
- **Kalite:** Bilgisayarında çalışacak küçük bir modeldir. Büyük dillerde iyidir, küçüklerde kaba kalabilir. Argo en iyi İngilizce, Almanca, Lehçe, Portekizce, Rusça ve Türkçede çalışır.
- **Kullanmak güvenli mi?** Uygulama, oyunun yazdığı bir metin dosyasını okur ve normal bir pencere çizer. Oyunun belleğini okumaz, dosyalarını değiştirmez ve oyunun içine bir şey yerleştirmez.
  Valve tarafından yapılmadı ya da onaylanmadı, bu yüzden Valve'ın buna nasıl bakacağı konusunda kimse söz veremez.
- **İnternet:** Modeli ve dil algılayıcıyı bir kez indirmek ve günde bir kez yeni sürüm aramak için kullanılır. Sonuncusunu **Ayarlar > Gelişmiş** altında kapatabilirsin. İzin verirsen uygulama anlamadığı cümleleri de gönderir; aşağıya bak.

## Bir şey çalışmazsa

| Sorun | Şunu dene |
|---|---|
| "CS2'de sohbet günlüğünü açın" | Başlatma seçeneklerine `-condebug` ekle ve CS2'yi bir kez başlat |
| Oyunda mesaj görünmüyor | **Metin** sayfası her mesajı ve neden ekranda olmadığını gösterir. Varsayılan olarak yalnızca diğer dillerdeki mesajlar gösterilir; bunu **Overlay** sayfasında değiştir. Ayrıca pencereli tam ekran kullan |
| Test mesajı çalışıyor ama sohbet çalışmıyor | **Ayarlar > Gelişmiş** altında oyun klasörünü kontrol et |
| Bir kısayolda "Başka program kullanıyor" yazıyor | Üzerine tıkla ve başka tuşlara bas |
| OBS katmanı boş | Bu uygulamayı başlat ve bir sohbet mesajı bekle |
| Bazı mesajlar çevrilmiyor | **Metin** sayfasında yanlarındaki **Çevir** bağlantısına tıkla ve bir çeviri ekle |
| Başka bir şey | **Ayarlar > Hakkında** altında **Bildir** düğmesine tıklayın. GitHub'da uygulama sürümü ve son hatalarla doldurulmuş bir form açılır; sohbet mesajı ve isim içermez |

## Çevirileri geliştirmek

Argo listeleri [`cs2trans/slang`](../cs2trans/slang) klasöründeki düz metin dosyalarıdır, her dil için bir tane. Oyuncuların İngilizce dışındaki dillerde nasıl konuştuğu da [`cs2trans/slang/said`](../cs2trans/slang/said) içindedir. Anadili konuşanların düzeltmeleri çok makbule geçer: bir issue ya da pull request aç.

Yeni ve düzeltilmiş argo, yeni sürüm gerekmeden günde bir kez sana ulaşır: uygulama GitHub'daki bu sayfadan küçük bir liste indirir. Bunu **Ayarlar > Çevirileri geliştirme > Her gün yeni argo indir** ile kapatabilirsin.

Uygulama, anlamadığı cümleleri bir güncellemeye eklenmeleri için oturumdan sonra kendisi gönderebilir. Önce sorar ve sen kabul edene kadar göndermez: **Ayarlar > Çevirileri geliştirme > Her oturumdan sonra otomatik gönder**.
Mesaj, diller, uygulamanın kendi çevirisi ve sürümü gönderilir. Oyuncu adları ve seninle ilgili hiçbir şey gönderilmez; bağlantı, adres ya da uzun numara içeriyor gibi görünen mesajlar atlanır.

Bunları kendin de gönderebilirsin: **Ayarlar > Çevirileri geliştirme > Gönder**. Burada, GitHub'da doldurulmuş bir issue açılır. Ücretsiz bir
hesap gerekir ve gönderdiğin şey herkese açıktır, bu yüzden önce gözden geçir. Sen onaylayana kadar hiçbir şey gönderilmez.
Listelerin nasıl çalıştığı ve uygulamayı kendin nasıl çalıştırıp derleyeceğin [DEVELOPING.md](DEVELOPING.md) dosyasında anlatılıyor (İngilizce).

**Kendi çeviri modelimizi eğitmeye yardım et (varsayılan olarak kapalı).** **Ayarlar > Çevirileri geliştirme > Modeli eğitmek için sohbeti ve ses dökümlerini gönder** açıkken uygulama oyun sohbetini ve ses dökümlerini toplar ve oturumdan sonra gönderir. Çeviri ve yerelleştirme için özel bir model eğitmekte kullanılır, başka hiçbir şey için kullanılmaz.
Uygulama önce bunu açıklar ve ancak sen kabul edince başlar. Oyuncu adı yok, Discord'dan hiçbir şey yok; bağlantı, adres ya da uzun sayı içeriyor gibi görünen mesajlar atlanır. Bunlar senin ve diğer oyuncuların yazıp söyledikleridir ve gönderildikten sonra çıkarılamaz.
Sayfanın en üstündeki **Ayarlar > Yalnızca veri topla** ile uygulama yalnızca bunu yapar: overlay yok, yayında hiçbir şey yok ve çeviri yok. Bir konuşma modeli indirdiysen sesli sohbet de yazıya dökülür.

## Emeği geçenler ve lisanslar

- Bu uygulamanın kodu: [MIT](../LICENSE). Kendi projelerin dahil, kullanabilir, değiştirebilir ve paylaşabilirsin. Çeviri modelinin kendine ait, daha sıkı bir lisansı var:
- Çeviri modeli: Meta AI'dan [NLLB-200](https://github.com/facebookresearch/fairseq/tree/nllb), JustFrederik tarafından [dönüştürüldü](https://huggingface.co/JustFrederik/nllb-200-distilled-600M-ct2-int8).
  [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/): **yalnızca ticari olmayan kullanım için**.
- Dilleri ayıran tablolar ve kısa günlük ifadeler şu kaynaklardan oluşturuldu: [FLORES-200 and NLLB-Seed](https://github.com/facebookresearch/flores) (Meta AI, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)), [Tatoeba](https://tatoeba.org) ([CC BY 2.0 FR](https://creativecommons.org/licenses/by/2.0/fr/)), [Wikipedia](https://www.wikipedia.org) ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)), [Steam Reviews](https://www.kaggle.com/datasets/kieranpoc/steam-reviews) (kieranpoc, [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)).
- [PySide6](https://doc.qt.io/qtforpython-6/) (Qt 6, LGPL 3.0), [CTranslate2](https://github.com/OpenNMT/CTranslate2), [SentencePiece](https://github.com/google/sentencepiece) ve [Lingua](https://github.com/pemistahl/lingua-py) ile yapıldı.
- Sesli sohbet, yalnızca sen seçersen indirilir: [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx), [Vosk](https://alphacephei.com/vosk/) (Apache 2.0), [Silero VAD](https://github.com/snakers4/silero-vad), [Whisper](https://github.com/openai/whisper) (OpenAI, MIT), [Parakeet](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3) (NVIDIA, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)), [Parakeet Ultra](https://huggingface.co/csukuangfj/sherpa-onnx-nemo-parakeet-tdt-0.6b-ultra-int8) (Moondream, CC BY 4.0), [GigaAM](https://github.com/salute-developers/GigaAM) (MIT), [Omnilingual ASR](https://github.com/facebookresearch/omnilingual-asr) (Meta, Apache 2.0).
- Valve tarafından yapılmadı ve Valve ile bağlantısı yok. Counter-Strike, Valve Corporation'ın ticari markasıdır. Logo özgündür ve Valve'ın hiçbir görselini kullanmaz.
- [Gizlilik politikası](PRIVACY.md) · [Kod imzalama politikası](CODE_SIGNING.md) (İngilizce)
