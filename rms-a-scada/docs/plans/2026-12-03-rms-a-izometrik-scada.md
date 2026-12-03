# RMS-A izometrik SCADA görselleri — uygulama planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Tek komutla RMS-A istasyonunun 1740×900 izometrik arka planını, durum başına şeffaf sembol PNG'lerini, `placement.csv` yerleşim listesini ve bir önizleme sayfasını üreten Python betiği.

**Architecture:** Saf Python, SVG'yi metin olarak üretir. Tek bir izometrik projeksiyon modülü dünya koordinatını (x, y, z) ekran pikseline çevirir; arka plan ve tüm semboller bu projeksiyonla çizilir, bu yüzden üst üste oturur. İstasyon topolojisi veri olarak tek dosyada tutulur; sahne, sembol ve PNG üretimi bu veriyi okur. SVG→PNG dönüşümü önceden kurulu Chromium (Playwright) ile yapılır.

**Tech Stack:** Python 3.11+, pytest, Playwright (kurulu, `require`/`import` ile; tekrar kurma), Pillow (PNG testleri için).

**Spec:** `rms-a-scada/docs/2026-12-03-rms-a-izometrik-scada-design.md`

## Global Constraints

- Mimik alanı **1740×900** px; `background.png` tam bu boyutta, `@2x` tam iki katı (3480×1800).
- Durum renkleri birebir: open `#2F9E44`, transit `#FAB005`, closed `#E03131`, fault `#7048E8`, unknown `#ADB5BD`; aktüatör/diyafram/pilot sabit `#3B5BDB`.
- Fault durumunda mor "!" rozeti sembolün sağ üst köşesinde; diğer durumlarda rozet yok.
- Dosya adı: `<sembol>__<durum>.png` (y eksenindeki örnekler `<sembol>_y__<durum>.png`), `@2x` eki ile 2x kopya.
- **Arka planda ve sembollerde hiç `<text>` yok**: tag, isim, rakam, birim, marka, logo yok.
- Tag numaraları eski ekrandaki gibi: 201A, 211A, 301A/B–303A/B, 504A/B, 511, 501A/B–503A/B, 601A/B–603A/B, 601R–603R, 608A, PAH 608, PAHH 211A, PAHH 211B, 700, 710, 761B-SS, 762B-SS, Kazan-1..3, Pompa-1..3. Yalnızca `placement.csv`'de kullanılır.
- Filtreler, PT/TT/PDT transmitterler, eşanjörler, kazan fanları, yakıt sayacı gövdesi: sabit gri/çelik, arka plana gömülü, ayrı dosya yok.
- Transmitter formu: yuvarlak vidalı kapaklı başlık (ön ekran koyu, boş), yan kablo girişi, silindirik boyun, altta altıgen bağlantı; TT'de thermowell, PDT'de iki bağlantılı manifold.
- Zemin ve stil B taslağıyla aynı: koyu zemin `#1b2129`, kaide üst `#38414b`, çelik degradeler, ışık sol üstten.
- Harici servis, internet, yeni paket yok.

## Review Focus

1. **Durum değiştirince kayma** — aynı sembolün tüm durum PNG'leri aynı piksel boyutunda ve aynı çapada olmalı; Reliance'ta resim değişince hiçbir çizgi oynamamalı. (Task 3 testi)
2. **Sembol, arka plandaki nötr halini tamamen örtmeli** — PNG konunca altta eski çizginin kenarı görünmemeli. Her durumun opak alanı nötr halin opak alanını kapsamalı. (Task 6 testi)
3. **Kesirli koordinat** — yerleşim listesindeki x, y, w, h tam sayı olmalı; 2x dosya tam iki katı olmalı, yoksa Reliance yarım piksel bulanıklaştırır. (Task 5 ve 6 testleri)
4. **Semboller birbirinin üstüne binmesin ve mimik dışına taşmasın** — her sembol kutusu 0..1740 × 0..900 içinde ve başka bir sembol kutusuyla kesişmiyor. (Task 5 testi)
5. **Fault rozeti kırpılmasın** — rozet sembolün viewBox'ı içinde tam görünmeli. (Task 3 testi)

---

## Dosya yapısı

```
rms-a-scada/
  build/
    iso.py           projeksiyon ve sahne sabitleri
    style.py         renkler, degradeler (<defs>), durum listesi
    prims.py         ortak SVG çizim parçaları (kutu, boru, silindir, flanş, rozet)
    symbols.py       durumlu semboller: SYMBOLS kaydı + draw(sym, state, axis)
    statics.py       gri ekipmanlar: filtre, PT, TT, PDT, eşanjör, fan, yakıt sayacı
    layout.py        istasyon topolojisi: kaideler, borular, örnekler (Instance)
    scene.py         arka plan SVG'si (derinlik sıralı)
    sprites.py       sembol kutuları, durum SVG'leri, placement satırları
    render.py        SVG→PNG (Chromium), 1x ve 2x
    preview.py       preview.html
    build.py         tek komut: python rms-a-scada/build/build.py
  tests/             pytest testleri (her modül için bir dosya)
  out/               üretilen dosyalar (git'e girmez, .gitignore)
```

---

### Task 1: Projeksiyon ve stil temeli

**Files:**
- Create: `rms-a-scada/build/iso.py`, `rms-a-scada/build/style.py`, `rms-a-scada/tests/test_iso.py`, `rms-a-scada/tests/conftest.py` (build klasörünü `sys.path`'e ekler), `rms-a-scada/.gitignore` (`out/`)

**Interfaces:**
- Produces:
  - `iso.W = 1740`, `iso.H = 900`, `iso.S: float` (birim başına piksel), `iso.OX`, `iso.OY`
  - `iso.P(x: float, y: float, z: float = 0.0) -> tuple[float, float]` — `X = OX + (x - y)*0.866*S`, `Y = OY + (x + y)*0.5*S - z*S`
  - `iso.axis_dir(axis: str) -> tuple[float, float]` — `'x'` → `(0.866, 0.5)`, `'y'` → `(-0.866, 0.5)`
  - `style.STATES = ("open", "transit", "closed", "fault", "unknown")`
  - `style.COLOR: dict[str, str]` (Global Constraints değerleri), `style.ACTUATOR = "#3B5BDB"`, `style.STEEL: dict[str, str]`, `style.BG`
  - `style.defs() -> str` — tüm degradelerin `<defs>…</defs>` bloğu; id'ler `g-steel-v`, `g-steel-h`, `g-state-<durum>` (her durum için gövde degradesi)

- [ ] **Step 1: Write the failing test** — `test_iso.py`:
  - `test_origin_axes`: `P(1,0)[0] > P(0,0)[0]` ve `P(0,1)[0] < P(0,0)[0]`; `P(0,0,1)[1] == P(0,0)[1] - S`
  - `test_scene_fits`: layout'un sınır kutusu henüz yok; bunun yerine `P(-6,0)`, `P(98,4)`, `P(-2,64)`, `P(98,64)` ve `P(-2,4,14)` noktalarının hepsi `0 <= X <= 1740`, `0 <= Y <= 900` (sahnenin dünya sınırları; Task 4 bu sınırların içinde kalır)
  - `test_state_colors`: `COLOR == {"open":"#2F9E44","transit":"#FAB005","closed":"#E03131","fault":"#7048E8","unknown":"#ADB5BD"}`
  - `test_defs_ids`: `defs()` içinde `g-state-open` … `g-state-unknown` ve `g-steel-v` id'leri var
- [ ] **Step 2: Run** `cd rms-a-scada && python -m pytest tests/test_iso.py -v` — Expected: FAIL (modül yok)
- [ ] **Step 3: Implement** `iso.py` ve `style.py`. `S`, `OX`, `OY`'yi `test_scene_fits` geçecek ve sahne alanı dengeli dolacak şekilde seç (başlangıç önerisi `S=9.6`, `OX=720`, `OY=150`; gerekirse ayarla). Durum degradesi: üstte rengin %45 beyaza karışımı, ortada renk, altta %35 siyaha karışımı.
- [ ] **Step 4: Run** aynı komut — Expected: PASS
- [ ] **Step 5: Commit** `git add rms-a-scada && git commit -m "rms-a: isometric projection and style base"`

### Task 2: Ortak çizim parçaları ve gri ekipmanlar

**Files:**
- Create: `rms-a-scada/build/prims.py`, `rms-a-scada/build/statics.py`, `rms-a-scada/tests/test_statics.py`

**Interfaces:**
- Consumes: `iso.P`, `iso.axis_dir`, `style.STEEL`, `style.defs`
- Produces (hepsi SVG parça metni `str` döner, mutlak ekran koordinatında):
  - `prims.box(x0,y0,x1,y1,z0,z1, top, left, right) -> str`
  - `prims.pipe(points: list[tuple[float,float,float]], width_px: float, kind: str = "gas") -> str` — `kind` ∈ `gas` (çelik), `hot` (kırmızımsı çelik `#8a4a4a` tonlu), `cold` (mavimsi `#4a6a8a` tonlu), `fuel`
  - `prims.vcyl(x,y,z0,h,r, fill_id: str) -> str` (dikey silindir, bombeli kapak), `prims.hcyl(a: float, b: float, fixed: float, z: float, r: float, axis: str, fill_id: str) -> str`
  - `prims.flange(x,y,z, axis) -> str`, `prims.badge(cx: float, cy: float) -> str` (mor daire + beyaz "!" **yol olarak**, metin değil)
  - `statics.filter_(x,y) -> str`, `statics.pt(x,y,z) -> str`, `statics.tt(x,y,z) -> str`, `statics.pdt(x,y,z) -> str`, `statics.exchanger(x,y) -> str`, `statics.fan(x,y,axis) -> str`, `statics.fuel_meter(x,y,axis) -> str`, `statics.skid(x0,y0,x1,y1) -> str`

- [ ] **Step 1: Write the failing test** — `test_statics.py`:
  - `test_no_text`: her `statics.*` ve `prims.badge` çıktısında `"<text"` geçmez
  - `test_wellformed`: her çıktı `<svg xmlns="http://www.w3.org/2000/svg">` + `defs()` ile sarılınca `xml.dom.minidom.parseString` hatasız
  - `test_transmitter_parts`: `pt()` çıktısında en az bir `<circle` veya `<ellipse` (yuvarlak başlık kapağı) ve bir altıgen `<polygon` (6 köşe) var; `tt()` `pt()`'den uzun (thermowell); `pdt()` iki ayrı bağlantı parçası içerir (çıktıda `data-part="port"` iki kez)
  - `test_gray_only`: `statics` çıktılarında `style.COLOR`'daki open/transit/closed/fault renkleri ve `g-state-` id'leri geçmez
- [ ] **Step 2: Run** `python -m pytest tests/test_statics.py -v` — Expected: FAIL
- [ ] **Step 3: Implement** `prims.py` ve `statics.py`. Boru: üç katmanlı çizgi (koyu geniş, orta %68, parlak %18 yukarı kaydırılmış) — B taslağındaki gibi. Transmitter başlığı eksene dik yuvarlak kapak + gövde; ölçüleri dünya biriminde (başlık çapı ≈ 1.1, toplam yükseklik ≈ 2.6).
- [ ] **Step 4: Run** — Expected: PASS
- [ ] **Step 5: Commit** `git commit -am "rms-a: drawing primitives and gray equipment"` (yeni dosyaları `git add` ile ekleyerek)

### Task 3: Durumlu semboller

**Files:**
- Create: `rms-a-scada/build/symbols.py`, `rms-a-scada/tests/test_symbols.py`

**Interfaces:**
- Consumes: `prims.*`, `style.*`, `iso.axis_dir`
- Produces:
  - `symbols.SYMBOLS: dict[str, tuple[str, ...]]` — sembol → izinli durumlar:
    `valve_actuated`, `valve_manual`: 5 durum · `regulator`, `slam_shut`, `psv`, `pressure_switch`: `("open","closed","unknown")` · `heater`, `pump`: `("open","closed","fault","unknown")` · `turbine_meter`, `usm`: `("open","fault","unknown")`
  - `symbols.draw(sym: str, state: str | None, axis: str = "x") -> str` — **yerel** koordinatta (sembolün çapa noktası yerel (0,0) = ekipmanın boru eksenindeki merkezi) SVG parçası. `state=None` → nötr çelik hal (arka plan için).
  - `symbols.local_box(sym: str, axis: str) -> tuple[int, int, int, int]` — (sol, üst, genişlik, yükseklik), tam sayı, tüm durumları ve fault rozetini kapsar; aynı sembol+eksen için her zaman aynı
  - Renk kuralı: durum rengi gövdeye (`g-state-<durum>`); aktüatör/diyafram/pilot `ACTUATOR`; boru uçları/flanşlar çelik. `psv` ve `pressure_switch` için `open` yeşil = normal, `closed` kırmızı = alarm.

- [ ] **Step 1: Write the failing test** — `test_symbols.py`:
  - `test_registry`: `SYMBOLS` yukarıdaki 10 sembol ve durum kümeleriyle birebir
  - `test_state_color_used`: her (sembol, durum) için `draw()` çıktısında `g-state-<durum>` geçer; `state=None` çıktısında hiçbir `g-state-` yok
  - `test_actuator_constant`: `draw("valve_actuated", s)` her durumda `#3B5BDB` içerir
  - `test_badge_only_fault`: rozet işareti (`data-part="badge"`) yalnızca `fault` çıktısında
  - `test_badge_inside_box` (Review Focus 5): rozet merkezinin ±7 px çevresi `local_box` içinde
  - `test_box_stable` (Review Focus 1): `local_box(sym, axis)` her çağrıda aynı ve dört değeri `int`
  - `test_no_text`: hiçbir çıktıda `"<text"` yok
  - `test_y_axis`: `draw(sym, "open", "y")` geçerli ve `"x"` çıktısından farklı
- [ ] **Step 2: Run** `python -m pytest tests/test_symbols.py -v` — Expected: FAIL
- [ ] **Step 3: Implement** `symbols.py`. Her sembol için bir `_draw_<sym>(state, axis)` fonksiyonu; `local_box` her sembolün çizimini kapsayan sabit bir tablo (elle ölçülmüş, rozet köşesi dahil) — test bunu doğrular. Formlar: küresel vana gövdesi + flanşlar; manuel vanada kol, aktüatörlüde mavi kutu aktüatör; regülatörde mavi diyafram kubbesi + pilot; slam-shut'ta mavi tetik kutusu; PSV dik yaylı gövde; pompa in-line gövde + motor; kazan yatay gövde + brülör kutusu (fan ayrı, gri); türbinmetre ve USM kalın gövde + gri başlık; basınç anahtarı küçük kutu + gösterge lambası kubbesi (lamba durum renginde).
- [ ] **Step 4: Run** — Expected: PASS
- [ ] **Step 5: Commit** `git add rms-a-scada && git commit -m "rms-a: stateful isometric symbols"`

### Task 4: İstasyon topolojisi

**Files:**
- Create: `rms-a-scada/build/layout.py`, `rms-a-scada/tests/test_layout.py`

**Interfaces:**
- Consumes: `symbols.SYMBOLS`
- Produces:
  - `@dataclass(frozen=True) class Instance: tag: str; sym: str; x: float; y: float; z: float; axis: str`
  - `@dataclass(frozen=True) class Static: kind: str; x: float; y: float; z: float; axis: str` (`kind` ∈ `filter, pt, tt, pdt, exchanger, fan, fuel_meter`)
  - `@dataclass(frozen=True) class Pipe: points: tuple[tuple[float,float,float], ...]; width_px: float; kind: str`
  - `layout.station(n_filters=3, n_meter_lines=3, n_reg_lines=3, n_heaters=3) -> Station` — `Station(skids: list[tuple[float,float,float,float]], pipes: list[Pipe], instances: list[Instance], statics: list[Static])`
  - Dünya sınırları Task 1'deki `test_scene_fits` noktalarının içinde.

- [ ] **Step 1: Write the failing test** — `test_layout.py`:
  - `test_all_tags`: `{i.tag for i in station().instances}` tam olarak şu küme: `201A, 211A, 301A, 301B, 302A, 302B, 303A, 303B, 504A, 504B, 511, 501A, 501B, 502A, 502B, 503A, 503B, 601A, 601B, 602A, 602B, 603A, 603B, 601R, 602R, 603R, 608A, PAH 608, PAHH 211A, PAHH 211B, 700, 710, 761B-SS, 762B-SS, Kazan-1, Kazan-2, Kazan-3, Pompa-1, Pompa-2, Pompa-3, FT-1, FT-2, FT-3, USM`
  - `test_symbol_types`: 201A/211A/50xA/B → `valve_actuated`; 30xA/B, 504A/B, 511, 60xA/B, 700, 710 → `valve_manual`; 60xR → `regulator`; 761B-SS/762B-SS → `slam_shut`; 608A → `psv`; PAH/PAHH → `pressure_switch`; Kazan → `heater`; Pompa → `pump`; FT-n → `turbine_meter`; USM → `usm`
  - `test_pid_order`: ana gaz hattında x sırası `201A < 30xA < 30xB < 504A < USM < 504B < 50xA < FT-n < 50xB < 60xA < 60xR < 60xB < 211A` (her hat için); 511'in x'i 504A ile 504B arasında ve y'si USM'den farklı (bypass)
  - `test_statics_counts`: 3 `filter`, 3 `exchanger`, 3 `pdt`, 3 `fan`, 1 `fuel_meter`; `pt` sayısı 9 (giriş, USM, 3 hat, 3 regülatör çıkışı, çıkış) + 1 yakıt = 10; `tt` sayısı 7 (giriş, USM, 3 hat, çıkış, yakıt) + 3 eşanjör sıcak su girişi = 10
  - `test_heating_loop`: `hot` ve `cold` boruları var; her eşanjörün koordinatına bir `hot` ve bir `cold` boru ucu 1 birimden yakın
  - `test_parametric`: `station(n_meter_lines=2)` FT-3 ve 503A/B içermez
- [ ] **Step 2: Run** `python -m pytest tests/test_layout.py -v` — Expected: FAIL
- [ ] **Step 3: Implement** `layout.py`. Ana kaide üstünde gaz hattı (y ekseni boyunca paralel hatlar, akış +x yönünde), önde ikinci kaidede pompa–kazan–yakıt hattı; B taslağındaki düzen temel. Yakıt hattı çıkış tarafından ayrılır: iki paralel kol (761B-SS, 762B-SS slam-shut + regülatör), birleşip 710 vana ve yakıt sayacı, 700 bypass. Transmitterler boru üstünde, değer kutusu için yanlarında ≥ 4 birim boş zemin.
- [ ] **Step 4: Run** — Expected: PASS
- [ ] **Step 5: Commit** `git add rms-a-scada && git commit -m "rms-a: station topology from old screen P&ID"`

### Task 5: Arka plan sahnesi ve yerleşim listesi

**Files:**
- Create: `rms-a-scada/build/scene.py`, `rms-a-scada/build/sprites.py`, `rms-a-scada/tests/test_scene.py`

**Interfaces:**
- Consumes: `layout.station`, `symbols.draw/local_box`, `statics.*`, `prims.*`, `iso.P`
- Produces:
  - `scene.background_svg(st: Station) -> str` — tam `<svg width="1740" height="900" viewBox="0 0 1740 900">` belgesi; derinlik sırası: zemin, kaideler, boru katmanları (soğuk/sıcak altta, gaz üstte), sonra statik + instance'lar `x + y` artan sırada; instance'lar `symbols.draw(sym, None, axis)` nötr haliyle
  - `sprites.screen_box(inst: Instance) -> tuple[int,int,int,int]` — `round(P(x,y,z))` + `local_box`
  - `sprites.placement_rows(st: Station) -> list[dict]` — anahtarlar `tag, symbol, files, x, y, w, h`; `files` = `"|"`-ayrık durum dosya adları (`valve_manual__open.png|...`)
  - `sprites.write_placement(rows, path) -> None` — `;` ayraçlı CSV, UTF-8, başlık satırlı

- [ ] **Step 1: Write the failing test** — `test_scene.py`:
  - `test_background_size_and_no_text`: `background_svg` çıktısı `width="1740" height="900"` içerir, `"<text"` içermez, XML olarak parse edilir
  - `test_no_state_colors_in_background`: arka planda `g-state-` geçmez (her şey nötr)
  - `test_rows_integer` (Review Focus 3): her satırda x, y, w, h `int`
  - `test_rows_in_frame` (Review Focus 4): `0 <= x`, `x + w <= 1740`, `0 <= y`, `y + h <= 900`
  - `test_rows_no_overlap` (Review Focus 4): hiçbir iki satırın kutusu kesişmez
  - `test_csv_roundtrip`: `write_placement` sonrası `csv.DictReader(delimiter=";")` 44 satır okur, `tag` sütunu `test_all_tags` kümesiyle aynı
- [ ] **Step 2: Run** `python -m pytest tests/test_scene.py -v` — Expected: FAIL
- [ ] **Step 3: Implement** `scene.py` ve `sprites.py`. Kesişme testi kalırsa önce `layout.py`'de ekipman aralıklarını aç; sembol kutularını küçültme.
- [ ] **Step 4: Run** `python -m pytest -v` (tüm testler) — Expected: PASS
- [ ] **Step 5: Commit** `git add rms-a-scada && git commit -m "rms-a: background scene and placement list"`

### Task 6: PNG üretimi, önizleme ve tek komut

**Files:**
- Create: `rms-a-scada/build/render.py`, `rms-a-scada/build/preview.py`, `rms-a-scada/build/build.py`, `rms-a-scada/tests/test_render.py`, `rms-a-scada/README.md`

**Interfaces:**
- Consumes: hepsi
- Produces:
  - `render.svg_to_png(svgs: dict[str, str], out_dir: Path, scale: int) -> None` — tek Chromium oturumunda her SVG'yi `omit_background=True` ile tam viewBox boyutunda × `scale` olarak kaydeder (`page.set_viewport_size`, `device_scale_factor=scale`)
  - `sprites.symbol_svgs() -> dict[str, str]` — dosya adı (uzantısız) → tek sembol SVG'si; viewBox `local_box`; her (sembol, eksen, durum) için; sadece layout'ta kullanılan eksenler
  - `preview.write(out_dir: Path, rows) -> None` — `preview.html`: arka plan + her satırdaki PNG mutlak konumda; tıklayınca o sembolün sonraki durumuna geçer; üstte "Tümünü: açık / kapalı / arıza / gri" düğmeleri
  - `build.py` CLI: `python rms-a-scada/build/build.py [--out rms-a-scada/out]` → `background.png`, `background@2x.png`, `symbols/*.png` (+`@2x`), `placement.csv`, `preview.html`; sonunda dosya sayılarını yazdırır

- [ ] **Step 1: Write the failing test** — `test_render.py` (gerçek Chromium ile, `tmp_path`):
  - `test_background_png`: `background.png` boyutu `(1740, 900)`, `@2x` `(3480, 1800)`
  - `test_state_pngs_same_size` (Review Focus 1): her sembol+eksen için tüm durum PNG'leri aynı boyutta ve `local_box` w×h'ye eşit; `@2x` tam iki katı
  - `test_transparent_corners`: her sembol PNG'sinin sol alt köşe pikseli alfa 0
  - `test_covers_neutral` (Review Focus 2): her sembol+eksen için nötr hal ayrıca render edilir; her durumun alfa > 0 maskesi nötr halin alfa > 128 maskesini kapsar (kapsanmayan piksel sayısı 0; kenar yumuşatma için 1 px aşındırılmış nötr maske kullan)
  - `test_build_cli`: `build.py --out tmp_path` sıfır çıkış koduyla biter; `placement.csv`'deki her `files` adı `symbols/` altında var
- [ ] **Step 2: Run** `python -m pytest tests/test_render.py -v` — Expected: FAIL
- [ ] **Step 3: Implement** `render.py`, `sprites.symbol_svgs`, `preview.py`, `build.py`; `README.md`'ye çalıştırma komutu, çıktılar ve Reliance'a yerleştirme notu (çapa = PNG'nin sol üstü, koordinatlar `placement.csv`'den).
- [ ] **Step 4: Run** `python -m pytest -v` ve `python rms-a-scada/build/build.py` — Expected: tüm testler PASS; komut çıktısında `background.png`, sembol dosya sayısı ve `placement.csv 44 satır`
- [ ] **Step 5: Commit** `git add rms-a-scada && git commit -m "rms-a: png export, preview and build command"`

### Task 7: Görsel kontrol ve kullanıcıya teslim

**Files:**
- Modify: gerektiğinde `layout.py`, `symbols.py`, `statics.py`

**Interfaces:**
- Consumes: `build.py` çıktıları

- [ ] **Step 1:** `preview.html`'in 1740×900 ekran görüntüsünü al (Playwright, `deviceScaleFactor: 1`), dört durum düğmesiyle dört görüntü. Kendin incele: P&ID sırası, transmitter yanlarında boş zemin, sembol–arka plan dikişi, kazan/eşanjör/pompa okunurluğu.
- [ ] **Step 2:** Bulunan sorunları ilgili modülde düzelt; `python -m pytest -v` PASS kalmalı.
- [ ] **Step 3:** Önizleme ve örnek görüntüleri kullanıcıya göster (Design canvas'ına yeni bir artboard veya `SendUserFile`), PNG'leri ve `placement.csv`'yi ulaşabileceği yerde bırak (`out/` ayrıca zip'lenip kullanıcıya gönderilir).
- [ ] **Step 4: Commit** `git add rms-a-scada && git commit -m "rms-a: visual fixes after preview review"`
