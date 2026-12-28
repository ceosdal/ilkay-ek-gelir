from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import requests


def _env(name: str, default: str = "") -> str:
    return (os.getenv(name, default) or "").strip()


class FacebookPublisher:
    def __init__(self) -> None:
        self.page_id = _env("FB_PAGE_ID") or _env("FACEBOOK_PAGE_ID")
        self.token = _env("META_ACCESS_TOKEN") or _env("FACEBOOK_PAGE_ACCESS_TOKEN") or _env("FB_ACCESS_TOKEN")
        self.ver = _env("META_GRAPH_VERSION", "v21.0")
        self.base = f"https://graph.facebook.com/{self.ver}"

    def is_ready(self) -> bool:
        return bool(self.page_id and self.token)

    def publish_reel(self, video_path: Path, description: str) -> dict[str, Any]:
        # 1) Start upload session
        r1 = requests.post(
            f"{self.base}/{self.page_id}/video_reels",
            data={"upload_phase": "start", "access_token": self.token},
            timeout=30,
        )
        r1.raise_for_status()
        vid = r1.json()["video_id"]

        # 2) Upload binary
        data = video_path.read_bytes()
        r2 = requests.post(
            f"https://rupload.facebook.com/video-upload/{self.ver}/{vid}",
            headers={
                "Authorization": f"OAuth {self.token}",
                "offset": "0",
                "file_size": str(len(data)),
            },
            data=data,
            timeout=180,
        )
        r2.raise_for_status()

        # 3) Finish & publish
        r3 = requests.post(
            f"{self.base}/{self.page_id}/video_reels",
            data={
                "upload_phase": "finish",
                "video_id": vid,
                "video_state": "PUBLISHED",
                "description": description,
                "access_token": self.token,
            },
            timeout=60,
        )
        r3.raise_for_status()
        return {"video_id": vid, "resp": r3.json()}

    def publish_photo_post(self, photo_path: Path, message: str) -> dict[str, Any]:
        with open(photo_path, "rb") as f:
            r = requests.post(
                f"{self.base}/{self.page_id}/photos",
                data={"caption": message, "published": "true", "access_token": self.token},
                files={"source": (photo_path.name, f, "image/png")},
                timeout=60,
            )
        r.raise_for_status()
        return r.json()

    def publish_photo_story(self, photo_path: Path) -> dict[str, Any]:
        with open(photo_path, "rb") as f:
            r1 = requests.post(
                f"{self.base}/{self.page_id}/photos",
                data={"published": "false", "access_token": self.token},
                files={"source": (photo_path.name, f, "image/png")},
                timeout=60,
            )
        r1.raise_for_status()
        pid = r1.json()["id"]
        r2 = requests.post(
            f"{self.base}/{self.page_id}/photo_stories",
            data={"photo_id": pid, "access_token": self.token},
            timeout=60,
        )
        r2.raise_for_status()
        return r2.json()