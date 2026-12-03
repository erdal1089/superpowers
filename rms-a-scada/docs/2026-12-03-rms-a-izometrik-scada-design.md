# RMS-A izometrik SCADA ekranı — tasarım dokümanı

Tarih: 2026-12-03 · Hedef sistem: Reliance SCADA · Durum: onay bekliyor

## 1. Amaç ve neden

Doğalgaz RMS-A istasyonunun Reliance SCADA genel görünüm ekranı yenileniyor. Mevcut ekran düz 2D bir P&ID kopyası. Yeni ekran:

- operatörün **her gün** kullanacağı ana ekran olacak,
- rakip firmaların ekranlarına karşı **modern** görünecek (müşteriye satış ve teklif aşamasında fark yaratacak).

Seçilen tarz **"B · İzometrik 3D, sade renk"**: koyu zemin, çelik tonlarında izometrik ekipmanlar, renk yalnızca ekipman durumunu gösterir.

## 2. Hedefler, hedef olmayanlar, istenmeyenler

**Hedefler**
- İstasyonun tüm proses ekipmanlarının (aşağıdaki liste) eski ekrandaki P&ID sırasına uygun, özenle çizilmiş izometrik bir **arka plan** görseli.
- Durumu tag'e göre değişen her ekipman için, arka planla aynı açı, ölçek ve ışıkta çizilmiş, **durum başına ayrı şeffaf PNG**.
- Reliance'a yerleştirme için **yerleşim listesi** (tag, dosya, X, Y, genişlik, yükseklik).
- Aynı betikle başka istasyonlar için (hat sayısı değişik) yeniden üretilebilir olmak.

**Hedef olmayanlar**
- Değer kutuları, kutu içi yazılar, ekipman isimleri, tag etiketleri, bağlantı çizgileri: **kullanıcı Reliance'ta kendisi ekler.** Arka planda hiçbir yazı olmaz.
- Reliance projesine tag bağlama, script, animasyon (ileride ayrıca konuşulabilir).
- Üst menü, alarm paneli, sekme çubuğu gibi ekran çerçevesi.

**İstenmeyenler (teknik olarak çalışsa bile başarısızlık sayılır)**
- Durum PNG'si arka planın üstüne konduğunda kayma, dikiş, ışık ya da açı farkı görünmesi.
- P&ID'ye aykırı ekipman sırası veya uydurma ekipman.
- Ekipman içinde metin, rakam, birim, marka/logo.
- Fotoğraf-gerçekçi olmaya çalışıp okunabilirliği kaybetmek; renkli olmayan her şey çelik/gri kalmalı ki durum rengi göze çarpsın.

## 3. Kısıtlar

- Reliance durumu **tag değerine göre resim seçerek** gösterir; CSS/script ile renk değiştirme yok. Her durum ayrı dosya, durum dosyaları birebir aynı boyut ve çapada.
- Renkler kullanıcının mevcut standardı (eski `scada-assets/scripts/sym25d.py`):
  - yeşil `#2F9E44` açık / çalışıyor / normal
  - sarı `#FAB005` ara durum
  - kırmızı `#E03131` kapalı / duruyor (PSV'de: anormal)
  - mor `#7048E8` arıza / alarm — küçük mor "!" rozeti ile
  - gri `#ADB5BD` ekipman var ama sinyal yok
  - aktüatör, diyafram, pilot gövdesi durumdan bağımsız sabit mavi `#3B5BDB`
- Dosya adı kuralı eski paketle aynı: `<sembol>__<durum>.png`, durumlar `open, transit, closed, fault, unknown` (ekipmanın kullandığı alt küme).
- Mimik alanı: **1740×900 piksel** (solda menü, altta alarm banner'ı; bunlar mimiğin dışında).
- Sıfır harici servis: Python betiği + Chromium (Playwright) ile SVG→PNG.

## 4. Yaklaşımlar

| Yol | Özet | Artı | Eksi |
|---|---|---|---|
| **1. Kodla izometrik çizim (SVG→PNG) — SEÇİLDİ** | Tek Python betiği aynı izometrik projeksiyonla arka planı ve tüm sembolleri çizer, PNG'ye çevirir, yerleşim listesini yazar. | Birebir hizalama garanti; yer/hat değişikliği birkaç sayı; eski paketin akışına uyar; tekrar üretilebilir. | Görünüm özenli illüstrasyon düzeyinde, fotoğraf-gerçekçi değil. |
| 2. Blender ile 3D model + render | Gerçek modeller, sabit kamera, her durum ayrı render. | En gerçekçi. | Birkaç kat iş; her değişiklik yeniden render; kullanıcının da Blender'a ihtiyacı. |
| 3. Karışık | Büyük ekipman Blender, semboller SVG. | — | İki tarz yan yana göze batar. |

Kullanıcı 1. yolu seçti. Sonuç beğenilmezse aynı yerleşim planı 2. yola taşınabilir.

## 5. Proses topolojisi (eski ekran + kullanıcının işaretlemeleri + adres listesi)

Akış soldan sağa; izometrik sahnede istasyon ana kaide (shelter) üstünde, ısıtma ve yakıt hattı ön tarafta ikinci bir kaide üstünde. Giriş (201A, giriş PT/TT) ve çıkış (211A, çıkış PT/TT, PSV/basınç anahtarı kolu) shelter dışında, beton boru mesnetleri üstünde (2026-12-03 revizyonu).

1. **Giriş**: 201A aktüatörlü küresel vana; giriş PT ve TT.
2. **Filtreler**: 3 paralel kartuşlu filtre 301/302/303; her biri giriş (A) ve çıkış (B) kollu küresel vana; her filtrede PDT.
3. **Kontrol ölçümü**: USM, giriş/çıkış küresel vanaları **504A/504B**, USM üzerinde PT ve TT; **511** küresel vana USM bypass'ı.
4. **Ölçüm hatları ×3**: 50xA ve 50xB aktüatörlü vana, türbinmetre, hat PT ve TT.
5. **Isıtma + regülasyon hatları ×3**: 60xA ve 60xB kollu küresel vana; arada dikey **eşanjör** (sıcak su gidiş kırmızı hat, dönüş mavi hat), ardından pilotlu regülatör 60xR; regülatör çıkışında PT.
6. **Çıkış**: 211A aktüatörlü vana; çıkış PT ve TT; ayrı bir emniyet kolu üzerinde sırasıyla **PSV 608A** (ilk), basınç anahtarları **PAH 608, PAHH 211A, PAHH 211B**.
7. **Isıtma devresi**: 3 kazan (brülör + fan), kazan çıkışı → sirkülasyon pompası (salyangoz gövdeli, sıcak hatta) → sıcak hat → eşanjörler → soğuk hat → kazanlar.
8. **Yakıt hattı** (çıkış tarafından alınır, kazanlara doğru akar): 2 paralel kol **761B-SS ve 762B-SS** (ek regülatör sembolü yok) → yakıt sayacı (durum renkli) → yakıt PT ve TT → **710** vana → kazanlar; **700** sayaç ve 710'u bypass eder.

Boru hattında hat sayıları (filtre 3, ölçüm 3, regülasyon 3, kazan 3, pompa 3) betikte tek yerde parametre olur.

## 6. Ekipmanlar ve durumları

| Sembol | Ekipmanlar | Durumlar ve tag mantığı |
|---|---|---|
| `valve_actuated` | 201A, 211A, 501A/B–503A/B | open (yalnız ZSO), closed (yalnız ZSC), transit (ikisi de yok), fault (ikisi birden veya timeout), unknown |
| `valve_manual` | 301A/B–303A/B, 504A/B, 511, 601A/B–603A/B, 700, 710 | aynı |
| `regulator` | 601R–603R | open (Closed yok), closed (Closed var), unknown |
| `slam_shut` | 761B-SS, 762B-SS | open, closed, unknown |
| `psv` | 608A | open = **normal, yeşil**; closed dosyası = **anormal (Safety Valve Open), kırmızı**; unknown |
| `heater` | Kazan 1–3 | open (Running), closed (duruyor), fault (Fail), unknown |
| `pump` | Pompa 1–3 | open (Running), closed (duruyor), fault (Fail / frekans konv. fail / timeout), unknown |
| `turbine_meter` | 3 ölçüm hattı | open (normal), fault (FC haberleşme / HW fail), unknown |
| `usm` | USM | open, fault, unknown |
| `fuel_meter` | Yakıt sayacı | open, fault, unknown (Fuel line counter / corrector comm fail) |
| `pressure_switch` | PAH 608, PAHH 211A, PAHH 211B | open (normal, yeşil), closed (alarm, kırmızı), unknown — güvenlik ekipmanı olduğu için PSV ile aynı mantık |
| Sabit gri (arka plana gömülü, ayrı dosya yok) | Filtreler 301–303, tüm PT/TT/PDT transmitterler, eşanjörler, borular, kaideler, mesnetler (kazan fanı kazan sembolünün içinde, hep gri) | — |

Notlar:
- **Filtre** tek halde gri; DP Hi göstergesini (bar) kullanıcı ekler.
- **Transmitterler** sade gri; form referansı kullanıcının gönderdiği tipte bir basınç transmitteri: yuvarlak, vidalı kapaklı ekran başlığı (ekranı koyu cam, boş), yan kablo girişi, silindirik boyun, altta altıgen proses bağlantısı. Marka/yazı yok. TT: aynı başlık + thermowell; PDT: başlık + iki bağlantılı manifold bloğu.
- Arıza durumunda mor "!" rozeti sembolün sağ üst köşesinde; çizim o köşeyi boş bırakır.

## 7. Çıktılar

```
rms-a-scada/
  docs/                         bu doküman
  build/                        betikler (projeksiyon, çizim, PNG, yerleşim)
  out/
    background.png              1740×900 arka plan (1x) + background@2x.png
    symbols/<sembol>__<durum>.png   (1x ve @2x)
    placement.csv               tag; sembol; durum dosyaları; x; y; w; h
    preview.html                arka plan + tüm sembollerin yerinde, durum değiştirilebilir önizleme
```

- Her sembol örneği (ör. 301A) yerleşim listesinde kendi satırıdır; aynı tipteki örnekler aynı dosyaları paylaşır (izometrik açı her yerde aynı olduğu için).
- Arka planda durum sembollerinin olduğu yerlerde **nötr çelik** halleri çizilir; PNG üstüne geldiğinde tamamen örter, kaldırılırsa delik görünmez.
- Arka planda değer kutuları ve etiketler için transmitterlerin yanında ve kaide kenarlarında boş zemin bırakılır.

## 8. Yapanın kararına kalanlar

- Kaide düzeni, ekipman aralıkları, boru güzergâhları (P&ID sırası korunarak).
- Işık yönü (sol üst), gölge ve degrade detayları — B taslağındaki görünüm temel.
- PNG ölçek ve kırpma payları; çapa noktası sembolün sol üst köşesi.
- Önizleme sayfasının biçimi.

## 9. Kullanıcının kararları ve yapanın varsayımları

Kullanıcının kararları: mimik 1740×900; basınç anahtarları normalde yeşil, alarmda kırmızı; PSV normalde yeşil, anormalde kırmızı; filtre ve transmitterler gri; arka planda yazı yok.

Kullanıcının ek kararları:
- Tag numaraları ve ekipman adları **çizimde hiç yer almaz**; yalnızca `placement.csv`'de ekipmanı tanımlamak için kullanılır.
- Doğru tag numaraları **eski ekrandakilerdir** (504A/B, 761B-SS/762B-SS, PAH 608), adres listesindeki farklı numaralar değil.
- Kazan sıcaklıkları eski ekranda eşanjörlerin üstündeki göstergelerdir: her eşanjörün sıcak su girişine bir TT çizilir; kazanların üstüne ayrıca TT çizilmez.

Yapanın varsayımları (kullanıcı düzeltebilir):
- Durum çizilen sembolde renk, ekipmanın gövdesine verilir (vana gövdesi/küresi, pompa gövdesi, kazan gövdesi); borular ve kaideler hep çelik.
- Animasyon kareleri (dönen türbin, pompa) bu işin kapsamında değil.
