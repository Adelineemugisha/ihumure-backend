import os
import psycopg2
from psycopg2.extras import RealDictCursor

DATABASE_URL = os.environ.get(
    "DATABASE_URL", 
    "postgresql://postgres:your_local_password@localhost:5432/postgres" 
)

def get_db():
    connection_url = DATABASE_URL
    if connection_url.startswith("postgres://"):
        connection_url = connection_url.replace("postgres://", "postgresql://", 1)
        
    conn = psycopg2.connect(connection_url, cursor_factory=RealDictCursor)
    try:
        yield conn
    finally:
        conn.close()
