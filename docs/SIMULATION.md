# Simülasyon motoru

Tezdeki olay tabanlı simülasyonun (Bölüm 3.3, 3.8, 3.9 ve Algoritma 1) çekirdeğidir.
Buse'nin sensör, öncelik ve atama modüllerini (`src/sensor/`) kullanır; kendi
mantığını onlara kopyalamaz. Yalnızca standart kütüphane gerekir (Python 3.9+).

## Çalıştırma (kök dizinden)

```bash
python -m src.simulation.run_experiments            # 6 senaryo x 3 politika = 18 koşu
python -m unittest tests.simulation.test_engine -v  # testler (bir test için: pip install networkx)
```

Çıktılar `data/simulation/` altındadır:
`kpi_summary.csv` (18 satır) ve `runs/<senaryo>__<politika>_missions.csv` / `_events.csv`.
Ek seçenekler: `--horizon 180`, `--service-min 30`.

## Kurallar

| Konu | Kural |
|---|---|
| Saat | Dakika; deprem = 0. Gözlem süresi **180 dk** |
| Karar anı | Aynı dakikadaki **tüm** olaylar işlendikten sonra tek karar. Ekip müsait olunca da karar verilir |
| Bilgi | Karar yalnızca `time_min` anına kadar ulaşmış raporlarla verilir (`observed_min` kullanılmaz) |
| Görev | Fotoğraf veya sensör raporuyla önceliği > 0 olan her bina bir görevdir. Bir bina yalnızca bir kez atanır |
| Hizmet süresi | Varışta **30 dk** (varsayım). Bitince ekip o binada müsait olur, merkeze dönmez |
| Yol kapanması | Ekip üzerinde olduğu yolu bitirir. Kalan rotada kapalı yol varsa bir sonraki düğümde yeniden planlar |
| Rota yoksa | Ekip o düğümde bekler (görev iptal olmaz), yol açılınca devam eder |
| Yol açılması | Yoldaki ekiplerin rotası değiştirilmez; yalnızca bekleyen ekipler devam eder |
| Rastgelelik | Yok. Aynı girdi her zaman aynı sonucu verir |

KPI'lar `src/sensor/simulation_kpis.py` ile hesaplanır. `route_replanning_count`, başarılı
her yeniden rotalamayı (bekleyen ekibin devamı dahil) sayar.

## Güvenceler

Motor, her atamada rapor zamanını, rotadaki yolların o an açık olduğunu ve çifte atama
olmadığını kontrol eder; ihlalde `RuntimeError` verir. Testler ayrıca olay dosyasından
bağımsız olarak 18 koşunun tüm atamalarını yeniden doğrular ve yeniden planlama,
bekleme, ufuk kesmesi gibi durumları elle hesaplanmış küçük bir ağda sınar.

## Bilinen sınırlar

- Gerçek senaryo (S4) kapanışları hiçbir aktif rotayla kesişmez; yeniden planlama yalnızca
  küçük deneme ağında test edilmiştir.
- 30 dk hizmet süresiyle 5 ekip 180 dk'da en fazla ~25 binaya hizmet verebilir; sonuçlar bu
  varsayıma duyarlıdır (`--service-min` ile denenebilir).
- Veri tek bir sentetik şehir ve tek bir olay akışıdır; sonuçlar genelleme değil, yöntem
  karşılaştırmasının ilk çalıştırmasıdır.
- Tez metni olay zamanlayıcı için SimPy'dan söz eder; motor aynı dakikadaki olayları
  tek karar anında toplamak için `heapq` ile yazılmıştır. Metin buna göre düzeltilmeli
  (veya motor SimPy'a taşınmalı).
- FCFS sırası, Buse'nin belgesindeki gibi her binanın **ilk gelen raporunun** zamanına göredir
  (görev olabilmesi için gereken ilk kanıt zamanına göre değil).
