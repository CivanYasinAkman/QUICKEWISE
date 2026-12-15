# Masaüstü uygulaması

PySide6 ile yazılmış tek yerel uygulama; iki sekme aynı SQLite verisini okur (tez 3.10, 3.11).

## Kurulum ve çalıştırma (kök dizinden)

```bash
pip install PySide6          # testler için ayrıca: pip install networkx
python -m src.app.main       # veritabanı bellekte; kalıcı dosya için: --db quakewise.db
```

Testler:

```bash
python -m unittest tests.simulation.test_engine tests.app.test_controller tests.app.test_ui tests.app.test_network -v
```

## Operatör paneli

- Üst çubuk: senaryo (S1–S6), politika, hizmet süresi, hız; **Başlat/Duraklat**, **Adım** (sıradaki olaya atlar), **Sıfırla**.
- Harita: kurgusal koordinatlar; kapalı yollar kırmızı kesikli çizgi ve ✕ ile gösterilir; binalar öncelik rengiyle,
  rapor gelmemişler kesikli beyaz kutuyla; ekipler üçgenle (rota yoksa turuncu); fareyle bina bilgisi, tıklayınca tabloda seçim.
- **? Yardım** düğmesi: haritadaki tüm sembollerin (renk, şekil, çizgi) açıklaması, kısa kullanım kılavuzu ve uyarılar.
- Sekmeler: **Binalar** (tahmini kişi, öncelik, atanan ekip), **Ekipler**, **Olay günlüğü**, **Özet** (koşu bitince KPI'lar).

## Vatandaş sorgusu

Mahalle seçilir, isteğe bağlı bina numarası veya adı aranır. Yalnızca simülasyonda **ulaşmış** kayıtlar görünür:
görüntü sınıfı, sensör uyarısı, “ön değerlendirme” / “ek inceleme gerekli” ve rapor zamanı. Doluluk, ekip, öncelik
sayısı gösterilmez; fotoğraf, ihbar veya veri girişi yoktur. “Kayıt yok”, “belirgin hasar işareti yok”tan ayrı
gösterilir ve hiçbir yerde bina “güvenli” ilan edilmez.

## Yapı

| Dosya | Görev |
|---|---|
| `src/app/database.py` | SQLite şeması; statik veri ve koşuya bağlı tablolar |
| `src/app/controller.py` | Simülasyonu yürütür, SQLite'a yazar, arayüze sade veri verir (Qt'ye bağımlı değildir) |
| `src/app/main_window.py`, `map_view.py`, `citizen_view.py` | Arayüz |
| `src/app/labels.py` | Tüm Türkçe metinler |

Raporlar kaynak türüyle (`MODEL_PREDICTION`, `SYNTHETIC_SENSOR`, `SYNTHETIC_STRESS_TEST`) kaydedilir.
Yeni koşu önceki koşunun çalışma verisini siler.

## Bilinen sınırlar

- Görüntü sınıfları şimdilik `data/sensor/image_predictions.csv` dosyasındaki hazır tahminlerdir; model arayüze bağlı değildir
  (tez: önbellekteki tahmin rapor ulaşınca açılır).
- Ağır işler (model çıkarımı) eklendiğinde ayrı iş parçacığına alınmalıdır; şu an simülasyon hafiftir.
- Harita kurgusal koordinat kullanır; gerçek bir konumu temsil etmez.

## Yerel ağ gösterim modu

Operatör uygulaması (`python -m src.app.operator_main`, giriş: `admin` / `1234`) vatandaş ekranındaki bilgiyi
yerel ağda salt okunur olarak yayınlar; vatandaş uygulaması (`python -m src.app.citizen_main`) operatörün
adresine bağlanıp yalnızca o ekranı gösterir. İki ayrı `.exe` üretimi, güvenlik duvarı ve okul ağı sorunları için
bkz. [NETWORK_DEMO.md](NETWORK_DEMO.md). Testler: `tests/app/test_network.py`.
