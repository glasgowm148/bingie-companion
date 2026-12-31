# SPDX-License-Identifier: GPL-3.0-or-later
"""Order the feed before Bingie Helper builds a page of playable ListItems."""
import hashlib
import json

PUBLIC = {'trakt_popular': 'popular', 'trakt_trending': 'trending'}
SYNC = {'trakt_watchlist': 'watchlist', 'trakt_collection': 'collection'}
FILTERS = ('genres', 'years', 'query', 'languages', 'countries', 'runtimes', 'studio_ids')
TMDB_KEYS = {
    'movie': {'title': 'title', 'year': 'primary_release_date', 'rating': 'vote_average'},
    'tv': {'title': 'name', 'year': 'first_air_date', 'rating': 'vote_average'},
}


class IncompleteList(Exception):
    """A failed or inconsistent read must never become a cached ranking."""


def ordered(rows, field, direction):
    # Keep the provider's rank for ties. Unrated and undated titles go last both ways.
    present, missing = [], []
    for row in rows:
        (present if row.get(field) else missing).append(row)
    key = (lambda r: r['title'].casefold()) if field == 'title' else (lambda r: r[field])
    return sorted(present, key=key, reverse=direction == 'desc') + missing


def fetch_chart(request, path, kind, filters, cancelled):
    """Follow the actual page count. Keep only small sort keys and provider IDs."""
    rows = {}
    page = 1
    expected = None
    while True:
        if cancelled():
            raise IncompleteList
        response = request(path, page=page, limit=250, extended='full', **filters)
        if not response:
            raise IncompleteList
        headers = response.headers
        pages = int(headers['X-Pagination-Page-Count'])
        total = int(headers['X-Pagination-Item-Count'])
        if expected is None:
            expected = (pages, total)
        # These finite charts normally take 2–5 calls. Refuse unbounded feeds
        # and changes to the pagination contract instead of displaying a prefix.
        if (pages, total) != expected or not page <= pages <= 20 or int(headers['X-Pagination-Page']) != page:
            raise IncompleteList
        entries = response.json()
        if not isinstance(entries, list) or not entries:
            raise IncompleteList
        for entry in entries:
            media = entry.get(kind, entry)
            ids = media['ids']
            rows.setdefault(ids['trakt'], {
                'ids': ids, 'title': media['title'], 'year': media.get('year'),
                'rating': media['rating'], 'votes': media.get('votes', 0)})
        if page == pages:
            break
        page += 1
    if len(rows) != total:
        raise IncompleteList
    # The base helper cannot open entries without a TMDb ID either.
    return [r for r in rows.values() if r['ids'].get('tmdb')]


def chart(api, info, kind, params):
    import xbmc
    from tmdbbingiehelper.lib.files.bcache import BasicCache

    filters = {k: params[k] for k in FILTERS if params.get(k)}
    path = f'{kind}s/{PUBLIC[info]}'
    # Reuse one complete snapshot across pages, directions and sort methods.
    # Personal lists never enter this cache.
    key = hashlib.sha256(json.dumps([path, filters], sort_keys=True).encode()).hexdigest()
    cache = BasicCache(filename='grid-order.db')
    rows = cache.get_cache(key)
    if rows:
        return rows
    rows = fetch_chart(api.get_response, path, kind, filters, xbmc.Monitor().abortRequested)
    cache.set_cache(rows, key, cache_days=1/24)
    return rows


def sync_rows(api, info, kind):
    from tmdbbingiehelper.lib.api.trakt.sync.itemlist import ItemListSyncDataFactory

    # Read all entries from the active profile's existing sync store. Request
    # the community score, never the user's personal rating.
    source = ItemListSyncDataFactory(SYNC[info], api, item_type=kind, sort_by='title',
                                     item_keys=('year', 'trakt_rating', 'trakt_votes'))
    rows = []
    for item in source.items or ():
        props = item['infoproperties']
        rows.append({'ids': {'tmdb': item['id']}, 'title': item['title'],
                     'year': props['year'], 'rating': props['trakt_rating'],
                     'votes': props['trakt_votes']})
    return rows


def trakt_page(container, info, media, field, direction):
    from tmdbbingiehelper.lib.addon.consts import TRAKT_BASIC_LISTS, TRAKT_SYNC_LISTS
    from tmdbbingiehelper.lib.addon.plugin import convert_type, get_plugin_category
    from tmdbbingiehelper.lib.api.trakt.items import TraktItems
    from tmdbbingiehelper.lib.items.pages import PaginatedItems

    api = container.trakt_api
    kind = convert_type(media, 'trakt')
    params = container.params
    if info in PUBLIC:
        rows = chart(api, info, kind, params)
        model = TRAKT_BASIC_LISTS[info]
        limit = int(params.get('limit') or api.item_limit)
    else:
        rows = sync_rows(api, info, kind)
        model = TRAKT_SYNC_LISTS[info]
        limit = api.sync_item_limit

    page = PaginatedItems(ordered(rows, field, direction), page=params.get('page'), limit=limit)
    items = TraktItems(page.items, trakt_type=kind).configure_items()['items']
    # Preserve the helper's paths, context actions, artwork and play states.
    # A TMDb detail lookup must not silently swap the rating we just sorted by.
    by_id = {str(r['ids']['tmdb']): r for r in page.items}
    for item in items:
        row = by_id[str(item['unique_ids']['tmdb'])]
        props = item['infoproperties']
        props['Bingie.Total'] = f'{len(rows):,}'
        if field == 'rating' and row.get('rating'):
            props['Bingie.Rating'] = row['rating']
            props['Bingie.Score'] = f"Trakt {row['rating']:.2f}"
            props['Bingie.Votes'] = row['votes']
    container.tmdb_cache_only = False
    container.kodi_db = container.get_kodi_database(media)
    container.library = convert_type(media, 'library')
    container.container_content = convert_type(media, 'container')
    container.plugin_category = get_plugin_category(model, convert_type(media, 'plural'))
    return items + page.next_page


def get_items(container):
    params = container.params
    info, media = params.get('info'), params.get('tmdb_type')
    if (media not in TMDB_KEYS or (info not in PUBLIC and info not in SYNC and info != 'discover')
            or params.get('randomise') or params.get('random') or params.get('sort_key')):
        return container.get_items(**params)

    import xbmcplugin
    xbmcplugin.setProperty(container.handle, 'Bingie.Sort', 'all')
    field, _, direction = params.get('bingie_sort', '').partition('.')
    if field not in TMDB_KEYS[media] or direction not in ('asc', 'desc'):
        return container.get_items(**params)
    if info == 'discover':
        # Retain language, region, genre, certification and every other filter.
        query = dict(params)
        query.pop('bingie_sort')
        query['sort_by'] = f'{TMDB_KEYS[media][field]}.{direction}'
        return container.get_items(**query)

    try:
        return trakt_page(container, info, media, field, direction)
    except (IncompleteList, KeyError, TypeError, ValueError, OSError) as exc:
        import xbmc
        import xbmcgui
        xbmc.log('Bingie: could not order full list (' + type(exc).__name__ + ')', xbmc.LOGWARNING)
        if not xbmc.Monitor().abortRequested():
            xbmcgui.Dialog().notification('Bingie', 'Could not load the full list. Go back and try again.')
        return []
