"""Custom tools for the LangChain agent."""

import json
import logging
from typing import Dict, Any, List
from langchain.tools import BaseTool
from pydantic import BaseModel, Field

from ..database import bigquery_client
from ..config import config

logger = logging.getLogger(__name__)


class BigQueryTool(BaseTool):
    """Tool for executing SQL queries on BigQuery."""
    
    name: str = "bigquery_executor"
    description: str = "Execute SQL queries on BigQuery and return results. Use this to get data from the database."
    
    class InputSchema(BaseModel):
        query: str = Field(description="SQL query to execute")
    
    def _run(self, query: str) -> str:
        """Execute SQL query and return results."""
        try:
            result = bigquery_client.execute_query(query)
            
            if result["success"]:
                # Format results for the agent
                if result["data"]:
                    # Convert to JSON string for the LLM
                    return json.dumps({
                        "status": "success",
                        "row_count": result["row_count"],
                        "data": result["data"]
                    })
                else:
                    return json.dumps({
                        "status": "success",
                        "row_count": 0,
                        "message": "Query executed successfully but returned no results"
                    })
            else:
                return json.dumps({
                    "status": "error",
                    "error": result["error"]
                })
                
        except Exception as e:
            logger.error(f"BigQuery tool error: {e}")
            return json.dumps({
                "status": "error",
                "error": str(e)
            })


class DataDescriptionTool(BaseTool):
    """Tool for describing available data and schema."""
    
    name: str = "data_descriptor"
    description: str = "Get information about available tables, columns, and data structure. Use this when users ask about what data is available."
    
    class InputSchema(BaseModel):
        table_name: str = Field(description="Name of the table to describe (optional, leave empty for all tables)")
    
    def _run(self, table_name: str = "") -> str:
        """Get data description."""
        try:
            if table_name:
                # Get specific table schema
                schema = bigquery_client.get_table_schema(table_name)
                return json.dumps(schema)
            else:
                # Get all available tables and basic info
                tables = bigquery_client.get_available_tables()
                categories = bigquery_client.get_metric_categories()
                quarters = bigquery_client.get_available_quarters()
                
                return json.dumps({
                    "available_tables": tables,
                    "metric_categories": categories,
                    "available_quarters": quarters,
                    "dataset": config.BIGQUERY_DATASET
                })
                
        except Exception as e:
            logger.error(f"Data description tool error: {e}")
            return json.dumps({
                "status": "error",
                "error": str(e)
            })


class MetricsExplainerTool(BaseTool):
    """Tool for explaining what specific metrics mean."""
    
    name: str = "metrics_explainer"
    description: str = "Explain what specific metrics mean and how they are calculated. Use this when users ask about metric definitions."
    
    class InputSchema(BaseModel):
        metric_name: str = Field(description="Name of the metric to explain")
    
    def _run(self, metric_name: str) -> str:
        """Explain a specific metric."""
        try:
            # Query metric definitions table
            query = f"""
            SELECT metric_name, description, calculation_method, category
            FROM `{config.GCP_PROJECT_ID}.{config.BIGQUERY_DATASET}.metric_definitions`
            WHERE LOWER(metric_name) LIKE LOWER('%{metric_name}%')
            """
            
            result = bigquery_client.execute_query(query)
            
            if result["success"] and result["data"]:
                return json.dumps({
                    "status": "success",
                    "definitions": result["data"]
                })
            else:
                return json.dumps({
                    "status": "not_found",
                    "message": f"No definition found for metric: {metric_name}"
                })
                
        except Exception as e:
            logger.error(f"Metrics explainer tool error: {e}")
            return json.dumps({
                "status": "error",
                "error": str(e)
            })


class ComprehensiveDataTool(BaseTool):
    """Tool for getting comprehensive data overview."""
    
    name: str = "comprehensive_data_overview"
    description: str = "Get complete overview of all data including tables, schemas, sample data, and statistics. Use this to show users what data is available."
    
    class InputSchema(BaseModel):
        overview_type: str = Field(description="Type of overview: 'full' for complete overview, 'summary' for quick summary")
    
    def _run(self, overview_type: str = "full") -> str:
        """Get comprehensive data overview."""
        try:
            overview = bigquery_client.get_comprehensive_data_overview()
            
            if "error" in overview:
                return json.dumps({
                    "status": "error",
                    "error": overview["error"]
                })
            
            return json.dumps({
                "status": "success",
                "overview": overview
            })
            
        except Exception as e:
            logger.error(f"Comprehensive data tool error: {e}")
            return json.dumps({
                "status": "error",
                "error": str(e)
            })


class QueryValidatorTool(BaseTool):
    """Tool for validating SQL queries before execution."""
    
    name: str = "query_validator"
    description: str = "Validate SQL queries for syntax and safety before execution."
    
    class InputSchema(BaseModel):
        query: str = Field(description="SQL query to validate")
    
    def _run(self, query: str) -> str:
        """Validate SQL query."""
        try:
            # Basic validation checks
            query_upper = query.upper().strip()
            
            # Check for dangerous operations
            dangerous_keywords = ["DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "CREATE"]
            for keyword in dangerous_keywords:
                if keyword in query_upper:
                    return json.dumps({
                        "status": "invalid",
                        "error": f"Query contains dangerous keyword: {keyword}"
                    })
            
            # Check for required table references
            if "quarterly_metrics" not in query_upper:
                return json.dumps({
                    "status": "warning",
                    "message": "Query should reference quarterly_metrics table"
                })
            
            return json.dumps({
                "status": "valid",
                "message": "Query appears to be safe for execution"
            })
            
        except Exception as e:
            logger.error(f"Query validator tool error: {e}")
            return json.dumps({
                "status": "error",
                "error": str(e)
            })
