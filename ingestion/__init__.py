"""Stage 1: ClinicalTrials.gov API v2 ingestion with offline fallback."""

from ingestion.clinicaltrials_client import ClinicalTrialsClient, list_demo_trials

__all__ = ["ClinicalTrialsClient", "list_demo_trials"]
