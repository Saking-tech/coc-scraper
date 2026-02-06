import asyncio
import urllib.parse
from collections import Counter
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy import select, update, and_
from app.database import AsyncSessionLocal
from app.models import ValidatedClan, CWLGroup, CWLStanding
from app.services.client import api_client
import httpx

# Tuning: 2000 concurrent requests
SEMAPHORE = asyncio.Semaphore(2000)

async def fetch_with_semaphore(url, client):
    async with SEMAPHORE:
        return await api_client.fetch(url, client)

# --- WORKER 1: Grid Discovery (Fast Scan) ---
async def fetch_locations():
    data = await api_client.fetch("https://api.clashofclans.com/v1/locations")
    if data and "items" in data:
        return [loc["id"] for loc in data["items"] if loc["isCountry"]]
    return []

async def grid_discovery_worker(location_id: int, min_level: int):
    url = f"https://api.clashofclans.com/v1/clans?limit=50&locationId={location_id}&minClanLevel={min_level}"
    data = await fetch_with_semaphore(url, None)
    if not data or "items" not in data: return

    clans = []
    for c in data["items"]:
        lid = c.get("warLeague", {}).get("id", 48000000)
        clans.append({
            "tag": c.get("tag"), "name": c.get("name"), 
            "level": c.get("clanLevel"), "members": c.get("members"),
            "war_league_id": lid, "location_id": location_id,
            "is_8_digit": len(c.get("tag").replace("#", "")) == 8
        })
        
    if clans:
        async with AsyncSessionLocal() as session:
            stmt = insert(ValidatedClan).values(clans)
            stmt = stmt.on_conflict_do_update(index_elements=['tag'], set_={"war_league_id": stmt.excluded.war_league_id})
            await session.execute(stmt)
            await session.commit()

# --- WORKER 2: Deep Scan (TH Distributions) ---
async def deep_scan_worker(tag: str):
    """Fetches full clan details to count Town Halls"""
    encoded_tag = api_client.encode_tag(tag)
    url = f"https://api.clashofclans.com/v1/clans/{encoded_tag}"
    data = await fetch_with_semaphore(url, None)

    if not data or "memberList" not in data: return

    # Calculate TH Distribution
    # Format: {"16": 5, "15": 10, ...}
    th_counts = Counter()
    for member in data["memberList"]:
        th_level = str(member.get("townHallLevel", 0))
        th_counts[th_level] += 1
    
    # Save to DB
    async with AsyncSessionLocal() as session:
        await session.execute(
            update(ValidatedClan)
            .where(ValidatedClan.tag == tag)
            .values(th_distribution=dict(th_counts))
        )
        await session.commit()

async def process_deep_scan_batch(tags: list):
    tasks = [deep_scan_worker(tag) for tag in tags]
    await asyncio.gather(*tasks)

# --- WORKER 3: CWL Aggregator ---
async def smart_cwl_worker(tag: str):
    encoded_tag = api_client.encode_tag(tag)
    url = f"https://api.clashofclans.com/v1/clans/{encoded_tag}/currentwar/leaguegroup"
    group_data = await fetch_with_semaphore(url, None)
    
    if not group_data or "state" not in group_data or group_data["state"] == "notInWar": return
    season = group_data.get("season")
    
    async with AsyncSessionLocal() as session:
        exists = await session.execute(select(CWLGroup).where(and_(CWLGroup.source_clan_tag == tag, CWLGroup.season == season)))
        if exists.scalar(): return
        session.add(CWLGroup(season=season, source_clan_tag=tag, data=group_data))
        await session.commit()

    stats = {c['tag']: {"name": c['name'], "stars": 0, "dest": 0.0} for c in group_data.get("clans", [])}
    
    war_urls = []
    for round_entry in group_data.get("rounds", []):
        for wtag in round_entry.get("warTags", []):
            if wtag != "#0": 
                encoded = urllib.parse.quote(wtag)
                war_urls.append(f"https://api.clashofclans.com/v1/clanwarleagues/wars/{encoded}")

    tasks = [fetch_with_semaphore(u, None) for u in war_urls]
    war_results = await asyncio.gather(*tasks)

    for war in war_results:
        if not war: continue
        def add_stats(c):
            if c['tag'] in stats:
                stats[c['tag']]['stars'] += c.get('stars', 0)
                stats[c['tag']]['dest'] += c.get('destructionPercentage', 0.0)
        add_stats(war.get('clan', {}))
        add_stats(war.get('opponent', {}))

    ranking_list = [{"tag": k, **v} for k, v in stats.items()]
    ranking_list.sort(key=lambda x: (x['stars'], x['dest']), reverse=True)

    standings_db = []
    for rank, clan in enumerate(ranking_list, 1):
        standings_db.append({
            "season": season, "clan_tag": clan['tag'], "clan_name": clan['name'],
            "stars": clan['stars'], "destruction": clan['dest'], "rank": rank
        })

    if standings_db:
        async with AsyncSessionLocal() as session:
            await session.execute(insert(CWLStanding).values(standings_db))
            await session.commit()
            print(f"🏆 Saved Group: {tag}")

async def process_smart_cwl_batch(tags: list):
    tasks = [smart_cwl_worker(tag) for tag in tags]
    await asyncio.gather(*tasks)
