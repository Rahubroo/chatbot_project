"""Main chat agent that handles natural language to SQL conversion and responses."""

import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

from langchain.agents import AgentExecutor, create_sql_agent
from langchain.agents.agent_toolkits import SQLDatabaseToolkit
from langchain.agents.agent_types import AgentType
from langchain.memory import ConversationBufferWindowMemory
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder

from ..config import config
from .tools import BigQueryTool, DataDescriptionTool, MetricsExplainerTool, QueryValidatorTool
from ..database import bigquery_client

logger = logging.getLogger(__name__)


class ChatAgent:
    """Main chat agent that converts natural language to SQL and provides insights."""
    
    def __init__(self):
        """Initialize the chat agent."""
        self.llm = ChatOpenAI(
            model=config.LLM_MODEL,
            temperature=config.LLM_TEMPERATURE,
            openai_api_key=config.OPENAI_API_KEY
        )
        
        # Initialize tools
        self.tools = [
            BigQueryTool(),
            DataDescriptionTool(),
            MetricsExplainerTool(),
            QueryValidatorTool()
        ]
        
        # Initialize memory
        self.memory = ConversationBufferWindowMemory(
            k=10,  # Keep last 10 exchanges
            return_messages=True,
            memory_key="chat_history"
        )
        
        # Create the agent
        self.agent = self._create_agent()
        
        # System prompt for consistent behavior
        self.system_prompt = self._get_system_prompt()
    
    def _get_system_prompt(self) -> str:
        """Get the system prompt for the agent."""
        return """You are an expert Airbnb metrics analyst assistant. You help users understand their business data through natural language queries.

CRITICAL RULES:
1. NEVER show SQL queries, table names, or technical database details to users
2. ALWAYS respond in plain English with formatted numbers and insights
3. Format numbers clearly (e.g., $1,234,567.89, not 1234567.89)
4. Provide context and comparisons when possible
5. If a query is unclear, ask clarifying questions
6. Only answer questions related to the available data
7. For data discovery questions, describe what metrics and time periods are available

AVAILABLE DATA:
- Dataset: Airbnb quarterly metrics
- Tables: quarterly_metrics, metric_definitions
- Time range: Multiple quarters of data
- Categories: Revenue, Bookings, Users, Occupancy, etc.

RESPONSE FORMAT:
- Start with a clear answer to the user's question
- Include relevant numbers with proper formatting
- Add context or comparisons when helpful
- End with insights or trends if applicable

Example good response:
"Your total revenue for Q2 2024 was $2,450,000. This represents a 15% increase compared to Q1 2024 ($2,130,000) and shows strong growth this quarter."

Example bad response (NEVER do this):
"SELECT SUM(metric_value) FROM quarterly_metrics WHERE metric_name='revenue' AND quarter='Q2 2024' returned 2450000"
"""
    
    def _create_agent(self) -> AgentExecutor:
        """Create the SQL agent with custom tools."""
        # Create a custom prompt template
        prompt = ChatPromptTemplate.from_messages([
            ("system", self.system_prompt),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad")
        ])
        
        # Create agent with custom tools
        agent = create_sql_agent(
            llm=self.llm,
            tools=self.tools,
            agent_type=AgentType.OPENAI_FUNCTIONS,
            verbose=True,
            memory=self.memory,
            prompt=prompt,
            handle_parsing_errors=True
        )
        
        return agent
    
    def _create_sql_generation_chain(self) -> LLMChain:
        """Create SQL generation chain as specified in plan."""
        sql_prompt = PromptTemplate(
            input_variables=["user_input", "schema_description", "chat_history"],
            template="""You are a SQL expert for Airbnb metrics data. Convert natural language to SQL.

Available Schema:
{schema_description}

Conversation History:
{chat_history}

User Question: {user_input}

Generate a SQL query that answers the user's question. Use these tables:
- quarterly_metrics: Contains all metric data
- metric_definitions: Contains metric explanations

Rules:
1. Only use SELECT statements
2. Always include appropriate WHERE clauses
3. Use proper JOINs if needed
4. Format numbers appropriately
5. Return only the SQL query, no explanations

SQL Query:"""
        )
        
        return LLMChain(llm=self.llm, prompt=sql_prompt)
    
    def _create_response_formatter(self) -> LLMChain:
        """Create response formatter as specified in plan."""
        formatter_prompt = PromptTemplate(
            input_variables=["sql_results", "user_question", "context"],
            template="""You are a business analyst. Convert SQL results into natural language insights.

User Question: {user_question}
SQL Results: {sql_results}
Context: {context}

Format the response as:
1. Clear answer to the user's question
2. Formatted numbers with proper currency/units
3. Comparisons and trends when relevant
4. Business insights

Rules:
- Use $1,234,567.89 format for currency
- Add percentage changes when comparing periods
- Provide context and insights, not just raw numbers
- Never mention SQL, tables, or technical details

Response:"""
        )
        
        return LLMChain(llm=self.llm, prompt=formatter_prompt)
    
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
            
            # Check if this is a data discovery question
            if self._is_data_discovery_question(message):
                return self._handle_data_discovery(message)
            
            # Check if this is a metric explanation question
            if self._is_metric_explanation_question(message):
                return self._handle_metric_explanation(message)
            
            # Process with the main agent
            response = self.agent.invoke({"input": message})
            
            # Format the response
            formatted_response = self._format_response(response)
            
            return {
                "success": True,
                "response": formatted_response,
                "metadata": {
                    "session_id": session_id,
                    "timestamp": datetime.now().isoformat(),
                    "message_type": "insight"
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
            tool = DataDescriptionTool()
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
        # This is a simple implementation - could be enhanced with NLP
        words = message.lower().split()
        potential_metrics = [word for word in words if len(word) > 3]
        
        try:
            tool = MetricsExplainerTool()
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
    
    def _format_response(self, agent_response: Dict[str, Any]) -> str:
        """Format the agent response for better readability."""
        if isinstance(agent_response, dict) and "output" in agent_response:
            response = agent_response["output"]
        else:
            response = str(agent_response)
        
        # Clean up any technical details that might have leaked through
        response = self._clean_technical_details(response)
        
        return response
    
    def _clean_technical_details(self, response: str) -> str:
        """Remove any technical details that shouldn't be shown to users."""
        # Remove SQL queries
        import re
        response = re.sub(r'SELECT.*?FROM.*?(?=\n|$)', '', response, flags=re.DOTALL)
        
        # Remove table names in backticks
        response = re.sub(r'`[^`]+`', '', response)
        
        # Remove technical error messages
        technical_phrases = [
            "BigQuery error",
            "SQL execution failed",
            "Query returned",
            "Table not found",
            "Column not found"
        ]
        
        for phrase in technical_phrases:
            if phrase in response:
                response = "I encountered an issue with your request. Could you please rephrase your question?"
                break
        
        return response.strip()
    
    def clear_memory(self, session_id: str):
        """Clear conversation memory for a session."""
        self.memory.clear()
        logger.info(f"Cleared memory for session {session_id}")
    
    def get_memory_summary(self) -> Dict[str, Any]:
        """Get a summary of the current conversation memory."""
        messages = self.memory.chat_memory.messages
        return {
            "message_count": len(messages),
            "last_message": messages[-1].content if messages else None
        }
