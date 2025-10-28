"""Simplified chat agent that handles natural language to SQL conversion and responses."""

import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, AIMessage

from ..config import config
from .tools import BigQueryTool, DataDescriptionTool, MetricsExplainerTool, QueryValidatorTool, ComprehensiveDataTool
from ..database import bigquery_client

logger = logging.getLogger(__name__)


class SimpleChatAgent:
    """Simplified chat agent that converts natural language to SQL and provides insights."""
    
    def __init__(self):
        """Initialize the chat agent."""
        self.llm = ChatOpenAI(
            model=config.LLM_MODEL,
            temperature=config.LLM_TEMPERATURE,
            openai_api_key=config.OPENAI_API_KEY
        )
        
        # Initialize tools
        self.tools = {
            "bigquery": BigQueryTool(),
            "data_description": DataDescriptionTool(),
            "metrics_explainer": MetricsExplainerTool(),
            "query_validator": QueryValidatorTool(),
            "comprehensive_data": ComprehensiveDataTool()
        }
        
        # System prompt for consistent behavior
        self.system_prompt = self._get_system_prompt()
    
    def _get_system_prompt(self) -> str:
        """Get the system prompt for the agent."""
        return """You are an expert Airbnb metrics analyst assistant. You help users understand their business data by querying the BigQuery database directly.

CRITICAL RULES:
1. ALWAYS start by showing the complete data structure from BigQuery database
2. NEVER show SQL queries, table names, or technical database details to users
3. ALWAYS respond in plain English with formatted numbers and insights
4. Format numbers clearly (e.g., $1,234,567.89, not 1234567.89)
5. Provide context and comparisons when possible
6. If a query is unclear, ask clarifying questions
7. Only answer questions related to the BigQuery database data
8. ALWAYS display comprehensive BigQuery data overview first, then answer specific questions
9. ALL answers must come from querying the BigQuery database, not from any PDF or external source

RESPONSE FORMAT:
- FIRST: Show complete BigQuery database structure with all tables, columns, sample data, and available time periods
- THEN: Answer the specific user question by querying BigQuery database with formatted numbers and insights
- Include context or comparisons when helpful
- End with insights or trends if applicable

Example good response:
"Here's your BigQuery database structure:
📊 Available Tables: quarterly_metrics, metric_definitions
📅 Time Periods: Q1 2024, Q2 2024, Q3 2024, Q4 2024
📈 Metric Categories: Revenue, Bookings, Users, Occupancy
📋 Sample Data: [show sample records from BigQuery]

Now, regarding your question about Q2 2024 revenue: Your total revenue for Q2 2024 was $2,450,000. This represents a 15% increase compared to Q1 2024 ($2,130,000) and shows strong growth this quarter."

Example bad response (NEVER do this):
"SELECT SUM(metric_value) FROM quarterly_metrics WHERE metric_name='revenue' AND quarter='Q2 2024' returned 2450000"
"""
    
    def chat(self, message: str, session_id: str) -> Dict[str, Any]:
        """
        Process a chat message and return a response.
        
        Args:
            message: User's message
            session_id: Session identifier for memory management
            
        Returns:
            Dictionary with response and metadata
        """
        try:
            logger.info(f"Processing message for session {session_id}: {message[:100]}...")
            
            # Check if question is data-related
            if self._is_data_related_question(message):
                # Handle data question with backend data access
                response = self._handle_data_query(message, session_id)
            else:
                # Handle non-data questions politely
                response = self._handle_non_data_question(message)
            
            return {
                "success": True,
                "response": response,
                "metadata": {
                    "session_id": session_id,
                    "timestamp": datetime.now().isoformat(),
                    "message_type": "focused_response"
                }
            }
            
        except Exception as e:
            logger.error(f"Chat processing error: {e}")
            return {
                "success": False,
                "response": "I apologize, but I encountered an error processing your request. Please try rephrasing your question.",
                "error": str(e),
                "metadata": {
                    "session_id": session_id,
                    "timestamp": datetime.now().isoformat()
                }
            }
    
    def _is_data_related_question(self, message: str) -> bool:
        """Check if the question is related to business data."""
        # Non-data keywords that should be excluded
        non_data_keywords = [
            'weather', 'cook', 'recipe', 'joke', 'capital', 'city', 'country',
            'movie', 'music', 'sport', 'game', 'news', 'politics', 'science',
            'history', 'geography', 'language', 'math', 'physics', 'chemistry'
        ]
        
        message_lower = message.lower()
        
        # If it contains non-data keywords, it's not data-related
        if any(keyword in message_lower for keyword in non_data_keywords):
            return False
        
        # Data-related keywords
        data_keywords = [
            'revenue', 'booking', 'occupancy', 'user', 'quarter', 'q1', 'q2', 'q3', 'q4',
            '2024', '2025', 'data', 'metric', 'performance', 'growth', 'compare',
            'show', 'what', 'how much', 'total', 'average', 'percentage', 'airbnb',
            'business', 'financial', 'earnings', 'profit', 'loss', 'income'
        ]
        
        return any(keyword in message_lower for keyword in data_keywords)
    
    def _handle_non_data_question(self, message: str) -> str:
        """Handle non-data related questions politely."""
        return """I'm specialized in analyzing Airbnb business metrics and data. I can help you with questions about:

• Revenue and financial performance
• Booking metrics and occupancy rates  
• User growth and engagement
• Quarterly comparisons and trends
• Regional performance data

Please ask me about any of these business metrics, and I'll provide detailed insights from our database."""

    def _get_comprehensive_data_overview(self) -> str:
        """Get comprehensive data overview from BigQuery database."""
        try:
            # Get data directly from BigQuery database
            response = "BIGQUERY DATABASE OVERVIEW\n"
            response += "=" * 50 + "\n\n"
            
            # Get quarterly metrics data from BigQuery
            quarters_query = f"SELECT DISTINCT quarter FROM `{config.GCP_PROJECT_ID}.{config.BIGQUERY_DATASET}.quarterly_metrics` ORDER BY quarter"
            quarters_result = bigquery_client.execute_query(quarters_query)
            
            if quarters_result.get("success"):
                quarters = [row["quarter"] for row in quarters_result["data"]]
                response += f"AVAILABLE QUARTERS IN DATABASE: {', '.join(quarters)}\n\n"
            
            # Get metric categories from BigQuery
            categories_query = f"SELECT DISTINCT metric_category FROM `{config.GCP_PROJECT_ID}.{config.BIGQUERY_DATASET}.quarterly_metrics`"
            categories_result = bigquery_client.execute_query(categories_query)
            
            if categories_result.get("success"):
                categories = [row["metric_category"] for row in categories_result["data"]]
                response += f"DATA CATEGORIES IN DATABASE: {', '.join(categories)}\n\n"
            
            # Get metric names from BigQuery
            metrics_query = f"SELECT DISTINCT metric_name FROM `{config.GCP_PROJECT_ID}.{config.BIGQUERY_DATASET}.quarterly_metrics`"
            metrics_result = bigquery_client.execute_query(metrics_query)
            
            if metrics_result.get("success"):
                metrics = [row["metric_name"] for row in metrics_result["data"]]
                response += f"AVAILABLE METRICS IN DATABASE: {', '.join(metrics)}\n\n"
            
            # Show actual data from BigQuery database
            response += "ACTUAL DATA FROM BIGQUERY DATABASE:\n"
            response += "-" * 40 + "\n"
            
            for quarter in quarters:
                quarter_query = f"""
                SELECT metric_name, metric_value, unit, metric_category 
                FROM `{config.GCP_PROJECT_ID}.{config.BIGQUERY_DATASET}.quarterly_metrics` 
                WHERE quarter = '{quarter}'
                ORDER BY metric_category, metric_name
                """
                quarter_result = bigquery_client.execute_query(quarter_query)
                
                if quarter_result.get("success") and quarter_result.get("data"):
                    response += f"\n{quarter} (from BigQuery):\n"
                    for row in quarter_result["data"]:
                        metric_name = row.get("metric_name", "")
                        metric_value = row.get("metric_value", 0)
                        unit = row.get("unit", "")
                        category = row.get("metric_category", "")
                        
                        # Format the value nicely
                        if unit == "USD":
                            formatted_value = f"${metric_value:,.0f}"
                        elif unit == "percentage":
                            formatted_value = f"{metric_value:.1%}"
                        else:
                            formatted_value = f"{metric_value:,.0f}"
                        
                        response += f"  - {category}: {metric_name} = {formatted_value}\n"
            
            response += "\n" + "=" * 50 + "\n"
            response += "Ask me questions about this BigQuery data:\n"
            response += "- 'What was our revenue in Q2 2024?' (queries BigQuery)\n"
            response += "- 'Show me all Q1 2024 data' (queries BigQuery)\n"
            response += "- 'Compare Q1 and Q2 2024' (queries BigQuery)\n"
            response += "- 'What bookings data do you have?' (queries BigQuery)\n"
            
            return response
                
        except Exception as e:
            logger.error(f"BigQuery data overview error: {e}")
            return "ERROR: Unable to retrieve data from BigQuery database. Please try again."
    
    def _handle_specific_question(self, message: str, session_id: str) -> str:
        """Handle the specific user question after showing data overview."""
        try:
            # Check if this is a metric explanation question
            if self._is_metric_explanation_question(message):
                return self._handle_metric_explanation(message)
            
            # For other questions, try to generate SQL and execute it
            return self._handle_data_query(message, session_id)
            
        except Exception as e:
            logger.error(f"Specific question handling error: {e}")
            return f"❓ **Regarding your question**: I encountered an error processing your specific question. Please try rephrasing it."
    
    def _is_data_discovery_question(self, message: str) -> bool:
        """Check if the message is asking about available data."""
        discovery_keywords = [
            "what data", "what metrics", "what information", "available data",
            "what can you tell me", "what do you have", "show me what"
        ]
        return any(keyword in message.lower() for keyword in discovery_keywords)
    
    def _is_metric_explanation_question(self, message: str) -> bool:
        """Check if the message is asking for metric explanations."""
        explanation_keywords = [
            "what does", "what is", "explain", "define", "meaning of",
            "how is calculated", "what means"
        ]
        return any(keyword in message.lower() for keyword in explanation_keywords)
    
    def _handle_data_discovery(self, message: str) -> Dict[str, Any]:
        """Handle data discovery questions."""
        try:
            # Get available data information
            tool = self.tools["data_description"]
            data_info = tool._run("")
            data_dict = json.loads(data_info)
            
            response = f"""I have access to Airbnb quarterly metrics data with the following information:

📊 **Available Data Categories:**
{', '.join(data_dict.get('metric_categories', []))}

📅 **Time Periods Available:**
{', '.join(data_dict.get('available_quarters', [])[-5:])}  # Show last 5 quarters

🗂️ **Data Tables:**
{', '.join(data_dict.get('available_tables', []))}

You can ask me questions like:
- "What was our revenue in Q2 2024?"
- "How many bookings did we have last quarter?"
- "Compare our performance between Q1 and Q2 2024"
- "What are our top metrics this year?"

What would you like to know about your business data?"""
            
            return {
                "success": True,
                "response": response,
                "metadata": {
                    "message_type": "data_discovery",
                    "available_categories": data_dict.get('metric_categories', []),
                    "available_quarters": data_dict.get('available_quarters', [])
                }
            }
            
        except Exception as e:
            logger.error(f"Data discovery error: {e}")
            return {
                "success": False,
                "response": "I can help you explore your Airbnb metrics data. You can ask about revenue, bookings, users, occupancy rates, and other business metrics across different quarters.",
                "error": str(e)
            }
    
    def _handle_metric_explanation(self, message: str) -> Dict[str, Any]:
        """Handle metric explanation questions."""
        # Extract potential metric names from the message
        words = message.lower().split()
        potential_metrics = [word for word in words if len(word) > 3]
        
        try:
            tool = self.tools["metrics_explainer"]
            explanations = []
            
            for metric in potential_metrics[:3]:  # Check first 3 potential metrics
                result = tool._run(metric)
                if result and "definitions" in result:
                    explanations.append(result)
            
            if explanations:
                response = "Here's what I found about those metrics:\n\n"
                for explanation in explanations:
                    for definition in explanation.get("definitions", []):
                        response += f"**{definition.get('metric_name', 'Unknown')}**: {definition.get('description', 'No description available')}\n\n"
            else:
                response = "I can explain various business metrics. Could you be more specific about which metric you'd like me to explain? For example, you could ask about 'revenue', 'bookings', 'occupancy rate', etc."
            
            return {
                "success": True,
                "response": response,
                "metadata": {
                    "message_type": "metric_explanation"
                }
            }
            
        except Exception as e:
            logger.error(f"Metric explanation error: {e}")
            return {
                "success": False,
                "response": "I can explain business metrics and their meanings. Could you specify which metric you'd like me to explain?",
                "error": str(e)
            }
    
    def _handle_data_query(self, message: str, session_id: str) -> str:
        """Handle data queries by generating SQL and executing it."""
        try:
            # Get available tables and their structure
            tables_query = f"""
            SELECT table_name 
            FROM `{config.GCP_PROJECT_ID}.{config.BIGQUERY_DATASET}.INFORMATION_SCHEMA.TABLES`
            WHERE table_name IN ('Company overall level', 'regional_performance', 'financial guidance outlook', 'guest exp quality', 'strategic initiatives')
            """
            tables_result = bigquery_client.execute_query(tables_query)
            available_tables = [row["table_name"] for row in tables_result["data"]] if tables_result.get("success") else []
            
            # Get sample data from main tables for context
            quarters = ["Q1 2024", "Q2 2024", "Q3 2024", "Q4 2024", "Q1 2025"]
            categories = ["Financial Performance", "Volume Metrics", "Regional Growth", "Guest Experience", "Strategic Initiatives"]
            metrics = ["Total Revenue", "Total Nights & Experiences Booked", "YoY Growth", "Guest Favorites", "Icons Program"]
            
            # Generate SQL query using LLM with full context
            sql_prompt = f"""Convert this natural language question to a SQL query for BigQuery:

Question: {message}

Available data context:
- Quarters: {', '.join(quarters)}
- Categories: {', '.join(categories)}
- Metrics: {', '.join(metrics)}

Available tables:
- `{config.GCP_PROJECT_ID}.{config.BIGQUERY_DATASET}.Company overall level`: Contains financial and volume metrics with columns: Q1_2024, Q2_2024, Q3_2024, Q4_2024, Q1_2025, Metric, Super_Category, Sub_Category
- `{config.GCP_PROJECT_ID}.{config.BIGQUERY_DATASET}.regional_performance`: Contains regional growth data with columns: Region, Q1_2024, Q2_2024, Q3_2024, Q4_2024, Q1_2025, Metric, Super_Category
- `{config.GCP_PROJECT_ID}.{config.BIGQUERY_DATASET}.financial guidance outlook`: Contains guidance data with columns: Q1_2024_Guidance, Q2_2024_Guidance, Q3_2024_Guidance, Q4_2024_Guidance, Q1_2025_Guidance, Metric, Super_Category
- `{config.GCP_PROJECT_ID}.{config.BIGQUERY_DATASET}.guest exp quality`: Contains guest experience metrics with columns: Q1_2024, Q2_2024, Q3_2024, Q4_2024, Q1_2025, Metric, Super_Category, Sub_Category
- `{config.GCP_PROJECT_ID}.{config.BIGQUERY_DATASET}.strategic initiatives`: Contains strategic initiative data with columns: Q1_2024, Q2_2024, Q3_2024, Q4_2024, Q1_2025, Metric, Super_Category, Sub_Category

IMPORTANT: 
- Always use the full table names with backticks (e.g., `project.dataset.table`)
- Use the exact quarter names from the available data (Q1_2024, Q2_2024, etc.)
- Use the exact metric names from the available data
- Return ONLY the SQL query, no explanations
- For revenue questions, use 'Company overall level' table
- For regional questions, use 'regional_performance' table
- For guidance questions, use 'financial guidance outlook' table

Generate a SQL query that answers the question:"""
            
            sql_response = self.llm.invoke([HumanMessage(content=sql_prompt)])
            sql_query = sql_response.content.strip()
            
            # Clean up the SQL query
            if sql_query.startswith("```sql"):
                sql_query = sql_query.replace("```sql", "").replace("```", "").strip()
            elif sql_query.startswith("```"):
                sql_query = sql_query.replace("```", "").strip()
            
            logger.info(f"Generated SQL: {sql_query}")
            
            # Execute the query
            tool = self.tools["bigquery"]
            result = tool._run(sql_query)
            result_data = json.loads(result)
            
            if result_data.get("status") == "success":
                # Format the response using LLM with better context - FOCUSED RESPONSE
                response_prompt = f"""Convert this SQL result into a natural language response:

User Question: {message}
SQL Results: {json.dumps(result_data.get('data', []))}
Available Quarters: {', '.join(quarters)}
Available Categories: {', '.join(categories)}

Format the response as:
1. Direct answer to the user's specific question
2. Formatted numbers with proper currency/units
3. Business insights and context
4. If comparing quarters, show percentage changes
5. If showing multiple metrics, organize by category

Rules:
- Use $1,234,567.89 format for currency
- Use 68.0% format for percentages
- Add percentage changes when comparing periods
- Provide context and insights, not just raw numbers
- Never mention SQL, tables, or technical details
- Be conversational and helpful
- If no data found, suggest what data is available
- Keep response focused and relevant to the specific question
- Do NOT show full data overview - only answer the specific question
- Provide a direct, concise answer

Response:"""
                
                response = self.llm.invoke([HumanMessage(content=response_prompt)])
                formatted_response = response.content
                
                return formatted_response
            else:
                return f"I encountered an issue retrieving the data: {result_data.get('error', 'Unknown error')}. Please try asking about the available data: quarters {', '.join(quarters)}, categories {', '.join(categories)}."
                
        except Exception as e:
            logger.error(f"Data query error: {e}")
            return f"I apologize, but I encountered an error processing your request: {str(e)}. Please try rephrasing your question."
    
    def clear_memory(self, session_id: str):
        """Clear conversation memory for a session."""
        logger.info(f"Cleared memory for session {session_id}")
    
    def get_memory_summary(self) -> Dict[str, Any]:
        """Get a summary of the current conversation memory."""
        return {
            "message_count": 0,
            "last_message": None
        }
