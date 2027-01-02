# SPDX-License-Identifier: GPL-3.0-or-later
"""Order the feed before Bingie Helper builds a page of playable ListItems."""
import hashlib
import json
import re

PUBLIC = {'trakt_popular': 'popular', 'trakt_trending': 'trending'}
SYNC = {'trakt_watchlist': 'watchlist', 'trakt_collection': 'collection', 'trakt_history': 'watched'}
RECOMMENDATIONS = 'trakt_recommendations'
CACHE_FORMAT = 2  # Older snapshots may contain unvalidated sort keys.
FILTERS = ('genres', 'years', 'query', 'languages', 'countries', 'runtimes', 'studio_ids')
TMDB_KEYS = {
    'movie': {'title': 'title', 'year': 'primary_release_date', 'rating': 'vote_average'},
    'tv': {'title': 'name', 'year': 'first_air_date', 'rating': 'vote_average'},
}


class IncompleteList(Exception):
    """A failed or inconsistent read must never become a cached ranking."""


class ChangedChart(IncompleteList):
    """Individually valid public pages disagree about the chart."""


def ordered(rows, field, direction):
    # Keep the provider's rank for ties. Unrated and undated titles go last both ways.
    present, missing = [], []
    for row in rows:
        (present if row.get(field) else missing).append(row)
    def key(row):
        if field == 'title':
            return row['title'].casefold()
        if field == 'year':
            return row['year'], row.get('date') or ''
        return row[field]

    return sorted(present, key=key, reverse=direction == 'desc') + missing


def chart_row(entry, kind):
    """Validate the sort keys before they can enter the shared chart cache."""
    media = entry.get(kind, entry) if isinstance(entry, dict) else None
    if not isinstance(media, dict):
        raise IncompleteList('invalid chart entry')
    ids, title, year = media.get('ids'), media.get('title'), media.get('year')
    date = media.get('released') or media.get('first_aired') or ''
    rating, votes = media.get('rating'), media.get('votes') or 0
    if not isinstance(ids, dict) or type(ids.get('trakt')) is not int or ids['trakt'] <= 0:
        raise IncompleteList('invalid Trakt ID')
    if ids.get('tmdb') and (type(ids['tmdb']) is not int or ids['tmdb'] < 0):
        raise IncompleteList('invalid TMDb ID')
    if not isinstance(title, str) or not isinstance(date, str) or (year is not None and type(year) is not int):
        raise IncompleteList('invalid title or date')
    if rating is not None and (type(rating) not in (int, float) or not 0 <= rating <= 10):
        raise IncompleteList('invalid rating')
    if type(votes) is not int or votes < 0:
        raise IncompleteList('invalid vote count')
    return {'ids': ids, 'title': title, 'year': year, 'date': date[:10], 'rating': rating, 'votes': votes}


def fetch_chart(request, path, kind, filters, cancelled, *, personal=False, limit=250):
    """Follow the actual page count. Keep only small sort keys and provider IDs."""
    rows = {}
    page = 1
    expected = None
    while True:
        if cancelled():
            raise IncompleteList('cancelled')
        response = request(path, page=page, limit=100 if personal else limit, extended='full', **filters)
        if not response:
            raise IncompleteList('request failed')
        headers = response.headers
        entries = response.json()
        if not isinstance(entries, list):
            raise IncompleteList('invalid response')
        # The recommendations endpoint can return one finite set without
        # pagination headers. Never apply this exception to a public chart.
        if personal and not any(k.lower().startswith('x-pagination-') for k in headers):
            pages, total, current = 1, len(entries), 1
        else:
            pages = int(headers['X-Pagination-Page-Count'])
            total = int(headers['X-Pagination-Item-Count'])
            current = int(headers['X-Pagination-Page'])
        if personal and page == current == 1 and pages in (0, 1) and total == 0 and not entries:
            return []
        if expected is None:
            expected = (pages, total)
        # These finite charts normally take 2–5 calls. Refuse unbounded feeds
        # and changes to the pagination contract instead of displaying a prefix.
        if not 0 < pages <= 20:
            raise IncompleteList('invalid page count')
        if (pages, total) != expected or current != page or not entries:
            raise ChangedChart('pagination changed at page %d' % page)
        for entry in entries:
            row = chart_row(entry, kind)
            rows.setdefault(row['ids']['trakt'], row)
        if page == pages:
            break
        page += 1
    if cancelled():
        raise IncompleteList('cancelled')
    if len(rows) != total:
        raise ChangedChart('received %d distinct titles of %d' % (len(rows), total))
    # The base helper cannot open entries without a TMDb ID either.
    return [r for r in rows.values() if r['ids'].get('tmdb')]


def chart(api, info, kind, params):
    import xbmc
    from tmdbbingiehelper.lib.files.bcache import BasicCache

    filters = {k: params[k] for k in FILTERS if params.get(k)}
    path = f'{kind}s/{PUBLIC[info]}'
    # Reuse one complete snapshot across pages, directions and sort methods.
    # Personal lists never enter this cache.
    key = hashlib.sha256(json.dumps([CACHE_FORMAT, path, filters], sort_keys=True).encode()).hexdigest()
    cache = BasicCache(filename='grid-order.db')
    rows = cache.get_cache(key)
    if rows:
        return rows
    cancelled = xbmc.Monitor().abortRequested
    try:
        rows = fetch_chart(api.get_response, path, kind, filters, cancelled)
    except ChangedChart as exc:
        # Adjacent pages can belong to different chart updates. Start over
        # once with fresh page boundaries, never merge different snapshots.
        xbmc.log('Bingie: refreshing public chart (%s)' % exc, xbmc.LOGINFO)
        rows = fetch_chart(api.get_response, path, kind, filters, cancelled, limit=200)
    cache.set_cache(rows, key, cache_days=1/24)
    return rows


def sync_rows(api, info, kind):
    from tmdbbingiehelper.lib.api.trakt.sync.itemlist import ItemListSyncDataFactory

    # Read all entries from the active profile's existing sync store. Request
    # the community score, never the user's personal rating.
    source = ItemListSyncDataFactory(SYNC[info], api, item_type=kind, sort_by='title',
                                     item_keys=('year', 'premiered', 'trakt_rating', 'trakt_votes'))
    rows = []
    for item in source.items or ():
        props = item['infoproperties']
        rows.append({'ids': {'tmdb': item['id']}, 'title': item['title'],
                     'year': props['year'], 'date': props['premiered'],
                     'rating': props['trakt_rating'],
                     'votes': props['trakt_votes']})
    return rows


LIST_KEYS = {'rating': 'percentage', 'title': 'title', 'year': 'released'}


def add_score(item, row, provider='Trakt'):
    score = row.get('rating')
    props = item['infoproperties']
    # Override detail lookups even for unrated entries. Otherwise a different
    # provider's score can appear among the unrated titles at the bottom.
    props['Bingie.Rating'] = score or 0.0
    props['Bingie.Votes'] = row.get('votes', 0)
    precision = 1 if provider == 'TMDb' else 2
    props['Bingie.Score'] = f'{provider} {score:.{precision}f}' if score else provider + ' unrated'


def user_list_page(container, field, direction):
    """Curated lists support server ordering, even when longer than the API limit."""
    from tmdbbingiehelper.lib.api.trakt.items import TraktItems
    from tmdbbingiehelper.lib.items.pages import get_next_page

    params = container.params
    slug, user = params['list_slug'], params.get('user_slug') or 'me'
    path = f'lists/{slug}/items' if user == 'official' else f'users/{user}/lists/{slug}/items'
    api = container.trakt_api
    page = int(params.get('page') or 1)
    key = LIST_KEYS[field]
    response = api.get_response(path, page=page, limit=api.item_limit, extended='full',
                                sort_by=key, sort_how=direction)
    if not response:
        raise IncompleteList
    h = response.headers
    if (h.get('X-Sort-By') != key or h.get('X-Sort-How') != direction
            or int(h['X-Pagination-Page']) != page):
        raise IncompleteList
    records = response.json()
    result = TraktItems(records, headers=h).configure_items(permitted_types=['movie', 'show', 'person', 'episode'])
    container.tmdb_cache_only = False
    container.set_mixed_content(result)
    for kind, plural in (('movie', 'movies'), ('show', 'shows')):
        meta = {str(r[kind]['ids']['trakt']): r[kind] for r in records if r.get('type') == kind}
        for item in result.get(plural, []):
            item['infoproperties']['Bingie.Total'] = f"{int(h['X-Pagination-Item-Count']):,}"
            if field == 'rating':
                add_score(item, meta[str(item['unique_ids']['trakt'])])
    return result['items'] + get_next_page(result['headers'])


def trakt_page(container, info, media, field, direction):
    from tmdbbingiehelper.lib.addon.consts import TRAKT_BASIC_LISTS, TRAKT_SYNC_LISTS
    from tmdbbingiehelper.lib.addon.plugin import convert_type, get_plugin_category
    from tmdbbingiehelper.lib.api.trakt.items import TraktItems
    from tmdbbingiehelper.lib.items.pages import PaginatedItems

    api = container.trakt_api
    kind = convert_type(media, 'trakt')
    params = container.params
    if info in PUBLIC or info == RECOMMENDATIONS:
        if info == RECOMMENDATIONS:
            import xbmc
            # Use the helper's active account and the same exclusion as its
            # own directory. Never store personal recommendations in grid-order.db.
            filters = {k: params[k] for k in FILTERS if params.get(k)}
            filters['ignore_collected'] = 'true'
            rows = fetch_chart(api.get_response, f'recommendations/{kind}s', kind, filters,
                               xbmc.Monitor().abortRequested, personal=True)
        else:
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
        if field == 'rating':
            add_score(item, row)
    container.tmdb_cache_only = False
    container.kodi_db = container.get_kodi_database(media)
    container.library = convert_type(media, 'library')
    container.container_content = convert_type(media, 'container')
    container.plugin_category = get_plugin_category(model, convert_type(media, 'plural'))
    return items + page.next_page


def get_items(container):
    params = container.params
    info, media = params.get('info'), params.get('tmdb_type')
    custom = (info == 'trakt_userlist' and re.fullmatch(r'[a-zA-Z0-9_-]+', params.get('list_slug') or '')
              and re.fullmatch(r'[a-zA-Z0-9_-]+', params.get('user_slug') or 'me'))
    supported = media in TMDB_KEYS and (info in PUBLIC or info in SYNC or info in ('discover', RECOMMENDATIONS))
    if (not supported and not custom) or params.get('randomise') or params.get('random') or params.get('sort_key'):
        return container.get_items(**params)
    import xbmcplugin
    xbmcplugin.setProperty(container.handle, 'Bingie.Sort', 'all')
    field, _, direction = params.get('bingie_sort', '').partition('.')
    if field not in LIST_KEYS or direction not in ('asc', 'desc'):
        return container.get_items(**params)
    if info == 'discover':
        # Retain language, region, genre, certification and every other filter.
        query = dict(params)
        query.pop('bingie_sort')
        query['sort_by'] = f'{TMDB_KEYS[media][field]}.{direction}'
        items = container.get_items(**query)
        if field == 'rating':
            # Keep the precise Discover score through later detail lookups.
            # The server ranks on its own index and may return rounded votes.
            for item in items or ():
                if not item.get('next_page'):
                    add_score(item, item['infolabels'], 'TMDb')
        return items

    try:
        if custom:
            return user_list_page(container, field, direction)
        return trakt_page(container, info, media, field, direction)
    except (IncompleteList, KeyError, TypeError, ValueError, OSError) as exc:
        import xbmc
        import xbmcgui
        reason = str(exc) if isinstance(exc, IncompleteList) and str(exc) else type(exc).__name__
        xbmc.log('Bingie: could not order full list (' + reason + ')', xbmc.LOGWARNING)
        if not xbmc.Monitor().abortRequested():
            xbmcgui.Dialog().notification('Bingie', 'Could not load the full list. Go back and try again.')
        return []
