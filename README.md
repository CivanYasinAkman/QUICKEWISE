# QUAKEWISE

**Intelligent Earthquake Damage Assessment and Response System**  
Akıllı Deprem Hasar Değerlendirme ve Müdahale Sistemi

QUAKEWISE, deprem sonrası bina inceleme önceliklerini ve müdahale ekibi atamalarını karşılaştırmak için geliştirilmiş bir masaüstü simülasyon prototipidir. Hazır görüntü tahminleri, sentetik sensör verileri ve senaryo kayıtlarıyla çalışır. Operatör ekranında harita, yollar, ekipler ve olaylar izlenebilir. Vatandaş ekranında simülasyona ulaşan bina raporları sorgulanabilir.

## Kurulum ve uygulamayı açma

Python 3.11 önerilir.

```bash
git clone https://github.com/beyzanurmusul/QUICKEWISE.git
cd QUICKEWISE
python -m pip install PySide6
python -m src.app.main
```

İlk deneme için operatör ekranında **S1** senaryosunu ve **QUAKEWISE** politikasını seçin. **Başlat** ile koşuyu başlatabilir veya **Adım** ile olayları tek tek ilerletebilirsiniz. Koşu bittiğinde performans göstergeleri **Özet** sekmesinde görünür.

[Uygulama kılavuzu](docs/APP.md)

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

Görüntü sınıfları `data/sensor/image_predictions.csv` içindeki hazır tahminlerden okunur. Görüntü modeli, ayrı tutulan 100 fotoğrafta değerlendirildi. Doğruluk %35,
macro-F1 0,318 ve ağır hasar veya çökme sınıfında yakalama oranı %42,5 olarak
ölçüldü. Testi başka bir bilgisayarda yeniden çalıştırmak için orijinal
fotoğraflara erişim gerekiyor.

[Görüntü modeli değerlendirmesi ve yeniden çalıştırma adımları](results/image/REPRODUCIBILITY.md)

[Veri sözleşmesi](docs/DATA_CONTRACT.md) · [Sensör entegrasyonu](BUSE_INTEGRATION.md) · [Ekip çalışma kuralları](CONTRIBUTING.md)
