import asyncio
from app.database import engine
from app.models import Base

async def init():
    print("Connecting to database...")
    async with engine.begin() as conn:
        print("Creating tables...")
        await conn.run_sync(Base.metadata.create_all)
    print("✅ Tables 'validated_clans' and 'cwl_data' created successfully!")

if __name__ == "__main__":
    asyncio.run(init())
