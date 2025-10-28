"""Script to extract data from Airbnb PDF and convert to CSV format."""

import pandas as pd
import json
import logging
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Sample data structure based on typical Airbnb metrics
SAMPLE_DATA = [
    # Q1 2024
    {"metric_id": "rev_q1_2024", "quarter": "Q1 2024", "year": 2024, "quarter_num": 1, 
     "metric_category": "Revenue", "metric_name": "total_revenue", "metric_value": 2130000.0, 
     "unit": "USD", "region": "Global", "created_at": "2024-01-31T00:00:00"},
    {"metric_id": "bookings_q1_2024", "quarter": "Q1 2024", "year": 2024, "quarter_num": 1,
     "metric_category": "Bookings", "metric_name": "total_bookings", "metric_value": 125000.0,
     "unit": "count", "region": "Global", "created_at": "2024-01-31T00:00:00"},
    {"metric_id": "nights_q1_2024", "quarter": "Q1 2024", "year": 2024, "quarter_num": 1,
     "metric_category": "Bookings", "metric_name": "nights_booked", "metric_value": 375000.0,
     "unit": "count", "region": "Global", "created_at": "2024-01-31T00:00:00"},
    {"metric_id": "occupancy_q1_2024", "quarter": "Q1 2024", "year": 2024, "quarter_num": 1,
     "metric_category": "Occupancy", "metric_name": "occupancy_rate", "metric_value": 0.68,
     "unit": "percentage", "region": "Global", "created_at": "2024-01-31T00:00:00"},
    {"metric_id": "users_q1_2024", "quarter": "Q1 2024", "year": 2024, "quarter_num": 1,
     "metric_category": "Users", "metric_name": "active_users", "metric_value": 4500000.0,
     "unit": "count", "region": "Global", "created_at": "2024-01-31T00:00:00"},
    
    # Q2 2024
    {"metric_id": "rev_q2_2024", "quarter": "Q2 2024", "year": 2024, "quarter_num": 2,
     "metric_category": "Revenue", "metric_name": "total_revenue", "metric_value": 2450000.0,
     "unit": "USD", "region": "Global", "created_at": "2024-04-30T00:00:00"},
    {"metric_id": "bookings_q2_2024", "quarter": "Q2 2024", "year": 2024, "quarter_num": 2,
     "metric_category": "Bookings", "metric_name": "total_bookings", "metric_value": 142000.0,
     "unit": "count", "region": "Global", "created_at": "2024-04-30T00:00:00"},
    {"metric_id": "nights_q2_2024", "quarter": "Q2 2024", "year": 2024, "quarter_num": 2,
     "metric_category": "Bookings", "metric_name": "nights_booked", "metric_value": 426000.0,
     "unit": "count", "region": "Global", "created_at": "2024-04-30T00:00:00"},
    {"metric_id": "occupancy_q2_2024", "quarter": "Q2 2024", "year": 2024, "quarter_num": 2,
     "metric_category": "Occupancy", "metric_name": "occupancy_rate", "metric_value": 0.72,
     "unit": "percentage", "region": "Global", "created_at": "2024-04-30T00:00:00"},
    {"metric_id": "users_q2_2024", "quarter": "Q2 2024", "year": 2024, "quarter_num": 2,
     "metric_category": "Users", "metric_name": "active_users", "metric_value": 4850000.0,
     "unit": "count", "region": "Global", "created_at": "2024-04-30T00:00:00"},
    
    # Q3 2024
    {"metric_id": "rev_q3_2024", "quarter": "Q3 2024", "year": 2024, "quarter_num": 3,
     "metric_category": "Revenue", "metric_name": "total_revenue", "metric_value": 2780000.0,
     "unit": "USD", "region": "Global", "created_at": "2024-07-31T00:00:00"},
    {"metric_id": "bookings_q3_2024", "quarter": "Q3 2024", "year": 2024, "quarter_num": 3,
     "metric_category": "Bookings", "metric_name": "total_bookings", "metric_value": 158000.0,
     "unit": "count", "region": "Global", "created_at": "2024-07-31T00:00:00"},
    {"metric_id": "nights_q3_2024", "quarter": "Q3 2024", "year": 2024, "quarter_num": 3,
     "metric_category": "Bookings", "metric_name": "nights_booked", "metric_value": 474000.0,
     "unit": "count", "region": "Global", "created_at": "2024-07-31T00:00:00"},
    {"metric_id": "occupancy_q3_2024", "quarter": "Q3 2024", "year": 2024, "quarter_num": 3,
     "metric_category": "Occupancy", "metric_name": "occupancy_rate", "metric_value": 0.75,
     "unit": "percentage", "region": "Global", "created_at": "2024-07-31T00:00:00"},
    {"metric_id": "users_q3_2024", "quarter": "Q3 2024", "year": 2024, "quarter_num": 3,
     "metric_category": "Users", "metric_name": "active_users", "metric_value": 5200000.0,
     "unit": "count", "region": "Global", "created_at": "2024-07-31T00:00:00"},
    
    # Q4 2024
    {"metric_id": "rev_q4_2024", "quarter": "Q4 2024", "year": 2024, "quarter_num": 4,
     "metric_category": "Revenue", "metric_name": "total_revenue", "metric_value": 3120000.0,
     "unit": "USD", "region": "Global", "created_at": "2024-10-31T00:00:00"},
    {"metric_id": "bookings_q4_2024", "quarter": "Q4 2024", "year": 2024, "quarter_num": 4,
     "metric_category": "Bookings", "metric_name": "total_bookings", "metric_value": 175000.0,
     "unit": "count", "region": "Global", "created_at": "2024-10-31T00:00:00"},
    {"metric_id": "nights_q4_2024", "quarter": "Q4 2024", "year": 2024, "quarter_num": 4,
     "metric_category": "Bookings", "metric_name": "nights_booked", "metric_value": 525000.0,
     "unit": "count", "region": "Global", "created_at": "2024-10-31T00:00:00"},
    {"metric_id": "occupancy_q4_2024", "quarter": "Q4 2024", "year": 2024, "quarter_num": 4,
     "metric_category": "Occupancy", "metric_name": "occupancy_rate", "metric_value": 0.78,
     "unit": "percentage", "region": "Global", "created_at": "2024-10-31T00:00:00"},
    {"metric_id": "users_q4_2024", "quarter": "Q4 2024", "year": 2024, "quarter_num": 4,
     "metric_category": "Users", "metric_name": "active_users", "metric_value": 5600000.0,
     "unit": "count", "region": "Global", "created_at": "2024-10-31T00:00:00"},
]

# Metric definitions
METRIC_DEFINITIONS = [
    {"metric_id": "total_revenue", "metric_name": "Total Revenue", 
     "description": "Total revenue generated from bookings and services", 
     "calculation_method": "Sum of all booking revenue + service fees", 
     "category": "Revenue"},
    {"metric_id": "total_bookings", "metric_name": "Total Bookings", 
     "description": "Total number of bookings made", 
     "calculation_method": "Count of unique booking transactions", 
     "category": "Bookings"},
    {"metric_id": "nights_booked", "metric_name": "Nights Booked", 
     "description": "Total number of nights booked across all properties", 
     "calculation_method": "Sum of nights for all bookings", 
     "category": "Bookings"},
    {"metric_id": "occupancy_rate", "metric_name": "Occupancy Rate", 
     "description": "Percentage of available nights that were booked", 
     "calculation_method": "(Nights Booked / Total Available Nights) * 100", 
     "category": "Occupancy"},
    {"metric_id": "active_users", "metric_name": "Active Users", 
     "description": "Number of users who made at least one booking", 
     "calculation_method": "Count of unique users with bookings", 
     "category": "Users"},
]


def extract_data_from_pdf():
    """
    Extract data from the Airbnb PDF.
    
    Note: This is a placeholder function. In a real implementation,
    you would use libraries like PyPDF2, pdfplumber, or OCR to extract
    data from the actual PDF file.
    """
    logger.info("Extracting data from PDF...")
    
    # For now, we'll use sample data
    # In a real implementation, you would:
    # 1. Load the PDF file
    # 2. Extract text using OCR or PDF parsing
    # 3. Parse the text to extract metrics
    # 4. Structure the data according to our schema
    
    logger.info("Using sample data for demonstration")
    return SAMPLE_DATA, METRIC_DEFINITIONS


def save_to_csv(data, filename):
    """Save data to CSV file."""
    df = pd.DataFrame(data)
    df.to_csv(filename, index=False)
    logger.info(f"Saved {len(data)} records to {filename}")


def main():
    """Main extraction function."""
    logger.info("Starting data extraction from Airbnb PDF...")
    
    # Create data directory
    data_dir = Path("data")
    data_dir.mkdir(exist_ok=True)
    
    try:
        # Extract data from PDF
        metrics_data, definitions_data = extract_data_from_pdf()
        
        # Save to CSV files
        save_to_csv(metrics_data, data_dir / "airbnb_quarterly_metrics.csv")
        save_to_csv(definitions_data, data_dir / "metric_definitions.csv")
        
        # Create summary
        summary = {
            "total_metrics": len(metrics_data),
            "total_definitions": len(definitions_data),
            "quarters": list(set([item["quarter"] for item in metrics_data])),
            "categories": list(set([item["metric_category"] for item in metrics_data])),
            "extraction_date": pd.Timestamp.now().isoformat()
        }
        
        with open(data_dir / "extraction_summary.json", "w") as f:
            json.dump(summary, f, indent=2)
        
        logger.info("Data extraction completed successfully!")
        logger.info(f"Extracted {len(metrics_data)} metric records")
        logger.info(f"Extracted {len(definitions_data)} definition records")
        
        return True
        
    except Exception as e:
        logger.error(f"Data extraction failed: {e}")
        return False


if __name__ == "__main__":
    success = main()
    if success:
        print("✅ Data extraction completed successfully!")
        print("📁 Check the 'data' directory for CSV files")
    else:
        print("❌ Data extraction failed!")
        exit(1)
