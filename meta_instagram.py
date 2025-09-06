import os, httpx, datetime
from typing import List, Dict, Any, Optional

META_BASE = "https://graph.facebook.com/v20.0"

def _token():
    return os.getenv("META_ACCESS_TOKEN")

def _ig_id():
    return os.getenv("IG_BUSINESS_ID")

async def fetch_ig_media_and_insights() -> Dict[str, Any]:
    """
    Pull latest IG media + basic insights for each media.
    Requires: IG_BUSINESS_ID, META_ACCESS_TOKEN with permissions:
      instagram_manage_insights, pages_read_engagement (usually needed via connected FB Page), instagram_basic
    """
    token = _token()
    ig_id = _ig_id()
    if not token or not ig_id or "replace_me" in (token + ig_id):
        return {"ok": False, "reason": "Missing IG credentials in .env", "items": []}

    fields_media = "id,caption,media_type,permalink,timestamp"
    async with httpx.AsyncClient(timeout=30) as client:
        media_resp = await client.get(f"{META_BASE}/{ig_id}/media", params={
            "fields": fields_media,
            "access_token": token,
            "limit": 50
        })
        media_resp.raise_for_status()
        media = media_resp.json().get("data", [])

        items = []
        for m in media:
            media_id = m["id"]
            # Basic per-media insights vary by media_type; using common metrics when available
            try:
                ins = await client.get(f"{META_BASE}/{media_id}/insights", params={
                    "metric": "impressions,reach,likes,comments,saves",
                    "access_token": token
                })
                ins.raise_for_status()
                metrics_map = {d["name"]: d.get("values", [{}])[-1].get("value") for d in ins.json().get("data", [])}
            except Exception:
                metrics_map = {}

            items.append({
                "platform_post_id": media_id,
                "title": (m.get("caption") or "")[:120],
                "media_type": m.get("media_type"),
                "url": m.get("permalink"),
                "published_at": m.get("timestamp"),
                "metrics": {
                    "impressions": metrics_map.get("impressions"),
                    "reach": metrics_map.get("reach"),
                    "likes": metrics_map.get("likes"),
                    "comments": metrics_map.get("comments"),
                    "saves": metrics_map.get("saves"),
                }
            })
        return {"ok": True, "items": items}
