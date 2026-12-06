from typing import List

from pydantic import BaseModel


class SkillGapItem(BaseModel):
    skill: str
    level: str
    reason: str


class RoadmapDay(BaseModel):
    day: int
    focus: str
    action: str


class AIHiringAnalysisResponse(BaseModel):
    overall_performance_summary: str
    technical_strengths: List[str]
    technical_weaknesses: List[str]
    skill_gaps: List[str]
    recommended_topics: List[str]
    practical_exercises: List[str]
    preparation_roadmap: List[RoadmapDay]
    next_assessment_recommendation: str
    source: str
    overall_recommendation: str
    hiring_confidence: int
    technical_fit: str
    communication_fit: str
    integrity_risk: str
    leetcode_readiness: str
    strengths: List[str]
    weaknesses: List[str]
    recruiter_notes: str
    improvement_roadmap: List[str]
    skill_gap_analysis: List[SkillGapItem]
