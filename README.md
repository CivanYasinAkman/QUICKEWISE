# QUAKEWISE

**Intelligent Earthquake Damage Assessment and Response System**  
Akıllı Deprem Hasar Değerlendirme ve Müdahale Sistemi

QUAKEWISE, deprem sonrası bina inceleme önceliklerini ve müdahale ekibi atamalarını karşılaştırmak için geliştirilmiş bir masaüstü simülasyon prototipidir. Hazır görüntü tahminleri, sentetik sensör verileri ve senaryo kayıtlarıyla çalışır. Operatör ekranında harita, yollar, ekipler ve olaylar izlenebilir. Vatandaş ekranında simülasyona ulaşan bina raporları sorgulanabilir.

Projenin adı **QUAKEWISE**, GitHub deposunun adı **QUICKEWISE**.

## Kurulum ve uygulamayı açma

Python 3.11 önerilir.

```bash
git clone https://github.com/beyzanurmusul/QUICKEWISE.git
cd QUICKEWISE
python -m pip install PySide6
python -m src.app.main
```

Uygulama açıldığında rol seçimi görünür. Operatör rolü için varsayılan demo girişi `admin` / `1234`.

İlk deneme için operatör ekranında **S1** senaryosunu ve **QUAKEWISE** politikasını seçin. **Başlat** ile koşuyu başlatabilir veya **Adım** ile olayları tek tek ilerletebilirsiniz. Koşu bittiğinde performans göstergeleri **Özet** sekmesinde görünür.

[Uygulama kılavuzu](docs/APP.md)

## Yerel ağ gösterim modu

Demo için iki bilgisayarı aynı yerel ağa bağlayın ve komutları depo klasöründen çalıştırın. Operatör panelinde aynı bilgisayarda kullanılabilen bir vatandaş önizlemesi de bulunur. Demo sırasında iki cihazda da VPN’i kapatın. Operatör panelinde birden fazla adres görünüyorsa iki cihazın bağlı olduğu Wi-Fi veya mobil erişim noktasına ait IP adresini portuyla birlikte kullanın. Örneğin Wi-Fi için `192.168.1.20:8765`, telefonun erişim noktası için `172.20.10.2:8765` görünebilir.

- **Operatör:** `python -m src.app.operator_main` komutuyla uygulamayı açın ve `admin` / `1234` ile giriş yapın. Operatör simülasyonu yönetir. Ağ paylaşımı başladığında panelde vatandaşın kullanacağı IP adresi ve port görünür (ör. `192.168.1.20:8765`). Paylaşım, vatandaş ekranındaki bilgileri salt okunur olarak sunar.
- **Vatandaş:** `python -m src.app.citizen_main` komutuyla uygulamayı açın ve operatör ekranındaki adresi girin. Vatandaş, operatörün simülasyonu ilerledikçe güncellenen vatandaş ekranını izler.

Windows’ta `QUAKEWISE-Operator.exe` ve `QUAKEWISE-Vatandas.exe` dosyalarını üretmek için gösterim kılavuzundaki adımları izleyin. [Yerel ağ gösterim kılavuzu](docs/NETWORK_DEMO.md)

## Testleri çalıştırma

Aşağıdaki komutları deponun ana klasöründe çalıştırın. PySide6 arayüz testleri, NetworkX ise en kısa yol sonuçlarını bağımsız olarak karşılaştıran test için kullanılır.

```bash
python -m pip install PySide6 networkx
python -m unittest tests.simulation.test_engine tests.app.test_controller tests.app.test_ui tests.app.test_network -v
```

## 18 simülasyon deneyini yeniden üretme

Deney çalıştırıcısı, altı senaryonun her birinde FCFS, Nearest Team ve QUAKEWISE politikalarını çalıştırır. Varsayılan gözlem süresi 180 dakika, bina başına saha hizmeti süresi 30 dakikadır.

```bash
python -m src.simulation.run_experiments --out simulation-output
```

KPI özeti `simulation-output/kpi_summary.csv` dosyasına, görev ve olay kayıtları `simulation-output/runs/` klasörüne yazılır.

[Simülasyon kuralları](docs/SIMULATION.md) · [Repodaki KPI sonuçları](data/simulation/kpi_summary.csv)

## Senaryo verileri

Girdi dosyaları repoda yer alır. Senaryoyu doğrulamak için ilk komutu kullanın. İkinci komut, `data/scenario/` altındaki dosyaları 42 rastgelelik tohumuyla yeniden üretir ve mevcut senaryo dosyalarının üzerine yazar.

```bash
python src/scenario/validate_scenario.py
python src/scenario/generate_scenario.py
```

## Görüntü modeli ve veri seti

Simülasyon, hazır görüntü tahminlerini `data/sensor/image_predictions.csv` dosyasından okur. İnce ayarlı ResNet18 modeli ayrı tutulan 100 etiketli görüntüde **%35 doğruluk**, **0,318 makro F1** ve **%42,5 ağır hasar veya çökme sınıfı duyarlılığı** elde etti.

Modelin %35 doğruluğu, dört sınıf arasında eşit olasılıkla tahminin beklenen %25 doğruluğunun üzerinde ve her görüntüye en sık sınıfı atamanın %40 doğruluğunun altında kaldı. Bu testte ağır hasar veya çökme sınıfında 100 görüntünün 40’ı yer alıyordu. Model çıktıları görünür hasar için düşük güvenilirlikte bir ön değerlendirme olarak yorumlanmalıdır.

`dataset-v1` yayın açıklamasında, StEER Haiti FAST-3269 kaynaklı 500 etiketli eğitim/değerlendirme görüntüsü ve 5 Cayes demo görüntüsü listelenir. [GitHub yayını](https://github.com/beyzanurmusul/QUICKEWISE/releases/tag/dataset-v1) · [Kaynak veri seti ve DOI](https://doi.org/10.17603/ds2-6ptj-4c37)

100 görüntülük final testi ekip içinde özgün fotoğraflarla yeniden çalıştırılmıştır. Değerlendirme raporu gerekli dosya yollarını ve çalıştırma komutunu verir. Final test fotoğraflarının tamamı için doğrulanmış bir indirme adresi henüz belgelenmemiştir. [Final test raporu ve yeniden çalıştırma adımları](results/image/REPRODUCIBILITY.md)

[Veri sözleşmesi](docs/DATA_CONTRACT.md) · [Sensör entegrasyonu](BUSE_INTEGRATION.md) · [Ekip çalışma kuralları](CONTRIBUTING.md)
