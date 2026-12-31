# Weekly YouTube compilation (Stick Scrap only)

Every Saturday, all finished fights completed Monday to Friday are joined into one landscape YouTube video.

- `videos.json`: every finished fight. **When a fight is finished (narrator recorded, approved), push its YouTube version to this repo and add an entry here.** Drafts, silent versions and music tests never go in. One entry per fight: the full YouTube cut, not the shorter TikTok cut of the same fight.
- `log.json`: every compilation, its videos and its link. A video listed here is never used again.
- `build.py`: builds the video, thumbnail and chapters, and runs the checks. It never uploads.

`python3 compilation/build.py --saturday YYYY-MM-DD --thumb id,id,id --thumb-text "8 STICK FIGHTS"` (about 1.5 minutes per fight, so run it in the background).

The finished video goes on the `weekly-video` branch, which is replaced each week, so Metricool can fetch it.

`log.json` entry: `{"saturday","status":"booked|published|failed","videos":[ids],"title","seconds","metricool_uuid","publish_at","youtube_url"}`
