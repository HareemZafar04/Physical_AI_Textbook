import os
import asyncpg
from typing import Optional
from contextlib import asynccontextmanager
from dotenv import load_dotenv
import aiosqlite

load_dotenv()

class Database:
    def __init__(self):
        self.pool = None
        self.db_url = os.getenv("NEON_DATABASE_URL")
        if not self.db_url:
            raise ValueError("NEON_DATABASE_URL environment variable is required")

    async def connect(self):
        """Create connection pool"""
        try:
            if self.db_url.startswith("sqlite"):
                # For SQLite, we'll use aiosqlite instead of asyncpg
                print("Using SQLite database")
                self.pool = self.db_url  # Store the path for SQLite
            else:
                # For Postgres (Neon), use asyncpg
                self.pool = await asyncpg.create_pool(
                    dsn=self.db_url,
                    min_size=1,
                    max_size=10,
                    command_timeout=60,
                )
                print("Successfully connected to Neon database")
        except Exception as e:
            print(f"Error connecting to database: {e}")
            raise

    async def disconnect(self):
        """Close connection pool"""
        if self.pool and isinstance(self.pool, asyncpg.pool.Pool):
            await self.pool.close()

    @asynccontextmanager
    async def get_connection(self):
        """Get a connection from the pool"""
        if not self.pool:
            await self.connect()

        if isinstance(self.pool, str) and self.pool.startswith("sqlite"):
            # For SQLite, create a connection
            async with aiosqlite.connect(self.pool) as conn:
                yield conn
        else:
            # For Postgres, acquire from pool
            conn = await self.pool.acquire()
            try:
                yield conn
            finally:
                await self.pool.release(conn)

async def init_db():
    """Initialize the database and create required tables"""
    # For now, just connect to the database
    # In a real implementation, you would create tables here
    await db.connect()

# Global database instance
db = Database()