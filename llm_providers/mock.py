"""Deterministic offline mock LLM and embedding providers for testing & demos.

Produces schema-valid parsed JSON for Stage 2 and evidence-grounded clinical
verifications for Stage 4 unstructured RAG without any network calls.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from typing import Dict, List, Tuple

from llm_providers.base import EmbeddingProvider, LLMProvider


class MockEmbeddingProvider(EmbeddingProvider):
    """Lightweight deterministic bag-of-words hashed embedder (cosine-ready)."""

    provider_name = "mock"
    is_cloud = False

    def __init__(self, dimension: int = 384) -> None:
        self.dimension = dimension

    def _tokenize(self, text: str) -> List[str]:
        return re.findall(r"[a-z0-9]+", text.lower())

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        vectors: List[List[float]] = []
        for text in texts:
            vec = [0.0] * self.dimension
            tokens = self._tokenize(text)
            for tok in tokens:
                digest = hashlib.sha256(tok.encode("utf-8")).digest()
                idx = int.from_bytes(digest[:4], "little") % self.dimension
                sign = 1.0 if digest[4] % 2 == 0 else -1.0
                vec[idx] += sign
            # Add bigrams for better medical phrase overlap
            for i in range(len(tokens) - 1):
                bg = f"{tokens[i]}_{tokens[i + 1]}"
                digest = hashlib.sha256(bg.encode("utf-8")).digest()
                idx = int.from_bytes(digest[:4], "little") % self.dimension
                vec[idx] += 0.7
            norm = math.sqrt(sum(v * v for v in vec)) or 1.0
            vectors.append([v / norm for v in vec])
        return vectors


def _parse_numeric_criterion(statement: str) -> Tuple[str, str, float]:
    """Extract (entity_hint, operator, threshold) from a serialized NLP statement."""
    lower = statement.lower()
    m = re.search(
        r"(greater than or equal to|less than or equal to|greater than|less than|equal to|>=|<=|>|<)\s*(-?\d+(?:\.\d+)?)",
        lower,
    )
    if not m:
        return "", "", 0.0
    op_map = {
        "greater than or equal to": ">=",
        ">=": ">=",
        "less than or equal to": "<=",
        "<=": "<=",
        "greater than": ">",
        ">": ">",
        "less than": "<",
        "<": "<",
        "equal to": "==",
    }
    return statement, op_map[m.group(1)], float(m.group(2))


class MockLLMProvider(LLMProvider):
    """Rule-assisted offline mock LLM for Stage 2 parsing & Stage 4 verification."""

    provider_name = "mock"
    is_cloud = False

    def generate(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 2048,
    ) -> str:
        if "clinical informatics parser" in system_prompt.lower():
            return self._mock_parse_criteria(user_prompt)
        return self._mock_verify_unstructured(user_prompt)

    def _mock_parse_criteria(self, user_prompt: str) -> str:
        nct_match = re.search(r"NCT ID:\s*(NCT\d+)", user_prompt)
        nct_id = nct_match.group(1) if nct_match else "NCT00000000"

        raw_block = user_prompt.split("Raw Eligibility Criteria:", 1)[-1]
        raw_block = raw_block.split("PREVIOUS OUTPUT FAILED VALIDATION", 1)[0]

        criteria: List[Dict[str, object]] = []
        section = "INCLUSION"
        inc_i = 1
        exc_i = 1

        for raw_line in raw_block.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            low = line.lower()
            if "inclusion criteria" in low:
                section = "INCLUSION"
                continue
            if "exclusion criteria" in low:
                section = "EXCLUSION"
                continue
            cleaned = re.sub(r"^[-*•\d.)]+\s*", "", line).strip()
            if len(cleaned) < 5:
                continue

            cid = f"INC-{inc_i:02d}" if section == "INCLUSION" else f"EXC-{exc_i:02d}"
            if section == "INCLUSION":
                inc_i += 1
            else:
                exc_i += 1

            parsed = self._line_to_criterion(cid, section, cleaned)
            criteria.append(parsed)

        return json.dumps({"nct_id": nct_id, "criteria": criteria}, indent=2)

    def _line_to_criterion(self, cid: str, ctype: str, text: str) -> Dict[str, object]:
        # Normalize Unicode comparison symbols for consistent parsing
        low = text.lower().replace("≥", ">=").replace("≤", "<=").replace("˃", ">").replace("˂", "<")

        # Age range: e.g. "Age 18 to 75 years"
        m = re.search(r"age\s*(?:between\s*)?(\d+)\s*(?:to|and|-)\s*(\d+)\s*years?", low)
        if m:
            return {
                "criterion_id": cid,
                "type": ctype,
                "category": "DEMOGRAPHICS",
                "entity": "Age",
                "operator": "BETWEEN",
                "value": [int(m.group(1)), int(m.group(2))],
                "unit": "years",
                "timeframe": None,
                "raw_text": text,
            }
        m = re.search(r"age\s*(>=|≥|at least)\s*(\d+)", low)
        if m:
            return {
                "criterion_id": cid,
                "type": ctype,
                "category": "DEMOGRAPHICS",
                "entity": "Age",
                "operator": "GTE",
                "value": int(m.group(2)),
                "unit": "years",
                "timeframe": None,
                "raw_text": text,
            }

        # HbA1c range or threshold
        if "hba1c" in low:
            mb = re.search(r"(\d+(?:\.\d+)?)\s*%?\s*(?:to|and|-)\s*(\d+(?:\.\d+)?)\s*%", low)
            if mb:
                return {
                    "criterion_id": cid,
                    "type": ctype,
                    "category": "LAB",
                    "entity": "HbA1c",
                    "operator": "BETWEEN",
                    "value": [float(mb.group(1)), float(mb.group(2))],
                    "unit": "%",
                    "timeframe": "last 6 months" if "6 month" in low else None,
                    "raw_text": text,
                }
            mt = re.search(r"(<=|>=|<|>)\s*(\d+(?:\.\d+)?)\s*%", low)
            if mt:
                op_map = {"<=": "LTE", ">=": "GTE", "<": "LT", ">": "GT"}
                return {
                    "criterion_id": cid,
                    "type": ctype,
                    "category": "LAB",
                    "entity": "HbA1c",
                    "operator": op_map[mt.group(1)],
                    "value": float(mt.group(2)),
                    "unit": "%",
                    "timeframe": None,
                    "raw_text": text,
                }

        # eGFR
        if "egfr" in low:
            mt = re.search(r"(<=|>=|<|>)\s*(\d+(?:\.\d+)?)", low)
            if mt:
                op_map = {"<=": "LTE", ">=": "GTE", "<": "LT", ">": "GT"}
                return {
                    "criterion_id": cid,
                    "type": ctype,
                    "category": "LAB",
                    "entity": "eGFR",
                    "operator": op_map[mt.group(1)],
                    "value": float(mt.group(2)),
                    "unit": "mL/min/1.73m2",
                    "timeframe": None,
                    "raw_text": text,
                }

        # ECOG performance status (unstructured clinical assessment)
        if "ecog" in low:
            m_ecog = re.search(r"ecog[^\d]*(\d)\s*(?:to|or|-|–)\s*(\d)", low)
            val = [int(m_ecog.group(1)), int(m_ecog.group(2))] if m_ecog else 1
            op = "BETWEEN" if isinstance(val, list) else "LTE"
            return {
                "criterion_id": cid,
                "type": ctype,
                "category": "CLINICAL_ASSESSMENT",
                "entity": "ECOG Performance Status",
                "operator": op,
                "value": val,
                "unit": "score",
                "timeframe": None,
                "raw_text": text,
            }

        # Imaging criteria
        if any(k in low for k in ["ct scan", "chest ct", "radiology", "imaging", "mri", "measurable lesion", "ground-glass"]):
            entity = "Measurable Target Lesion on CT" if "measurable" in low else "Chest CT Findings"
            if "interstitial" in low or "fibrosis" in low:
                entity = "Interstitial Lung Disease on Imaging"
            return {
                "criterion_id": cid,
                "type": ctype,
                "category": "IMAGING",
                "entity": entity,
                "operator": "EXISTS",
                "value": True,
                "unit": None,
                "timeframe": "last 3 months" if "3 month" in low else None,
                "raw_text": text,
            }

        # Contraception / childbearing potential inclusion clauses are not active Pregnancy
        if any(k in low for k in ["childbearing potential", "contraception", "avoid pregnancy", "negative serum pregnancy"]):
            return {
                "criterion_id": cid,
                "type": ctype,
                "category": "CLINICAL_ASSESSMENT",
                "entity": "Contraception / Pregnancy Testing Compliance",
                "operator": "EXISTS",
                "value": True,
                "unit": None,
                "timeframe": None,
                "raw_text": text,
            }

        # Specific known conditions
        condition_patterns = [
            ("type 2 diabetes", "Type 2 Diabetes Mellitus"),
            ("heart failure", "Heart Failure"),
            ("nyha", "Decompensated Heart Failure"),
            ("non-small cell lung cancer", "Non-Small Cell Lung Cancer"),
            ("nsclc", "Non-Small Cell Lung Cancer"),
            ("hypertension", "Hypertension"),
            ("chronic kidney disease", "Chronic Kidney Disease"),
            ("pregnancy", "Pregnancy"),
            ("pregnant", "Pregnancy"),
            ("diabetic retinopathy", "Proliferative Diabetic Retinopathy"),
            ("brain metastas", "Brain Metastases"),
            ("covid-19", "COVID-19"),
            ("sars-cov-2", "COVID-19"),
        ]
        for pat, norm in condition_patterns:
            if pat in low:
                category = "CLINICAL_ASSESSMENT" if "nyha" in low else "CONDITION"
                return {
                    "criterion_id": cid,
                    "type": ctype,
                    "category": category,
                    "entity": norm,
                    "operator": "EXISTS",
                    "value": True,
                    "unit": None,
                    "timeframe": "last 6 months" if "6 month" in low else None,
                    "raw_text": text,
                }

        # Specific medications
        med_patterns = [
            ("metformin", "Metformin"),
            ("insulin", "Insulin"),
            ("pembrolizumab", "Pembrolizumab"),
            ("remdesivir", "Remdesivir"),
            ("semaglutide", "Semaglutide"),
        ]
        for pat, norm in med_patterns:
            if pat in low:
                return {
                    "criterion_id": cid,
                    "type": ctype,
                    "category": "MEDICATION",
                    "entity": norm,
                    "operator": "EXISTS",
                    "value": True,
                    "unit": None,
                    "timeframe": "last 3 months" if "3 month" in low else None,
                    "raw_text": text,
                }

        return {
            "criterion_id": cid,
            "type": ctype,
            "category": "OTHER",
            "entity": text[:60],
            "operator": "EXISTS",
            "value": True,
            "unit": None,
            "timeframe": None,
            "raw_text": text,
        }

    def _mock_verify_unstructured(self, user_prompt: str) -> str:
        stmt_match = re.search(
            r"Eligibility Statement to Verify:\s*(.+?)\n\s*\nPatient-Scoped Clinical Document Excerpts:",
            user_prompt,
            re.DOTALL,
        )
        statement = stmt_match.group(1).strip() if stmt_match else ""
        stmt_low = statement.lower()

        chunks: List[Dict[str, str]] = []
        for m in re.finditer(
            r"\[(DOC-[^\s|]+)\s*\|\s*([^|]+?)\s*\|\s*([^\]]+?)\]\s*\n(.*?)(?=\n\[DOC-|\Z)",
            user_prompt,
            re.DOTALL,
        ):
            chunks.append(
                {
                    "doc_id": m.group(1).strip(),
                    "doc_type": m.group(2).strip(),
                    "doc_date": m.group(3).strip(),
                    "text": m.group(4).strip(),
                }
            )

        if not chunks:
            return json.dumps(
                {
                    "status": "INSUFFICIENT_DATA",
                    "confidence": 0.15,
                    "reasoning": "No patient-scoped clinical notes or reports were retrieved for this criterion.",
                    "quoted_snippets": [],
                }
            )

        combined = "\n".join(c["text"] for c in chunks)
        comb_low = combined.lower()

        def pick_snippet(keywords: List[str]) -> List[Dict[str, str]]:
            for c in chunks:
                cl = c["text"].lower()
                if any(k in cl for k in keywords):
                    return [
                        {
                            "doc_id": c["doc_id"],
                            "doc_type": c["doc_type"],
                            "doc_date": c["doc_date"],
                            "excerpt": c["text"][:220],
                        }
                    ]
            return []

        # ECOG evaluation
        if "ecog" in stmt_low:
            m_ecog = re.search(r"ecog(?:\s+performance\s+status)?\s*(?:of|score|=|:)?\s*(\d)", comb_low)
            if m_ecog:
                score = int(m_ecog.group(1))
                m_range = re.search(r"between\s*(\d)\s*and\s*(\d)", stmt_low)
                low_b, high_b = (int(m_range.group(1)), int(m_range.group(2))) if m_range else (0, 1)
                status = "MATCH" if low_b <= score <= high_b else "NO_MATCH"
                return json.dumps(
                    {
                        "status": status,
                        "confidence": 0.91,
                        "reasoning": f"Clinical note documents ECOG performance status {score}, which "
                        + (f"falls within [{low_b}, {high_b}]." if status == "MATCH" else f"is outside [{low_b}, {high_b}]."),
                        "quoted_snippets": pick_snippet(["ecog"]),
                    }
                )

        # HbA1c narrative verification
        if "hba1c" in stmt_low:
            m_val = re.search(r"hba1c[^\d]*(\d+(?:\.\d+)?)\s*%", comb_low)
            if m_val:
                val = float(m_val.group(1))
                m_range = re.search(r"between\s*(\d+(?:\.\d+)?)\s*%?\s*and\s*(\d+(?:\.\d+)?)", stmt_low)
                if m_range:
                    lo, hi = float(m_range.group(1)), float(m_range.group(2))
                    ok = lo <= val <= hi
                    return json.dumps(
                        {
                            "status": "MATCH" if ok else "NO_MATCH",
                            "confidence": 0.93,
                            "reasoning": f"Lab/progress note records HbA1c of {val}% vs. required range [{lo}%, {hi}%].",
                            "quoted_snippets": pick_snippet(["hba1c"]),
                        }
                    )
                _, op, thresh = _parse_numeric_criterion(stmt_low)
                if op:
                    ok = (
                        (val <= thresh if op == "<=" else False)
                        or (val >= thresh if op == ">=" else False)
                        or (val < thresh if op == "<" else False)
                        or (val > thresh if op == ">" else False)
                    )
                    return json.dumps(
                        {
                            "status": "MATCH" if ok else "NO_MATCH",
                            "confidence": 0.92,
                            "reasoning": f"Documented HbA1c {val}% evaluated against {op} {thresh}%.",
                            "quoted_snippets": pick_snippet(["hba1c"]),
                        }
                    )

        # Heart failure / NYHA
        if "heart failure" in stmt_low or "nyha" in stmt_low:
            neg_pats = ["no history of heart failure", "no heart failure", "denies heart failure", "negative for heart failure", "without heart failure"]
            pos_pats = ["decompensated heart failure", "active heart failure", "chronic heart failure", "nyha class iii", "nyha class iv", "acute heart failure", "congestive heart failure", "chf"]
            if any(p in comb_low for p in pos_pats):
                return json.dumps(
                    {
                        "status": "MATCH",
                        "confidence": 0.94,
                        "reasoning": "Clinical documentation explicitly indicates active or decompensated heart failure.",
                        "quoted_snippets": pick_snippet(pos_pats),
                    }
                )
            if any(p in comb_low for p in neg_pats):
                return json.dumps(
                    {
                        "status": "NO_MATCH",
                        "confidence": 0.89,
                        "reasoning": "Clinical note explicitly denies history of heart failure.",
                        "quoted_snippets": pick_snippet(neg_pats),
                    }
                )

        # Measurable target lesion on CT
        if "measurable" in stmt_low or "target lesion" in stmt_low:
            if "no measurable" in comb_low:
                return json.dumps(
                    {
                        "status": "NO_MATCH",
                        "confidence": 0.9,
                        "reasoning": "Radiology report explicitly states no measurable target lesions.",
                        "quoted_snippets": pick_snippet(["no measurable"]),
                    }
                )
            if any(k in comb_low for k in ["measurable", "recist", "target lesion"]):
                return json.dumps(
                    {
                        "status": "MATCH",
                        "confidence": 0.92,
                        "reasoning": "Radiology report confirms RECIST-measurable target lesion(s) on CT.",
                        "quoted_snippets": pick_snippet(["measurable", "recist", "target lesion"]),
                    }
                )

        # Interstitial lung disease / fibrosis
        if "interstitial" in stmt_low or "fibrosis" in stmt_low:
            if any(k in comb_low for k in ["no interstitial", "no evidence of ild", "no pulmonary fibrosis", "clear lung"]):
                return json.dumps(
                    {
                        "status": "NO_MATCH",
                        "confidence": 0.88,
                        "reasoning": "Imaging report finds no evidence of interstitial lung disease.",
                        "quoted_snippets": pick_snippet(["no interstitial", "no evidence of ild", "clear lung"]),
                    }
                )
            if any(k in comb_low for k in ["interstitial lung disease", "pulmonary fibrosis", "ild"]):
                return json.dumps(
                    {
                        "status": "MATCH",
                        "confidence": 0.91,
                        "reasoning": "Radiology report identifies interstitial lung disease / fibrosis.",
                        "quoted_snippets": pick_snippet(["interstitial", "fibrosis", "ild"]),
                    }
                )

        # Brain metastases
        if "brain metastas" in stmt_low:
            if any(k in comb_low for k in ["no brain metastas", "no intracranial metastas", "negative for brain metastas"]):
                return json.dumps(
                    {
                        "status": "NO_MATCH",
                        "confidence": 0.9,
                        "reasoning": "MRI/radiology report shows no evidence of brain metastases.",
                        "quoted_snippets": pick_snippet(["brain metastas", "intracranial"]),
                    }
                )
            if any(k in comb_low for k in ["brain metastas", "intracranial lesion"]):
                return json.dumps(
                    {
                        "status": "MATCH",
                        "confidence": 0.93,
                        "reasoning": "Imaging/clinical note documents active brain metastases.",
                        "quoted_snippets": pick_snippet(["brain metastas", "intracranial lesion"]),
                    }
                )

        # Retinopathy
        if "retinopathy" in stmt_low:
            if any(k in comb_low for k in ["proliferative diabetic retinopathy", "active retinopathy"]):
                return json.dumps(
                    {
                        "status": "MATCH",
                        "confidence": 0.92,
                        "reasoning": "Clinical note documents proliferative diabetic retinopathy.",
                        "quoted_snippets": pick_snippet(["retinopathy"]),
                    }
                )
            if "no retinopathy" in comb_low or "no diabetic retinopathy" in comb_low:
                return json.dumps(
                    {
                        "status": "NO_MATCH",
                        "confidence": 0.88,
                        "reasoning": "Ophthalmology/progress note rules out diabetic retinopathy.",
                        "quoted_snippets": pick_snippet(["retinopathy"]),
                    }
                )

        # eGFR narrative fallback
        if "egfr" in stmt_low:
            m_egfr = re.search(r"egfr[^\d]*(\d+(?:\.\d+)?)", comb_low)
            if m_egfr:
                val = float(m_egfr.group(1))
                _, op, thresh = _parse_numeric_criterion(stmt_low)
                if op:
                    ok = (
                        (val >= thresh if op == ">=" else False)
                        or (val > thresh if op == ">" else False)
                        or (val <= thresh if op == "<=" else False)
                        or (val < thresh if op == "<" else False)
                    )
                    return json.dumps(
                        {
                            "status": "MATCH" if ok else "NO_MATCH",
                            "confidence": 0.88,
                            "reasoning": f"Note documents eGFR of {val} mL/min/1.73m2 against {op} {thresh}.",
                            "quoted_snippets": pick_snippet(["egfr"]),
                        }
                    )

        # COVID-19 / SARS-CoV-2
        if "covid" in stmt_low or "sars-cov-2" in stmt_low:
            if any(k in comb_low for k in ["positive for sars-cov-2", "confirmed covid-19", "pcr positive"]):
                return json.dumps(
                    {
                        "status": "MATCH",
                        "confidence": 0.92,
                        "reasoning": "Lab/admission note confirms SARS-CoV-2 / COVID-19 infection.",
                        "quoted_snippets": pick_snippet(["sars-cov-2", "covid"]),
                    }
                )
            if any(k in comb_low for k in ["negative for sars-cov-2", "pcr negative"]):
                return json.dumps(
                    {
                        "status": "NO_MATCH",
                        "confidence": 0.9,
                        "reasoning": "Lab report shows negative SARS-CoV-2 PCR.",
                        "quoted_snippets": pick_snippet(["sars-cov-2", "covid"]),
                    }
                )

        # Metformin / medication narrative fallback
        for med in ["metformin", "insulin", "pembrolizumab", "remdesivir"]:
            if med in stmt_low:
                if f"no {med}" in comb_low or f"not taking {med}" in comb_low or f"stopped {med}" in comb_low:
                    return json.dumps(
                        {
                            "status": "NO_MATCH",
                            "confidence": 0.85,
                            "reasoning": f"Clinical note indicates patient is not currently taking {med.title()}.",
                            "quoted_snippets": pick_snippet([med]),
                        }
                    )
                if med in comb_low:
                    return json.dumps(
                        {
                            "status": "MATCH",
                            "confidence": 0.86,
                            "reasoning": f"Clinical note documents active use of {med.title()}.",
                            "quoted_snippets": pick_snippet([med]),
                        }
                    )

        return json.dumps(
            {
                "status": "INSUFFICIENT_DATA",
                "confidence": 0.35,
                "reasoning": "Retrieved clinical excerpts do not contain definitive evidence for this criterion.",
                "quoted_snippets": [],
            }
        )
