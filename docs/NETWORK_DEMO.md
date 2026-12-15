# Yerel ağ gösterim modu (operatör + vatandaş)

Amaç: Sunum günü operatör kendi bilgisayarında simülasyonu başlatır; ekip arkadaşları **aynı Wi-Fi ağında**
vatandaş uygulamasını açıp o simülasyonun vatandaş ekranını canlı izler.

Bu bir **yerel ağ gösterim modudur**, genel/internete açık bir portal değildir. Veriler sentetiktir; internete
açılırsa gerçek bina durumu sanılabileceği için bilerek yalnızca yerel ağ için tasarlanmıştır.

## Nasıl çalışır

- **Operatör uygulaması** (`QUAKEWISE-Operator.exe`): kullanıcı adı/şifre ister (`admin` / `1234`), simülasyonu
  yönetir. Üst kısımda vatandaşların gireceği adres görünür (örn. `192.168.1.20:8765`).
- **Vatandaş uygulaması** (`QUAKEWISE-Vatandas.exe`): giriş yoktur; açılınca operatörün adresi sorulur.
  Yalnızca vatandaş ekranını gösterir; operatörün başlattığı simülasyon ilerledikçe saniyede bir güncellenir.
- Operatör, yalnızca vatandaş ekranındaki bilgiyi (bina, adres, durum, görüntü değerlendirmesi, sensör, rapor
  zamanı) salt okunur JSON olarak yayınlar. Ekip, öncelik, doluluk/tahmini kişi, politika adı gibi operatör
  verisi **ağa çıkmaz**. Vatandaş tarafından veri gönderilemez ve simülasyon başlatılamaz (yalnızca GET).
- Giriş (admin/1234) gösterim amaçlı basit bir denetimdir; gerçek kimlik doğrulama sistemi değildir.
  İstenirse ortam değişkenleriyle değiştirilir: `QUAKEWISE_ADMIN_USER`, `QUAKEWISE_ADMIN_PASSWORD`.

## Sunumdan önce: .exe dosyalarını üretme (Windows, bir kez)

Depo kökünde VS Code PowerShell terminalinde:

```powershell
powershell -ExecutionPolicy Bypass -File tools\build_exe.ps1
```

Birkaç dakika sürer. Sonuç `dist\QUAKEWISE-Operator.exe` ve `dist\QUAKEWISE-Vatandas.exe` olur
(her biri yaklaşık 70-80 MB). `dist\` ve `build\` klasörleri Git'e eklenmez (`.gitignore`).
Vatandaş dosyasını ekip arkadaşlarına gönderin (WhatsApp/Drive/USB). İmzasız olduğu için Windows
SmartScreen "Bilinmeyen yayıncı" uyarısı verebilir: **Ek bilgi → Yine de çalıştır**.

## Sunum günü

1. Operatör ve arkadaşlar **aynı Wi-Fi ağına** bağlanır.
2. Operatör `QUAKEWISE-Operator.exe`'yi açar, `admin` / `1234` ile girer. İlk açılışta Windows Güvenlik Duvarı
   sorarsa **Özel ve Genel ağlara izin ver** deyin (aksi halde arkadaşlar bağlanamaz).
3. Operatör ekranının üstündeki adresi (örn. `192.168.1.20:8765`) arkadaşlarına söyler/yazar.
4. Arkadaşlar `QUAKEWISE-Vatandas.exe`'yi açar, adresi yazar, **Bağlan**'a basar. Üstte yeşil
   "Operatöre bağlı" görünür.
5. Operatör senaryoyu seçip **Başlat**'a basar; vatandaşlar simülasyon saatinin ilerlediğini ve satırların
   değiştiğini görür. Senaryo/politika değiştirilirse ya da sıfırlanırsa vatandaş ekranı da buna uyar.

## Okul Wi-Fi'si izin vermezse

Bazı okul/kurum ağları cihazların birbirini görmesini engeller ("istemci yalıtımı"). Belirtisi: adres doğru,
güvenlik duvarı izinli, ama vatandaş "bağlanılamıyor" der. Çözümler (önceden deneyin):

1. **Telefon hotspot'u:** Bir kişi telefonundan hotspot açar; operatör ve diğerleri ona bağlanır. Operatör
   ekranında görünen adres değişir, onu kullanın. (Telefon interneti gerekmez, yalnızca yerel bağlantı yeterli.)
2. **Operatörün bilgisayarından hotspot:** Windows → Ayarlar → Ağ ve internet → Mobil etkin nokta. Bu durumda
   operatör adresi genelde `192.168.137.1:8765` olur.
3. Operatör ekranında birden çok adres varsa sırayla deneyin (Wi-Fi adresi genelde `192.168.x.x` / `10.x.x.x`).

## Sorun giderme

| Belirti | Olası neden / çözüm |
|---|---|
| "Operatöre bağlanılamıyor" | Operatör uygulaması kapalı; farklı ağdasınız; adres yanlış; güvenlik duvarı engelliyor; okul ağı yalıtımı (yukarı bakın) |
| Operatörde "boş port bulunamadı" uyarısı | 8765-8774 portları dolu; diğer QUAKEWISE pencerelerini kapatın |
| Adres yerine "ağ adresi bulunamadı" | Operatör Wi-Fi'ye bağlı değil |
| Veri bir süre sonra donuyor | Bağlantı koptu; vatandaş ekranı son bilinen veriyi korur ve kırmızı uyarı gösterir, bağlantı gelince kendiliğinden devam eder |

## Geliştirici notu (geliştirme ortamında çalıştırma)

```powershell
& "C:\Users\yasin\AppData\Local\Programs\Python\Python311\python.exe" -m src.app.operator_main
& "C:\Users\yasin\AppData\Local\Programs\Python\Python311\python.exe" -m src.app.citizen_main --server 127.0.0.1:8765
```

Aynı bilgisayarda iki uygulamayı denemek için adres olarak `127.0.0.1:8765` kullanılır.
`python -m src.app.main` rol seçimi sorar (tek komutla demo için).

## Tez ile ilişkisi

Tez, vatandaş görünümünü genel bir portal olarak değil, yerel prototip içinde ayrı bir sorgu görünümü olarak
tanımlar. Bu mod aynı görünümü yalnızca gösterim için yerel ağda ayrı bir istemciye taşır; veri sentetiktir,
kimlik doğrulama gösterim amaçlıdır. Tezde "yerel ağ gösterim modu" olarak kısaca belirtilmesi önerilir.
