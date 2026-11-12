"""Profiles filter identity, continuation boundaries, detail navigation and errors."""
from copy import deepcopy
from threading import Event
from unittest import TestCase
from unittest.mock import Mock, patch

from pathlib import Path
import sys
_ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(_ROOT/'python'))
sys.path.insert(0,str(_ROOT/'vendor/runtime.zip')+'/python')
from felismusic import profiles


def page(rows=None, header=None):
    return {'contents': {'singleColumnBrowseResultsRenderer': {'tabs': [
        {'tabRenderer': {'selected': True, 'content': {'sectionListRenderer': {
            'contents': rows or [], 'header': header or {}}}}},
        {'tabRenderer': {'content': {'sectionListRenderer': {'contents': []}}}}
    ]}}}


def profile_row(name, ident, kind='MUSIC_PAGE_TYPE_USER_CHANNEL'):
    return {'musicResponsiveListItemRenderer': {
        'navigationEndpoint': {'browseEndpoint': {'browseId': ident,
            'browseEndpointContextSupportedConfigs': {'browseEndpointContextMusicConfig': {'pageType': kind}}}},
        'flexColumns': [{'musicResponsiveListItemFlexColumnRenderer': {
            'text': {'runs': [{'text': text}]}}} for text in (name, '@handle')]}}


def landing():
    return page(header={'chipCloudRenderer': {'chips': [{'chipCloudChipRenderer': {
        'text': {'runs': [{'text': 'Libovolný jazyk'}]},
        'navigationEndpoint': {'commandExecutorCommand': {'commands': [
            {'browseEndpoint': {'browseId': profiles.PROFILE_FILTER, 'params': 'SERVER_PARAMS'}},
            {'musicLibraryPersistLaunchNavigationCommand': {'command': {
                'browseEndpoint': {'browseId': 'WRONG', 'params': 'NOT_FOR_REQUEST'}}}}]}}
    }}]}})


class ProfilesParserTests(TestCase):
    def test_issued_profiles_filter_exact_params_and_continuation(self):
        api = Mock()
        api._send_request.side_effect = [landing(),
            page([{'musicShelfRenderer': {'contents': [profile_row('Napalm', 'UC1')],
                'continuations': [{'nextContinuationData': {'continuation': 'NEXT'}}]}}]),
            {'continuationContents': {'musicShelfContinuation': {'contents': [
                profile_row('Napalm', 'UC1'), profile_row('Rock', 'UC2')]}}}]
        self.assertEqual([x['artist'] for x in profiles.load_library_profiles(api)], ['Napalm', 'Rock'])
        self.assertEqual([x.args for x in api._send_request.call_args_list], [
            ('browse', {'browseId': 'FEmusic_library_landing'}),
            ('browse', {'browseId': profiles.PROFILE_FILTER, 'params': 'SERVER_PARAMS'}),
            ('browse', {'continuation': 'NEXT'})])
        api.get_library_channels.assert_not_called()

    def test_missing_filter_or_contents_do_not_become_empty_success(self):
        for responses in ([page()], [landing(), {}]):
            api = Mock(); api._send_request.side_effect = responses
            with self.assertRaises(ValueError):
                profiles.load_library_profiles(api)

    def test_explicit_empty_profiles_message_is_valid(self):
        api = Mock(); api._send_request.side_effect = [landing(), page([{'messageRenderer': {'text': {'runs': [{'text': 'Empty'}]}}}])]
        self.assertEqual(profiles.load_library_profiles(api), [])

    def test_artist_rows_are_never_mislabeled_as_profiles(self):
        api = Mock(); api._send_request.side_effect = [landing(), page([{'musicShelfRenderer': {'contents': [
            profile_row('Artist', 'UCa', 'MUSIC_PAGE_TYPE_ARTIST')]}}])]
        with self.assertRaises(ValueError): profiles.load_library_profiles(api)

    def test_repeated_continuation_fails_instead_of_looping(self):
        api = Mock()
        block = {'contents': [profile_row('Napalm', 'UC1')], 'continuations': [
            {'nextContinuationData': {'continuation': 'LOOP'}}]}
        api._send_request.side_effect = [landing(), page([{'musicShelfRenderer': block}]),
                                       {'continuationContents': {'musicShelfContinuation': block}}]
        with self.assertRaises(ValueError): profiles.load_library_profiles(api)
        self.assertEqual(api._send_request.call_count, 3)

    def test_profile_header_and_not_podcast_channel(self):
        api = Mock()
        response = page(); response['header'] = {'musicVisualHeaderRenderer': {'title': {'runs': [{'text': 'Napalm'}]}}}
        api._send_request.return_value = response
        api.parser.parse_channel_contents.return_value = {'videos': {'results': []}, 'playlists': {'results': []}}
        self.assertEqual(profiles.load_profile(api, 'UC1')['name'], 'Napalm')
        api.get_channel.assert_not_called()
        response['header'] = {'musicImmersiveHeaderRenderer': {'title': {'runs': [{'text': 'Artist'}]}}}
        with self.assertRaises(ValueError): profiles.load_profile(api, 'UC1')

    def test_profile_page_preserves_params_and_consumes_one_page(self):
        api = Mock()
        grid = {'items': [], 'continuations': [{'nextContinuationData': {'continuation': 'N'}}]}
        api._send_request.side_effect = [page([{'gridRenderer': grid}]),
            {'continuationContents': {'gridContinuation': {'items': []}}}]
        items, state = profiles.load_profile_page(api, 'UC1', 'videos', {'params': 'V'})
        self.assertFalse(state['complete'])
        _, state = profiles.load_profile_page(api, 'UC1', 'videos', state)
        self.assertTrue(state['complete'])
        self.assertEqual(api._send_request.call_args_list[0].args[1], {'browseId': 'UC1', 'params': 'V'})
        self.assertEqual(api._send_request.call_args_list[1].args[1], {'continuation': 'N'})

    def test_unknown_profile_renderers_are_errors_not_empty_lists(self):
        api = Mock()
        api._send_request.side_effect = [landing(), page([{'musicShelfRenderer': {
            'contents': [{'newUnknownRenderer': {}}]}}])]
        with self.assertRaises(ValueError): profiles.load_library_profiles(api)
        api._send_request.side_effect = None
        api._send_request.return_value = page([{'gridRenderer': {'items': [{'newUnknownRenderer': {}}]}}])
        with self.assertRaises(ValueError): profiles.load_profile_page(api, 'UC1', 'videos', {'params': 'V'})


