"""Open a show in Kodi's native information dialog without changing its season URL."""
import xbmc

SEASON_ROUTES = ('seasons', 'flatseasons')
MARKER = 'Bingie.TVInfo'


def _show_id(item):
    params = item.params
    if (item.is_folder and not item.next_page and item.infolabels.get('mediatype') == 'tvshow'
            and item.path == 'plugin://plugin.video.tmdb.bingie.helper/'
            and params.get('tmdb_type') == 'tv' and params.get('info') in SEASON_ROUTES
            and not item.infoproperties.get('isPlayable')):
        tmdb_id = str(params.get('tmdb_id') or '')
        if tmdb_id.isdecimal() and tmdb_id.strip('0'):
            return tmdb_id


def directory_items(container, items):
    # Kodi ignores skin onclick actions in its Videos window. A non-playable,
    # non-folder plugin entry is dispatched to the helper with handle -1.
    # Widget providers and the skin's sorted grid still need real folders.
    enabled = (not container.is_widget and xbmc.getSkinDir() == 'skin.bingie'
               and xbmc.getCondVisibility('Skin.HasSetting(Bingie_TVShowInfo)'))
    native = enabled and xbmc.getCondVisibility('Window.IsActive(Videos)')
    mark_shows = native or (enabled and xbmc.getCondVisibility('Window.IsActive(1172)'))
    result = []
    for item in items:
        if not item:
            continue
        url, entry, folder = item.get_url(), item.get_listitem(), item.is_folder
        show_id = _show_id(item) if mark_shows else None
        if show_id:
            entry.setProperty(MARKER, show_id)
            folder = not native
        result.append((url, entry, folder))
    return result


def open_info(params):
    if params.get('info') not in SEASON_ROUTES or params.get('tmdb_type') != 'tv':
        return False
    show_id = str(params.get('tmdb_id') or '')
    if (not show_id or xbmc.getSkinDir() != 'skin.bingie'
            or not xbmc.getCondVisibility('Skin.HasSetting(Bingie_TVShowInfo)')):
        return False
    # The user may have moved focus while Kodi started the plugin.
    if (xbmc.getCondVisibility('Window.IsActive(Videos)')
            and xbmc.getInfoLabel(f'ListItem.Property({MARKER})') == show_id):
        xbmc.executebuiltin('Action(Info)')
    # A stale click has no valid directory handle. Do not fetch a season
    # listing or act on the newly focused title.
    return True
