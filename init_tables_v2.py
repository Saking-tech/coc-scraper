import asyncio
from app.database import engine
from app.models import Base

async def init():
    print("⏳ Connecting to database...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✅ SUCCESS: Tables 'validated_clans', 'cwl_groups', and 'cwl_standings' created!")

if __name__ == "__main__":
    asyncio.run(init())
