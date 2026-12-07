# RMS-A izometrik SCADA görselleri

Reliance SCADA'daki RMS-A genel görünüm ekranları için izometrik arka plan, durum sembolleri ve yerleşim listesi üretir. Her istasyon `stations/` altındaki bir TOML dosyasıyla tarif edilir; ekipmanlar ve borular otomatik yerleştirilir.

## Gereksinimler

- Python 3.11+ (ek paket yok; testler için `pytest` ve `Pillow`)
- Node.js ve Node `playwright` paketi (Chromium ile SVG → PNG dönüşümü ve sembol kutusu ölçümü için)

## Üretmek

```bash
python rms-a-scada/build/build.py rms-a-scada/stations/golbasi.toml
```

```bash
python rms-a-scada/build/build.py --hepsi
```

Biri hatalıysa diğerleri yine üretilir; sonda özet yazılır, çıkış kodu 1 olur.

| Çıktı | Ne |
|---|---|
| `out/<istasyon>/background.png` (+`@2x`) | 1740×900 arka plan (yazı yok) |
| `out/<istasyon>/placement.csv` | `tag;symbol;files;x;y;w;h;set` — her ekipman için konum ve kullanılacak sembol seti |
| `out/<istasyon>/placement_transmitters.csv` | İsteğe bağlı PT/TT durum resimleri için konumlar |
| `out/<istasyon>/preview.html` | Arka plan + semboller; sembole tıklayınca durum değişir |
| `out/semboller/<ölçek>/*.png` (+`@2x`) | Durum sembolleri; aynı ölçekteki istasyonlar paylaşır |

## İstasyon tanımı (TOML)

```toml
istasyon = "ESENYURT-2 RMS/A"
dosya_adi = "esenyurt-2"          # çıktı klasörü
# olcek = 8.5                     # 9.4 | 8.5 | 7.6 — verilmezse sığan en büyüğü seçilir
# orijin = [740, 100]             # yerleşimi sabitlemek için (Reliance'ta yerleştirilmiş ekranlar)

[giris]
vana = "201A"                     # pt = true, tt = true varsayılan

[[bolum]]                         # sıra = soldan sağa sıra
tip = "filter"                    # filter | usm_control | metering | heating_regulation | regulation
hat = 3                           # 1–4
# a_vanasi = true, pdt = true

[[bolum]]
tip = "usm_control"               # tek hat: 504A – USM – PT/TT – 504B (vanalar = false: vanasız USM)
bypass = { vana = "511" }         # bu bölümü atlayan bypass hattı (her bölümde kullanılabilir)

[[bolum]]
tip = "metering"
hat = 3
sayac = "turbin"                  # turbin | usm | rotary | orifis
a_vanasi = "aktuatorlu"           # aktuatorlu | manuel | yok
b_vanasi = "aktuatorlu"           # aktuatorlu | manuel
pay_check = true                  # ikinci PT/TT seti
akis_kontrol_vanasi = true        # FCV-50x
c_vanasi = false                  # 50xC

[[bolum]]
tip = "heating_regulation"
hat = 3
psv = "hat_basina"                # yok | hat_basina (608A/B/C)

[[ara_psv]]                       # iki bölüm arasındaki header'dan inen PSV
sonra = 2
tag = "PSV-608A"

[cikis]
vana = "211A"
psv = "608A"                      # emniyet kolunun ilk elemanı; "" = yok
basinc_anahtari = ["PAH 608", "PAHH 211A", "PAHH 211B"]

[isitma]                          # heating_regulation varsa zorunlu
kazan = 3                         # 1–4
pompa = 3                         # 1–3 (pompa < kazan ise kazanlar ortak toplayıcıya bağlanır)
pid_grubu = false                 # sıcak hatta PID grubu: OV-1 / PID-KV / OV-2 (2 oransal + 1 küresel vana)

[yakit]
slam_shut = ["761B-SS", "762B-SS"]  # [] = yok
sayac = true
vana = "710"                        # "" = yok
bypass = "700"                      # "" = yok
vana2 = ""                          # sayacın diğer yanındaki ikinci vana (ör. "710B")
# pt = true, tt = true              # yakıt hattı PT/TT
# sonra = 2                         # yakıtı 2. bölümden sonraki header'dan al (verilmezse çıkış header'ı)

[tag]                             # varsayılan tag → istasyon tag'i
"301B" = "310"
"bolum:2/504A" = "505A"           # yalnız 2. bölümdeki 504A

[[kaydir]]
hedef = "602R"                    # ekipman: yalnız üstünde durduğu hat boyunca (dx veya dy)
dx = 1.5
[[kaydir]]
hedef = "bolum:3/hat:2"           # bir hattın tamamı (dy)
dy = 1.0
[[kaydir]]
hedef = "bolum:2"                 # bölüm ve sonrası (dx) — araya boşluk açar
dx = 3.0
# hedef = "isitma" / "yakit"       # ön kaide blokları (dx, dy)
```

### Serbest ekipman listeleri ve tip değiştirme

Varsayılan düzen yetmediğinde (araya ekipman eklemek, sırayı değiştirmek) bir bölümün, çıkışın ya da yakıt hattının
ekipmanlarını sırayla yazın. Liste yazılan yerde aralıklar otomatik hesaplanır, bölüm gerekirse genişler.
`{i}` hat numarası yerine geçer.

```toml
[[bolum]]
tip = "heating_regulation"
hat = 3
ekipman = ["60{i}A:vana", "esanjor", "60{i}M:monitor", "60{i}R:regulator", "pt", "60{i}B:aktuatorlu_vana"]

[cikis]
ekipman = ["211A:aktuatorlu_vana", "FCV-211:akis_kontrol_vanasi", "pt", "tt"]   # emniyet kolu yine ayrı

[yakit]
ekipman = ["710B:vana", "sayac", "pt", "tt", "710:vana"]   # akış yönünde (slam-shut'lardan sonra), 700 bypass yine "bypass" ile

[tip]                     # tek bir ekipmanın tipini değiştir (son tag ile)
"601B" = "aktuatorlu_vana"
```

Ekipman tipleri: `vana`, `aktuatorlu_vana`, `regulator`, `monitor` (regülatör monitör), `slam_shut`, `psv`, `akis_kontrol_vanasi`, `oransal_vana`,
`uc_yollu_vana`, `turbinmetre`, `usm`, `rotary`, `orifis`, `sayac`, ve tag'siz yazılabilenler `pt`, `tt`, `pdt`, `esanjor`, `filtre`.
Tag'i yazılmayan `pt`/`tt`, kendinden önceki ekipmanın tag'ini alır (ör. `PT-601R`). `heating_regulation` listesinde bir `esanjor` olmalı.

Hatalı bir tanımda (bilinmeyen anahtar, aralık dışı değer, var olmayan `kaydir` hedefi, aynı tag'in iki ekipmanda olması, üst üste binen semboller) komut dosya adını ve yeri söyleyen Türkçe bir hata verir.

Hazır istasyonlar (`stations/`): Gölbaşı, Ambarlı, EÜAŞ-1, EÜAŞ-2, Esenyurt-2/3/4, Pendik Şehir 2, Pendik Sahil, Silivri, Tepeören 2. Eski ekranlarda isimsiz olan vanalara varsayılan tag'ler verildi; dosyalardaki yorumlar bunları gösteriyor.

## Reliance'a yerleştirme

1. `background.png`'yi mimiğin (0,0) noktasına 1740×900 olarak koy.
2. `placement.csv`'deki her satır için bir resim nesnesi ekle: sol üst köşe `x,y`, boyut `w×h`, dosyalar `out/semboller/<set>/` altında.
3. `files` sütunundaki dosyaları tag değerine göre seç: open yeşil, transit sarı, closed kırmızı, fault mor, unknown gri. PSV ve basınç anahtarlarında open = normal, closed = alarm. Kazanda `running_1`, `running_2`, `running_3` çalışma animasyonunun kareleridir (alev penceresi yanar, gövdeden ısı dalgaları yükselir): kazan çalışırken bu üç resmi sırayla gösterin (ör. 300 ms aralıkla); `open` alevsiz yeşil gövdedir (hazır / beklemede). Pompada da `running_1..3` aynı şekilde kullanılır (gövde önündeki çark kanatları döner); `open` hareketsiz yeşil pompadır.

## Geliştirme

- Testler: `cd rms-a-scada && python -m pytest`
- Bir sembolün çizimini değiştirdikten sonra kutuları yeniden ölç: `python rms-a-scada/build/measure_boxes.py`
- Yeni bölüm tipi: `build/modules/main.py` içine bir üretici ve `config.py` şemasına bir giriş.
