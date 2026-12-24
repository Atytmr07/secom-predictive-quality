# Research Notebook (Araştırma Defteri)

Dersin kural 6'sı gereği tutulan kayıt. Her çalışma oturumunda buraya tarih ve not ekleyin.

## 1. Okunan makaleler ve doğrulama durumu
Durum: **Özet** = sadece özet/yayıncı sayfası görüldü (AI ile tarandı). **Tam metin** = bir öğrenci PDF'i okudu. Rapor teslim edilmeden önce tüm satırların "Tam metin" olması hedeflenir.

| Makale | Durum | Tam metinde teyit edilecek | Okuyan / Tarih |
|---|---|---|---|
| Tercan & Meisen (2022), J. Intell. Manuf. 33(7) | Özet | Kapsam, "overall view eksik" ifadesi | |
| Kang, Catal & Tekinerdogan (2020), Comput. Ind. Eng. | Özet | 271 -> 39 sayıları, cilt/sayfa | |
| Kerdprasop & Kerdprasop (2011), IMECS | Özet | Doğrulama yöntemi, sonuç sayıları | |
| Salem, Taheri & Yuan (2018), BDCC 2(4):30 | Özet | Doğrulama zaman bazlı mı? | |
| Nuhu et al. (2023), J. Supercomput. | Özet | **%99,5–100 doğruluk nasıl elde edilmiş? SMOTE bölmeden önce mi?** | |
| Park et al. (2024), Sensors 24(17):5461 | Özet | Hangi model/ön işleme en iyi, doğrulama nasıl | |
| Zheng et al. (2025), APEM 20(4) | Özet | **AUPRC 0,97 hangi sınıf pozitif? Zaman bazlı test var mı?** | |
| Kourti & MacGregor (1995), Chemom. Intell. Lab. Syst. 28 | Özet | T² ve PCA anlatımı | |
| He & Wang (2007), IEEE TSM 20(4) | Sadece künye/arama özeti | Yöntem ve veri, yazar adları | |
| Gama et al. (2014), ACM Comput. Surv. 46(4) | Özet | Drift türleri tanımı | |
| Jourdan et al. (2021), arXiv | Özet (arXiv sayfası) | Hakem denetimli yayına dönüşmüş mü? | |
| Hinder, Vaquet & Hammer (2024), Front. AI | Özet | Cilt/sayfa bilgisi | |

**Önemli:** Research Gap 1 ("SECOM çalışmaları zaman bazlı doğrulama yapmıyor") şu an sadece özetlere dayanıyor. Tam metinde biri yapıyorsa gap ifadesi yumuşatılmalı.

### 2026-11-13 – Hoca geri bildirimi
- Report 1 hoca tarafından beğenildi; konu ve veri seti (SECOM) onaylandı, bu şekilde devam edilecek.
- Makale taslağı hazırlandı: `reports/Paper_SECOM_validation.docx` (üreten kod: `src/make_paper.py`, figürler: `src/make_paper_figures.py`). Tüm sayılar `reports/*.csv` dosyalarından geliyor. `cost_shap.py` artık `cost_cv.csv` ve `shap_top.csv` de yazıyor.
- Makalede açıkça belirtilen dürüstlük notları: (a) hipotezler pilot sonrası yazıldı; (b) kronolojik testte yalnızca 26 kusurlu var; (c) stabil sensör havuzu tam 101 sensör olduğu için o gruptaki "20 çekiliş" aynı sensörlerin farklı sütun sırasıdır; (d) literatür özetlerden doğrulandı, tam metin okunmadı.

### 2026-11-27 – Yayına hazırlık turu (sert hakem eleştirisi sonrası)
- Yeni analizler (hepsi `reports/*.csv`): eşleştirilmiş aynı-koşu protokol farkı + hareketli-blok bootstrap (`robust_eval.py`), 3 pencereli çok başlangıçlı değerlendirme, permütasyon testleri, adversarial validation (`adversarial_validation.csv`, `adversarial_by_sensor_set.csv`), yalnızca-zaman (run index) modeli (`time_proxy.py`), iç içe hiperparametre ayarı (`tuning.py`), 5 SPC/anomali yöntemi (`spc_variants.py`), kronolojik maliyet kontrolü, sıra-karıştırma negatif kontrolü (`permutation_control.py`), gaz-sensörü pozitif kontrolü ve AI4I (`control_datasets.py`).
- Ana bulgular: aynı 471 koşuda RF PR-AUC rastgele CV 0,190 vs kronolojik 0,053 (eşleştirilmiş fark 0,137; %95 GA 0,054–0,278). Yalnızca run index kullanan model rastgele CV'de lift 1,88 (LogReg 1,81). Erken/geç koşular sensörlerden AUC ~0,99 ile ayrılıyor; "stabil" sensörlerde bile 0,915. Sıra karıştırılınca protokol farkı yok. Gaz-drift veri setinde macro-F1 0,99 -> 0,61–0,74.
- Dürüstlük notları: AI4I'nin indeks sırasında durağan OLMADIĞI görüldü (339 hatanın 134'ü tek bloktta) ve negatif kontrol olarak sunulmadı. Kronolojik testte yalnızca 26 kusurlu var. Hipotezler pilot sonrası yazıldı.
- Makale: `src/make_paper_final.py` -> `reports/Paper_final.docx/.pdf` (repoda takip edilmiyor). Gönderim öncesi engeller: `PRESUBMISSION_REVIEW.md`.

### 2026-12-03 – Report 3 hazırlandı
- `src/make_report3.py` -> `reports/Report3_Data_Analysis.docx/.pdf` (19 sayfa, 17 tablo, 10 figür). Bölümler hocanın istediği sırada: veri hazırlama, EDA, uygulama (Report 2'den sapmalar açıkça listelendi), sonuçlar, karşılaştırma, tartışma, RQ cevapları, sonuç.
- EDA çıktıları İngilizce üretildi: `top_sensor_stats.csv`, `fig_eda_extra.png`, `fig_boxplots.png`, `fig_corr.png`.
- Report 3'te Report 2'nin RQ1–RQ4 ve H1–H4 yapısı korundu; makaledeki RQ1–RQ5 yapısı ayrıdır.

## 2. Veri kaynağı
- UCI SECOM: https://archive.ics.uci.edu/dataset/179/secom (McCann & Johnston, 2008). Dosyalar: `secom.data`, `secom_labels.data`, `secom.names`. İndirme tarihi: 2026-10-05.
- 1567 gözlem, 590 sensör, 104 kusurlu (%6,6), 19.07.2008 – 17.10.2008.
- Etiket kodu orijinalde 1 = fail, -1 = pass; kodda kusurlu = 1 olarak çevrildi.

## 3. Denenen yöntemler ve sonuçlar (gerçek çıktılar, `reports/*.csv`)
- Rastgele 5-fold CV x3: Random Forest PR-AUC 0,187; XGBoost 0,153; LogReg ~0,12 (rastgele tahmin 0,066).
- Zaman bazlı %70/%30: tüm modeller rastgele düzeyine yakın (PR-AUC 0,05–0,07; baz 0,055).
- Walk-forward (6 konfigürasyon): en iyi RF, tüm özellikler, PR-AUC 0,067 (baz 0,042). Özellik sayısı azaltmak ve kayan pencere **işe yaramadı** (olumsuz sonuç, rapora yazılacak).
- SMOTE, class_weight'e göre belirgin bir kazanç sağlamadı.
- Drift (KS testi, Bonferroni): 446 sensörün 270'i (%61) kaymış; seçilen 40 sensörün 31'i (%78).
- SPC (PCA tabanlı Hotelling T², UCL %99): zaman testinde PR-AUC 0,066, ML 0,053; ikisinin de %95 bootstrap aralığı baz oranı (0,055) kapsıyor.
- Maliyet analizi: C_FN/C_FP oranları **varsayımdır**, gerçek fabrika verisi değil.

### 2026-10-16 ek analizler (gerçek çıktılar)
- **Protokol karşılaştırması** (`reports/protocol_comparison.csv`): Random Forest lift'i rastgele stratified CV'de 2,69 -> blok CV 1,60 -> kronolojik 70/30 0,95 -> walk-forward 1,12. LogReg ve XGBoost'ta da aynı yönde düşüş. RQ1/H1 destekleniyor (güven aralıkları geniş).
- **Drift-performans bağı** (`reports/drift_performance_link.csv`): Eğitim içinden drift'li işaretlenen sensörler test döneminde de daha çok kayıyor (ort. KS 0,213 vs 0,107; H2a destekleniyor). Ama yalnızca stabil sensörlerle kurulan RF (PR-AUC 0,068) drift'li sensörlerle kurulandan (0,076) veya rastgele alt kümeden (0,065) daha iyi DEĞİL; hepsi rastgeleye yakın (baz 0,055). **H2b desteklenmiyor** -> "drift performans kaybını açıklıyor" iddiası kaldırıldı.
- **Maliyet, kronolojik (katı) kontrol** (`reports/cost_chronological.csv`): Eşik eğitim döneminden seçilip son %30'da uygulanınca model, en iyi basit stratejiyi (hiç kontrol etme / hepsini kontrol et) hiçbir maliyet oranında yenemiyor. Rastgele CV'deki ~%35 kazanç iyimserdi. Bu bulgu README, PROJE_ANLATIM ve eski raporda düzeltildi.
- **Ek EDA** (`reports/eda_extra_summary.csv`, `eda_extra.png`, `boxplots_top_sensors.png`): 446 kalan sensörde hücrelerin %3'ü aykırı (robust z>3,5); 347 sensör çifti |r|>0,9; kusurlu ürünlerde ortalama aykırı sensör sayısı 16,2, sağlamlarda 13,2.

## 4. Kararlar ve metodoloji değişiklikleri
- %50'den fazla eksik sensörler çıkarıldı (hedef etiketine bakmadan verilen kural).
- Tüm ön işleme/seçim/SMOTE adımları Pipeline içinde, yalnızca eğitim katmanında öğreniliyor (sızıntı önleme).
- Mutual information seçimine `random_state=0` verildi; öncesinde sonuçlar her çalıştırmada biraz değişiyordu.
- Hiperparametre ayarı bilinçli olarak yapılmadı (104 pozitif örnekle gürültüye uyum riski). Nested CV Report 2/3'te değerlendirilebilir.
- Drift'li/stabil sensör ayrımı sızıntıyı önlemek için yalnızca eğitim dönemi içinden (ilk yarı vs ikinci yarı) yapılıyor.
- Eşik seçimi kronolojik testte yalnızca eğitim dönemi OOF tahminlerinden yapılıyor.
- Zaman bazlı değerlendirme eklendi, çünkü rastgele CV'nin iyimser olabileceği düşünüldü (drift literatürü).

## 5. Karşılaşılan sorunlar
- `models.py` import edilince tüm modelleri yeniden çalıştırıyordu -> `if __name__ == '__main__'` eklendi.
- `oof_preds.csv` 3 CV tekrarının ortalaması; bu yüzden `cv_bootstrap.csv` değerleri (RF 0,206) `model_results.csv`'den (0,187) biraz yüksek. Raporda not düşüldü.
- Bazı makale sayfaları (PMC, Springer, MDPI) otomatik erişimi engelledi; bunlar elle okunmalı.

## 6. Yapay zekâ kullanımı (kural 4 gereği şeffaf kayıt)
- Claude Code (AI asistan): kod iskeleti ve analiz scriptleri, rapor taslakları, literatür aramasında makale bulma ve özet çıkarma.
- **Öğrencilerin sorumluluğu:** kodun anlaşılması ve çalıştırılması, referansların tam metinden doğrulanması, raporun kendi cümleleriyle yeniden yazılması, sonuçların savunulması.
- Hocaya sorulacak: AI kullanımının raporda nasıl belirtilmesi isteniyor (örn. "Acknowledgements" bölümünde bir cümle).

## 7. Yapılacaklar
- [ ] Tablodaki 12 makalenin tam metin okunması (yukarıdaki tablo)
- [ ] Künyelerin tamamlanması (cilt/sayfa/DOI)
- [ ] Report 1'in kendi cümlelerimizle gözden geçirilmesi
- [ ] Report 2 (13 Kasım): taslak `reports/Report2_Methodology.docx` (src/make_report2.py) hazır; [köşeli parantezli] yerleri ve Report 1 geri bildirimine göre revizyonu tamamlayın
- [ ] Report 3 (4 Aralık): sabit seed ile `python run_all.py`, sonuçları dondurup yorumlayın
- [ ] Not: H2b ve kronolojik maliyet sonuçları hipotezleri desteklemiyor; rapora olduğu gibi yazılacak
- [ ] İsteğe bağlı: ikinci veri seti ile doğrulama

## 2026-12-18 — Final paper (Report 4): grey-literature search, new checks, third author
- Third author added: Sueda Yurdakonar. Paper reformatted (running header, ruled abstract, justified text, colour study-design diagram `fig_design.png`; text stays black).
- **Grey-literature search** (arXiv, Research Square, web). Found a closely related preprint: Allahverdi & Akbarzadeh (2026), Research Square, posted 26 Oct 2026, DOI 10.21203/rs.3.rs-11317815/v1 (read in full from the PDF). Same direction on SECOM (RF ROC-AUC 0.768 random CV vs 0.514–0.599 rolling-origin; screening rule 23/26 at 68.6% flagged). It asserts but does not test the mechanism and has no paired design, controls, SPC baselines or random-flagging comparison. **The novelty claim in the paper was rewritten accordingly** (observation not new; contribution = paired design, mechanism tests, controls, decision-level checks).
- Also found: Farrag et al. 2024 (arXiv 2406.04533, SECOM, 70/30 + 5-fold CV, AUC 0.95, no time-ordered evaluation described) and Nguyen Duy et al. 2022 (arXiv 2211.01645, federated MSPC on SECOM). A web post summarising the preprint without citing it was excluded as unsourced.
- New analyses (`src/extra_checks.py`): purged blocked CV (gap 0/30/100 runs; gap 100 -> lift ≈ 1 for all models and the run-index predictor) → `purged_blocked_cv.csv`; screening operating point with hypergeometric test (our RF: 67% flagged, 19/26 caught, enrichment 1.09, p=0.34) → `screening_operating_point.csv`.
- References completed: Roberts et al. full author list, Zheng DOI 10.14743/apem2025.4.552, Kang volume 149. Still unverified from publisher pages: Nuhu et al. 2023, Park et al. 2024.

## 2026-12-25 — Paper revised after an internal referee-style review
- New pipeline (`core.py`, `exp.py`, `analyse.py`, `build_paper.py`); all SECOM numbers in the paper recomputed with 20 random partitions and without the two small leaks (missing-value filter, XGBoost class weight). Details: `PRESUBMISSION_REVIEW.md`.
- **Corrections to earlier entries:** 100 runs span a median of 4.3 days, not one to two weeks. The single-partition gap for random forest (PR-AUC 0.137) is 0.082 over 20 partitions. "Gap 100 removes all skill" was partly a pooling artefact.
- **Correction on prior work:** the Allahverdi & Akbarzadeh preprint has been published (J. Eng. Appl. Sci. 73:507). A secondary summary says the published version compares its rule with random flagging, so the remark above that it does not is no longer valid. The article itself has not been read in full.
- The paper is now maintained in LaTeX only; the Word version is superseded. Reports 1-3 keep their original single-partition numbers.
