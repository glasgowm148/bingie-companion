"""Provider ordering must be complete before pagination or artwork lookup."""
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from integrations.tmdb_helper import grid_order as grid
from scripts import build_tmdb_helper as package


def record(n):
    return {'ids': {'trakt': n, 'tmdb': n + 50}, 'title': f'Movie {n}',
            'rating': n / 10, 'year': 2000 + n, 'date': '', 'votes': 30}


def batch(page, items, total=42):
    return SimpleNamespace(headers={'X-Pagination-Page': str(page),
                                    'X-Pagination-Item-Count': str(total),
                                    'X-Pagination-Page-Count': '3'},
                           json=lambda: items)


class ChartTests(unittest.TestCase):
    def test_global_sort_uses_effective_pagination_and_preserves_all_entries(self):
        entries = [record(n) for n in range(1, 43)]
        fetch = Mock(side_effect=[batch(1, entries[:20]), batch(2, entries[20:40]), batch(3, entries[40:])])
        rows = grid.fetch_chart(fetch, 'movies/popular', 'movie', {'genres': 'action'}, lambda: False)
        for i, call in enumerate(fetch.call_args_list, 1):
            self.assertEqual(call.kwargs, dict(genres='action', page=i, extended='full', limit=250))
        self.assertEqual(fetch.call_count, 3)
        ranking = grid.ordered(rows, 'rating', 'desc')
        self.assertEqual(ranking, list(reversed(entries)))
        self.assertEqual(rows, entries)
        self.assertEqual(grid.ordered(rows, 'year', 'asc'), entries)
        self.assertEqual(grid.ordered(rows, 'title', 'asc')[1]['title'], 'Movie 10')

    def test_unsupported_ids_are_excluded_after_verifying_the_full_chart(self):
        a = record(1)
        a['ids'].pop('tmdb')
        request = Mock(side_effect=[batch(1, [{'show': a}], 3), batch(2, [{'show': record(2)}], 3),
                                    batch(3, [{'show': record(3)}], 3)])
        rows = grid.fetch_chart(request, 'shows/trending', 'show', {}, lambda: False)
        self.assertEqual(rows, [record(2), record(3)])

    def test_incomplete_and_repeated_pages_are_never_treated_as_a_whole_list(self):
        first = batch(1, [record(1)], 3)
        for replies in ([None], [first, None], [first, first], [first, batch(2, [], 3)],
                        [first, batch(2, [record(2)], 4)],
                        [first, batch(2, [record(2)], 3), batch(3, [record(2)], 3)]):
            with self.assertRaises(grid.IncompleteList):
                grid.fetch_chart(Mock(side_effect=replies), 'movies/popular', 'movie', {}, lambda: False)
        request = Mock()
        with self.assertRaises(grid.IncompleteList):
            grid.fetch_chart(request, 'movies/popular', 'movie', {}, lambda: True)
        request.assert_not_called()

    def test_ties_stay_stable_and_missing_scores_are_last(self):
        a, b, c, d = (record(i) for i in range(4))
        b['rating'] = c['rating']
        self.assertEqual(grid.ordered([d, b, c, a], 'rating', 'asc'), [b, c, d, a])
        self.assertEqual(grid.ordered([a, b, c, d], 'rating', 'desc'), [d, b, c, a])

    def test_same_year_orders_by_release_date(self):
        rows = [dict(record(3), date=d) for d in ('2003-05-08', '2003-12-20', '2003-01-19')]
        self.assertEqual(grid.ordered(rows, 'year', 'desc'), [rows[1], rows[0], rows[2]])
        self.assertEqual(grid.ordered(rows, 'year', 'asc'), [rows[2], rows[0], rows[1]])

    def test_original_requests_and_unsupported_routes_use_stock_code(self):
        for info in ('discover', 'trakt_popular', 'trakt_collection', 'trakt_trending', 'trakt_watchlist',
                     'trakt_inprogress', 'episodes', 'search'):
            params = {'info': info, 'tmdb_type': 'movie', 'page': '2'}
            c, plugin = Mock(params=params), Mock()
            with patch.dict(sys.modules, xbmcplugin=plugin):
                self.assertIs(grid.get_items(c), c.get_items.return_value)
            c.get_items.assert_called_once_with(**params)
            self.assertEqual(plugin.setProperty.called, info in grid.PUBLIC or info in grid.SYNC or info == 'discover')

    def test_discover_keeps_filters_and_uses_provider_order(self):
        for media, key in [('movie', 'primary_release_date'), ('tv', 'first_air_date')]:
            params = dict(info='discover', tmdb_type=media, with_genres='35', page=3, sort_by='popularity.desc')
            c = Mock(params=dict(params, bingie_sort='year.desc'))
            with patch.dict(sys.modules, xbmcplugin=Mock()):
                grid.get_items(c)
            c.get_items.assert_called_once_with(**dict(params, sort_by=key + '.desc'))
            self.assertEqual(c.params['sort_by'], 'popularity.desc')

    def test_discover_preserves_the_original_score_and_server_ranking(self):
        params = dict(info='discover', tmdb_type='movie', bingie_sort='rating.desc', with_genres='16')
        c = Mock(params=params)
        items = [{'infoproperties': {}, 'infolabels': {'rating': value, 'votes': 701}}
                 for value in (8.631, 8.6, 8.619, 0)] + [{'next_page': 2}]
        c.get_items.return_value = items
        with patch.dict(sys.modules, xbmcplugin=Mock()):
            self.assertIs(grid.get_items(c), items)
        c.get_items.assert_called_once_with(info='discover', tmdb_type='movie', sort_by='vote_average.desc',
                                            with_genres='16')
        self.assertEqual([i['infoproperties'].get('Bingie.Rating') for i in items[:-1]],
                         [8.631, 8.6, 8.619, None])
        self.assertEqual(items[0]['infoproperties']['Bingie.Score'], 'TMDb 8.6')
        self.assertEqual(items[0]['infoproperties']['Bingie.Votes'], 701)
        self.assertEqual(items[-1], {'next_page': 2})

    def test_untrusted_base_packages_are_rejected(self):
        with self.assertRaises(ValueError):
            package.files(b'not the pinned helper')
        with self.assertRaises(ValueError):
            package.patch_container('unexpected source')


class TraktAdapterTests(unittest.TestCase):
    def test_user_list_uses_native_sort_and_validates_provider_confirmation(self):
        from types import ModuleType
        sysmods = {'tmdbbingiehelper.lib.api.trakt.items': ModuleType('items'),
                   'tmdbbingiehelper.lib.items.pages': ModuleType('pages')}
        params = {'info': 'trakt_userlist', 'user_slug': 'viewer', 'list_slug': 'weekend',
                  'page': '2', 'bingie_sort': 'rating.desc'}
        c = Mock(params=params)
        api = c.trakt_api
        api.item_limit = 20
        headers = {'X-Sort-By': 'percentage', 'X-Sort-How': 'desc',
                   'X-Pagination-Page': '2', 'X-Pagination-Item-Count': '385'}
        api.get_response.return_value = SimpleNamespace(
            headers=headers, json=lambda: [{'type': 'movie', 'movie': record(81)}])
        item = {'infoproperties': {}, 'unique_ids': {'trakt': 81}}
        mapper = Mock()
        mapper.return_value.configure_items.return_value = {
            'items': [item], 'movies': [item], 'headers': headers}
        sysmods['tmdbbingiehelper.lib.api.trakt.items'].TraktItems = mapper
        sysmods['tmdbbingiehelper.lib.items.pages'].get_next_page = lambda h: [{'next_page': 3}]
        with patch.dict(sys.modules, sysmods, xbmcplugin=Mock()):
            self.assertEqual(grid.get_items(c), [item, {'next_page': 3}])
            api.get_response.assert_called_once_with('users/viewer/lists/weekend/items', page=2, limit=20,
                                                     extended='full', sort_by='percentage', sort_how='desc')
            self.assertEqual(item['infoproperties']['Bingie.Rating'], 8.1)
            self.assertEqual(item['infoproperties']['Bingie.Total'], '385')
            headers['X-Sort-By'] = 'rank'
            with self.assertRaises(grid.IncompleteList):
                grid.user_list_page(c, 'rating', 'desc')

    def test_personal_lists_only_use_the_current_profile(self):
        api = Mock()
        local = Mock()
        local.ItemListSyncDataFactory.return_value.items = [
            {'id': 22, 'title': 'A title', 'infoproperties': dict(
                year=2026, premiered='2026-08-03', trakt_rating=8.2, trakt_votes=900, rating=1)}]
        with patch.dict(sys.modules, {'tmdbbingiehelper.lib.api.trakt.sync.itemlist': local}):
            for info in ('trakt_watchlist', 'trakt_collection'):
                row, = grid.sync_rows(api, info, 'movie')
                self.assertEqual(row['rating'], 8.2)
                self.assertEqual(row['ids'], {'tmdb': 22})
                self.assertIs(local.ItemListSyncDataFactory.call_args.args[1], api)
        api.get_response.assert_not_called()

    def test_unrecognised_user_list_paths_stay_with_the_provider(self):
        c = Mock(params={'info': 'trakt_userlist', 'list_slug': 'not/a/slug', 'bingie_sort': 'title.asc'})
        self.assertIs(grid.get_items(c), c.get_items.return_value)
        c.trakt_api.get_response.assert_not_called()
