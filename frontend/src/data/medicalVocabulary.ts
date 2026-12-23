export interface VocabItem {
  label: string;
  code?: string;
  codeSystem?: "ICD-10" | "CPT" | "GPI" | "LOINC" | "ECOG" | "NYHA" | "SNOMED";
  defaultUnit?: string;
  dosages?: string[];
  description?: string;
}

export const CATEGORY_OPTIONS: {
  value: string;
  label: string;
  doctorLabel: string;
  hint: string;
}[] = [
  {
    value: "CONDITION",
    label: "CONDITION",
    doctorLabel: "Disease / Condition",
    hint: "Diagnoses & ICD-10 codes",
  },
  {
    value: "LAB",
    label: "LAB",
    doctorLabel: "Lab Result",
    hint: "Blood tests, biomarkers & LOINC codes",
  },
  {
    value: "MEDICATION",
    label: "MEDICATION",
    doctorLabel: "Medication & Dosage",
    hint: "Drug names, GPI codes & dosages",
  },
  {
    value: "PROCEDURE",
    label: "PROCEDURE",
    doctorLabel: "Procedure / Surgery",
    hint: "Procedures & CPT codes",
  },
  {
    value: "DEMOGRAPHICS",
    label: "DEMOGRAPHICS",
    doctorLabel: "Demographics",
    hint: "Age, sex, BMI & baseline status",
  },
  {
    value: "CLINICAL_ASSESSMENT",
    label: "CLINICAL_ASSESSMENT",
    doctorLabel: "Clinical Assessment",
    hint: "NYHA class, ECOG score & staging",
  },
  {
    value: "IMAGING",
    label: "IMAGING",
    doctorLabel: "Imaging / Radiology",
    hint: "CT, MRI, X-Ray & Echo findings",
  },
  {
    value: "OTHER",
    label: "OTHER",
    doctorLabel: "Other Clinical Note",
    hint: "Free-text eligibility requirements",
  },
];

export const VOCAB_BY_CATEGORY: Record<string, VocabItem[]> = {
  CONDITION: [
    { label: "Type 2 Diabetes Mellitus", code: "E11", codeSystem: "ICD-10" },
    { label: "Type 1 Diabetes Mellitus", code: "E10", codeSystem: "ICD-10" },
    { label: "Diabetic Nephropathy", code: "E11.21", codeSystem: "ICD-10" },
    { label: "Essential Hypertension", code: "I10", codeSystem: "ICD-10" },
    { label: "Heart Failure", code: "I50", codeSystem: "ICD-10" },
    { label: "Coronary Artery Disease", code: "I25.1", codeSystem: "ICD-10" },
    { label: "Chronic Kidney Disease", code: "N18", codeSystem: "ICD-10" },
    { label: "Chronic Kidney Disease, Stage 3", code: "N18.3", codeSystem: "ICD-10" },
    { label: "End-Stage Renal Disease", code: "N18.6", codeSystem: "ICD-10" },
    { label: "Non-Small Cell Lung Cancer", code: "C34.9", codeSystem: "ICD-10" },
    { label: "Breast Cancer", code: "C50.9", codeSystem: "ICD-10" },
    { label: "Acute Pancreatitis", code: "K85", codeSystem: "ICD-10" },
    { label: "Peripheral Arterial Disease", code: "I73.9", codeSystem: "ICD-10" },
    { label: "Atrial Fibrillation", code: "I48", codeSystem: "ICD-10" },
    { label: "Hyperlipidemia", code: "E78.5", codeSystem: "ICD-10" },
    { label: "Ischemic Heart Disease", code: "I25.9", codeSystem: "ICD-10" },
    { label: "Brain Metastases", code: "C79.31", codeSystem: "ICD-10" },
    { label: "Acute Myocardial Infarction", code: "I21", codeSystem: "ICD-10" },
    { label: "Cerebrovascular Accident (Stroke)", code: "I63", codeSystem: "ICD-10" },
    { label: "COPD", code: "J44.9", codeSystem: "ICD-10" },
    { label: "Major Depressive Disorder", code: "F32.9", codeSystem: "ICD-10" },
    { label: "Rheumatoid Arthritis", code: "M06.9", codeSystem: "ICD-10" },
  ],
  LAB: [
    { label: "HbA1c", code: "4548-4", codeSystem: "LOINC", defaultUnit: "%" },
    { label: "eGFR", code: "33914-3", codeSystem: "LOINC", defaultUnit: "mL/min/1.73m²" },
    { label: "Serum Creatinine", code: "2160-0", codeSystem: "LOINC", defaultUnit: "mg/dL" },
    { label: "Fasting Blood Glucose", code: "1558-6", codeSystem: "LOINC", defaultUnit: "mg/dL" },
    { label: "Hemoglobin", code: "718-7", codeSystem: "LOINC", defaultUnit: "g/dL" },
    { label: "Platelet Count", code: "777-3", codeSystem: "LOINC", defaultUnit: "×10³/µL" },
    { label: "Absolute Neutrophil Count (ANC)", code: "751-8", codeSystem: "LOINC", defaultUnit: "cells/µL" },
    { label: "ALT (Alanine Aminotransferase)", code: "1742-6", codeSystem: "LOINC", defaultUnit: "U/L" },
    { label: "AST (Aspartate Aminotransferase)", code: "1920-8", codeSystem: "LOINC", defaultUnit: "U/L" },
    { label: "Total Bilirubin", code: "1975-2", codeSystem: "LOINC", defaultUnit: "mg/dL" },
    { label: "LDL Cholesterol", code: "13457-7", codeSystem: "LOINC", defaultUnit: "mg/dL" },
    { label: "NT-proBNP", code: "33762-6", codeSystem: "LOINC", defaultUnit: "pg/mL" },
    { label: "PD-L1 Expression", code: "85147-7", codeSystem: "LOINC", defaultUnit: "%" },
    { label: "Potassium", code: "2823-3", codeSystem: "LOINC", defaultUnit: "mmol/L" },
    { label: "INR", code: "6301-6", codeSystem: "LOINC", defaultUnit: "ratio" },
  ],
  MEDICATION: [
    {
      label: "Metformin",
      code: "2725005000",
      codeSystem: "GPI",
      defaultUnit: "mg",
      dosages: ["500 mg", "850 mg", "1000 mg", "1500 mg/day", "2000 mg/day"],
    },
    {
      label: "Insulin Glargine",
      code: "2710002010",
      codeSystem: "GPI",
      defaultUnit: "units",
      dosages: ["10 units/day", "20 units/day", "40 units/day"],
    },
    {
      label: "Empagliflozin (SGLT2i)",
      code: "2770003000",
      codeSystem: "GPI",
      defaultUnit: "mg",
      dosages: ["10 mg", "25 mg"],
    },
    {
      label: "Semaglutide (GLP-1 RA)",
      code: "2717007000",
      codeSystem: "GPI",
      defaultUnit: "mg",
      dosages: ["0.25 mg", "0.5 mg", "1 mg", "2 mg"],
    },
    {
      label: "Atorvastatin",
      code: "3940001010",
      codeSystem: "GPI",
      defaultUnit: "mg",
      dosages: ["10 mg", "20 mg", "40 mg", "80 mg"],
    },
    {
      label: "Lisinopril",
      code: "3610003000",
      codeSystem: "GPI",
      defaultUnit: "mg",
      dosages: ["5 mg", "10 mg", "20 mg", "40 mg"],
    },
    {
      label: "Warfarin",
      code: "8310002010",
      codeSystem: "GPI",
      defaultUnit: "mg",
      dosages: ["2 mg", "5 mg", "7.5 mg"],
    },
    {
      label: "Apixaban",
      code: "8337001000",
      codeSystem: "GPI",
      defaultUnit: "mg",
      dosages: ["2.5 mg", "5 mg"],
    },
    {
      label: "Pembrolizumab",
      code: "2135306000",
      codeSystem: "GPI",
      defaultUnit: "mg",
      dosages: ["200 mg Q3W", "400 mg Q6W"],
    },
    {
      label: "Osimertinib",
      code: "2135405520",
      codeSystem: "GPI",
      defaultUnit: "mg",
      dosages: ["40 mg", "80 mg"],
    },
    {
      label: "Carboplatin",
      code: "2110202000",
      codeSystem: "GPI",
      defaultUnit: "AUC",
      dosages: ["AUC 5", "AUC 6"],
    },
    {
      label: "Furosemide",
      code: "3720003000",
      codeSystem: "GPI",
      defaultUnit: "mg",
      dosages: ["20 mg", "40 mg", "80 mg"],
    },
    {
      label: "Systemic Corticosteroids",
      code: "2210004000",
      codeSystem: "GPI",
      defaultUnit: "mg",
      dosages: ["10 mg/day", "20 mg/day", "40 mg/day"],
    },
  ],
  PROCEDURE: [
    { label: "Transthoracic Echocardiography", code: "93306", codeSystem: "CPT" },
    { label: "Electrocardiogram (12-lead ECG)", code: "93000", codeSystem: "CPT" },
    { label: "Chest X-Ray (2 views)", code: "71046", codeSystem: "CPT" },
    { label: "CT Chest with Contrast", code: "71260", codeSystem: "CPT" },
    { label: "MRI Brain with/without Contrast", code: "70553", codeSystem: "CPT" },
    { label: "Percutaneous Coronary Intervention", code: "92928", codeSystem: "CPT" },
    { label: "Coronary Artery Bypass Grafting", code: "33533", codeSystem: "CPT" },
    { label: "Lung Biopsy", code: "32408", codeSystem: "CPT" },
    { label: "Colonoscopy", code: "45378", codeSystem: "CPT" },
    { label: "Upper GI Endoscopy", code: "43239", codeSystem: "CPT" },
    { label: "Hemodialysis", code: "90935", codeSystem: "CPT" },
    { label: "Venipuncture / Blood Draw", code: "36415", codeSystem: "CPT" },
  ],
  DEMOGRAPHICS: [
    { label: "Age", defaultUnit: "years", description: "Patient age at enrollment" },
    { label: "Sex / Gender", description: "Biological sex or gender" },
    { label: "BMI", defaultUnit: "kg/m²", description: "Body Mass Index" },
    { label: "Weight", defaultUnit: "kg", description: "Body weight" },
    { label: "Pregnancy Status", description: "Current pregnancy or lactation status" },
    { label: "Smoking Status", description: "Current/former/never smoker" },
    { label: "Informed Consent", description: "Signed protocol consent" },
  ],
  CLINICAL_ASSESSMENT: [
    { label: "NYHA Functional Class", code: "NYHA", codeSystem: "NYHA", description: "Class I–IV heart failure symptoms" },
    { label: "ECOG Performance Status", code: "ECOG", codeSystem: "ECOG", description: "0–4 functional performance scale" },
    { label: "LVEF (Left Ventricular Ejection Fraction)", code: "10230-1", codeSystem: "LOINC", defaultUnit: "%" },
    { label: "Systolic Blood Pressure", code: "8480-6", codeSystem: "LOINC", defaultUnit: "mmHg" },
    { label: "Diastolic Blood Pressure", code: "8462-4", codeSystem: "LOINC", defaultUnit: "mmHg" },
    { label: "RECIST Measurable Disease", description: "At least one measurable target lesion" },
    { label: "Life Expectancy", defaultUnit: "months", description: "Estimated clinical survival" },
  ],
  IMAGING: [
    { label: "Chest X-Ray Finding", code: "71046", codeSystem: "CPT", description: "Cardiomegaly, congestion, infiltrates" },
    { label: "Brain MRI Lesion", code: "70553", codeSystem: "CPT", description: "Intracranial metastases / edema" },
    { label: "Echocardiogram LVEF", code: "93306", codeSystem: "CPT", defaultUnit: "%" },
    { label: "CT Target Lesion Size", code: "71260", codeSystem: "CPT", defaultUnit: "mm" },
    { label: "PET-CT FDG Avidity", code: "78815", codeSystem: "CPT" },
  ],
  OTHER: [
    { label: "Prior Therapy Washout", defaultUnit: "weeks" },
    { label: "Allergy / Hypersensitivity" },
    { label: "Contraception Requirement" },
    { label: "Active Infection" },
    { label: "Substance Use Disorder" },
  ],
};

export const OPERATOR_OPTIONS: {
  value: string;
  label: string;
  doctorLabel: string;
  numeric: boolean;
}[] = [
  { value: "BETWEEN", label: "BETWEEN (Range)", doctorLabel: "Between range", numeric: true },
  { value: "GTE", label: "GTE (>=)", doctorLabel: "At least (≥)", numeric: true },
  { value: "LTE", label: "LTE (<=)", doctorLabel: "At most (≤)", numeric: true },
  { value: "GT", label: "GT (>)", doctorLabel: "Greater than (>)", numeric: true },
  { value: "LT", label: "LT (<)", doctorLabel: "Less than (<)", numeric: true },
  { value: "EQ", label: "EQ (=)", doctorLabel: "Equal to (=)", numeric: true },
  { value: "NEQ", label: "NEQ (!=)", doctorLabel: "Not equal to (≠)", numeric: true },
  { value: "EXISTS", label: "EXISTS", doctorLabel: "Present / Documented", numeric: false },
  { value: "NOT_EXISTS", label: "NOT_EXISTS", doctorLabel: "Absent / Excluded", numeric: false },
  { value: "IN", label: "IN (List)", doctorLabel: "Any of list", numeric: false },
  {
    value: "WITHIN_TIMEFRAME",
    label: "WITHIN_TIMEFRAME",
    doctorLabel: "Within timeframe",
    numeric: false,
  },
];

export const UNIT_SUGGESTIONS: string[] = [
  "%",
  "years",
  "kg/m²",
  "kg",
  "mg",
  "mg/day",
  "mg/dL",
  "g/dL",
  "mL/min/1.73m²",
  "pg/mL",
  "U/L",
  "mmol/L",
  "mmHg",
  "mm",
  "×10³/µL",
  "cells/µL",
  "units/day",
  "weeks",
  "months",
  "days",
];

export const TIMEFRAME_SUGGESTIONS: string[] = [
  "Within 30 days",
  "Within 8 weeks",
  "At least 12 weeks",
  "Within 3 months",
  "Within 6 months",
  "Within 12 months",
  "Within 2 years",
  "Within 5 years",
  "Current / Active",
  "Lifetime history",
];
