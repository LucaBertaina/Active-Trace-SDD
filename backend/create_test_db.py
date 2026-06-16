"""Create the test database if it doesn't exist."""
import asyncio
import asyncpg


async def main():
    conn = await asyncpg.connect(
        user="postgres",
        password="postgres",
        host="localhost",
        port=5432,
        database="postgres",
    )
    try:
        db_exists = await conn.fetchval(
            "SELECT 1 FROM pg_database WHERE datname='activia_trace_test'"
        )
        if not db_exists:
            await conn.execute("CREATE DATABASE activia_trace_test")
            print("Created test database: activia_trace_test")
        else:
            print("Test database already exists: activia_trace_test")
    finally:
        await conn.close()


asyncio.run(main())
