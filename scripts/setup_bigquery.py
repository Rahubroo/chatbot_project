"""Script to set up BigQuery dataset and tables."""

import json
import logging
from pathlib import Path
from google.cloud import bigquery
from google.cloud.exceptions import NotFound
import pandas as pd

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_dataset(client, project_id, dataset_id):
    """Create BigQuery dataset if it doesn't exist."""
    try:
        dataset_ref = client.dataset(dataset_id)
        dataset = bigquery.Dataset(dataset_ref)
        dataset.location = "US"  # Set location
        dataset.description = "Airbnb quarterly metrics data"
        
        dataset = client.create_dataset(dataset, exists_ok=True)
        logger.info(f"Dataset {dataset_id} created or already exists")
        return True
    except Exception as e:
        logger.error(f"Failed to create dataset {dataset_id}: {e}")
        return False


def create_table_from_schema(client, project_id, dataset_id, table_name, schema_config):
    """Create table from schema configuration."""
    try:
        table_ref = client.dataset(dataset_id).table(table_name)
        
        # Create schema from config
        schema = []
        for column_name, column_config in schema_config["columns"].items():
            field = bigquery.SchemaField(
                column_name,
                column_config["type"],
                description=column_config.get("description", "")
            )
            schema.append(field)
        
        table = bigquery.Table(table_ref, schema=schema)
        table.description = schema_config.get("description", "")
        
        table = client.create_table(table, exists_ok=True)
        logger.info(f"Table {table_name} created or already exists")
        return True
    except Exception as e:
        logger.error(f"Failed to create table {table_name}: {e}")
        return False


def load_csv_data(client, project_id, dataset_id, table_name, csv_file):
    """Load data from CSV file to BigQuery table."""
    try:
        # Read CSV file
        df = pd.read_csv(csv_file)
        
        # Get table reference
        table_ref = client.dataset(dataset_id).table(table_name)
        table = client.get_table(table_ref)
        
        # Configure job
        job_config = bigquery.LoadJobConfig(
            source_format=bigquery.SourceFormat.CSV,
            skip_leading_rows=1,
            autodetect=False,
            write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE
        )
        
        # Load data
        with open(csv_file, "rb") as source_file:
            job = client.load_table_from_file(source_file, table_ref, job_config=job_config)
        
        job.result()  # Wait for job to complete
        
        logger.info(f"Loaded {len(df)} rows into {table_name}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to load data into {table_name}: {e}")
        return False


def main():
    """Main setup function."""
    logger.info("Setting up BigQuery dataset and tables...")
    
    # Configuration
    project_id = "open-analytics-475909"
    dataset_id = "airbnb_metrics"
    
    try:
        # Initialize BigQuery client
        client = bigquery.Client(project=project_id)
        logger.info(f"Connected to BigQuery project: {project_id}")
        
        # Create dataset
        if not create_dataset(client, project_id, dataset_id):
            return False
        
        # Load schema configuration
        schema_file = Path("config/bigquery_schema.json")
        if not schema_file.exists():
            logger.error("Schema configuration file not found")
            return False
        
        with open(schema_file, "r") as f:
            schema_config = json.load(f)
        
        # Create tables
        for table_name, table_config in schema_config["tables"].items():
            if not create_table_from_schema(client, project_id, dataset_id, table_name, table_config):
                return False
        
        # Load data from CSV files
        data_dir = Path("data")
        if data_dir.exists():
            csv_files = {
                "quarterly_metrics": data_dir / "airbnb_quarterly_metrics.csv",
                "metric_definitions": data_dir / "metric_definitions.csv"
            }
            
            for table_name, csv_file in csv_files.items():
                if csv_file.exists():
                    if not load_csv_data(client, project_id, dataset_id, table_name, csv_file):
                        return False
                else:
                    logger.warning(f"CSV file not found: {csv_file}")
        
        logger.info("BigQuery setup completed successfully!")
        return True
        
    except Exception as e:
        logger.error(f"BigQuery setup failed: {e}")
        return False


if __name__ == "__main__":
    success = main()
    if success:
        print("✅ BigQuery setup completed successfully!")
        print("📊 Dataset and tables are ready for use")
    else:
        print("❌ BigQuery setup failed!")
        exit(1)
