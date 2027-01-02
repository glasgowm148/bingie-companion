"""Merge explicitly configured video folders without accounts or shared profile state."""
import math
import re
from urllib.parse import urlsplit

from .common import rpc


def allowed_source(value):
    try:
        if not isinstance(value, str) or not value.strip():
            return False
        parsed = urlsplit(value)
        if parsed.username is not None or parsed.password is not None:
            return False
        if parsed.scheme == 'plugin':
            # Asking Kodi to list this very widget would enter serve() again.
            return (bool(re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_.-]*', parsed.netloc)) and
                    parsed.netloc.casefold() != 'script.bingie.companion')
        return parsed.scheme == 'videodb' and bool(parsed.netloc or parsed.path.strip('/'))
    except ValueError:
        return False


def _seconds(item, field):
    resume = item.get('resume')
    value = resume.get(field) if isinstance(resume, dict) else None
    if isinstance(value, bool):
        return 0.0
    try:
        seconds = float(value)
    except (TypeError, ValueError, OverflowError):
        return 0.0
    return seconds if math.isfinite(seconds) and seconds > 0 else 0.0


def resume_position(item):
    return _seconds(item, 'position')


def _text(row, *keys):
    for key in keys:
        value = row.get(key)
        if isinstance(value, str) and value.strip():
            return value
    return ''


def _number(value):
    """Kodi may return the same non-negative number as text or an integer."""
    if isinstance(value, str) and value.isdecimal() and len(value) <= 10:
        value = int(value)
    return value if type(value) is int and 0 <= value <= 2147483647 else None


def item_key(item):
    unique = item.get('uniqueid')
    tmdb = _number(unique.get('tmdb')) if isinstance(unique, dict) else None
    season, episode = _number(item.get('season')), _number(item.get('episode'))
    show = _text(item, 'showtitle').strip().casefold()
    title = _text(item, 'title', 'label').strip().casefold()
    kind = item.get('type')
    if kind == 'episode' or (kind != 'movie' and (show or episode is not None)):
        # Some providers use the series ID for every episode. Without episode
        # numbers we cannot safely identify a duplicate across two folders.
        if season is None or episode is None or not (tmdb or show or title):
            return ('file', item['file'])
        return ('episode', tmdb or show or title, season, episode)
    if tmdb:
        return ('tmdb', tmdb)
    if title:
        return ('title', title, _number(item.get('year')) or None)
    return ('file', item['file'])


def merge(rows):
    """Keep original playback URLs; a resumable duplicate wins over an unstarted episode."""
    found, order = {}, []
    for items in rows:
        for item in items:
            if not isinstance(item, dict) or not _text(item, 'file'):
                continue
            if _number(item.get('playcount')) and not resume_position(item):
                continue
            key = item_key(item)
            if key not in found:
                found[key] = item
                order.append(key)
            elif resume_position(item) and not resume_position(found[key]):
                found[key] = item
    return [found[k] for k in order]


def load_rows(xbmc, addon):
    rows, failures = [], 0
    # Kodi creates a separate settings store for this add-on in each profile. Never read
    # master-profile settings, another user's cache, or cloud watch history as a fallback.
    for index in range(1, 4):
        source = addon.getSetting('source%d' % index).strip()
        if not source:
            continue
        if not allowed_source(source):
            failures += 1
            continue
        try:
            # Kodi applies ``limits`` after the source add-on has built its whole listing: this caps
            # only the size of the reply, not the work done by that add-on or the request's duration.
            result = rpc(xbmc, 'Files.GetDirectory', directory=source, media='video',
                            limits={'start': 0, 'end': 100},
                            properties=['title', 'year', 'showtitle', 'season', 'episode', 'playcount',
                                        'resume', 'art', 'uniqueid'])
            if not isinstance(result, dict):
                raise ValueError('Invalid directory result')
            files = result.get('files', [])
            if not isinstance(files, list):
                raise ValueError('Invalid directory entries')
            valid = [item for item in files if isinstance(item, dict) and _text(item, 'file')]
            if len(valid) != len(files):
                failures += 1
            rows.append(valid)
        except (RuntimeError, ValueError, TypeError, AttributeError):
            failures += 1
    return merge(rows), failures


def add_items(xbmcgui, xbmcplugin, handle, rows):
    for row in rows:
        li = xbmcgui.ListItem(label=_text(row, 'label', 'title'), offscreen=True)
        art = row.get('art')
        if isinstance(art, dict):
            li.setArt({k: v for k, v in art.items() if isinstance(k, str) and isinstance(v, str)})
        info = li.getVideoInfoTag()  # InfoTagVideo setters: Kodi 20+ (xbmc.python 3.0.1)
        info.setTitle(_text(row, 'title', 'label'))
        info.setTvShowTitle(_text(row, 'showtitle'))
        for key, setter in (('season', info.setSeason), ('episode', info.setEpisode)):
            number = _number(row.get(key))
            if number is not None:
                setter(number)
        count = _number(row.get('playcount'))
        if count is not None:
            info.setPlaycount(count)
        position = resume_position(row)
        if position:
            info.setResumePoint(position, _seconds(row, 'total'))
        folder = row.get('filetype') == 'directory'
        li.setProperty('IsPlayable', 'false' if folder else 'true')
        xbmcplugin.addDirectoryItem(handle, row['file'], li, isFolder=folder)


def serve(handle, mode):
    import xbmc
    import xbmcaddon
    import xbmcgui
    import xbmcplugin
    # Kodi waits for exactly one endOfDirectory per plugin call, whatever happens below.
    succeeded = False
    try:
        addon = xbmcaddon.Addon()
        if mode == 'settings':
            addon.openSettings()
            succeeded = True
        elif mode == 'continue':
            rows, failures = load_rows(xbmc, addon)
            xbmcplugin.setContent(handle, 'episodes')
            add_items(xbmcgui, xbmcplugin, handle, rows)
            # Do not mark a failed request as an authoritative empty successful folder/cache.
            succeeded = bool(rows) or not failures
    except Exception as exc:
        # Provider exceptions can include the complete signed playback URL.
        xbmc.log('[Bingie Companion] Continue Watching failed (%s)' % type(exc).__name__, xbmc.LOGERROR)
        succeeded = False
    finally:
        xbmcplugin.endOfDirectory(handle, succeeded=succeeded, cacheToDisc=False)
