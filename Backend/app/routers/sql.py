# Backend/app/routers/sql.py

"""
SQL Viewer API - Read-only SQL execution endpoint for the frontend.
Provides safe, read-only access to database tables for visualization.
"""

import json
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.orm import Session

from ..db import get_db

router = APIRouter(prefix="/sql", tags=["SQL Viewer"])


class SqlQueryRequest(BaseModel):
    query: str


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
