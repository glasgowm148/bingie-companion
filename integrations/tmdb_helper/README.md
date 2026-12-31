# TMDb Bingie Helper for Bingie Experience

Version 1.0.3.2, 31 December 2026. Modified by glasgowm148. Based on
[TMDb Bingie Helper 1.0.3 by jurialmunkey and Matke](https://github.com/matke-84/repository.bingie/tree/17b28087ea7113e9f02bd3709b0d7a92c39f8614/omega/plugin.video.tmdb.bingie.helper).
This distribution and its modifications are GPL-3.0-or-later. The original
license is in the installed add-on's LICENSE.txt.

This is the same Kodi add-on ID. Updating it also updates the copy that other
skins use. Ordinary directory requests still use the original provider code.

In Bingie Poster, press **Up** from the first row and choose **Highest rated**
to rank the full list. **Original order** restores the provider ranking.

- For Trakt Popular and Trending, the helper reads the complete chart when
  you first choose a sort. It keeps IDs, titles, release dates, years, ratings and vote
  counts for an hour, then loads artwork and details for the current page.
  It checks that all batches arrived before storing a ranking. If a chart
  shifts between pages, it retries the whole chart once with a different
  page size. It never caches an incomplete result.
- Curated Trakt lists, including the IMDb rows, use Trakt’s server-side
  sort. The helper verifies which order the server applied.
- Trakt watchlists, collections and watched titles use the current profile's
  synced entries. Recommendations come from the same signed-in account.
  Neither goes into the public chart cache. The sort uses Trakt's community
  rating and labels missing scores as unrated.
- TMDb Discover keeps the original filters and requests the new order from
  TMDb before pagination. TMDb decides which results are available.
- Directories without whole-list support keep the skin's page sort.

## Rebuild

Run `python3 scripts/build_tmdb_helper.py` from the root of
[bingie-companion](https://github.com/glasgowm148/bingie-companion/tree/tmdb-helper-v1.0.3.2).
The builder verifies the upstream ZIP, adds the grid ordering module and
this notice, updates the manifest and hooks into `items/container.py` to
order results, preserve scores and finish empty directory requests. The ZIP includes the complete installed Python source.
The other Kodi add-ons and the Android components are separate packages.
