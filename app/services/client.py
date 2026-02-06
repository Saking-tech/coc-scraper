import httpx
import asyncio
import random
import urllib.parse
from app.config import settings

class CoCClient:
    def __init__(self):
        self.tokens = settings.api_tokens_list
        # Pre-build headers for rotation
        self.headers_pool = [
            {"Authorization": f"Bearer {t}", "Accept": "application/json"} 
            for t in self.tokens
        ]
        
        # TUNING: Massive Connection Pool for 192 vCPUs
        limits = httpx.Limits(max_keepalive_connections=5000, max_connections=10000)
        timeout = httpx.Timeout(15.0, connect=10.0)
        
        self.client = httpx.AsyncClient(limits=limits, timeout=timeout)

    def get_random_header(self):
        return random.choice(self.headers_pool)

    async def fetch(self, url: str, client: httpx.AsyncClient = None):
        # Use internal high-perf client if none provided
        active_client = client if client else self.client
        
        retries = 3
        for i in range(retries):
            try:
                response = await active_client.get(url, headers=self.get_random_header())
                
                if response.status_code == 200:
                    return response.json()
                elif response.status_code == 404:
                    return None
                elif response.status_code == 429:
                    # Intelligent Backoff
                    wait = 0.5 * (2 ** i) # 0.5s, 1s, 2s
                    await asyncio.sleep(wait)
                    continue
                else:
                    return None
            except Exception:
                await asyncio.sleep(0.5)
        return None

    def encode_tag(self, tag: str):
        if not tag.startswith("#"): tag = f"#{tag}"
        return urllib.parse.quote(tag)

api_client = CoCClient()
