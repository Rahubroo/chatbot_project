"""FastAPI application with chat and agent-to-agent endpoints."""

import logging
from typing import Dict, Any
from datetime import datetime

from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .models import (
    ChatRequest, ChatResponse, AgentQueryRequest, AgentQueryResponse,
    SessionRequest, SessionResponse, DatasetInfo, HealthResponse
)
from ..agents.simple_chat_agent import SimpleChatAgent as ChatAgent
from ..utils import session_manager
from ..database import bigquery_client
from ..config import config

# Configure logging
logging.basicConfig(level=getattr(logging, config.LOG_LEVEL))
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="BigQuery Chatbot API",
    description="Natural language interface for Airbnb metrics data",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize chat agent
chat_agent = ChatAgent()


def verify_api_key(x_api_key: str = Header(None)) -> str:
    """Verify API key for authentication."""
    if not x_api_key or x_api_key != config.API_KEY:
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API key"
        )
    return x_api_key


@app.get("/", response_model=Dict[str, str])
async def root():
    """Root endpoint with API information."""
    return {
        "message": "BigQuery Chatbot API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/v1/health"
    }


@app.get("/api/v1/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    try:
        # Test BigQuery connection
        bigquery_connected = bigquery_client.test_connection()
        
        return HealthResponse(
            status="healthy" if bigquery_connected else "degraded",
            bigquery_connected=bigquery_connected,
            timestamp=datetime.now().isoformat(),
            version="1.0.0"
        )
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return HealthResponse(
            status="unhealthy",
            bigquery_connected=False,
            timestamp=datetime.now().isoformat(),
            version="1.0.0"
        )


@app.post("/api/v1/session/new", response_model=SessionResponse)
async def create_session(
    request: SessionRequest,
    api_key: str = Depends(verify_api_key)
):
    """Create a new chat session."""
    try:
        session_id = session_manager.create_session(request.user_type)
        return SessionResponse(
            session_id=session_id,
            expires_in=config.SESSION_TIMEOUT
        )
    except Exception as e:
        logger.error(f"Failed to create session: {e}")
        raise HTTPException(status_code=500, detail="Failed to create session")


@app.delete("/api/v1/session/{session_id}")
async def delete_session(
    session_id: str,
    api_key: str = Depends(verify_api_key)
):
    """Delete a chat session."""
    try:
        success = session_manager.delete_session(session_id)
        if not success:
            raise HTTPException(status_code=404, detail="Session not found")
        return {"message": "Session deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete session {session_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete session")


@app.post("/api/v1/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    api_key: str = Depends(verify_api_key)
):
    """Main chat endpoint for human users and agents."""
    try:
        # Validate session
        if not session_manager.is_session_valid(request.session_id):
            raise HTTPException(status_code=401, detail="Session expired or invalid")
        
        # Process chat message
        result = chat_agent.chat(request.message, request.session_id)
        
        # Update session with message count
        session_manager.update_session(request.session_id, {
            "message_count": session_manager.get_session(request.session_id).get("message_count", 0) + 1
        })
        
        return ChatResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Chat processing failed: {e}")
        return ChatResponse(
            success=False,
            response="I apologize, but I encountered an error processing your request.",
            error=str(e)
        )


@app.post("/api/v1/agent/query", response_model=AgentQueryResponse)
async def agent_query(
    request: AgentQueryRequest,
    api_key: str = Depends(verify_api_key)
):
    """Agent-to-agent query endpoint with structured data support."""
    try:
        # Create or validate session
        session_id = request.session_id or session_manager.create_session("agent")
        
        # Validate session if provided
        if request.session_id and not session_manager.is_session_valid(request.session_id):
            raise HTTPException(status_code=401, detail="Session expired or invalid")
        
        # Process query
        result = chat_agent.chat(request.query, session_id)
        
        if not result["success"]:
            return AgentQueryResponse(
                success=False,
                answer=result["response"],
                error=result.get("error")
            )
        
        # Format response for agents
        response = AgentQueryResponse(
            success=True,
            answer=result["response"],
            metadata={
                "agent_id": request.agent_id,
                "session_id": session_id,
                "timestamp": datetime.now().isoformat()
            }
        )
        
        # Add structured data if requested
        if request.return_structured:
            # This would be enhanced to extract structured data from the query results
            # For now, return basic structure
            response.structured_data = []
            response.key_insights = ["Data processed successfully"]
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Agent query processing failed: {e}")
        return AgentQueryResponse(
            success=False,
            answer="I encountered an error processing your query.",
            error=str(e)
        )


@app.get("/api/v1/datasets", response_model=DatasetInfo)
async def get_datasets(api_key: str = Depends(verify_api_key)):
    """Get information about available datasets."""
    try:
        # Get available data information
        from ..agents.tools import DataDescriptionTool
        tool = DataDescriptionTool()
        data_info = tool._run("")
        
        import json
        data_dict = json.loads(data_info)
        
        return DatasetInfo(
            available_datasets=[config.BIGQUERY_DATASET],
            metric_categories=data_dict.get("metric_categories", []),
            available_quarters=data_dict.get("available_quarters", []),
            sample_questions=[
                "What was our revenue in Q2 2024?",
                "How many bookings did we have last quarter?",
                "Compare revenue between Q1 and Q2 2024",
                "What are our top performing metrics this year?",
                "Show me occupancy rates by quarter"
            ]
        )
        
    except Exception as e:
        logger.error(f"Failed to get dataset info: {e}")
        raise HTTPException(status_code=500, detail="Failed to get dataset information")


@app.get("/api/v1/session/{session_id}/stats")
async def get_session_stats(
    session_id: str,
    api_key: str = Depends(verify_api_key)
):
    """Get session statistics."""
    try:
        session_data = session_manager.get_session(session_id)
        if not session_data:
            raise HTTPException(status_code=404, detail="Session not found")
        
        return {
            "session_id": session_id,
            "user_type": session_data.get("user_type"),
            "message_count": session_data.get("message_count", 0),
            "created_at": session_data.get("created_at"),
            "last_activity": session_data.get("last_activity"),
            "status": session_data.get("status")
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get session stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to get session statistics")


# Error handlers
@app.exception_handler(404)
async def not_found_handler(request, exc):
    return JSONResponse(
        status_code=404,
        content={"detail": "Endpoint not found"}
    )


@app.exception_handler(500)
async def internal_error_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
