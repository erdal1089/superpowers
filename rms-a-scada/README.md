# RMS-A izometrik SCADA görselleri

Reliance SCADA'daki RMS-A genel görünüm ekranı için izometrik arka plan, durum sembolleri ve yerleşim listesi üretir.

## Üretmek

```bash
python rms-a-scada/build/build.py
```

Çıktılar `rms-a-scada/out/` altına yazılır:

| Dosya | Ne |
|---|---|
| `background.png`, `background@2x.png` | 1740×900 arka plan (yazı yok) |
| `symbols/<sembol>__<durum>.png` (+`@2x`) | Durum başına şeffaf sembol. `_y` ekli olanlar y yönündeki örnekler |
| `placement.csv` | `tag;symbol;files;x;y;w;h` — her ekipman örneği için konum (px, mimiğin sol üstüne göre) |
| `preview.html` | Arka plan + semboller yerinde; sembole tıklayınca durum değişir |

## Reliance'a yerleştirme

1. `background.png`'yi mimiğin (0,0) noktasına 1740×900 olarak koy.
2. `placement.csv`'deki her satır için bir resim nesnesi ekle: sol üst köşe `x,y`, boyut `w×h`.
3. `files` sütunundaki dosyaları tag değerine göre seç (open yeşil, transit sarı, closed kırmızı, fault mor, unknown gri; PSV ve basınç anahtarlarında open = normal, closed = alarm).

Semboller arka planla aynı açı ve ölçekte çizildi; aynı sembolün tüm durum dosyaları aynı boyutta, birbirinin yerine konduğunda kayma olmaz.

## Değiştirmek

- Ekipman yerleri ve hat sayıları: `build/layout.py` (`station(n_filters, n_meter_lines, n_reg_lines, n_heaters)`).
- Renkler: `build/style.py`. Sembol çizimleri: `build/symbols.py`, gri ekipmanlar: `build/statics.py`.
- Testler: `cd rms-a-scada && python -m pytest`.
