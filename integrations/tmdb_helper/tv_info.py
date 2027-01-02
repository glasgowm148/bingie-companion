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


def cache_to_disc(container):
    # Kodi reuses slow listings without running the plugin. A cached series
    # would keep its old folder action after the user changes the switch.
    # Mixed lists take their content type from the most frequent item.
    has_shows = container.container_content == 'tvshows' or getattr(container, 'bingie_has_shows', False)
    return not (has_shows and xbmc.getSkinDir() == 'skin.bingie'
                and xbmc.getCondVisibility('Window.IsActive(Videos)'))


def directory_items(container, items):
    # Kodi ignores skin onclick actions in its Videos window. A non-playable,
    # non-folder plugin entry is dispatched to the helper with handle -1.
    # Widget providers and the skin's sorted grid still need real folders.
    bingie = xbmc.getSkinDir() == 'skin.bingie'
    enabled = bingie and xbmc.getCondVisibility('Skin.HasSetting(Bingie_TVShowInfo)')
    native = enabled and xbmc.getCondVisibility('Window.IsActive(Videos)')
    sorted_grid = enabled and xbmc.getCondVisibility('Window.IsActive(1172)')
    # Next page inherits widget=true, which controls the provider's filters
    # and page size. A whole-list sort starts over without a page number.
    if container.is_widget and not container.parent_params.get('page'):
        native = False
        sorted_grid = sorted_grid and bool(container.parent_params.get('bingie_sort'))
    mark_shows = native or sorted_grid
    result = []
    for item in items:
        if not item:
            continue
        url, entry, folder = item.get_url(), item.get_listitem(), item.is_folder
        show_id = _show_id(item) if bingie else None
        if show_id:
            container.bingie_has_shows = True
        if show_id and mark_shows:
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
