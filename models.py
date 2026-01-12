"""
Data models for AMAR System agents
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel


class SubQuestion(BaseModel):
    """Represents a sub-question derived from the main research query"""
    id: str
    question: str
    priority: Optional[int] = None


class EvidenceItem(BaseModel):
    """Represents a piece of evidence (text chunk) from a paper"""
    sub_question_id: str
    text: str
    provenance: str  # e.g., "[paper.pdf:p3:c12]"
    score: Optional[float] = None  # Relevance score


class WriterInput(BaseModel):
    """Input data for the Writer Agent"""
    topic: str
    sub_questions: List[SubQuestion]
    evidence: List[EvidenceItem]


class WriterOutput(BaseModel):
    """Output from the Writer Agent"""
    review_text: str
    sections: Dict[str, str] = {
        "introduction": "",
        "key_findings": "",
        "comparisons": "",
        "gaps_and_open_questions": "",
        "conclusion": ""
    }