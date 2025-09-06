import os, httpx, datetime
from typing import Dict, Any, List

API = "https://www.googleapis.com/youtube/v3"

def _key():
    return os.getenv("YOUTUBE_API_KEY")

def _channel():
    return os.getenv("YOUTUBE_CHANNEL_ID")

async def fetch_channel_videos_and_stats() -> Dict[str, Any]:
    """
    Public read-only using API key:
      - List recent videos from uploads playlist
      - Fetch statistics for each video
    """
    key = _key()
    ch = _channel()
    if not key or not ch or "replace_me" in (key + ch):
        return {"ok": False, "reason": "Missing YouTube API key or channel id", "items": []}

    async with httpx.AsyncClient(timeout=30) as client:
        # get uploads playlist id
        ch_resp = await client.get(f"{API}/channels", params={
            "part": "contentDetails",
            "id": ch,
            "key": key
        })
        ch_resp.raise_for_status()
        items = ch_resp.json().get("items", [])
        if not items:
            return {"ok": False, "reason": "Channel not found", "items": []}
        uploads_id = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]

        # list videos
        vids_resp = await client.get(f"{API}/playlistItems", params={
            "part": "contentDetails,snippet",
            "playlistId": uploads_id,
            "maxResults": 30,
            "key": key
        })
        vids_resp.raise_for_status()
        vids = vids_resp.json().get("items", [])

        video_ids = [v["contentDetails"]["videoId"] for v in vids]
        if not video_ids:
            return {"ok": True, "items": []}

        stats_resp = await client.get(f"{API}/videos", params={
            "part": "statistics,snippet",
            "id": ",".join(video_ids),
            "key": key
        })
        stats_resp.raise_for_status()
        stats = {v["id"]: v for v in stats_resp.json().get("items", [])}

        items_out = []
        for v in vids:
            vid = v["contentDetails"]["videoId"]
            s = stats.get(vid, {})
            snip = s.get("snippet", v.get("snippet", {}))
            st = s.get("statistics", {})
            items_out.append({
                "platform_post_id": vid,
                "title": snip.get("title"),
                "media_type": "video",
                "url": f"https://youtu.be/{vid}",
                "published_at": v["contentDetails"]["videoPublishedAt"],
                "metrics": {
                    "views": int(st.get("viewCount", 0)) if st.get("viewCount") is not None else None,
                    "likes": int(st.get("likeCount", 0)) if st.get("likeCount") is not None else None,
                    "comments": int(st.get("commentCount", 0)) if st.get("commentCount") is not None else None
                }
            })
        return {"ok": True, "items": items_out}
