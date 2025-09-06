import os, asyncio, time
from apscheduler.schedulers.background import BackgroundScheduler
from dotenv import load_dotenv
from httpx import AsyncClient

load_dotenv()

BASE = os.getenv("BASE_URL", "http://127.0.0.1:8000")

scheduler = BackgroundScheduler()

async def pull_all():
    async with AsyncClient(timeout=60) as client:
        for p in ["instagram", "facebook", "youtube"]:
            try:
                resp = await client.post(f"{BASE}/api/pull/{p}")
                print(p, resp.status_code, resp.text[:200])
            except Exception as e:
                print("error pulling", p, e)

def job():
    asyncio.run(pull_all())

if __name__ == "__main__":
    scheduler.add_job(job, "interval", hours=6, id="pull_all")
    scheduler.start()
    print("Scheduler started. Press Ctrl+C to exit.")
    try:
        while True:
            time.sleep(60)
    except KeyboardInterrupt:
        scheduler.shutdown()
