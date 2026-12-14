# Qərar Jurnalı (DECISIONS.md)

**Tələbə ID:** 2026201159  
**Dataset:** `sales_2026201159.csv` (978,121 data sətri, 40.14 MB)

## Qərar 1: Analitik saxlama formatı kimi Parquet (`zstd`) seçilməsi
* **Seçilən variant:** Apache Parquet (`zstd` sıxışdırma ilə).
* **Rədd edilən alternativlər:** JSON Lines və Parquet (`snappy`).
* **Əsaslandırma (öz datamla):** Mənim datasetimdə JSON Lines faylı **86.30 MB** yer tutur (orijinal 40.14 MB CSV-dən 2.15 dəfə böyükdür) və tək `amount` sütununun oxunması **2.4809 s** çəkir. Parquet (`snappy`) ölçünü **7.50 MB**-a endirsə də, Parquet (`zstd`) faylı **4.62 MB**-a qədər kiçildir (CSV-dən ~8.7 dəfə, JSON Lines-dan ~18.7 dəfə kiçik) və tam oxunma müddətini **0.0286 s**-ə endirir. Yazma fərqi cəmi **0.0162 s** (`0.2400 s` vs `0.2238 s`) olduğu üçün saxlama və oxuma səmərəliliyinə görə `zstd` seçildi.

## Qərar 2: Xətalı `amount` dəyərlərinin silinməyib bərpa edilməsi
* **Seçilən variant:** `try/except ValueError` bloku ilə vergülün nöqtəyə çevrilməsi (`replace(",", ".")`) və `float` tipinə salınması.
* **Rədd edilən alternativ:** `float()`-a çevrilməyən sətirlərin atılması (drop) və ya `0.0` ilə əvəz edilməsi.
* **Əsaslandırma (öz datamla):** Datasetdəki 978,121 sətirdən **2,917 sətir (0.298%)** onluq ayırıcı kimi vergül ehtiva edir (məsələn, `"12,45"`). Bu sətirlərin ümumi məbləği **103,829.42** təşkil edir. Onları silsəydik, ümumi satış dövriyyəsi (`32,379,982.71`) **0.321%** azalacaq və bütün kateqoriya-mağaza aqreqasiyaları sistematik olaraq aşağı hesablanacaqdı.

## Qərar 3: CSV oxunmasında `csv.DictReader` və explicit `VARCHAR` sxeminin tətbiqi
* **Seçilən variant:** Python standart kitabxanasından `csv.DictReader`, `pandas` və `DuckDB` tərəfində isə `amount` sütununun əvvəlcə mətn (`string`/`VARCHAR`) kimi oxunub sonra təmizlənməsi.
* **Rədd edilən alternativ:** `line.split(",")` ilə parsinq və alətlərin avtomatik tip təxmininə (auto-inference) güvənmək.
* **Əsaslandırma (öz datamla):** `store` sütunundakı `"Bakı, Nərimanov"` dəyəri daxilində vergül olduğu üçün sadə `split(",")` sütunları sağa sürüşdürürdü; `csv.DictReader` RFC 4180 dırnaq qaydalarını avtomatik tanıyır. Həmçinin `DuckDB` avtomatik tip təxminində `amount` sütununu 2,917 vergüllü sətrə görə `VARCHAR` kimi təyin etdiyi üçün açıq tip çevrilməsi tətbiq edildi.

## Qərar 4: Böyük faylların sürətli analitik aqreqasiyası üçün DuckDB seçilməsi
* **Seçilən variant:** Lokal analitik sorğular üçün DuckDB SQL mühərriki.
* **Rədd edilən alternativ:** Yalnız Python Generator və ya `pandas` (`chunksize=100,000`).
* **Əsaslandırma (öz datamla):** Eyni `32,379,982.71` nəticəsini hesablamaq üçün `pandas` (`chunksize=100k`) **5.9442 s** və **6,659.39 KB** Python yaddaşı, Python Generator **4.7553 s** və **197.10 KB** yaddaş sərf etdiyi halda, DuckDB vektorlaşdırılmış C++ icrası ilə işi **0.5295 s**-ə (generator-dan ~9 dəfə, pandas-dan ~11.2 dəfə sürətli) tamamladı.