"""One-click information must never change the destination for browsing episodes."""
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from scripts.build_tmdb_helper import patch_up_next

with patch.dict(sys.modules, xbmc=Mock()):
    from integrations.tmdb_helper import tv_info


def show(route='seasons', **changes):
    params = dict(info=route, tmdb_type='tv', tmdb_id=42)
    base = 'plugin://plugin.video.tmdb.bingie.helper/'
    values = dict(params=params, path=base, is_folder=True, next_page=None,
                  infolabels={'mediatype': 'tvshow'}, infoproperties={},
                  get_url=Mock(return_value=f'{base}?info={route}&tmdb_type=tv&tmdb_id=42'),
                  get_listitem=Mock(return_value=Mock()))
    values.update(changes)
    return SimpleNamespace(**values)


class ShowInfoTests(unittest.TestCase):
    def setUp(self):
        self.container = SimpleNamespace(is_widget=False, parent_params={})
        self.kodi = Mock()
        self.kodi.getSkinDir.return_value = 'skin.bingie'
        self.kodi.getCondVisibility.return_value = True
        self.kodi.getInfoLabel.return_value = '42'
        stub = patch.object(tv_info, 'xbmc', self.kodi)
        stub.start()
        self.addCleanup(stub.stop)

    def test_select_and_browse_use_the_same_unchanged_url(self):
        for route in ('seasons', 'flatseasons'):
            with self.subTest(route=route):
                item = show(route)
                rows = tv_info.directory_items(self.container, [None, item])
                self.assertEqual(rows, [(item.get_url.return_value, item.get_listitem.return_value, False)])
                self.assertTrue(item.is_folder)
                self.assertEqual(item.params, dict(info=route, tmdb_type='tv', tmdb_id=42))
                item.get_listitem.return_value.setProperty.assert_called_once_with('Bingie.TVInfo', '42')
                self.assertTrue(tv_info.open_info(item.params))
                self.kodi.executebuiltin.assert_called_once_with('Action(Info)')
                self.kodi.executebuiltin.reset_mock()

    def test_changing_the_preference_rebuilds_the_same_slow_video_directory(self):
        self.container.container_content = 'tvshows'
        for enabled in (False, True):
            conditions = {'Window.IsActive(Videos)'}
            if enabled:
                conditions.add('Skin.HasSetting(Bingie_TVShowInfo)')
            self.kodi.getCondVisibility.side_effect = conditions.__contains__
            self.assertFalse(tv_info.cache_to_disc(self.container))
            self.assertEqual(tv_info.directory_items(self.container, [show()])[0][2], not enabled)

    def test_mixed_lists_with_show_actions_rebuild_even_when_movies_outnumber_shows(self):
        # The helper labels this list 'movies' based on the largest group.
        for enabled in (False, True):
            with self.subTest(enabled=enabled):
                conditions = {'Window.IsActive(Videos)'}
                if enabled:
                    conditions.add('Skin.HasSetting(Bingie_TVShowInfo)')
                self.kodi.getCondVisibility.side_effect = conditions.__contains__
                container = SimpleNamespace(is_widget=False, container_content='movies')
                film = show('details', infolabels={'mediatype': 'movie'})
                rows = tv_info.directory_items(container, [film, show(), film])
                self.assertEqual([row[2] for row in rows], [True, not enabled, True])
                self.assertFalse(tv_info.cache_to_disc(container))

    def test_other_directory_caches_stay_available(self):
        for content, skin, native in (('movies', 'skin.bingie', True), ('seasons', 'skin.bingie', True),
                                      ('tvshows', 'skin.estuary', True), ('tvshows', 'skin.bingie', False)):
            with self.subTest(content=content, skin=skin, native=native):
                self.container.container_content = content
                self.kodi.getSkinDir.return_value = skin
                self.kodi.getCondVisibility.return_value = native
                self.assertTrue(tv_info.cache_to_disc(self.container))

    def test_sorted_grid_marks_the_same_titles_but_keeps_them_as_folders(self):
        self.kodi.getCondVisibility.side_effect = lambda condition: condition in {
            'Window.IsActive(1172)', 'Skin.HasSetting(Bingie_TVShowInfo)'}
        item = show()
        self.assertTrue(tv_info.directory_items(self.container, [item])[0][2])
        item.get_listitem.return_value.setProperty.assert_called_once_with('Bingie.TVInfo', '42')

    def test_next_page_from_home_opens_info_and_preserves_the_next_tile(self):
        params = dict(widget='true', page='2', info='trakt_trending', tmdb_type='tv')
        container = SimpleNamespace(is_widget=True, parent_params=params.copy())
        item, more = show(), show(next_page=3)
        rows = tv_info.directory_items(container, [item, more])
        self.assertFalse(rows[0][2])
        self.assertTrue(rows[1][2])
        item.get_listitem.return_value.setProperty.assert_called_once_with('Bingie.TVInfo', '42')
        more.get_listitem.return_value.setProperty.assert_not_called()
        self.assertEqual(container.parent_params, params)

    def test_sorted_widget_results_keep_folders_and_open_info_even_on_page_one(self):
        self.kodi.getCondVisibility.side_effect = lambda condition: condition in {
            'Window.IsActive(1172)', 'Skin.HasSetting(Bingie_TVShowInfo)'}
        for params in (dict(page='2'), dict(bingie_sort='rating.desc'), dict(page='3', bingie_sort='title.asc')):
            with self.subTest(params=params):
                container = SimpleNamespace(is_widget=True, parent_params=params)
                item = show()
                self.assertTrue(tv_info.directory_items(container, [item])[0][2])
                item.get_listitem.return_value.setProperty.assert_called_once_with('Bingie.TVInfo', '42')

    def test_widget_continuations_respect_the_active_window_skin_and_preference(self):
        container = SimpleNamespace(is_widget=True, parent_params=dict(page='2'))
        for window, skin, enabled in (('Home', 'skin.bingie', True), ('Videos', 'skin.bingie', False),
                                      ('Videos', 'skin.estuary', True), ('1172', 'skin.bingie', False)):
            with self.subTest(window=window, skin=skin, enabled=enabled):
                self.kodi.getSkinDir.return_value = skin
                conditions = {f'Window.IsActive({window})'}
                if enabled:
                    conditions.add('Skin.HasSetting(Bingie_TVShowInfo)')
                self.kodi.getCondVisibility.side_effect = conditions.__contains__
                item = show()
                self.assertTrue(tv_info.directory_items(container, [item])[0][2])
                item.get_listitem.return_value.setProperty.assert_not_called()

    def test_home_does_not_intercept_even_a_widget_without_a_widget_parameter(self):
        self.kodi.getCondVisibility.side_effect = lambda condition: condition == 'Skin.HasSetting(Bingie_TVShowInfo)'
        item = show()
        self.assertTrue(tv_info.directory_items(self.container, [item])[0][2])
        item.get_listitem.return_value.setProperty.assert_not_called()

    def test_mixed_directories_leave_every_other_action_untouched(self):
        items = [show(next_page=2), show('episodes', infolabels={'mediatype': 'season'}),
                 show(infolabels={'mediatype': 'movie'}), show(infolabels={'mediatype': 'episode'}),
                 show('play', is_folder=False), show('related', is_folder=False), show('trakt_upnext'),
                 show(infoproperties={'isPlayable': 'true'}), show(path='videodb://tvshows/'),
                 show(params={'info': 'seasons', 'tmdb_type': 'tv'}), show(is_folder=False)]
        rows = tv_info.directory_items(self.container, items)
        self.assertEqual(rows, [(i.get_url.return_value, i.get_listitem.return_value, i.is_folder) for i in items])
        for item in items:
            item.get_listitem.return_value.setProperty.assert_not_called()

    def test_widgets_other_skins_and_switch_off_preserve_folders(self):
        for widget, skin, enabled in ((True, 'skin.bingie', True), (False, 'skin.estuary', True),
                                      (False, 'skin.bingie', False)):
            self.container.is_widget = widget
            self.kodi.getSkinDir.return_value = skin
            self.kodi.getCondVisibility.return_value = enabled
            item = show()
            self.assertTrue(tv_info.directory_items(self.container, [item])[0][2])
            item.get_listitem.return_value.setProperty.assert_not_called()

    def test_queued_action_never_opens_information_for_a_different_item(self):
        for label in ('', '43'):
            self.kodi.getInfoLabel.return_value = label
            self.assertTrue(tv_info.open_info(show().params))
        self.kodi.getInfoLabel.return_value = '42'
        for route in ('episodes', 'play', 'related'):
            self.assertFalse(tv_info.open_info(show(route).params))
        self.kodi.getCondVisibility.return_value = False
        tv_info.open_info(show().params)
        self.kodi.executebuiltin.assert_not_called()


class NextEpisodeTests(unittest.TestCase):
    def test_only_the_info_dialog_limits_the_fallback_before_iteration(self):
        # Reproduce the pinned ListUpNext fallback without network access.
        source = '''def get_items(synced, episodes, **kwargs):
        items = synced
        if not items:
            items = episodes
            items = list(items) if items else []
        return items
'''
        namespace = {}
        exec(patch_up_next(source), namespace)
        get_items = namespace['get_items']
        episodes = iter(range(1, 1001))
        self.assertEqual(get_items([], episodes, bingie_preview='1'), [1])
        self.assertEqual(next(episodes), 2)
        self.assertEqual(get_items([], iter(range(1, 1001))), list(range(1, 1001)))
        self.assertEqual(get_items([20, 21], episodes, bingie_preview='1'), [20, 21])
        self.assertEqual(next(episodes), 3)
        self.assertEqual(get_items([], None, bingie_preview='1'), [])

    def test_changed_or_ambiguous_upstream_source_stops_the_build(self):
        line = '            items = list(items) if items else []'
        for source in ('', line + '\n' + line):
            with self.assertRaises(ValueError):
                patch_up_next(source)
