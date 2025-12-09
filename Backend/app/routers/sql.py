# Backend/app/routers/sql.py

"""
SQL Viewer API - Read-only SQL execution endpoint for the frontend.
Provides safe, read-only access to database tables for visualization.
Includes natural language to SQL generation using LLM.
"""

import json
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..db import get_db
from ..llm.client import generate_chat_completion

router = APIRouter(prefix="/sql", tags=["SQL Viewer"])


# Database schema for LLM context
DATABASE_SCHEMA = """
Database Schema for Product Sentiment Analysis System:

TABLE: products
- id (INTEGER, PRIMARY KEY)
- name (VARCHAR) - Product name like "iPhone 15", "Ordinary Niacinamide"
- description (TEXT) - Product description
- category (VARCHAR) - Product category like "General"

TABLE: posts
- id (INTEGER, PRIMARY KEY)
- reddit_id (VARCHAR) - Reddit post ID
- product_id (INTEGER, FOREIGN KEY -> products.id)
- title (VARCHAR) - Reddit post title
- url (VARCHAR) - Post URL
- upvotes (INTEGER) - Number of upvotes
- comments_count (INTEGER) - Number of comments
- created_at (TIMESTAMP) - When post was created
- raw_json (TEXT) - Raw JSON data
- comments_scraped_status (VARCHAR) - Status: 'pending', 'done', 'failed'

TABLE: comments
- id (INTEGER, PRIMARY KEY)
- reddit_comment_id (VARCHAR) - Reddit comment ID
- post_id (INTEGER, FOREIGN KEY -> posts.id)
- parent_comment_id (VARCHAR) - Parent comment ID if reply
- body (TEXT) - Comment text content
- upvotes (INTEGER) - Number of upvotes
- created_at (TIMESTAMP) - When comment was created
- raw_json (TEXT) - Raw JSON data
- comment_analysis_status (VARCHAR) - Status: 'pending', 'done', 'failed'

TABLE: comment_analyses
- id (INTEGER, PRIMARY KEY)
- comment_id (INTEGER, FOREIGN KEY -> comments.id)
- sentiment (VARCHAR) - 'positive', 'negative', 'neutral'
- complaint_category (VARCHAR) - Category like 'price', 'packaging', 'quality', etc.
- confidence (FLOAT) - LLM confidence score 0-1
- raw_response (TEXT) - Raw LLM response
- created_at (TIMESTAMP) - When analysis was created

TABLE: scrape_sessions
- id (INTEGER, PRIMARY KEY)
- product_id (INTEGER, FOREIGN KEY -> products.id)
- started_at (TIMESTAMP)
- finished_at (TIMESTAMP)
- data_range_start (TIMESTAMP)
- data_range_end (TIMESTAMP)
- time_window (VARCHAR) - 'month', 'week', 'year'
- total_posts_fetched (INTEGER)
- total_posts_filtered (INTEGER)
- status (VARCHAR) - 'running', 'success', 'failed'
- error_message (TEXT)

TABLE: chat_sessions
- id (UUID, PRIMARY KEY)
- title (VARCHAR) - Chat session title
- created_at (TIMESTAMP)
- updated_at (TIMESTAMP)
- meta_json (TEXT)

TABLE: chat_messages
- id (UUID, PRIMARY KEY)
- session_id (UUID, FOREIGN KEY -> chat_sessions.id)
- role (VARCHAR) - 'user' or 'assistant'
- content (TEXT) - Message content
- created_at (TIMESTAMP)
- meta_json (TEXT)

RELATIONSHIPS:
- posts.product_id -> products.id
- comments.post_id -> posts.id
- comment_analyses.comment_id -> comments.id
- scrape_sessions.product_id -> products.id
- chat_messages.session_id -> chat_sessions.id
"""


class SqlQueryRequest(BaseModel):
    query: str


class NaturalLanguageQueryRequest(BaseModel):
    question: str


class NaturalLanguageQueryResponse(BaseModel):
    question: str
    generated_sql: str
    error: str | None = None


class SqlQueryResponse(BaseModel):
    columns: List[str]
    data: List[Dict[str, Any]]
    rowCount: int
    error: str | None = None


# Allowed tables for security
ALLOWED_TABLES = {
    "products",
    "posts",
    "comments",
    "comment_analyses",
    "scrape_sessions",
    "chat_sessions",
    "chat_messages",
}


def validate_query(query: str) -> tuple[bool, str]:
    """
    Validate that the query is safe (read-only SELECT only).
    Returns (is_valid, error_message).
    """
    query_upper = query.strip().upper()
    
    # Must start with SELECT
    if not query_upper.startswith("SELECT"):
        return False, "Only SELECT queries are allowed"
    
    # Forbidden keywords
    forbidden = ["INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "TRUNCATE", "CREATE", "GRANT", "REVOKE", "EXEC", "EXECUTE"]
    for kw in forbidden:
        if kw in query_upper:
            return False, f"Query contains forbidden keyword: {kw}"
    
    # Check for dangerous patterns
    if ";" in query and query.strip().rstrip(";").count(";") > 0:
        return False, "Multiple statements not allowed"
    
    return True, ""


@router.post("/query", response_model=SqlQueryResponse)
def execute_query(request: SqlQueryRequest, db: Session = Depends(get_db)) -> SqlQueryResponse:
    """
    Execute a read-only SQL query and return results.
    Only SELECT statements are allowed for security.
    """
    query = request.query.strip()
    
    if not query:
        return SqlQueryResponse(columns=[], data=[], rowCount=0, error="Empty query")
    
    # Validate the query
    is_valid, error_msg = validate_query(query)
    if not is_valid:
        return SqlQueryResponse(columns=[], data=[], rowCount=0, error=error_msg)
    
    try:
        result = db.execute(text(query))
        
        # Get column names
        columns = list(result.keys()) if result.keys() else []
        
        # Fetch all rows and convert to dictionaries
        rows = []
        for row in result:
            row_dict = {}
            for i, col in enumerate(columns):
                value = row[i]
                # Handle special types for JSON serialization
                if hasattr(value, 'isoformat'):  # datetime
                    row_dict[col] = value.isoformat()
                elif isinstance(value, bytes):
                    row_dict[col] = value.decode('utf-8', errors='replace')
                else:
                    row_dict[col] = value
            rows.append(row_dict)
        
        return SqlQueryResponse(
            columns=columns,
            data=rows,
            rowCount=len(rows),
            error=None
        )
        
    except Exception as e:
        return SqlQueryResponse(
            columns=[],
            data=[],
            rowCount=0,
            error=f"Query failed: {str(e)}"
        )


@router.get("/tables")
def get_tables(db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    """
    Get list of available tables with metadata.
    """
    tables_info = []
    
    for table_name in ALLOWED_TABLES:
        try:
            # Get row count
            count_result = db.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
            row_count = count_result.scalar() or 0
            
            # Get column info
            col_result = db.execute(text(f"SELECT * FROM {table_name} LIMIT 1"))
            columns = list(col_result.keys()) if col_result.keys() else []
            
            tables_info.append({
                "name": table_name,
                "rowCount": row_count,
                "columns": columns
            })
        except Exception as e:
            # Table might not exist, skip it
            continue
    
    return tables_info


@router.post("/nl-to-sql", response_model=NaturalLanguageQueryResponse)
def natural_language_to_sql(request: NaturalLanguageQueryRequest) -> NaturalLanguageQueryResponse:
    """
    Convert a natural language question to a SQL query using LLM.
    Does not execute the query - just generates it.
    """
    question = request.question.strip()
    
    if not question:
        return NaturalLanguageQueryResponse(
            question=question,
            generated_sql="",
            error="Please provide a question"
        )
    
    # Build the prompt for the LLM
    system_prompt = f"""You are a SQL query generator. Your ONLY job is to convert natural language questions into valid PostgreSQL SELECT queries.

{DATABASE_SCHEMA}

RULES:
1. ONLY output the SQL query, nothing else
2. NO explanations, NO markdown, NO code blocks
3. ONLY SELECT queries are allowed (read-only)
4. Always use proper table joins when needed
5. Use LIMIT 100 by default unless user specifies otherwise
6. If the question cannot be answered with a SELECT query, respond with: ERROR: <reason>
7. Use lowercase for SQL keywords for consistency

Example:
Question: "How many products do we have?"
Output: select count(*) from products

Question: "Show me all comments with negative sentiment"
Output: select c.body, ca.sentiment, ca.confidence from comments c join comment_analyses ca on c.id = ca.comment_id where ca.sentiment = 'negative' limit 100

Question: "What are the most upvoted posts?"
Output: select title, upvotes, comments_count from posts order by upvotes desc limit 20"""

    user_message = f"Question: {question}"
    
    try:
        # Call the LLM
        response = generate_chat_completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ],
            temperature=0.1,  # Low temperature for consistent SQL generation
            max_tokens=500
        )
        
        generated_sql = response.strip()
        
        # Check if it's an error response
        if generated_sql.upper().startswith("ERROR:"):
            return NaturalLanguageQueryResponse(
                question=question,
                generated_sql="",
                error=generated_sql
            )
        
        # Clean up the response (remove any markdown code blocks if present)
        if generated_sql.startswith("```"):
            lines = generated_sql.split("\n")
            generated_sql = "\n".join(lines[1:-1] if lines[-1] == "```" else lines[1:])
        
        generated_sql = generated_sql.strip().rstrip(";") + ";"
        
        return NaturalLanguageQueryResponse(
            question=question,
            generated_sql=generated_sql,
            error=None
        )
        
    except Exception as e:
        return NaturalLanguageQueryResponse(
            question=question,
            generated_sql="",
            error=f"Failed to generate SQL: {str(e)}"
        )
