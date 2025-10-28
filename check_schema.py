"""Check the actual BigQuery schema and data structure."""

import sys
from pathlib import Path

# Add src to path
sys.path.append(str(Path(__file__).parent / "src"))

def check_bigquery_schema():
    """Check the actual BigQuery schema and data."""
    print("CHECKING BIGQUERY SCHEMA AND DATA")
    print("=" * 60)
    
    try:
        from src.database import bigquery_client
        from src.config import config
        
        print(f"Project: {config.GCP_PROJECT_ID}")
        print(f"Dataset: {config.BIGQUERY_DATASET}")
        print()
        
        # Get all tables
        tables = bigquery_client.get_available_tables()
        print(f"Available Tables: {tables}")
        print()
        
        # Check each table in detail
        for table_name in tables:
            print(f"TABLE: {table_name.upper()}")
            print("-" * 40)
            
            # Get table schema
            schema = bigquery_client.get_table_schema(table_name)
            print(f"Schema: {schema}")
            
            # Get sample data
            sample_data = bigquery_client.get_sample_data(table_name, limit=3)
            if sample_data.get("success"):
                print(f"Sample Data:")
                for i, row in enumerate(sample_data["data"], 1):
                    print(f"  Row {i}: {row}")
            else:
                print(f"Error getting sample data: {sample_data.get('error')}")
            
            print()
        
        # Specifically check quarterly_metrics table structure
        if "quarterly_metrics" in tables:
            print("DETAILED QUARTERLY_METRICS ANALYSIS")
            print("-" * 40)
            
            # Get all columns and their types
            schema_query = f"""
            SELECT column_name, data_type, is_nullable
            FROM `{config.GCP_PROJECT_ID}.{config.BIGQUERY_DATASET}.INFORMATION_SCHEMA.COLUMNS`
            WHERE table_name = 'quarterly_metrics'
            ORDER BY ordinal_position
            """
            schema_result = bigquery_client.execute_query(schema_query)
            if schema_result.get("success"):
                print("Column Details:")
                for col in schema_result["data"]:
                    print(f"  {col['column_name']}: {col['data_type']} (nullable: {col['is_nullable']})")
            
            # Get sample data with all columns
            sample_query = f"SELECT * FROM `{config.GCP_PROJECT_ID}.{config.BIGQUERY_DATASET}.quarterly_metrics` LIMIT 2"
            sample_result = bigquery_client.execute_query(sample_query)
            if sample_result.get("success"):
                print("\nSample Records:")
                for i, row in enumerate(sample_result["data"], 1):
                    print(f"  Record {i}:")
                    for key, value in row.items():
                        print(f"    {key}: {value}")
            else:
                print(f"Error getting sample data: {sample_result.get('error')}")
        
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    check_bigquery_schema()



