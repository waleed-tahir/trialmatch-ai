"""Strict identifier validation & safe database filter builders (TM-06)."""

from __future__ import annotations

import re

SAFE_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
SAFE_NCT_PATTERN = re.compile(r"^NCT\d{8}$", re.IGNORECASE)
SAFE_DOC_ID_PATTERN = re.compile(r"^DOC-[A-Za-z0-9-]{1,60}$", re.IGNORECASE)


class InvalidIdentifierError(ValueError):
    """Raised when an identifier fails strict allowlist validation."""


def validate_identifier(value: str, field_name: str = "identifier") -> str:
    """Validate an identifier against strict alphanumeric/underscore/hyphen allowlist."""
    if not isinstance(value, str):
        raise InvalidIdentifierError(f"Invalid {field_name}: expected string.")
    cleaned = value.strip()
    if not SAFE_ID_PATTERN.match(cleaned):
        raise InvalidIdentifierError(
            f"Invalid {field_name} '{value}': only letters, digits, '_' and '-' (1-64 chars) are allowed."
        )
    return cleaned


def validate_patient_id(patient_id: str) -> str:
    return validate_identifier(patient_id, field_name="patient_id")


def validate_criterion_id(criterion_id: str) -> str:
    return validate_identifier(criterion_id, field_name="criterion_id")


def validate_nct_id(nct_id: str) -> str:
    if not isinstance(nct_id, str):
        raise InvalidIdentifierError("Invalid nct_id: expected string.")
    cleaned = nct_id.strip().upper()
    if not SAFE_NCT_PATTERN.match(cleaned):
        raise InvalidIdentifierError(
            f"Invalid nct_id '{nct_id}': expected format NCT########."
        )
    return cleaned


def validate_doc_id(doc_id: str) -> str:
    if not isinstance(doc_id, str):
        raise InvalidIdentifierError("Invalid doc_id: expected string.")
    cleaned = doc_id.strip()
    if ".." in cleaned or "/" in cleaned or "\\" in cleaned or not SAFE_DOC_ID_PATTERN.match(cleaned):
        raise InvalidIdentifierError(
            f"Invalid doc_id '{doc_id}': expected format DOC-<id> with no path separators."
        )
    return cleaned


def build_milvus_patient_filter(patient_id: str) -> str:
    """Build a guaranteed-safe Milvus scalar equality filter for strict patient isolation."""
    safe_pid = validate_patient_id(patient_id)
    return f'patient_id == "{safe_pid}"'
