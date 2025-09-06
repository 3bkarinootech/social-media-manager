import os, asyncio, datetime
from typing import List, Optional, Dict, Any
from fastapi import FastAPI, HTTPException, Depends, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from dotenv import load_dotenv

from db import Base, engine, SessionLocal, Account, Post, Metric
from sqlalchemy.orm import Session
from sqlalchemy import select, func, desc

# Load env
load_dotenv()

# Initialize DB
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Social Manager (Free)")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static frontend (optional if you want to open index.html directly)
frontend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "frontend"))
if os.path.exists(frontend_dir):
    app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="frontend")

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ------------------ Models ------------------
class ManualPost(BaseModel):
    platform: str  # "tiktok" or others
    platform_post_id: str
    title: Optional[str] = None
    media_type: Optional[str] = None
    url: Optional[str] = None
    published_at: Optional[datetime.datetime] = None

class ManualMetrics(BaseModel):
    platform_post_id: str
    views: Optional[int] = None
    likes: Optional[int] = None
    comments: Optional[int] = None
    shares: Optional[int] = None
    saves: Optional[int] = None
    reach: Optional[int] = None
    impressions: Optional[int] = None

# ------------------ Health ------------------
@app.get("/api/health")
async def health():
    return {"ok": True, "time": datetime.datetime.utcnow().isoformat()}

# ------------------ Manual Import (TikTok-friendly) ------------------
@app.post("/api/manual-import/post")
async def manual_import_post(payload: ManualPost, db: Session = Depends(get_db)):
    p = db.query(Post).filter_by(platform_post_id=payload.platform_post_id).first()
    if p:
        # update basic fields
        p.title = payload.title or p.title
        p.media_type = payload.media_type or p.media_type
        p.url = payload.url or p.url
        p.published_at = payload.published_at or p.published_at
    else:
        p = Post(
            platform=payload.platform.lower(),
            account_id_fk=None,
            platform_post_id=payload.platform_post_id,
            title=payload.title,
            media_type=payload.media_type,
            url=payload.url,
            published_at=payload.published_at or datetime.datetime.utcnow()
        )
        db.add(p)
    db.commit()
    return {"ok": True, "post_id": p.id}

@app.post("/api/manual-import/metrics")
async def manual_import_metrics(payload: ManualMetrics, db: Session = Depends(get_db)):
    p = db.query(Post).filter_by(platform_post_id=payload.platform_post_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="post not found")
    m = Metric(
        post=p,
        views=payload.views,
        likes=payload.likes,
        comments=payload.comments,
        shares=payload.shares,
        saves=payload.saves,
        reach=payload.reach,
        impressions=payload.impressions,
    )
    db.add(m)
    db.commit()
    return {"ok": True, "metric_id": m.id}

# ------------------ Pull from Platforms ------------------
@app.post("/api/pull/{platform}")
async def pull_platform(platform: str, db: Session = Depends(get_db)):
    platform = platform.lower()
    items: List[Dict[str, Any]] = []
    ok = True
    reason = None

    if platform == "instagram":
        from services.meta_instagram import fetch_ig_media_and_insights
        resp = await fetch_ig_media_and_insights()
        ok, reason, items = resp.get("ok"), resp.get("reason"), resp.get("items", [])
    elif platform == "facebook":
        from services.meta_facebook import fetch_page_posts_and_insights
        resp = await fetch_page_posts_and_insights()
        ok, reason, items = resp.get("ok"), resp.get("reason"), resp.get("items", [])
    elif platform == "youtube":
        from services.youtube import fetch_channel_videos_and_stats
        resp = await fetch_channel_videos_and_stats()
        ok, reason, items = resp.get("ok"), resp.get("reason"), resp.get("items", [])
    else:
        raise HTTPException(status_code=400, detail="Unsupported platform")

    if not ok:
        return {"ok": False, "reason": reason}

    # Upsert posts + add a fresh Metric snapshot
    count_new = 0
    for it in items:
        p = db.query(Post).filter_by(platform_post_id=it["platform_post_id"]).first()
        if not p:
            p = Post(platform=platform, platform_post_id=it["platform_post_id"])
            count_new += 1
            db.add(p)
        p.title = it.get("title") or p.title
        p.media_type = it.get("media_type") or p.media_type
        p.url = it.get("url") or p.url
        # parse datetime
        pub = it.get("published_at")
        if pub:
            try:
                # handle ISO strings
                from dateutil import parser as dtparser
                p.published_at = dtparser.parse(pub)
            except Exception:
                pass
        # metric snapshot
        mt = it.get("metrics") or {}
        if mt:
            m = Metric(post=p,
                       views=mt.get("views"),
                       likes=mt.get("likes"),
                       comments=mt.get("comments"),
                       shares=mt.get("shares"),
                       saves=mt.get("saves"),
                       reach=mt.get("reach"),
                       impressions=mt.get("impressions"))
            db.add(m)
    db.commit()
    return {"ok": True, "new_posts": count_new, "fetched": len(items)}

# ------------------ Lists & Summary ------------------
@app.get("/api/posts")
async def list_posts(limit: int = 100, db: Session = Depends(get_db)):
    q = db.query(Post).order_by(desc(Post.published_at)).limit(limit).all()
    return [
        {
            "platform": p.platform,
            "platform_post_id": p.platform_post_id,
            "title": p.title,
            "media_type": p.media_type,
            "url": p.url,
            "published_at": p.published_at.isoformat() if p.published_at else None
        }
        for p in q
    ]

@app.get("/api/summary")
async def summary(days: int = 30, db: Session = Depends(get_db)):
    since = datetime.datetime.utcnow() - datetime.timedelta(days=days)
    # Aggregate by platform
    rows = db.execute(
        """
        SELECT posts.platform,
               COUNT(DISTINCT posts.id) as posts_count,
               SUM(COALESCE(metrics.views,0)) as views,
               SUM(COALESCE(metrics.likes,0)) as likes,
               SUM(COALESCE(metrics.comments,0)) as comments,
               SUM(COALESCE(metrics.shares,0)) as shares
        FROM posts
        LEFT JOIN metrics ON metrics.post_id = posts.id
        WHERE (posts.published_at IS NULL OR posts.published_at >= :since)
        GROUP BY posts.platform
        """,
        {"since": since}
    ).fetchall()

    out = []
    for r in rows:
        out.append(dict(r._mapping))
    return {"since": since.isoformat(), "by_platform": out}
