# Həftə 1 Hesabatı — Mühit, Formatlar və Böyük Fayllar

**Tələbə ID:** 2026201159 | **Mühit:** Python 3.14.2, pandas 3.1.2, pyarrow 26.0.1, duckdb 2.0.1  
**Dataset:** `sales_2026201159.csv` — **978,121** data sətri (başlıqla 978,122 sətir), ölçü: **40.14 MB**

---

## 1. Formatların Müqayisəsi (3 Ölçmənin Ortası)

| Format | Fayl Ölçüsü (MB) | Yazma (s) | Tam Oxunma (s) | Yalnız `amount` Oxunma (s) |
| :--- | :---: | :---: | :---: | :---: |
| **CSV (orijinal)** | 40.14 | — | — | — |
| **JSON Lines** | 86.30 | 2.8852 | 0.2848 | 2.4809 |
| **Parquet (`snappy`)** | 7.50 | 0.2238 | 0.1226 | 0.0035 |
| **Parquet (`zstd`)** | **4.62** | 0.2400 | **0.0286** | 0.0046 |

### (a) Ən səmərəli format və səbəbi
Mənim datasetimdə ən səmərəli format **Parquet (`zstd`)** oldu. Orijinal **40.14 MB** CSV faylı ilə müqayisədə `Parquet (zstd)` ölçünü **4.62 MB**-a (88.5% azalma), tam oxunma müddətini isə **0.0286 s**-ə endirdi. **JSON Lines** formatı hər sətirdə açar adlarını (`"id"`, `"category"`, `"store"`, `"amount"`, `"sold_at"`) təkrarladığı və ədədləri mətn kimi saxladığı üçün **86.30 MB**-a qədər şişdi (Parquet `zstd`-dən **18.7 dəfə** böyük). Parquet isə sütun yönümlü (columnar) saxlama, lüğət kodlaşdırması (dictionary encoding — cəmi 6 unikal kateqoriya və 4 mağaza üçün) və `zstd` sıxışdırması sayəsində həm disk yerinə qənaət edir, həm də tək `amount` sütununu **0.0046 s**-ə oxumağa imkan verir.

### (b) `store` sütunundakı vergülün CSV-də saxlanması
`"Bakı, Nərimanov"` dəyərindəki vergül ayırıcı vergüllə qarışmasın deyə `csv.writer` onu avtomatik olaraq qoşa dırnaq içində (`"Bakı, Nərimanov"`) yazır. Oxuma zamanı sadə `str.split(",")` əvəzinə RFC 4180 standartını dəstəkləyən `csv.DictReader`, `pandas.read_csv` və DuckDB `read_csv` istifadə olunduğu üçün dırnaq daxilindəki vergül sahə ayırıcısı kimi qəbul edilmədi və sütun sürüşməsi baş vermədi.

### (c) Ədədə çevrilməyən sətirlərin emalı və nəticəyə təsiri
Generator skripti ilə emal zamanı **978,121** sətirdən **2,917 sətir (0.298%)** `float()` çevrilməsində `ValueError` verdi; səbəb onluq nöqtənin vergüllə yazılması idi (`rnd.random() < 0.003` şərti). Bu sətirlər `replace(",", ".")` ilə bərpa edilərək hesablamaya daxil edildi. Düzəldilən 2,917 sətrin cəmi **103,829.42** təşkil etdi ki, bu da ümumi **32,379,982.71** satış məbləğinin **0.321%**-nə bərabərdir.

---

## 2. Üç Emal Üsulunun Müqayisəsi

| Üsul | İcra Müddəti (s) | Pik Python RAM (KB) | Hesablanan Ümumi Cəm | 2 Onluq Fərq Sayı |
| :--- | :---: | :---: | :---: | :---: |
| **Python Generator** | 4.7553 | 197.10 | 32,379,982.71 | Baza |
| **Pandas (`chunksize=100k`)** | 5.9442 | 6,659.39 | 32,379,982.71 | 0 (`max diff: 2.31e-08`) |
| **DuckDB SQL** | **0.5295** | **9.83** *(Python heap)* | 32,379,982.71 | 0 (`max diff: 2.49e-08`) |

*(Qeyd: Müstəqil generator icrasında pik yaddaş `197.99 KB`, icra müddəti `5.560 s` olmuşdur. Bütün 24 kateqoriya-mağaza qrupunda 2 onluq dəqiqliklə fərq **0**-dır; `10^-8` səviyyəsindəki cüzi fərq IEEE 754 `float64` toplama ardıcıllığından yaranır.)*

## 3. Peşəkar Alətlərdən Öyrənilənlər
1. **Parquet Metadata (`pyarrow.parquet.ParquetFile.metadata`):** Faylı yaddaşa oxumadan row group sayının (`1`), sətir sayının (`978,121`) və `amount` sütununun `min` (`0.18`) / `max` (`2130.34`) statistikasının birbaşa fayl başlığından oxuna bildiyini gördüm.
2. **DuckDB Schema Təxmini (`DESCRIBE SELECT * FROM ...`):** DuckDB-nin `id`-ni `BIGINT`, `sold_at`-ı `DATE` kimi dəqiq tanıdığını, lakin `amount` sütunundakı 0.298% vergüllü dəyərlərə görə bütün sütunu avtomatik `VARCHAR` təyin etdiyini müşahidə etdim.