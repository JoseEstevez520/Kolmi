# Monid live run (2026-12-16, our MonidClient, ~$0.0053 total)

All 4 runs COMPLETED; costs read correctly (billing matches published price).
- exa /search (type lite, 5 results): 2.2 s, $0.004. output.results[] = {id, title, url, publishedDate, author} (no image unless requested).
- parallel /image-search (fast): 2.9 s, $0.001. output.results[] = {title, image_url, source_page_url, width, height}.
- litescrape /google/scholar (sort=date, limit 5): 10.4 s (!), $0.00015. output.articles[] = {position, title, link, authors, publication_info, snippet, ...}.
- litescrape /wikipedia/article: 4.9 s, $0.00015. output.article = {page_id, title, link, text (~20 KB)}.
- discover: 0.7–3 s; ranking is noisy (zillow ranked first for "scientific papers"); many items `metrics.status=unknown`.

## Bugs / changes
1. Image extraction misses snake_case keys: `image_url` (parallel), also likely `thumbnail_url`, `thumbnailUrl`, `og_image`. Match keys case/sep-insensitively (image, image_url, imageurl, thumbnail, thumbnail_url, og:image, og_image, images[0], src for image results) and take https only. Link for a source: `url` | `link` | `source_page_url` | `id` when it's a URL.
2. find_tools result should show the agent `metrics.status` and `metrics.runTimeMs.p50` and price, and the prompt should prefer healthy/stable, fast and cheap endpoints (exa `type: lite|instant`, small `numResults`, parallel image-search `mode: fast`).
3. Scholar via litescrape is slow (~10 s): keep the 12 s cap; pass the endpoint's own `timeout` param when it has one (≤ 10).
4. Wikipedia output is ~20 KB: the `output=slice&outputMaxBytes=24000` cap is right; `_compact` must keep the first N chars of long text fields.
5. Good default toolkit to hint (not force): exa /search (web+recent), parallel /image-search (images), litescrape /google/scholar (papers), litescrape /wikipedia/article (grounding).
