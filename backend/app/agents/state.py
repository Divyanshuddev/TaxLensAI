from collections.abc import Callable
from typing import Any, TypedDict

from sqlalchemy.orm import Session

from app.schemas.audit import (
    ClassificationOutput,
    DocumentIntelligenceOutput,
    EvidenceValidationOutput,
    FinalReportOutput,
    ProposedFinding,
    RegulationResearchOutput,
    TaxResearchOutput,
)


class TaxLensGraphState(TypedDict, total=False):
    # Context inputs
    bill_id: str
    user_id: str
    db: Session
    allow_external_ai: bool
    language: str
    raw_text: str
    blocks: list[dict[str, Any]]
    ocr_engine: str
    existing_bill_overrides: dict[str, Any]
    existing_items: list[dict[str, Any]]
    progress_cb: Callable[[int, str, str], None]

    # Outputs passed between the 8 structured agents
    doc_intel: DocumentIntelligenceOutput
    classification: ClassificationOutput
    tax_research: TaxResearchOutput
    reg_research: RegulationResearchOutput
    calculations: dict[str, Any]
    proposed_findings: list[ProposedFinding]
    evidence_validation: EvidenceValidationOutput
    final_report: FinalReportOutput

    # Telemetry
    ai_provider_used: str | None
    tokens_used: int
    estimated_cost_usd: float
    ai_mode: str
    errors: list[str]
