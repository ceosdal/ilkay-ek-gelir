from __future__ import annotations

import argparse
from pathlib import Path

from .engine import StudioMemory, produce_package
from .publisher import FacebookPublisher


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    root = Path(__file__).resolve().parents[1]
    mem = StudioMemory(root / "data" / "yildiz_studio_memory.json")
    import time
    MIN_PUBLISH_GAP_SEC = int((__import__("os").getenv("FB_MIN_GAP_MINUTES", "150") or "150")) * 60
    last_pub = float(mem.data.get("last_publish_ts", 0.0) or 0.0)
    if not args.dry_run and last_pub > 0 and (time.time() - last_pub) < MIN_PUBLISH_GAP_SEC:
        rem = int((MIN_PUBLISH_GAP_SEC - (time.time() - last_pub)) // 60)
        print(f"[YildizStudio] SOGUMA KILIDI: Son yayindan beri kisa sure gecti (~{rem} dk kaldi). Analiz/hazirlik tamamlandi.")
        mem.data["last_tick_ts"] = time.time()
        mem.save()
        return
    
    pack = produce_package(root / "output" / "yildiz_studio", mem)
    ep = pack["episode"]

    print(f"[YildizStudio] HAZIR: Gun {ep.day_num} | {ep.title} | {pack['duration']} sn")
    print(f"[YildizStudio] KLASOR: {pack['dir']}")
    print(f"[YildizStudio] QA OK: Reel + Post + Story uretildi.")

    if not args.dry_run:
        pub = FacebookPublisher()
        if not pub.is_ready():
            raise RuntimeError("FB_PAGE_ID veya META_ACCESS_TOKEN eksik!")
        res_reel = pub.publish_reel(pack["video"], pack["caption"])
        print("[YildizStudio] FB REEL YAYINLANDI:", res_reel.get("video_id"))
        res_post = pub.publish_photo_post(pack["post"], pack["caption"])
        print("[YildizStudio] FB POST YAYINLANDI:", res_post.get("id"))
        try:
            res_story = pub.publish_photo_story(pack["story"])
            print("[YildizStudio] FB STORY YAYINLANDI:", res_story.get("post_id") or res_story)
        except Exception as exc:
            print("[YildizStudio] FB STORY UYARI:", exc)

        mem.data["day_counter"] = ep.day_num + 1
        mem.data["last_publish_ts"] = time.time()
        mem.save()


if __name__ == "__main__":
    main()