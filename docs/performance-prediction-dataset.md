# Phase 8: performance model data, target, and limitations

## Dataset and license

- **Dataset:** UCI Machine Learning Repository, *Student Performance* (Cortez, 2008), mathematics course file `student-mat.csv`.
- **Source:** https://archive.ics.uci.edu/dataset/320/student%2Bperformance
- **Citation:** Cortez, P. (2008). *Student Performance* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5TG7T
- **License:** Creative Commons Attribution 4.0 International (CC BY 4.0). The model metadata and this document preserve attribution.
- **Data scope:** 395 records from mathematics courses at two Portuguese secondary schools, from the 2005–2006 school year. The Portuguese-language file was not merged because UCI notes that students can appear in both subject files.

The raw file is kept locally at `data/raw/uci_student_performance/student-mat.csv` (ignored by Git). Download the UCI `student.zip`, extract it, and place the math CSV at that path before retraining.

## Exact prediction outcome

At the **end of the second course period**, predict whether a student's final mathematics grade `G3` will be **below 10 out of 20** (`below_threshold`) or **at least 10** (`at_or_above_threshold`). The cutoff is this project's operational classification rule; it is not presented as a universal or UCI-defined pass standard. The model's positive class and reported precision/recall/F1 are `below_threshold`.

## Model inputs

| Feature | Source meaning / valid range |
|---|---|
| `studytime` | Weekly study-time band, 1–4 |
| `failures` | Prior class failures recorded in the source, 0–3 |
| `schoolsup`, `famsup`, `paid`, `activities`, `higher`, `internet` | Yes/no questionnaire features |
| `G1`, `G2` | First- and second-period mathematics grades, 0–20 |

The pipeline imputes numeric values with a training-fold median, scales numeric features, imputes categorical values with the training-fold mode, and one-hot encodes categorical features. The API currently requires all fields and rejects values outside documented bounds.

## Data inspection and leakage review

Inspection of the actual 395-row mathematics file found **0 missing cells** and **0 exact duplicate rows**. The target distribution is **130 below threshold (32.9%)** and **265 at/above threshold (67.1%)**. The split uses 316 training rows and 79 held-out test rows, with stratification and random seed 42.

`G3` is never an input. The source documents that `G1` and `G2` strongly correlate with `G3` (observed Pearson correlations in this file: approximately **0.801** and **0.905**). They are retained because the stated prediction time is after period two, when both grades are available. This makes the estimate conditional on prior course performance and less useful for early-term intervention. `absences` is excluded because the source does not establish that its accumulation is complete at the selected prediction time. Other demographic, family, location, and lifestyle attributes are excluded from this prototype.

## Training and validation

The trainer compares Logistic Regression, Decision Tree, Random Forest, and Gradient Boosting. Preprocessing is part of each scikit-learn pipeline, so it is fitted inside each fold. Five-fold stratified cross-validation on the training partition selects the model by mean F1 for `below_threshold`. The selected pipeline is then fit on the full training partition and evaluated once on the held-out test partition. Test metrics are reported for every candidate, but are not used to select the winning model.

Reproduce training from the project root:

```powershell
python scripts/train_performance_model.py
```

This writes `models/student_performance_pipeline.joblib` and `models/student_performance_metadata.json`. The metadata contains data-quality counts, CV results, held-out metrics, feature names, seed, and limitations.

## Limitations and safe use

This is a small, historic dataset from two Portuguese schools; it does not establish performance for current learners, other subjects, regions, or institutions. The stratified 79-row test set is small, and one split is not external validation. F1/ROC-AUC do not establish calibration or fairness. `G1`/`G2` may dominate the output because they are closely related to the final grade. API probabilities are explicitly marked uncalibrated.

The endpoint is an experimental support signal only. Do not use it to exclude, discipline, rank, allocate scarce opportunities, or make another high-stakes decision about a student. A low prediction should prompt supportive human review and discussion of context, not an automated intervention.
