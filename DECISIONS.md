
**Tələbə ID:** 2026201239  
**Layihə:** Həftə 2 — Çirkli Məlumatların Təmizlənməsi, Birləşdirilməsi və Polars Müqayisəsi

---

## 1. Dublikatların Silinməsi (Unikallıq)
* **Qərar:** `customers` cədvəlindəki **22** və `orders` cədvəlindəki **372** tam təkrarlanan sətir `drop_duplicates()` ilə silindi.
* **Səbəb:** `customers` cədvəlində dublikatların qalması `many_to_one` birləşdirmə zamanı `MergeError` yaradır; `validate` yoxlaması olmadan birləşdirildikdə isə həmin müştərilərin sifarişləri ikiqat hesablanaraq tamamlanmış gəliri **+33,868.90** (`1,352,642.10` əvəzinə `1,386,511.00`) şişirdir.

## 2. Mətn və Format Standartlaşdırılması (Ardıcıllıq)
* **Qərar:**
  * `customers.city` sütunundakı **11** fərqli yazılış (`BAKU`, `baki`, ` Bakı `, `Gence`, `GANJA`, `Sumgait`, `Lankaran` və s.) **4** rəsmi ada (`Bakı`, `Gəncə`, `Sumqayıt`, `Lənkəran`) gətirildi (**1,365** sətir düzəldildi).
  * `customers.phone` sütunundakı bütün **2,239** nömrə vahid `+994XXXXXXXXX` standartına salındı.
  * `orders.status` sütunundakı `"Completed"` yazılışları kiçik hərfə (`"completed"`) çevrildi (**15,208** sətir düzəldildi).
* **Səbəb:** Registr və boşluq fərqləri qruplaşdırma (`groupby` / `pivot_table`) zamanı eyni şəhər və ya statusun ayrı-ayrı kateqoriyalar kimi parçalanmasına səbəb olurdu.

## 3. Eksik Dəyərlərin İdarə Edilməsi (Tamlıq)
* **Qərar 1 (`customers.email`):** Boş `email` dəyəri olan **89** müştəri qeydi **saxlanıldı**.
  * *Səbəb:* Layihənin əsas məqsədi şəhər və ay üzrə gəlir analizi, həmçinin sifariş intervallarının hesablanmasıdır. E-poçt ünvanının olmaması müştərinin `customer_id` və `city` məlumatlarının etibarlılığına təsir etmir.
* **Qərar 2 (`orders.amount`):** Məbləği boş (`N/A` / `NaN`) olan **191** sifariş **silindi**.
  * *Səbəb:* Boş satış məbləğlərini orta və ya median dəyərlə doldurmaq (imputation) real olmayan süni dövriyyə yaradardı.

## 4. Mənfi Məbləğlər və Gələcək Tarixlər (Düzgünlük və Vaxtında Olma)
* **Qərar:** `amount <= 0` olan **315** mənfi məbləğli sifariş və `2026-12-31` tarixindən sonraya (`15.03.2027`) aid **106** sifariş **silindi**.
* **Səbəb:** Mənfi məbləğlər texniki xəta qeydləridir; `2027` tarixli sətirlər isə 2026-cı il hesabat dövrünə aid olmayan anomal tarixlərdir.

## 5. Kəskin Outlier Dəyərlərin Təmizlənməsi (Dəqiqlik)
* **Qərar:** `amount > 1000` şərtinə düşən **141** sətir silindi (`REMOVE_OUTLIERS = True` parametri ilə idarə olunur).
* **Səbəb:** `gen_w2.py` generatorunda ~1% ehtimalla məbləğin `500` mislinə vurulması nəticəsində yaranan bu **141** sətir ümumi sifarişlərin cəmi **0.23%**-ni təşkil etsə də, ümumi məbləğin **53.83%**-ni (`3,218,155.38`) əhatə edirdi. Onların saxlanması şəhər və ay üzrə gəlir müqayisəsini tamamilə təhrif edərdi.

## 6. Müştərisi Tapılmayan Sifarişlər (`left_only`)
* **Qərar:** `orders` cədvəlini `customers` ilə `validate="many_to_one"` və `indicator=True` ilə birləşdirdikdən sonra `_merge == "left_only"` çıxan **851** sifariş (`customer_id > 2239`) analitik cədvəllərdən çıxarıldı.
* **Səbəb:** Müştəri kataloqunda qarşılığı olmayan ID-lərin şəhər məlumatı mövcud deyil; bu sətirlərin saxlanması `NaN` şəhər kateqoriyası yaradardı.