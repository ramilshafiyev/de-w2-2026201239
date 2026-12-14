# Həftə 2 Layihə Hesabatı: Məlumat Keyfiyyəti, Təmizləmə və Analitika

**Tələbə:** Ramil Şəfiyev (`2026201239`)  
**Tarix:** 14 Dekabr 2026  
**Mənbə fayllar:** `customers_2026201239.jsonl` və `orders_2026201239.csv` (GitHub-da `.gitignore` vasitəsilə istisna edilib)

---

## 1. İlkin Kəşfiyyat və Aşkar Edilən 3 Əsas Problem (`src/task1_explore.py`)
* **İlkin ölçülər:** `customers` — `(2261, 4)`, `orders` — `(61611, 5)`.
* **Şübhəli məqam 1 (Şəhər adlarında uyğunsuzluq):** `customers.city` sütununda 4 şəhər 11 fərqli formada yazılmışdı (məsələn, `Bakı`, `BAKU`, `baki`, ` Bakı `; `Gəncə`, `Gence`, `GANJA`).
* **Şübhəli məqam 2 (Status registr fərqi):** Tamamlanmış sifarişlər `"completed"` (**15,427**) və `"Completed"` (**15,303**) olaraq iki fərqli qrupa bölünmüşdü.
* **Şübhəli məqam 3 (Dublikatlar və anomal dəyərlər):** `customers` cədvəlində max ID `2239` olduğu halda `2261` sətir (22 dublikat) və `90` boş `email` var idi; `orders` cədvəlində isə `192` boş `amount`, mənfi məbləğlər, `15.03.2027` tarixli sətirlər və `1000`-dən böyük kəskin outlier-lər aşkar edildi.

---

## 2. Təmizləmə Mərhələləri Xülasəsi (`cleaning_log.csv`)

| Addım | Əvvəlki sətir | Sonrakı sətir | Təsir edən sətir | Tətbiq edilən qayda |
| :--- | :---: | :---: | :---: | :--- |
| `1a. customers: dublikatlar` | 2,261 | 2,239 | 22 | Tam dublikat müştərilərin silinməsi |
| `1b. orders: dublikatlar` | 61,611 | 61,239 | 372 | Tam dublikat sifarişlərin silinməsi |
| `2a. customers: city` | 2,239 | 2,239 | 1,365 | Şəhər adlarının standartlaşdırılması |
| `2b. customers: phone` | 2,239 | 2,239 | 2,239 | `+994XXXXXXXXX` formatına salınma |
| `2c. orders: status` | 61,239 | 61,239 | 15,208 | Status dəyərlərinin kiçik hərfə salınması |
| `3a. customers: boş email` | 2,239 | 2,239 | 89 | Boş `email` sətirlərinin qorunması |
| `3b. orders: boş amount` | 61,239 | 61,048 | 191 | `NaN` məbləğli sifarişlərin silinməsi |
| `3c. orders: mənfi amount` | 61,048 | 60,733 | 315 | `amount <= 0` sətirlərinin silinməsi |
| `3d. orders: gələcək tarix` | 60,733 | 60,627 | 106 | `2027` tarixli sətirlərin silinməsi |
| `4a. orders: outlier (>1000)` | 60,627 | 60,486 | 141 | 500x texniki xəta məbləğlərinin silinməsi |
| `5a. merge: left_only` | 60,486 | 59,635 | 851 | Müştərisi olmayan (`ID > 2239`) sifarişlərin çıxarılması |

---

## 3. Birləşdirmə və Analitik Nəticələr (`src/task3_4_analytics.py`)

### 3.1. Şəhər × Ay Gəlir Pivot Cədvəli (Yalnız `completed` sifarişlər)

| Şəhər | 2026-01 | 2026-02 | 2026-03 | 2026-04 | 2026-05 | 2026-06 | 2026-07 | 2026-08 | 2026-09 | 2026-10 | 2026-11 | 2026-12 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Bakı** | 29,895.53 | 30,602.69 | 27,910.40 | 29,062.87 | 27,609.82 | 24,683.89 | 29,067.01 | 25,816.53 | 28,898.53 | 27,789.12 | 30,329.83 | 30,880.43 |
| **Gəncə** | 27,870.78 | 29,612.99 | **31,456.57** | 28,317.33 | 30,162.81 | 28,101.79 | 29,087.81 | 27,125.47 | 27,754.79 | 28,949.95 | 28,031.59 | 29,261.95 |
| **Lənkəran** | 29,202.19 | 29,706.02 | 29,224.49 | 27,860.28 | 29,126.29 | 28,032.50 | 30,807.92 | 29,645.05 | 30,425.04 | 27,923.44 | 30,792.52 | 27,816.18 |
| **Sumqayıt** | 25,175.08 | 26,101.82 | 26,507.80 | 25,008.48 | 25,907.37 | 26,908.84 | 26,316.79 | 26,660.42 | 26,464.79 | 26,935.61 | 24,130.33 | 27,682.26 |

### 3.2. Əsas Analitik Göstəricilər
* **1-ci və 2-ci sifariş arasındakı günlərin medianası:**
  * Bütün etibarlı sifarişlər üzrə (`n = 2,239` müştəri): **9.0 gün**
  * Yalnız `completed` sifarişlər üzrə (`n = 2,239` müştəri): **18.0 gün**
* **Gəlirin ən çox olduğu ay:** **2026-02** (`116,023.52`)
* **Gəlirin ən çox olduğu şəhər:** **Lənkəran** (`350,561.92`)
* **Ən yüksək `(Şəhər × Ay)` göstəricisi:** **Gəncə — 2026-03** (`31,456.57`)

---

## 4. `pandas` vs `Polars` Lazy API Performans Müqayisəsi (`src/task5_polars_benchmark.py`)

5 təkrar üzrə orta icra müddəti və nəticələr:

| Mühərrik | Orta icra müddəti | Sürət nisbəti | Yekun `completed` gəlir |
| :--- | :---: | :---: | :---: |
| **pandas (Eager)** | `97.72 ms` (`0.0977 san`) | 1.00x | `1,352,642.10` |
| **Polars (Lazy API)** | `34.89 ms` (`0.0349 san`) | **2.80x daha sürətli** | `1,352,642.10` |

**Niyə Polars daha sürətlidir (`explain()` planı əsasında)?**
1. **Predicate Pushdown:** `SELECTION: (amount IS NOT NULL) & (amount > 0) & (amount <= 1000)` filtrləri CSV faylı oxunarkən birbaşa skan mərhələsində tətbiq olunur və yararsız sətirlər yaddaşa yüklənmir.
2. **Projection Pushdown:** `customers` faylından yalnız `["customer_id", "city"]` sütunları oxunur; `email` və `phone` sütunları ümumiyyətlə emal edilmir.
3. **Paralel və Vektorlaşdırılmış İcra:** Rust əsaslı Apache Arrow yaddaş modeli və çoxnüvəli icra sayəsində `join` və `group_by` əməliyyatları daha az yaddaş köçürməsi ilə tamamlanır.