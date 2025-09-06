import os, httpx
from typing import Dict, Any

META_BASE = "https://graph.facebook.com/v20.0"

def _token():
    return os.getenv("META_ACCESS_TOKEN")

def _page_id():
    return os.getenv("FB_PAGE_ID")

async def fetch_page_posts_and_insights() -> Dict[str, Any]:
    """
    Pull latest FB Page posts + basic insights.
    Requires: pages_read_engagement, pages_show_list (and possibly pages_read_user_content for comments data).
    """
    token = _token()
    page_id = _page_id()
    if not token or not page_id or "replace_me" in (token + page_id):
        return {"ok": False, "reason": "Missing FB credentials in .env", "items": []}

    fields_posts = "id,message,permalink_url,created_time"
    async with httpx.AsyncClient(timeout=30) as client:
        posts_resp = await client.get(f"{META_BASE}/{page_id}/posts", params={
            "fields": fields_posts,
            "access_token": token,
            "limit": 50
        })
        posts_resp.raise_for_status()
        posts = posts_resp.json().get("data", [])

        items = []
        for p in posts:
            post_id = p["id"]
            # Use a common set of insights where available
            try:
                ins = await client.get(f"{META_BASE}/{post_id}/insights", params={
                    "metric": "post_impressions,post_engaged_users,post_reactions_by_type_total,post_comments,post_shares",
                    "access_token": token
                })
                ins.raise_for_status()
                d = ins.json().get("data", [])
                def find(name):
                    for i in d:
                        if i.get("name") == name:
                            vals = i.get("values", [])
                            return vals[-1].get("value") if vals else None
                    return None
                metrics = {
                    "impressions": find("post_impressions"),
                    "engaged": find("post_engaged_users"),
                    "comments": find("post_comments"),
                    "shares": find("post_shares"),
                }
                reactions = find("post_reactions_by_type_total") or {}
                metrics["likes"] = reactions.get("like")
                metrics["love"] = reactions.get("love")
            except Exception:
                metrics = {}

            items.append({
                "platform_post_id": post_id,
                "title": (p.get("message") or "")[:120],
                "media_type": "post",
                "url": p.get("permalink_url"),
                "published_at": p.get("created_time"),
                "metrics": metrics
            })
        return {"ok": True, "items": items}
