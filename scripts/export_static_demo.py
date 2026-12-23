"""Export static JSON snapshots of the entire TrialMatch Clinical pipeline
into `frontend/public/demo-data/` so GitHub Pages can run the complete workflow
client-side with zero backend, Neo4j, or Milvus required.
"""

from __future__ import annotations

import base64
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from classifier.rule_classifier import RuleBasedCriteriaClassifier  # noqa: E402
from core.config import DeploymentMode, Settings  # noqa: E402
from criteria_parser.criteria_parser import CriteriaParser  # noqa: E402
from cypher_builder.compiler import CypherQueryBuilder  # noqa: E402
from ingestion.clinicaltrials_client import list_demo_trials  # noqa: E402
from llm_providers.mock import MockEmbeddingProvider, MockLLMProvider  # noqa: E402
from rag_milvus.chunker import chunk_clinical_document  # noqa: E402
from rag_milvus.store import InMemoryVectorStore  # noqa: E402
from rag_milvus.verifier import UnstructuredRAGVerifier  # noqa: E402
from reconciliation.engine import HybridMatchingEngine  # noqa: E402
from reconciliation.neo4j_adapter import InMemoryGraphAdapter  # noqa: E402
from scripts.generate_synthetic_data import OUTPUT_DIR, build_synthetic_dataset  # noqa: E402

STATIC_DIR = ROOT / "frontend" / "public" / "demo-data"


def main() -> int:
    STATIC_DIR.mkdir(parents=True, exist_ok=True)
    patients_path = OUTPUT_DIR / "patients.json"
    docs_path = OUTPUT_DIR / "documents.json"
    if patients_path.exists() and docs_path.exists():
        patients = json.loads(patients_path.read_text(encoding="utf-8"))
        documents = json.loads(docs_path.read_text(encoding="utf-8"))
    else:
        patients, documents = build_synthetic_dataset(seed=42)

    embedder = MockEmbeddingProvider(dimension=384)
    llm = MockLLMProvider()
    vec = InMemoryVectorStore(embedder=embedder)
    for doc in documents:
        vec.upsert_chunks(chunk_clinical_document(doc))

    cfg = Settings(
        deployment_mode=DeploymentMode.SOVEREIGN,
        llm_provider="mock",
        embedding_provider="mock",
        data_backend="static_cache",
    )
    engine = HybridMatchingEngine(
        parser=CriteriaParser(llm_provider=llm),
        classifier=RuleBasedCriteriaClassifier(),
        cypher_builder=CypherQueryBuilder(),
        graph_adapter=InMemoryGraphAdapter(patients=patients),
        rag_verifier=UnstructuredRAGVerifier(vector_store=vec, llm_provider=llm, top_k=4),
        settings=cfg,
    )

    # 1. Health snapshot
    (STATIC_DIR / "health.json").write_text(
        json.dumps(
            {
                "status": "ok",
                "deployment_mode": "sovereign",
                "mode_label": "Static Demo Cache (Offline)",
                "llm_provider": "mock",
                "embedding_provider": "mock",
                "data_backend": "static_cache",
                "prompt_adapter": "default",
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    # 2. Demo trials list
    trials = list_demo_trials()
    (STATIC_DIR / "trials.json").write_text(
        json.dumps([t.model_dump(mode="json") for t in trials], indent=2),
        encoding="utf-8",
    )

    # 3. Pre-computed match results for every demo trial
    for t in trials:
        res = engine.run(trial=t, force_fallback=(t.nct_id == "NCT05123456"))
        out = STATIC_DIR / f"match_{t.nct_id}.json"
        out.write_text(json.dumps(res.model_dump(mode="json"), indent=2), encoding="utf-8")
        print(f"Exported {out.name}: {len(res.classified_criteria)} criteria, {len(res.patients)} patients")

    # 4. Full enriched patient EHR profiles
    patients_out = STATIC_DIR / "patients"
    patients_out.mkdir(parents=True, exist_ok=True)
    for p in patients:
        (patients_out / f"{p['patient_id']}.json").write_text(
            json.dumps(p, indent=2), encoding="utf-8"
        )
    print(f"Exported {len(patients)} patient profiles to {patients_out}")

    # 5. Copy synthetic clinical PDFs + base64 JSON wrappers (so IDM never intercepts!)
    pdf_src = OUTPUT_DIR / "pdfs"
    docs_out = STATIC_DIR / "documents"
    docs_out.mkdir(parents=True, exist_ok=True)
    if pdf_src.exists():
        count = 0
        for pdf_file in sorted(pdf_src.glob("*.pdf")):
            doc_id = pdf_file.stem
            b64 = base64.b64encode(pdf_file.read_bytes()).decode("ascii")
            (docs_out / f"{doc_id}.json").write_text(
                json.dumps({"doc_id": doc_id, "pdf_base64": b64}),
                encoding="utf-8",
            )
            count += 1
        print(f"Exported {count} base64 PDF snapshots to {docs_out}")

    # Also ensure raw pdf dir copy isn't lingering
    return 0


if __name__ == "__main__":
    sys.exit(main())
