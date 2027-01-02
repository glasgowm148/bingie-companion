# TMDb Bingie Helper for Bingie Experience

Version 1.0.3.5, 2 January 2027. Modified by glasgowm148. Based on
[TMDb Bingie Helper 1.0.3 by jurialmunkey and Matke](https://github.com/matke-84/repository.bingie/tree/17b28087ea7113e9f02bd3709b0d7a92c39f8614/omega/plugin.video.tmdb.bingie.helper).
This distribution and its modifications are GPL-3.0-or-later. The original
license is in the installed add-on's LICENSE.txt.

This is the same Kodi add-on ID. Updating it also updates the copy that other
skins use. Ordinary directory requests still use the original provider code.

## Open a show

Select a series to see its details, including after **Next page** on a Home widget. Choose **More Episodes** to browse seasons. The helper keeps the widget’s filters and page size. Movies, seasons, episodes and **Browse** work as before.

Change this under **Skin settings → Video info dialog → Open TV show information in TMDb Bingie Helper**. Recent Bingie Experience installs have it on by default. Updates keep your existing choice.

Reopening a mixed list also picks up your choice, even when Kodi labels the list as movies.

The **Play** button needs just one next episode. When Trakt has no match, the info dialog asks the helper to prepare only the first episode of season one. Opening the season itself still lists all its episodes.

## Sort a grid

In Bingie Poster, press **Up** from the first row and choose **Highest rated**
to rank the full list. **Original order** restores the provider ranking.

- For Trakt Popular and Trending, the helper reads the complete chart when
  you first choose a sort. It keeps IDs, titles, release dates, years, ratings and vote
  counts for an hour, then loads artwork and details for the current page.
  It checks that all batches arrived before storing a ranking. If a chart
  shifts between pages, it retries the whole chart once with a different
  page size. It checks the sort keys before caching a chart. A malformed
  score can no longer break subsequent sorts for the full hour.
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
[bingie-companion](https://github.com/glasgowm148/bingie-companion) at the matching helper release tag.
The builder verifies the upstream ZIP, adds the grid ordering and TV information modules and
this notice, updates the manifest and hooks into `items/container.py` to
order results, preserve scores and finish empty directory requests. A hook in `items/router.py` opens information for marked shows. The fallback in `api/trakt/lists.py` honours the dialog’s single-episode request. The ZIP includes the complete installed Python source.
The other Kodi add-ons and the Android components are separate packages.
