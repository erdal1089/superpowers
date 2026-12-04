# İstasyon tanım sistemi — uygulama planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** RMS-A istasyonlarını TOML tanım dosyalarından otomatik yerleşimle çizen, `kaydir` ve opsiyonları destekleyen sistem; ilk adımda mevcut Gölbaşı çizimini birebir yeniden üretir.

**Architecture:** `config.py` TOML'u okuyup doğrular; `modules/` altındaki bölüm üreticileri dünya koordinatında ekipman/boru/port üretir; `engine.py` bölümleri dizer, `kaydir` uygular, bağlantıları kurar, ölçeği seçer; mevcut `scene/sprites/render` aynen çıktı üretir. Mevcut `layout.station(...)` imzası, testler bozulmasın diye motoru çağıran ince bir sarmalayıcı olarak kalır.

**Tech Stack:** Python 3.11+ (`tomllib`, `dataclasses`), pytest, Pillow (testler), Node Playwright (render, mevcut).

**Spec:** `rms-a-scada/docs/2026-12-04-istasyon-tanim-sistemi-design.md`

## Global Constraints

- Mimik 1740×900; durum renkleri, dosya adları, rozet ve "arka planda yazı yok" kuralı mevcut tasarımdaki gibi.
- Harici paket yok; TOML için yalnızca `tomllib`.
- Hata mesajları Türkçe, dosya adı + anahtar yolu içerir (ör. `golbasi.toml: bolum[2].hat: 1–4 arası olmalı, 6 verildi`).
- Sınırlar: `hat` 1–4, `kazan` 1–4, `pompa` 1–3, `basinc_anahtari` 0–3 eleman, `slam_shut` 0–2 eleman.
- Bölüm tipleri: `filter`, `usm_control`, `metering`, `heating_regulation`, `regulation`.
- Ölçek kümesi: `(9.4, 8.5, 7.6)` px/birim; sembol setleri `out/semboller/<ölçek>/`.
- `kaydir` borular çizilmeden önce uygulanır; çakışma/alan kontrolü ölçek ve ortalamadan sonra en son çalışır.
- Mevcut 50 test her görevin sonunda yeşil kalır.

## Review Focus

1. **Aynı tag iki ekipmana verilmiş** (`[tag]` iki varsayılanı aynı ada eşliyor) → yükleme hatası, ikisini de adlandırır. (Task 1 testi)
2. **`kaydir` var olmayan hedef** (yazım hatası, `[tag]` öncesi eski ad) → hata, mevcut adlara yakın öneriyle. (Task 4 testi)
3. **Ardışık bölümlerde farklı hat sayısı** (2 hatlı filtre → 3 hatlı ölçüm) → header'lar bağlanır, çakışma yok. (Task 2 testi)
4. **`heating_regulation` var ama `[isitma]` yok** ya da tersi → anlamlı hata / ısıtma bloğu çizilmez. (Task 1 testi)
5. **Küçük ölçeğe düşen istasyon** → `placement.csv` doğru sembol setini gösterir, o setin dosyaları vardır. (Task 6 testi)

---

## Dosya yapısı

```
rms-a-scada/
  stations/golbasi.toml, esenyurt-2.toml, silivri.toml, euas-1.toml
  build/config.py        TOML okuma + doğrulama → StationConfig
  build/tags.py          varsayılan tag → istasyon tag'i, kullanılmayan/çift tag kontrolü
  build/modules/__init__.py  Block, Port, build_section()
  build/modules/main.py  filter, usm_control, metering, heating_regulation, regulation, inlet, exit
  build/modules/front.py heating, fuel blokları
  build/engine.py        layout(cfg) -> Station; bağlantılar, kaydir, ölçek
  build/layout.py        veri sınıfları + check() + station(...) sarmalayıcı (mevcut)
  build/build.py         CLI (tek dosya / --hepsi)
  tests/golden/          Gölbaşı referans çıktıları
  tests/test_config.py, test_engine.py, test_golden.py, test_options.py
```

### Task 0: Gölbaşı referans çıktısını dondur

**Files:** Create: `tests/golden/golbasi_placement.csv`, `tests/golden/golbasi_placement_transmitters.csv`, `tests/golden/golbasi_background.png`, `tests/test_golden.py`

- [ ] **Step 1:** Mevcut kodla `python build/build.py --out /tmp/...` çalıştır, üç dosyayı `tests/golden/`'a kopyala.
- [ ] **Step 2:** `test_golden.py`'de `test_golden_matches_current_layout`: `layout.station()` çıktısının `placement_rows` / `transmitter_rows` CSV'si referansla birebir; `background.png` farkı (kanal farkı > 60 olan piksel) ≤ 200. Şimdi PASS olmalı (referans mevcut koddan).
- [ ] **Step 3: Commit** `rms-a: freeze Gölbaşı golden outputs`

### Task 1: Tanım dosyası okuma ve doğrulama

**Files:** Create: `build/config.py`, `build/tags.py`, `stations/golbasi.toml`, `tests/test_config.py`

**Interfaces — Produces:**
- `class ConfigError(Exception)`
- `@dataclass Section: tip: str; hat: int; opts: dict` (opts: bölüm tipine özel anahtarlar, doğrulanmış)
- `@dataclass StationConfig: istasyon: str; dosya_adi: str; giris: dict; bolumler: list[Section]; ara_psv: list[dict]; cikis: dict; isitma: dict | None; yakit: dict | None; tag: dict[str, str]; kaydir: list[dict]; olcek: float | None`
- `load_station(path: str | Path) -> StationConfig`; `parse_station(data: dict, name: str) -> StationConfig`
- `tags.TagMap(overrides: dict[str, str])`: `.get(default: str) -> str` (kullanılanı işaretler), `.check(name: str) -> None` (kullanılmayan override veya iki varsayılanın aynı sonuca düşmesi → `ConfigError`)

- [ ] **Step 1: Failing tests** — `test_config.py`:
  - `test_golbasi_loads`: `load_station("stations/golbasi.toml")` → `[s.tip for s in bolumler] == ["filter","usm_control","metering","heating_regulation"]`, hat sayıları `[3,1,3,3]`, `cikis["basinc_anahtari"] == ["PAH 608","PAHH 211A","PAHH 211B"]`, `yakit["slam_shut"] == ["761B-SS","762B-SS"]`
  - `test_unknown_key`: `parse_station({..., "bolum":[{"tip":"filter","hat":3,"renk":"x"}]}, "t.toml")` → `ConfigError` mesajında `t.toml`, `bolum[1].renk`
  - `test_range`: `hat = 6` → mesajda `1–4`
  - `test_unknown_section_type`: `tip = "boiler"` → mesaj geçerli tipleri listeler
  - `test_heating_requires_isitma` (Review Focus 4): `heating_regulation` var, `isitma` yok → `ConfigError`
  - `test_duplicate_tag` (Review Focus 1): `TagMap({"301B":"X","302B":"X"})` ile iki `get` + `check` → hata iki varsayılanı adlandırır
  - `test_unused_tag_override`: `TagMap({"999Z":"A"}).check("t.toml")` → hata `999Z`
- [ ] **Step 2: Run** `python -m pytest tests/test_config.py -q` → FAIL
- [ ] **Step 3: Implement** — her tablo için izinli anahtar ve tip/aralık tablosu (`_SCHEMA`); `stations/golbasi.toml` mevcut çizimi tarif eder (USM bölümünde `bypass = { vana = "511" }`, `[cikis] psv = "608A"`, `dosya_adi = "golbasi"`).
- [ ] **Step 4: Run** tüm testler → PASS
- [ ] **Step 5: Commit** `rms-a: station TOML loader and validation`

### Task 2: Bölüm üreticileri ve ana hat motoru

**Files:** Create: `build/modules/__init__.py`, `build/modules/main.py`, `build/engine.py`, `tests/test_engine.py`; Modify: `build/layout.py` (sabitler modüllere taşınır)

**Interfaces:**
- Consumes: `StationConfig`, `Section`, `TagMap`; `layout.Instance/Static/Pipe/Station`
- Produces:
  - `@dataclass Port: x: float; y0: float; y1: float`
  - `@dataclass Block: instances: list; statics: list; pipes: list; width: float; gas_in: Port | None; gas_out: Port | None; hot_x: float | None; cold_x: float | None; lines: dict[int, list]` (`lines[k]` = k. hattın instance/static/pipe referansları, `kaydir` için)
  - `build_section(sec: Section, x0: float, ys: list[float], tags: TagMap) -> Block`
  - `engine.layout_main(cfg, tags) -> tuple[Station, list[Block]]` — girişi, bölümleri, ara bağlantıları, bypass'ları ve çıkışı dizer
  - Header aralığı: ardışık iki header arası en az 3 birim + iki komşu sembol yarı genişliği (bugünkü değerler: 26/53/79/106.5)

- [ ] **Step 1: Failing tests** — `test_engine.py`:
  - `test_main_matches_golden_instances`: Gölbaşı için `layout_main` instance'larının (tag, sym, x, y, z, axis) kümesi, `layout.station()`'ın ana kaide instance'larıyla birebir (yakıt/ısıtma hariç)
  - `test_section_order_free`: aynı bölümler `filter, heating_regulation, metering` sırasıyla → her bölümün x aralığı sıraya uygun, `check()` hatasız
  - `test_mixed_line_counts` (Review Focus 3): filtre 2 hat + ölçüm 3 hat + regülasyon 2 hat → header bağlantı boruları `y_mid`'de, `check()` hatasız
  - `test_bypass_spans_section`: `usm_control` bypass borusunun uçları o bölümün `gas_in.x` ve `gas_out.x`'inde, y'si bölümün en dış hattından 4 birim ötede
- [ ] **Step 2: Run** → FAIL
- [ ] **Step 3: Implement** modüller (mevcut `layout.station` içindeki bölüm kodlarını taşı; sabit x'ler `x0`'a göre göreli)
- [ ] **Step 4: Run** tüm testler → PASS (golden testi henüz eski `layout.station`'ı kullanıyor)
- [ ] **Step 5: Commit** `rms-a: section modules and main-line engine`

### Task 3: Ön kaide, otomatik bağlantılar ve Gölbaşı birebir

**Files:** Create: `build/modules/front.py`; Modify: `build/engine.py`, `build/layout.py` (`station(...)` → motor sarmalayıcısı)

**Interfaces:**
- Produces: `engine.layout(cfg: StationConfig) -> Station` (tam istasyon); `layout.station(n_filters=3, n_meter_lines=3, n_reg_lines=3, n_heaters=3) -> Station` artık Gölbaşı TOML'unu bu sayılarla değiştirip `engine.layout` çağırır
- Bağlantı kuralları spec §5.5'teki gibi: sıcak/soğuk yükselticiler `heating_regulation.hot_x/cold_x`'ten koridora; koridor satırları `y_byp + 2 + 1.0` (sıcak) ve `+ 2.8` (soğuk); yakıt `exit` header'ından koridora; ısıtma bloğu solda, yakıt sağda.

- [ ] **Step 1: Failing tests** — `test_engine.py`:
  - `test_golden_through_engine`: `test_golden.py`'deki karşılaştırma `engine.layout(load_station("stations/golbasi.toml"))` ile (aynı eşikler)
  - `test_water_lines_follow_regulation_section`: regülasyon bölümü 2. sıradayken sıcak/soğuk yükselticilerin x'i o bölümün `hot_x/cold_x`'i, `check()` hatasız
  - `test_no_heating_block_without_section`: `heating_regulation` yerine `regulation` → kazan/pompa instance'ı yok, sıcak/soğuk boru yok
- [ ] **Step 2: Run** → FAIL
- [ ] **Step 3: Implement** `front.py` (mevcut ısıtma/yakıt kodu taşınır), `engine.layout`, `layout.station` sarmalayıcısı
- [ ] **Step 4: Run** tüm testler (eski 50 + yeni) → PASS
- [ ] **Step 5: Commit** `rms-a: front skid, auto connections, Gölbaşı reproduced from TOML`

### Task 4: `kaydir`

**Files:** Modify: `build/engine.py`; Test: `tests/test_engine.py`

**Interfaces — Produces:** `engine.apply_shifts(blocks: list[Block], shifts: list[dict], cfg_name: str) -> None` (yerinde; boru üretiminden önce çağrılır)

- [ ] **Step 1: Failing tests:**
  - `test_shift_equipment_along_pipe`: `{hedef="602R", dx=1.5}` → 602R x'i +1.5; 602R'nin hattındaki boru noktaları değişmez, boru 602R'nin y'sinden geçer
  - `test_shift_equipment_across_rejected`: `{hedef="602R", dy=1}` → `ConfigError` mesajında `bolum:` önerisi
  - `test_shift_line_moves_everything`: `{hedef="bolum:3/hat:2", dy=1}` → o hattın instance, static ve borularının y'si +1; header y aralığı yeni değeri kapsar
  - `test_shift_section_pushes_followers`: `{hedef="bolum:2", dx=3}` → 2. ve sonraki bölümlerin tüm x'leri +3, öncekiler aynı
  - `test_shift_unknown_target` (Review Focus 2): `{hedef="620R"}` → hata, `602R` önerir (`difflib.get_close_matches`)
  - `test_shift_front_blocks`: `{hedef="isitma", dx=-2}` ve `{hedef="yakit", dy=1}` → ilgili blokların tüm öğeleri kayar, koridor bağlantıları yeni konuma çizilir
  - `test_check_sees_shifted`: bir ekipmanı komşusuna doğru kaydır → `check()` o iki tag'i raporlar
- [ ] **Step 2: Run** → FAIL · **Step 3: Implement** · **Step 4: Run** tüm testler → PASS
- [ ] **Step 5: Commit** `rms-a: kaydir for equipment, lines, sections`

### Task 5: Opsiyonlar ve yeni semboller

**Files:** Modify: `build/modules/main.py`, `build/modules/front.py`, `build/symbols.py`; Test: `tests/test_options.py`

**Interfaces — Produces:** yeni semboller `flow_control_valve`, `three_way_valve` (5 durum, `SYMBOLS`'a eklenir, kutular ölçülür), `rotary_meter` (`open, fault, unknown`)

- [ ] **Step 1: Failing tests** — `test_options.py`, her biri Gölbaşı tanımının bir kopyasını değiştirerek:
  - `test_pay_check`: `pay_check=true` → hat başına 2 PT + 2 TT, `transmitter_rows` sayısı buna göre
  - `test_flow_control_valve`: `akis_kontrol_vanasi=true` → her hatta `flow_control_valve` instance'ı B vanasından önce
  - `test_c_valve`: `c_vanasi=true` → `50nC` tag'leri, x'i `50nB`'den büyük
  - `test_psv_per_line`: `heating_regulation psv="hat_basina"` → `608A, 608B, 608C` psv instance'ları
  - `test_ara_psv`: `[[ara_psv]] sonra=2 tag="608A"` → psv x'i 2. bölümün `gas_out.x`'i ile 3. bölümün `gas_in.x`'i arasında; `[cikis] psv=""`
  - `test_pid_three_way`: `pid_uc_yollu=true` → `three_way_valve` instance'ı sıcak hatta
  - `test_slam_shut_none`: `slam_shut=[]` → slam_shut instance'ı yok, yakıt hattı tek kol
  - `test_two_switches`: `basinc_anahtari=["PAHH 600A","PAHH 600B"]` → iki pressure_switch
  - `test_rotary_meter`: `sayac="rotary"` → `rotary_meter` instance'ları
  - Hepsinde `layout.check()` hatasız
- [ ] **Step 2: Run** → FAIL · **Step 3: Implement** · **Step 4: Run** → PASS (+ `test_render` yeni sembollerin PNG'lerini kapsar)
- [ ] **Step 5: Commit** `rms-a: station options and new symbols`

### Task 6: Ölçek seçimi ve sembol setleri

**Files:** Modify: `build/iso.py` (ölçek parametrik), `build/engine.py`, `build/sprites.py`, `build/symbols.py` (kutu tablosu ölçek başına: `local_box(sym, axis, scale)`)

**Interfaces — Produces:** `engine.fit(st: Station, olcek: float | None) -> float` (seçilen ölçek; `iso` sahne parametrelerini ayarlar); `placement` satırlarına `set` sütunu (`"9.4"` gibi)

- [ ] **Step 1: Failing tests:**
  - `test_golbasi_keeps_9_4`: Gölbaşı → 9.4, golden testi değişmeden geçer
  - `test_big_station_scales_down` (Review Focus 5): 4 filtre + 4 ölçüm + 4 regülasyon + 4 kazan → ölçek < 9.4, `check()` hatasız, placement `set` sütunu o ölçek ve `out/semboller/<ölçek>/` altında tüm dosyalar var (render testi)
  - `test_forced_scale`: `olcek = 8.5` → 8.5
  - `test_nothing_fits`: 5 hatlı bölüm → en küçük ölçekte de sığmazsa `check()` hatası
- [ ] **Step 2–4:** FAIL → implement (kutu tablosunu ölçek başına Chromium ile ölçen yardımcı betiği `build/measure_boxes.py` olarak ekle, sonuçları `symbols._BOX[(sym, axis, scale)]`'e yaz) → PASS
- [ ] **Step 5: Commit** `rms-a: scale fitting and per-scale symbol sets`

### Task 7: Komut satırı, örnek istasyonlar, görsel kontrol

**Files:** Modify: `build/build.py`, `build/preview.py`, `README.md`; Create: `stations/esenyurt-2.toml`, `stations/silivri.toml`, `stations/euas-1.toml`

- [ ] **Step 1: Failing tests** (`test_render.py`):
  - `test_cli_single`: `build.py stations/golbasi.toml --out tmp` → `tmp/golbasi/background.png`, `placement.csv`, `placement_transmitters.csv`, `preview.html`, `tmp/semboller/9.4/*.png`
  - `test_cli_all_continues_on_error`: `stations/` kopyasına bozuk bir TOML ekle → `--hepsi` diğerlerini üretir, çıkış kodu 1, özet bozuk dosyayı adlandırır
- [ ] **Step 2–4:** FAIL → implement → PASS. README'ye TOML şeması özeti, Node Playwright bağımlılığı ve komutlar.
- [ ] **Step 5:** Üç örnek istasyonun önizlemelerini görüntüle; P&ID sırasını eski ekranlarla karşılaştır; sorunları düzelt.
- [ ] **Step 6: Commit** `rms-a: CLI, example stations, README`
