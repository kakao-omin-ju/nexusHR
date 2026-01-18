from pydantic import BaseModel, Field
from uuid import UUID
from datetime import datetime
from typing import Optional


class PersonBase(BaseModel):
    display_name: str
    email: Optional[str] = None
    org_unit: Optional[str] = None
    role_title: Optional[str] = None


class PersonCreate(PersonBase):
    is_active: bool = True


class PersonResponse(PersonBase):
    person_id: UUID
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class ArtifactBase(BaseModel):
    source: str
    artifact_type: str
    key: str
    title: Optional[str] = None
    url: Optional[str] = None


class ArtifactResponse(ArtifactBase):
    artifact_id: UUID
    summary: Optional[str] = None
    occurred_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class SkillClaimResponse(BaseModel):
    claim_id: UUID
    person_id: UUID
    skill_key: str
    skill_label: Optional[str] = None
    status: str
    confidence: float
    verifier_note: Optional[str] = None

    class Config:
        from_attributes = True


class EvidenceInfo(BaseModel):
    artifact_id: Optional[UUID] = None
    artifact_type: Optional[str] = None
    title: Optional[str] = None
    url: Optional[str] = None
    strength: str = "indirect"


class CandidateRecommendation(BaseModel):
    person_id: UUID
    display_name: str
    role_title: Optional[str] = None
    match_score: float = Field(..., description="0-1 사이의 적합도 점수")
    matched_skills: list[str] = Field(default_factory=list, description="매칭된 스킬 목록")
    evidences: list[EvidenceInfo] = Field(default_factory=list, description="근거 목록")
    reasoning: str = Field(..., description="추천 이유")


class TeamRecommendation(BaseModel):
    team_score: float = Field(..., description="팀 조합 점수")
    members: list[CandidateRecommendation]
    collaboration_note: Optional[str] = Field(None, description="협업 이력 기반 코멘트")


class RecommendationRequest(BaseModel):
    project_description: str = Field(..., description="프로젝트 요구사항 설명")
    required_skills: list[str] = Field(default_factory=list, description="필요한 스킬 목록")
    team_size: int = Field(default=3, ge=1, le=10, description="필요한 팀 인원")
    prefer_collaboration: bool = Field(default=True, description="협업 이력 우선 여부")


class RecommendationResponse(BaseModel):
    request_id: UUID
    teams: list[TeamRecommendation]
    processing_note: Optional[str] = None
