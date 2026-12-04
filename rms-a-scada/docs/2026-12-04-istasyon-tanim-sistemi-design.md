# İstasyon tanım sistemi — tasarım dokümanı

Tarih: 2026-12-04 · Önceki iş: `2026-12-03-rms-a-izometrik-scada-design.md` (Gölbaşı RMS-A izometrik çizimi) · Durum: onay bekliyor

## 1. Amaç ve neden

Kullanıcı 12 RMS-A istasyonunun Reliance ekranını, ileride de yenilerini, aynı izometrik B tarzında çizecek. İstasyonların ekipman sayısı, bölüm sırası, opsiyonel ekipmanları ve tag numaraları farklı. Her istasyonu elle yeniden kodlamak yerine:

- her istasyon **bir TOML tanım dosyası** ile tarif edilir,
- sistem ekipmanları ve boruları **otomatik yerleştirir**,
- kullanıcı gerektiğinde tek ekipmanı veya hattı **`kaydir` (dx/dy)** ile oynatır, opsiyonları açıp kapatır,
- çıktı bugünkü gibi: arka plan PNG, durum sembolleri, `placement.csv`, `placement_transmitters.csv`, `preview.html`.

## 2. Hedefler, hedef olmayanlar, istenmeyenler

**Hedefler**
- Gönderilen 12 istasyon ekranındaki tüm varyasyonları bir tanım dosyasıyla çizebilmek (bkz. §6).
- Bölüm sırasının tanım dosyasında serbestçe verilebilmesi.
- Mevcut Gölbaşı çiziminin bu sistemle **birebir** yeniden üretilmesi (ilk kabul testi).
- Hatalı tanımda (bilinmeyen anahtar, geçersiz değer, sığmayan yerleşim, çakışan semboller) Türkçe ve yerini söyleyen hata mesajı.

**Hedef olmayanlar**
- Görsel/sürükle-bırak editör, Excel'den içe aktarma.
- Etiket/değer kutusu çizimi (kullanıcı Reliance'ta yapar; arka planda yazı yok kuralı sürer).
- Reliance proje dosyasına otomatik aktarım.

**İstenmeyenler**
- Kaydırılan bir ekipmanın borudan kopması, borunun ekipmanın içinden geçmesi.
- Bölüm sırası değişince bağlantıların (ana hat, sıcak/soğuk su, yakıt) birbirinin veya sembollerin üstünden geçmesi.
- Çakışma kontrolünün son yerleşimden önce çalışıp sonradan oluşan çakışmaları kaçırması.
- Gölbaşı yeniden üretiminde mevcut çıktıdan sapma.

## 3. Kısıtlar

- Mevcut kurallar aynen geçerli: 1740×900 mimik, beş durum rengi ve dosya adlandırması, rozet, yazısız arka plan, durum dosyaları birebir aynı boyut/çapa.
- Sıfır harici paket: Python 3.11+ standart kütüphanesi (`tomllib`), çizim/PNG akışı mevcut (Node Playwright ile render).
- Semboller bir ölçekte çizilir; ölçek değişirse sembol PNG'leri de değişir (bkz. §7.5).

## 4. Yaklaşımlar

| Yaklaşım | Artı | Eksi | Karar |
|---|---|---|---|
| **Otomatik yerleşim + kaydır** | 12 istasyon hızlı ve tutarlı; yeni istasyon = yeni TOML | İstasyona özel serbest çizim sınırlı | **Seçildi** (kullanıcı) |
| Serbest yerleşim (her ekipman koordinatla) | Tam esneklik | Her istasyon bir çizim işi; boru bağlantıları elle | Hayır |
| Format: **TOML** | Okunaklı, Python'da yerleşik | — | **Seçildi** (kullanıcı) |
| Format: JSON / Excel | — | JSON elle düzenlemesi zor; Excel iç içe yapıyı taşımaz | Hayır |

## 5. Mimari

```
stations/<istasyon>.toml ──► config.py (oku + doğrula) ──► Station tanımı
                                                               │
build/modules/  (bölüm kütüphanesi)                            ▼
  filter, usm_control, metering,            engine.py: 1) bölümleri yerleştir (dünya koord.)
  heating_regulation, regulation,                      2) kaydir uygula (hat/ekipman)
  inlet, exit, heating, fuel                           3) bağlantıları çiz (ana hat, su, yakıt)
                                                       4) ölçek seç + ortala
                                                       5) çakışma/alan kontrolü
                                                               │
scene.py / sprites.py / render.py (mevcut) ◄───────────────────┘
        └─► out/<istasyon>/{background.png, placement*.csv, preview.html}
            out/semboller/<ölçek>/*.png
```

### 5.1 Bölüm arayüzü

Her bölüm tipi bir Python sınıfı/fonksiyonu; girdisi TOML'daki ayarları, çıktısı dünya koordinatında:

- `instances`, `statics`, `pipes` (bugünkü veri yapıları),
- `width` (x yönünde kapladığı alan),
- **portlar**: `gas_in` ve `gas_out` header'ları (x konumu, y aralığı), varsa `hot_in` / `cold_out` (su yükseltici x konumu), `fuel_tap` (yakıt alma noktası).

Bölüm kendi hatlarını kendi içinde çizer; diğer bölümleri bilmez. Bağlantıları motor kurar.

### 5.2 Tanım dosyası şeması

```toml
istasyon = "ESENYURT-2 RMS/A"
dosya_adi = "esenyurt-2"          # çıktı klasörü

[giris]                           # 201A + PT/TT, shelter dışında
vana = "201A"
pt = true
tt = true

[[bolum]]                         # sıra = soldan sağa sıra
tip = "filter"                    # filter | usm_control | metering | heating_regulation | regulation
hat = 3
a_vanasi = true                   # 30xA vanaları
pdt = true

[[bolum]]
tip = "heating_regulation"
hat = 3
psv = "hat_basina"                # "yok" | "hat_basina" (608A/B/C) ; tek PSV için [cikis] veya [[ara_psv]]
a_vanasi = false

[[bolum]]
tip = "metering"
hat = 3
sayac = "turbin"                  # turbin | usm | rotary
pay_check = true                  # ikinci PT/TT seti
akis_kontrol_vanasi = true        # hat başına akış kontrol vanası (%)
c_vanasi = false                  # 50xC vanaları
bypass = { vana = "511" }         # bu bölümü atlayan bypass (bkz. §5.4)

[[ara_psv]]                       # bölümler arası header'a bağlı tek PSV
sonra = 2                         # 2. bölümden sonraki header
tag = "608A"

[cikis]
vana = "211A"
psv = "608A"                      # emniyet kolunda ilk eleman; "" = yok
basinc_anahtari = ["PAH 608", "PAHH 211A", "PAHH 211B"]

[isitma]                          # heating_regulation varsa zorunlu
kazan = 3
pompa = 3
pid_uc_yollu = false

[yakit]
slam_shut = ["761B-SS", "762B-SS"]  # [] = yok
sayac = true
vana = "710"                        # "" = yok
bypass = "700"                      # "" = yok

[tag]                             # varsayılan tag → istasyonun tag'i
"301B" = "310"
"601R" = "510R"

[[kaydir]]
hedef = "602R"                    # ekipman tag'i (son hali, [tag] sonrası)
dx = 1.5                          # dünya birimi; hat boyunca
[[kaydir]]
hedef = "bolum:3/hat:2"           # bir hattın tamamı
dy = 1.0
```

- Varsayılan tag'ler bölüm tipinden ve hat numarasından gelir (filtre 30xA/B, ölçüm 50xA/B/C, regülasyon 60xA/B/R, USM 504A/B, bypass 511, giriş 201A, çıkış 211A …). `[tag]` tablosu bunları istasyona göre değiştirir; listede olmayan bir tag'e yazmak hata verir.
- Bilinmeyen anahtar, yanlış tip, aralık dışı sayı (hat 1–4, kazan 1–4, pompa 1–3) veya `[isitma]` olmadan `heating_regulation` → dosya adı + anahtar yolu ile hata.

### 5.3 `kaydir` kuralları (kullanıcı maddesi 1)

`kaydir` motorun 2. adımında, **borular çizilmeden önce** uygulanır; bu yüzden borular, transmitterler ve portlar kaymış konuma göre üretilir.

- **Ekipman kaydırma** (`hedef = tag`): yalnızca ekipmanın üstünde durduğu boru ekseni boyunca uygulanır (x yönündeki hatta `dx`, y yönündeki hatta `dy`). Eksene dik bileşen verilirse hata: "602R yalnızca hat boyunca kayabilir; hattı kaydırmak için `bolum:3/hat:2` kullanın." Böylece ekipman borudan kopmaz.
- **Hat kaydırma** (`hedef = "bolum:N/hat:K"`): hattın tüm ekipmanı, transmitterleri ve borusu birlikte kayar; header'lar yeni aralığı kapsayacak şekilde uzar/kısalır.
- **Bölüm kaydırma** (`hedef = "bolum:N"`): bölüm ve ondan sonraki bölümler x'te `dx` kadar kayar (araya boşluk açmak için); bağlantılar yeniden çizilir.
- Ön kaide blokları için `hedef = "isitma"` / `"yakit"` (dx/dy).
- **Çakışma ve alan kontrolü** her zaman en son, ölçek seçimi ve ortalamadan sonra, PNG koordinatları üzerinde çalışır (bugünkü `layout.check` mantığı); kaydırmadan doğan çakışmayı da yakalar.

### 5.4 Özel hatlar ve opsiyonlar (kullanıcı maddesi 2)

- **Bypass (511 vb.)**: atladığı bölümün içinde `bypass = { vana = "511" }` olarak tanımlanır. Motor, o bölümün `gas_in` ve `gas_out` header'larını en dış hattın bir hat aralığı ötesinden (`y_max + 4`) geçen bir boruyla bağlar, vanayı ortasına koyar. Gölbaşı'nda USM bölümünde, EÜAŞ-2'de tek sayaçlı bölümde kullanılır.
- **USM kontrol bölümü** (`usm_control`): tek hat; 504A – USM – PT/TT – 504B. Bypass opsiyonel.
- **50xC vanası**: `metering` içinde `c_vanasi = true` → her hatta B vanasından sonra.
- **Akış kontrol vanası**: `metering` içinde → hat başına yeni sembol `flow_control_valve` (5 durum).
- **PAY/CHECK**: `metering` içinde → hat başına ikinci PT/TT seti (transmitter sayısı ve `placement_transmitters.csv` buna göre).
- **PSV**: üç yer — `heating_regulation` / `regulation` içinde `psv = "hat_basina"` (her hatta regülatörden sonra küçük kol), `[[ara_psv]]` (iki bölüm arası header'dan inen kol), `[cikis] psv` (emniyet kolunun ilk elemanı, bugünkü gibi).
- **PID grubu** (2026-12-04 revizyonu): `[isitma] pid_grubu = true` → sıcak hatta üç paralel kol: oransal vana `OV-1` (yeni sembol `proportional_valve`, 5 durum), küresel vana `PID-KV`, oransal vana `OV-2`.
- **Orifismetre**: `metering` içinde `sayac = "orifis"` → yeni sembol `orifice_meter`. Ölçüm vanası tipleri `a_vanasi` / `b_vanasi` = `aktuatorlu` | `manuel` (A için `yok` da).
- **Basınç anahtarı sayısı/isimleri**: `[cikis] basinc_anahtari` listesi (2 veya 3 eleman).
- **Slam-shut**: `[yakit] slam_shut` listesi (0 veya 2; tek eleman da kabul, tek kol çizilir).

### 5.5 Otomatik bağlantı kuralları (kullanıcı maddesi 3)

Dünya düzeni sabit: ana kaide (gaz hatları, y = hat satırları), arkasında boşluk yok; önünde 4 birimlik **boru koridoru**, onun önünde ön kaide (ısıtma solda, yakıt sağda). Kurallar bölüm sırasından bağımsızdır:

1. **Ana gaz hattı**: giriş, ilk bölümün `gas_in` header'ına istasyonun orta satırından (`y_mid`) bağlanır. Ardışık iki bölümde A'nın `gas_out` header'ı B'nin `gas_in` header'ına `y_mid` hizasında düz bir boruyla bağlanır; hat sayıları farklıysa header'lar kendi aralıklarını kapsar, bağlantı yine `y_mid`'dedir. Son bölümün `gas_out` header'ı çıkışa bağlanır. Header'lar arası mesafe en az bir vana aralığıdır (sembol kutuları çakışmasın).
2. **Sıcak/soğuk su**: her `heating_regulation` bölümü eşanjörlerinin yanında iki yükseltici verir (`hot_in`, `cold_out`, düşük z'de, gaz borularının altında). Yükselticiler +y yönünde boru koridoruna iner; koridorda sıcak hat bir satırda, soğuk hat diğer satırda x boyunca ısıtma bloğuna gider. Böylece regülasyon bölümü ister başta ister ortada olsun, su hatları gaz hatlarını yalnızca altından ve dik keser, hiçbir sembolün kutusuna girmez. Pompalar sıcak hatta (kazan çıkışı → pompa → sıcak koridor), soğuk hat kazan girişlerine döner (mevcut çizimdeki gibi).
3. **Yakıt**: çıkış bloğunun header'ından (son bölümün `gas_out`'u) koridora iner, ön kaidede sağdan sola akar: slam-shut kolları → sayaç → PT/TT → 710 → kazan brülörleri; 700 sayaç+710'u bypass eder. Isıtma bloğu solda, yakıt bloğu sağda yer alır; ön kaide genişliği ikisini kapsar.
4. **Emniyet kolu** (PSV + basınç anahtarları): çıkış borusundan arkaya (−y) doğru, shelter dışında.
5. Bir bağlantı bir sembol kutusundan geçecekse motor önce koridor satırını/header'ı kaydırmayı dener; olmuyorsa hangi bağlantının hangi sembole çarptığını söyleyen hata verir.

### 5.6 Ölçek ve ortalama

- Motor sahnenin dünya sınırlarını bulur, **sabit bir ölçek kümesinden** (ör. 9.4, 8.5, 7.6 px/birim) 1740×900'e sığan en büyüğünü seçer ve sahneyi ortalar. Kullanıcı TOML'da `olcek = 8.5` ile zorlayabilir.
- Sembol PNG'leri ölçeğe bağlı olduğundan her ölçek için ayrı sembol seti üretilir: `out/semboller/<ölçek>/`. Aynı ölçeği kullanan istasyonlar seti paylaşır; `placement.csv` hangi seti kullandığını sütun olarak yazar.

### 5.7 Çıktılar ve komutlar

- `python rms-a-scada/build/build.py stations/<istasyon>.toml` — tek istasyon.
- `python rms-a-scada/build/build.py --hepsi` — `stations/` altındaki tümü; biri hata verirse diğerleri yine üretilir, sonda özet.
- `out/<dosya_adi>/background.png` (+@2x), `placement.csv`, `placement_transmitters.csv`, `preview.html`; `out/semboller/<ölçek>/…`.

## 6. 12 istasyon kapsam tablosu (gönderilen ekranlardan)

| Varyasyon | Nasıl tanımlanır |
|---|---|
| Sıra: filtre → USM → ölçüm → regülasyon (Gölbaşı, Esenyurt 4, Tepeören 2, EÜAŞ 1) | `[[bolum]]` sırası |
| Sıra: filtre → regülasyon → ölçüm (Esenyurt 2/3, Pendik Şehir 2, Pendik Sahil, EÜAŞ Doğa) | `[[bolum]]` sırası |
| USM yok (Ambarlı, Tepeören 1, Silivri) | `usm_control` bölümü eklenmez |
| Tek sayaçlı ara bölüm + 511 (EÜAŞ 2) | `metering` hat=1, `bypass` |
| PAY/CHECK + akış kontrol vanası (Esenyurt 2/3, Pendik) | `metering` opsiyonları |
| 50xC vanaları, hat başına PSV 608A/B/C (EÜAŞ 1) | `c_vanasi`, `psv = "hat_basina"` |
| Ara header PSV-608A (Esenyurt 2/3, Pendik, EÜAŞ Doğa, Tepeören 1) | `[[ara_psv]]` |
| PID üç yollu grup (EÜAŞ 1/2) | `[isitma] pid_uc_yollu` |
| 2–4 kazan, 2–3 pompa | `[isitma]` |
| Slam-shut yok (Esenyurt 2/3, Pendik) | `[yakit] slam_shut = []` |
| 2 basınç anahtarı, farklı isimler (Silivri PAHH 600A/B) | `[cikis] basinc_anahtari` |
| Farklı tag serileri (Silivri 210/310/510…) | `[tag]` |
| Filtre A vanaları isimsiz/yok | `a_vanasi` |

## 7. Uygulayıcıya kalanlar

- Bölüm içi ölçüler ve aralıklar (Gölbaşı değerleri temel).
- Yeni semboller (`flow_control_valve`, `three_way_valve`, `rotary` sayaç) — mevcut sembollerin üslubunda.
- Ölçek kümesinin kesin değerleri, ortalama payları.
- Hata mesajlarının tam metni (Türkçe, yerini söyleyerek).

## 8. Kabul

1. Gölbaşı TOML'u ile üretilen `placement.csv` ve `placement_transmitters.csv` mevcut çıktıyla birebir aynı; `background.png`'de 60/255'ten büyük renk farkı olan piksel sayısı ≤ 200 (aynı-derinlikte çizim sırası farkından doğan kenar pikselleri için pay; görsel olarak aynı).
2. Esenyurt-2, Silivri ve EÜAŞ-1 TOML'ları hatasız üretilir, çakışma yok, önizlemede P&ID sırası eski ekranlarla aynı.
3. `kaydir` ile kaydırılan bir ekipman/hat sonrası testler: boru ekipmanın merkezinden geçer, çakışma kontrolü kaymış konumu görür.
