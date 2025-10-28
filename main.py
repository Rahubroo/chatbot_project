"""Main application entry point."""

import sys
import logging
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

from src.config import config
from src.database import bigquery_client

# Configure logging
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    """Main application entry point."""
    logger.info("Starting BigQuery Chatbot System...")
    
    try:
        # Validate configuration
        config.validate()
        logger.info("Configuration validated successfully")
        
        # Test BigQuery connection
        if bigquery_client.test_connection():
            logger.info("BigQuery connection successful")
        else:
            logger.error("BigQuery connection failed")
            return False
        
        # Start the FastAPI application
        import uvicorn
        from src.api.main import app
        
        logger.info("Starting FastAPI server...")
        uvicorn.run(
            app,
            host="0.0.0.0",
            port=9000,
            log_level=config.LOG_LEVEL.lower()
        )
        
    except Exception as e:
        logger.error(f"Application startup failed: {e}")
        return False


if __name__ == "__main__":
    success = main()
    if not success:
        sys.exit(1)
