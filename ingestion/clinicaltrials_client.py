"""Client for ClinicalTrials.gov API v2 with local cached/mock fallback."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Optional

import httpx

from core.config import Settings, get_settings
from core.models import TrialMetadata

DEMO_TRIALS_PATH = Path(__file__).parent / "mock_trials.json"
NCT_REGEX = re.compile(r"^NCT\d{8}$", re.IGNORECASE)


def _load_demo_trials() -> Dict[str, TrialMetadata]:
    if not DEMO_TRIALS_PATH.exists():
        return {}
    with DEMO_TRIALS_PATH.open("r", encoding="utf-8") as fh:
        raw = json.load(fh)
    return {item["nct_id"].upper(): TrialMetadata(**item) for item in raw}


def list_demo_trials() -> List[TrialMetadata]:
    return list(_load_demo_trials().values())


class ClinicalTrialsClient:
    """Fetches study metadata & eligibilityCriteria from ClinicalTrials.gov API v2."""

    def __init__(self, settings: Optional[Settings] = None, timeout: float = 12.0) -> None:
        self.settings = settings or get_settings()
        self.timeout = timeout
        self._demo_cache = _load_demo_trials()

    def fetch_trial(self, nct_id: str, prefer_mock: bool = False) -> TrialMetadata:
        normalized = nct_id.strip().upper()
        if not NCT_REGEX.match(normalized):
            raise ValueError(f"Invalid NCT ID format '{nct_id}'. Expected e.g. NCT04280705.")

        if prefer_mock and normalized in self._demo_cache:
            return self._demo_cache[normalized]

        url = f"{self.settings.clinicaltrials_api_base.rstrip('/')}/{normalized}"
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.get(url)
                resp.raise_for_status()
                return self._parse_v2_payload(normalized, resp.json())
        except Exception as exc:
            if self.settings.allow_mock_trial_fallback and normalized in self._demo_cache:
                return self._demo_cache[normalized]
            raise RuntimeError(
                f"Failed to fetch trial '{normalized}' from ClinicalTrials.gov API v2: {exc}"
            ) from exc

    def _parse_v2_payload(self, nct_id: str, payload: dict) -> TrialMetadata:
        proto = payload.get("protocolSection", {})
        ident = proto.get("identificationModule", {})
        status_mod = proto.get("statusModule", {})
        design_mod = proto.get("designModule", {})
        cond_mod = proto.get("conditionsModule", {})
        sponsor_mod = proto.get("sponsorCollaboratorsModule", {})
        desc_mod = proto.get("descriptionModule", {})
        elig_mod = proto.get("eligibilityModule", {})

        return TrialMetadata(
            nct_id=ident.get("nctId", nct_id),
            title=ident.get("briefTitle") or ident.get("officialTitle") or nct_id,
            status=status_mod.get("overallStatus", "UNKNOWN"),
            phase=design_mod.get("phases", []),
            conditions=cond_mod.get("conditions", []),
            sponsor=sponsor_mod.get("leadSponsor", {}).get("name", "Unknown Sponsor"),
            brief_summary=desc_mod.get("briefSummary", ""),
            raw_eligibility_criteria=elig_mod.get("eligibilityCriteria", ""),
            source="clinicaltrials.gov",
        )
