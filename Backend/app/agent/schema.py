# Backend/app/agent/schema.py

from app.db import Base
# Import all models so they are registered with Base.metadata
from app.models import Product, Post, Comment, ScrapeSession, ChatSession, ChatMessage, CommentAnalysis

def get_db_schema_string() -> str:
    """
    Returns a minified text representation of the database schema.
    Used to teach the LLM about the available tables and columns.
    """
    lines = []
    
    for table_name, table in Base.metadata.tables.items():
        columns = []
        for col in table.columns:
            # Format: name (type)
            # e.g., "id (INTEGER)", "created_at (DATETIME)"
            col_type = str(col.type).split("(")[0] 
            columns.append(f"{col.name} ({col_type})")
        
        lines.append(f"Table '{table_name}': {', '.join(columns)}")
    
    return "\n".join(lines)