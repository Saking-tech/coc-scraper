from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import AsyncAdaptedQueuePool

# Tuning for 192 vCPU Server
# We use a large pool because we have raised max_connections in Postgres
engine = create_async_engine(
    "postgresql+asyncpg://postgres:password@localhost/coc_data",
    echo=False,
    poolclass=AsyncAdaptedQueuePool,
    pool_size=200,          # Keep 200 connections open per worker
    max_overflow=300,       # Allow bursting up to 500 connections per worker
    pool_timeout=30,        # Wait 30s for a connection before failing
    pool_recycle=1800       # Recycle connections every 30 mins
)

AsyncSessionLocal = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False
)

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
