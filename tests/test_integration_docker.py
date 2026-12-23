"""End-to-end integration test against Dockerized Neo4j + Milvus Standalone.

Run manually after `make bootstrap`:
    pytest -m integration
"""

import pytest

from classifier.rule_classifier import RuleBasedCriteriaClassifier
from core.config import get_settings
from cypher_builder.compiler import CypherQueryBuilder
from ingestion.clinicaltrials_client import list_demo_trials
from llm_providers.factory import get_embedding_provider, get_llm_provider
from criteria_parser.criteria_parser import CriteriaParser
from rag_milvus.store import MilvusVectorStore
from rag_milvus.verifier import UnstructuredRAGVerifier
from reconciliation.engine import HybridMatchingEngine
from reconciliation.neo4j_adapter import Neo4jGraphAdapter


@pytest.mark.integration
def test_end_to_end_docker_neo4j_and_milvus():
    cfg = get_settings()
    llm = get_llm_provider(cfg)
    embedder = get_embedding_provider(cfg)
    graph = Neo4jGraphAdapter(settings=cfg)
    try:
        store = MilvusVectorStore(embedder=embedder, settings=cfg)
        engine = HybridMatchingEngine(
            parser=CriteriaParser(llm_provider=llm),
            classifier=RuleBasedCriteriaClassifier(),
            cypher_builder=CypherQueryBuilder(),
            graph_adapter=graph,
            rag_verifier=UnstructuredRAGVerifier(
                vector_store=store, llm_provider=llm, top_k=cfg.milvus_top_k
            ),
            settings=cfg,
        )
        trial = [t for t in list_demo_trials() if t.nct_id == "NCT05123456"][0]
        result = engine.run(trial)
        assert len(result.patients) > 0
    finally:
        graph.close()
