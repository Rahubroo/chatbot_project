"""BigQuery client for executing queries and managing connections."""

import json
import logging
from typing import Dict, List, Any, Optional
from google.cloud import bigquery
from google.cloud.exceptions import NotFound
from google.oauth2 import service_account

from ..config import config

logger = logging.getLogger(__name__)


class BigQueryClient:
    """BigQuery client wrapper with error handling and query optimization."""
    
    def __init__(self):
        """Initialize BigQuery client."""
        self.client = None
        self.dataset_id = f"{config.GCP_PROJECT_ID}.{config.BIGQUERY_DATASET}"
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize the BigQuery client with credentials."""
        try:
            if config.GOOGLE_APPLICATION_CREDENTIALS:
                # Use service account credentials
                credentials = service_account.Credentials.from_service_account_file(
                    config.GOOGLE_APPLICATION_CREDENTIALS
                )
                self.client = bigquery.Client(
                    project=config.GCP_PROJECT_ID,
                    credentials=credentials
                )
            else:
                # Use default credentials (for local development)
                self.client = bigquery.Client(project=config.GCP_PROJECT_ID)
            
            logger.info(f"BigQuery client initialized for project: {config.GCP_PROJECT_ID}")
            
        except Exception as e:
            logger.error(f"Failed to initialize BigQuery client: {e}")
            raise
    
    def execute_query(self, query: str, max_results: int = 1000) -> Dict[str, Any]:
        """
        Execute a SQL query and return formatted results.
        
        Args:
            query: SQL query string
            max_results: Maximum number of rows to return
            
        Returns:
            Dictionary containing query results and metadata
        """
        try:
            # Add LIMIT clause if not present (only for SELECT queries)
            if "LIMIT" not in query.upper() and query.strip().upper().startswith("SELECT"):
                query = f"{query.rstrip(';')} LIMIT {max_results}"
            
            logger.info(f"Executing query: {query[:100]}...")
            
            # Execute query
            query_job = self.client.query(query)
            results = query_job.result()
            
            # Convert to list of dictionaries
            rows = []
            for row in results:
                row_dict = dict(row)
                # Convert datetime objects to strings for JSON serialization
                for key, value in row_dict.items():
                    if hasattr(value, 'isoformat'):
                        row_dict[key] = value.isoformat()
                rows.append(row_dict)
            
            return {
                "success": True,
                "data": rows,
                "row_count": len(rows),
                "query": query,
                "job_id": query_job.job_id
            }
            
        except Exception as e:
            logger.error(f"Query execution failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "query": query,
                "data": []
            }
    
    def get_table_schema(self, table_name: str) -> Dict[str, Any]:
        """Get schema information for a table."""
        try:
            table_ref = self.client.dataset(config.BIGQUERY_DATASET).table(table_name)
            table = self.client.get_table(table_ref)
            
            schema_info = {
                "table_name": table_name,
                "columns": []
            }
            
            for field in table.schema:
                schema_info["columns"].append({
                    "name": field.name,
                    "type": field.field_type,
                    "description": field.description or ""
                })
            
            return schema_info
            
        except NotFound:
            logger.warning(f"Table {table_name} not found")
            return {"error": f"Table {table_name} not found"}
        except Exception as e:
            logger.error(f"Failed to get schema for {table_name}: {e}")
            return {"error": str(e)}
    
    def get_available_tables(self) -> List[str]:
        """Get list of available tables in the dataset."""
        try:
            dataset_ref = self.client.dataset(config.BIGQUERY_DATASET)
            tables = list(self.client.list_tables(dataset_ref))
            return [table.table_id for table in tables]
        except Exception as e:
            logger.error(f"Failed to list tables: {e}")
            return []
    
    def test_connection(self) -> bool:
        """Test BigQuery connection."""
        try:
            # Simple query to test connection
            query = "SELECT 1 as test"
            result = self.execute_query(query)
            return result["success"]
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return False
    
    def get_sample_data(self, table_name: str, limit: int = 5) -> Dict[str, Any]:
        """Get sample data from a table."""
        query = f"SELECT * FROM `{self.dataset_id}.{table_name}` LIMIT {limit}"
        return self.execute_query(query)
    
    def get_comprehensive_data_overview(self) -> Dict[str, Any]:
        """Get comprehensive overview of all data in the dataset."""
        try:
            overview = {
                "dataset_info": {
                    "project_id": config.GCP_PROJECT_ID,
                    "dataset": config.BIGQUERY_DATASET,
                    "full_dataset_id": self.dataset_id
                },
                "tables": {},
                "summary": {}
            }
            
            # Get all available tables
            tables = self.get_available_tables()
            
            for table_name in tables:
                # Get table schema
                schema = self.get_table_schema(table_name)
                
                # Get sample data
                sample_data = self.get_sample_data(table_name, limit=3)
                
                # Get row count
                count_query = f"SELECT COUNT(*) as total_rows FROM `{self.dataset_id}.{table_name}`"
                count_result = self.execute_query(count_query)
                
                overview["tables"][table_name] = {
                    "schema": schema,
                    "sample_data": sample_data.get("data", []) if sample_data.get("success") else [],
                    "total_rows": count_result.get("data", [{}])[0].get("total_rows", 0) if count_result.get("success") else 0,
                    "columns": [col["name"] for col in schema.get("columns", [])]
                }
            
            # Get summary statistics
            if "quarterly_metrics" in tables:
                # Get unique quarters
                quarters = self.get_available_quarters()
                
                # Get unique metric categories
                categories = self.get_metric_categories()
                
                # Get date range
                date_query = f"""
                SELECT 
                    MIN(quarter) as earliest_quarter,
                    MAX(quarter) as latest_quarter,
                    COUNT(DISTINCT quarter) as total_quarters
                FROM `{self.dataset_id}.quarterly_metrics`
                """
                date_result = self.execute_query(date_query)
                
                # Convert datetime objects to strings for JSON serialization
                date_range = date_result.get("data", [{}])[0] if date_result.get("success") else {}
                for key, value in date_range.items():
                    if hasattr(value, 'isoformat'):
                        date_range[key] = value.isoformat()
                    elif hasattr(value, 'strftime'):
                        date_range[key] = str(value)
                
                overview["summary"] = {
                    "available_quarters": quarters,
                    "metric_categories": categories,
                    "date_range": date_range,
                    "total_tables": len(tables)
                }
            
            return overview
            
        except Exception as e:
            logger.error(f"Failed to get comprehensive data overview: {e}")
            return {"error": str(e)}
    
    def get_metric_categories(self) -> List[str]:
        """Get distinct metric categories from the data."""
        query = f"""
        SELECT DISTINCT metric_category 
        FROM `{self.dataset_id}.quarterly_metrics` 
        ORDER BY metric_category
        """
        result = self.execute_query(query)
        if result["success"]:
            return [row["metric_category"] for row in result["data"]]
        return []
    
    def get_available_quarters(self) -> List[str]:
        """Get available quarters in the data."""
        query = f"""
        SELECT DISTINCT quarter, year, quarter_num
        FROM `{self.dataset_id}.quarterly_metrics` 
        ORDER BY year, quarter_num
        """
        result = self.execute_query(query)
        if result["success"]:
            return [row["quarter"] for row in result["data"]]
        return []


# Global BigQuery client instance
bigquery_client = BigQueryClient()
