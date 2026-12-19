# Complaint Dataset & License Record (SRS Section 1.4 & Risk #1)

- **Owner:** G. Mrudhula (AI/ML Lead)
- **Status:** Documented fictional demonstration dataset generated & evaluated

## Dataset Details

| Field | Details |
|---|---|
| Dataset Name | QuerySense AI Fictional Support Complaint Benchmark |
| Source / Provenance | Generated internally via `ml/demo_dataset.py` (100% synthetic/fictional, zero real customer PII per SRS 2.5 & NFR-14) |
| License Type | Project-authored demonstration data (MIT / Academic Use) |
| Supported Categories | `Billing & Payments`, `Account & Login`, `Technical Issue`, `Delivery & Shipping`, `Refund & Cancellation`, `Security & Fraud` |
| Train / Test Split | 80% / 20% stratified split (`random_state=42`, 480 total samples = 80 per category) |
| Model Evaluation Output | Recorded in `ml/artifacts/evaluation_report.json` (TF-IDF + Logistic Regression baseline vs Linear SVM) |
