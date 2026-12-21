"""Merge explicitly configured video folders without accounts or shared profile state."""
import math
import re
import traceback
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


def _playcount(row):
    value = row.get('playcount')
    if isinstance(value, str) and value.isdecimal() and len(value) <= 10:
        value = int(value)
    return value if type(value) is int and 0 <= value <= 2147483647 else None


def item_key(item):
    unique = item.get('uniqueid') or {}
    if isinstance(unique, dict) and unique.get('tmdb'):
        identity = ('tmdb', str(unique['tmdb']))
    else:
        identity = ('title', _text(item, 'showtitle', 'title', 'label').casefold())
    if not identity[1]:
        return ('file', item.get('file'))
    # JSON-RPC extensions occasionally return null, strings, or arrays here.
    # Keep malformed values from making the de-duplication dictionary fail.
    def hashable(value):
        try:
            hash(value)
        except TypeError:
            return repr(value)
        return value
    return identity + (hashable(item.get('season')), hashable(item.get('episode')))


def merge(rows):
    """Keep original playback URLs; a resumable duplicate wins over an unstarted episode."""
    found, order = {}, []
    for items in rows:
        for item in items:
            if not isinstance(item, dict) or not _text(item, 'file'):
                continue
            if _playcount(item) and not resume_position(item):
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
                            properties=['title', 'showtitle', 'season', 'episode', 'playcount',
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
            if type(row.get(key)) is int and -1 <= row[key] <= 2147483647:
                setter(row[key])
        count = _playcount(row)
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
    except Exception:
        xbmc.log('[Bingie Companion] Continue Watching failed:\n' + traceback.format_exc(), xbmc.LOGERROR)
        succeeded = False
    finally:
        xbmcplugin.endOfDirectory(handle, succeeded=succeeded, cacheToDisc=False)
