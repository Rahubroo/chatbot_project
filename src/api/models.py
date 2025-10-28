"""Pydantic models for API requests and responses."""

from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from datetime import datetime


class ChatRequest(BaseModel):
    """Request model for chat endpoint."""
    session_id: str = Field(..., description="Session identifier")
    message: str = Field(..., description="User's message")
    user_type: str = Field(default="human", description="Type of user (human or agent)")


class ChatResponse(BaseModel):
    """Response model for chat endpoint."""
    success: bool = Field(..., description="Whether the request was successful")
    response: str = Field(..., description="Bot's response")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Response metadata")
    error: Optional[str] = Field(None, description="Error message if unsuccessful")


class AgentQueryRequest(BaseModel):
    """Request model for agent-to-agent query endpoint."""
    query: str = Field(..., description="Natural language query")
    agent_id: str = Field(..., description="Identifier of the requesting agent")
    return_structured: bool = Field(default=False, description="Whether to return structured data")
    session_id: Optional[str] = Field(None, description="Optional session identifier")


class StructuredData(BaseModel):
    """Structured data item for agent responses."""
    metric: str = Field(..., description="Metric name")
    value: float = Field(..., description="Metric value")
    unit: str = Field(..., description="Unit of measurement")
    quarter: Optional[str] = Field(None, description="Time period")
    change_pct: Optional[float] = Field(None, description="Percentage change")


class AgentQueryResponse(BaseModel):
    """Response model for agent-to-agent query endpoint."""
    success: bool = Field(..., description="Whether the request was successful")
    answer: str = Field(..., description="Natural language answer")
    structured_data: Optional[List[StructuredData]] = Field(None, description="Structured data if requested")
    key_insights: Optional[List[str]] = Field(None, description="Key insights from the data")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Response metadata")
    error: Optional[str] = Field(None, description="Error message if unsuccessful")


class SessionRequest(BaseModel):
    """Request model for creating new sessions."""
    user_type: str = Field(default="human", description="Type of user (human or agent)")


class SessionResponse(BaseModel):
    """Response model for session creation."""
    session_id: str = Field(..., description="Created session identifier")
    expires_in: int = Field(..., description="Session expiry time in seconds")


class DatasetInfo(BaseModel):
    """Information about available datasets."""
    available_datasets: List[str] = Field(..., description="List of available datasets")
    metric_categories: List[str] = Field(..., description="Available metric categories")
    available_quarters: List[str] = Field(..., description="Available time periods")
    sample_questions: List[str] = Field(..., description="Example questions users can ask")


class HealthResponse(BaseModel):
    """Health check response."""
    status: str = Field(..., description="Service status")
    bigquery_connected: bool = Field(..., description="Whether BigQuery is connected")
    timestamp: str = Field(..., description="Health check timestamp")
    version: str = Field(..., description="Application version")
