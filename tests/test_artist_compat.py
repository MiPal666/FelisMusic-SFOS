"""Actual bundled get_artist/parser with the phone-reported missing-header shape."""
from copy import deepcopy
from gettext import NullTranslations
import contextlib
import io
import unittest
from unittest.mock import Mock
import test_browsing
from test_paging import song
from ytmusicapi import YTMusic
from ytmusicapi.parsers.i18n import Parser
from felismusic import artist_compat, browsing


def response(untitled=False):
    sections=[{'musicShelfRenderer':{'title':{'runs':[{'text':'Songs'}]},
                                    'contents':[song(test_browsing.A)]}}]
    if untitled:
        sections.append({'musicCarouselShelfRenderer':{'contents':[], 'opaque':'PRIVATE_VALUE'}})
    sections.append({'musicCarouselShelfRenderer':{
        'header':{'musicCarouselShelfBasicHeaderRenderer':{'title':{'runs':[{
            'text':'Albums','navigationEndpoint':{'browseEndpoint':{'browseId':'UCtest','params':'albums'}}}]}}},
        'contents':[]}})
    return {'header':{'musicImmersiveHeaderRenderer':{
        'title':{'runs':[{'text':'Artist'}]},
        'subscriptionButton':{'subscribeButtonRenderer':{'channelId':'UCsubscription','subscribed':True}},
        'playButton':{'buttonRenderer':{'navigationEndpoint':{'watchEndpoint':{'playlistId':'RDshuffle'}}}},
        'startRadioButton':{'buttonRenderer':{'navigationEndpoint':{'watchEndpoint':{'playlistId':'RDradio'}}}}}},
        'contents':{'singleColumnBrowseResultsRenderer':{'tabs':[{'tabRenderer':{'content':{
            'sectionListRenderer':{'contents':sections}}}}]}}}


def api_for(data):
    api=YTMusic.__new__(YTMusic)
    api.parser=Parser(NullTranslations())
    api._send_request=Mock(side_effect=lambda *args,**kwargs:deepcopy(data))
    return api


class ArtistCompatibilityTests(unittest.TestCase):
    def test_phone_shape_breaks_upstream_but_preserves_artist_songs_and_sections_after_fix(self):
        data=response(True);original=deepcopy(data);api=api_for(data)
        parser=api.parser;parse=parser.parse_channel_contents
        with self.assertRaises(KeyError):api.get_artist('UCtest')
        stream=io.StringIO()
        with contextlib.redirect_stderr(stream):
            fixed=artist_compat.get_artist(api,'UCtest')
        self.assertEqual(fixed['name'],'Artist')
        self.assertEqual(fixed['songs']['results'][0]['videoId'],test_browsing.A)
        self.assertEqual(fixed['albums']['browseId'],'UCtest')
        self.assertEqual(fixed['albums']['params'],'albums')
        self.assertEqual((fixed['radioId'],fixed['shuffleId']),('RDradio','RDshuffle'))
        self.assertEqual((fixed['channelId'],fixed['subscribed']),('UCsubscription',True))
        self.assertEqual(data,original)
        self.assertIs(api.parser,parser)
        self.assertEqual(api.parser.parse_channel_contents,parse)
        self.assertIn('artist.untitled_carousels',stream.getvalue())
        self.assertNotIn('PRIVATE_VALUE',stream.getvalue())
        # The shared client was not patched or left altered after the read.
        with self.assertRaises(KeyError):api.get_artist('UCtest')

    def test_ordinary_page_is_identical_and_emits_no_compatibility_record(self):
        api=api_for(response());expected=api.get_artist('UCtest');stream=io.StringIO()
        with contextlib.redirect_stderr(stream):
            actual=artist_compat.get_artist(api,'UCtest')
        self.assertEqual(actual,expected)
        self.assertEqual(stream.getvalue(),'')

    def test_other_parser_failures_are_not_swallowed(self):
        data=response(True)
        sections=data['contents']['singleColumnBrowseResultsRenderer']['tabs'][0]['tabRenderer']['content']['sectionListRenderer']['contents']
        sections[-1]['musicCarouselShelfRenderer']['header']={}
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(KeyError):
            artist_compat.get_artist(api_for(data),'UCtest')

    def test_content_adapter_displays_top_songs_and_keeps_sorting_and_subscription(self):
        stream=io.StringIO()
        with contextlib.redirect_stderr(stream):
            pages=list(browsing.content_pages(api_for(response(True)),'artist','UCtest','songs',lambda:False))
        self.assertEqual(len(pages),1)
        self.assertFalse(pages[0]['more'])
        self.assertEqual(pages[0]['items'][0]['videoId'],test_browsing.A)
        self.assertIn('a_to_z',pages[0]['sortOrders'])
        self.assertEqual(pages[0]['artistSubscription'],{'channelId':'UCsubscription','subscribed':True})
