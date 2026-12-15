QUAKEWISE
Intelligent Earthquake Damage Assessment and Response System  
Akıllı Deprem Hasar Değerlendirme ve Müdahale Sistemi
QUAKEWISE, deprem sonrası bina inceleme önceliklerini ve müdahale ekibi atamalarını karşılaştırmak için geliştirilmiş bir masaüstü simülasyon prototipidir. Hazır görüntü tahminleri, sentetik sensör verileri ve senaryo kayıtlarıyla çalışır. Operatör ekranında harita, yollar, ekipler ve olaylar izlenebilir. Vatandaş ekranında simülasyona ulaşan bina raporları sorgulanabilir.
Kurulum ve uygulamayı açma
Python 3.11 önerilir. Komutları deponun ana klasöründe çalıştırın.
```bash
git clone https://github.com/beyzanurmusul/QUICKEWISE.git
cd QUICKEWISE
python -m pip install PySide6
python -m src.app.main
```
Operatör ekranında bir senaryo ve atama politikası seçin. İlk deneme için S1 ve QUAKEWISE seçip Başlat düğmesine basabilir veya Adım ile olayları tek tek ilerletebilirsiniz. Koşu tamamlandığında performans göstergeleri Özet sekmesinde görünür. Uygulama kılavuzu
Testleri çalıştırma
PySide6 arayüz testleri, NetworkX ise en kısa yol sonuçlarını bağımsız olarak karşılaştıran test için kullanılır.
```bash
python -m pip install PySide6 networkx
python -m unittest tests.simulation.test_engine tests.app.test_controller tests.app.test_ui -v
```
18 simülasyon deneyini yeniden üretme
Deney çalıştırıcısı Python standart kütüphanesini kullanır. Altı senaryonun her birinde FCFS, Nearest Team ve QUAKEWISE politikalarını çalıştırır. Varsayılan gözlem süresi 180 dakika, bina başına saha hizmeti süresi 30 dakikadır.
```bash
python -m src.simulation.run_experiments --out simulation-output
```
Yeni özet `simulation-output/kpi_summary.csv` dosyasına, görev ve olay kayıtları `simulation-output/runs/` klasörüne yazılır. Simülasyon kuralları · Repodaki KPI sonuçları
Senaryo verileri
Girdi dosyaları repoda yer alır. Senaryo verisini doğrulamak veya 42 rastgelelik tohumuyla yeniden üretmek için aşağıdaki komutları kullanın. Üretici, `data/scenario/` altındaki senaryo dosyalarını yeniden yazar.
```bash
python src/scenario/validate_scenario.py
python src/scenario/generate_scenario.py
```
Görüntü sınıfları `data/sensor/image_predictions.csv` içindeki hazır tahminlerden okunur. Bağımsız görüntü modeli değerlendirmesi bekleniyor.
Veri sözleşmesi · Sensör entegrasyonu · Ekip çalışma kuralları
