from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime


class UserLogin(BaseModel):
    """User login request schema."""
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6, max_length=100)


class UserRegister(BaseModel):
    """User registration request schema."""
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6, max_length=100)
    email: str = Field(..., pattern=r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')


class Token(BaseModel):
    """JWT token response schema."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class UserResponse(BaseModel):
    """User information response schema."""
    username: str
    email: str


class DataSource(BaseModel):
    """Schema for a data source reference."""
    title: str
    url: str
    snippet: Optional[str] = None


class AnalysisMetadata(BaseModel):
    """Metadata about the analysis process."""
    sector: str
    generated_at: str
    sources_analyzed: int
    articles_analyzed: int
    status: str
    cached: bool = False


class AnalysisResponse(BaseModel):
    """Response schema for sector analysis."""
    sector: str
    report: str = Field(..., description="Markdown formatted analysis report")
    metadata: AnalysisMetadata
    sources: Optional[List[DataSource]] = None
    raw_data: Optional[dict] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "sector": "pharmaceuticals",
                "report": "# Trade Opportunities Report: Pharmaceuticals Sector\n\n...",
                "metadata": {
                    "sector": "pharmaceuticals",
                    "generated_at": "2026-01-14T10:30:00",
                    "sources_analyzed": 8,
                    "articles_analyzed": 5,
                    "status": "success",
                    "cached": False
                },
                "sources": [
                    {
                        "title": "India Pharma Exports Grow 12%",
                        "url": "https://example.com/news",
                        "snippet": "Indian pharmaceutical exports..."
                    }
                ]
            }
        }


class RateLimitInfo(BaseModel):
    """Rate limit information schema."""
    requests_remaining: int
    requests_limit: int
    period_seconds: int


class ErrorResponse(BaseModel):
    """Error response schema."""
    error: str
    detail: str
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class HealthResponse(BaseModel):
    """Health check response schema."""
    status: str
    timestamp: str
    version: str = "1.0.0"


class SectorsListResponse(BaseModel):
    """Response schema for available sectors list."""
    sectors: List[str]
    total: int
    description: str = "List of available sectors for analysis"
