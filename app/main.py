from fastapi import FastAPI, BackgroundTasks, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.database import engine, get_db
from app.models import Base, ValidatedClan
from app.services.workers import fetch_locations, grid_discovery_worker, process_smart_cwl_batch, process_deep_scan_batch
import asyncio

app = FastAPI()

@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

@app.post("/trigger/grid_discovery")
async def trigger_grid_discovery(background_tasks: BackgroundTasks):
    locations = await fetch_locations()
    print(f"🚀 Launching Grid Search: {len(locations)} Locations")
    count = 0
    for loc_id in locations:
        for level in range(2, 25, 2): 
            background_tasks.add_task(grid_discovery_worker, location_id=loc_id, min_level=level)
            count += 1
    return {"status": "Grid Discovery Started", "tasks_queued": count}

@app.post("/trigger/enrich")
async def trigger_enrichment(background_tasks: BackgroundTasks, db: AsyncSession = Depends(get_db)):
    """
    DEEP SCAN: Fetches full clan details to count Town Halls.
    """
    # Fetch clans that don't have TH data yet (th_distribution IS NULL)
    query = select(ValidatedClan.tag).where(ValidatedClan.th_distribution == None).limit(50000)
    result = await db.execute(query)
    tags = result.scalars().all()
    
    if not tags: return {"status": "All clans already enriched!"}

    batch_size = 500
    for i in range(0, len(tags), batch_size):
        batch_tags = tags[i : i + batch_size]
        background_tasks.add_task(process_deep_scan_batch, tags=batch_tags)
        
    return {"status": f"Enriching {len(tags)} clans with TH Data"}

@app.post("/trigger/smart_cwl")
async def trigger_smart_cwl(background_tasks: BackgroundTasks, db: AsyncSession = Depends(get_db)):
    query = select(ValidatedClan.tag).where(ValidatedClan.war_league_id != 48000000).limit(50000)
    result = await db.execute(query)
    tags = result.scalars().all()
    if not tags: return {"status": "No ranked clans found."}

    batch_size = 500
    for i in range(0, len(tags), batch_size):
        batch_tags = tags[i : i + batch_size]
        background_tasks.add_task(process_smart_cwl_batch, tags=batch_tags)
    return {"status": f"Queued CWL check for {len(tags)} clans"}
