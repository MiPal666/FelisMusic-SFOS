"""Count the uploaded artist list itself, not tracks in an artist detail."""
import contextlib
import io
import json
import unittest
from unittest.mock import Mock, patch
import test_paging
import test_browsing
from felismusic import browsing, library
from felismusic.controller import Controller
from felismusic.paging import LibraryCollectionPages


def artist(index):
    return {'musicResponsiveListItemRenderer': {
        'navigationEndpoint': {'browseEndpoint': {'browseId': library.UPLOAD_ARTIST+'_'+str(index)}},
        'flexColumns': [{'musicResponsiveListItemFlexColumnRenderer': {'text': {'runs': [{'text':'Private artist '+str(index)}]}}}]}}


def shelf(rows, token=None):
    result={'contents':rows}
    if token:result['continuations']=[{'nextContinuationData':{'continuation':token}}]
    return result


def records(stream):
    return [(line.split(' ',3)[2],json.loads(line.split(' ',3)[3]))
            for line in stream.getvalue().splitlines()]


class UploadedArtistCatalogTests(unittest.TestCase):
    def api(self,responses):
        return test_paging.LibraryPagesTests().api(responses)

    def test_complete_225_artist_list_keeps_progressive_pages_and_exact_totals(self):
        api=self.api([
            test_browsing.LibraryArtistPagesTests.initial(shelf([artist(i) for i in range(200)],'one')),
            {'continuationContents':{'musicShelfContinuation':shelf([artist(i) for i in range(200,225)])}}])
        stream=io.StringIO()
        with contextlib.redirect_stderr(stream):
            pages=browsing.catalog_pages(api,'upload_artists',lambda:False)
            first=next(pages)
            self.assertEqual((len(first['items']),first['more']),(200,True))
            self.assertEqual(api._send_request.call_count,1)
            last=next(pages)
            self.assertEqual((len(last['items']),last['more']),(25,False))
        batches=[data for phase,data in records(stream) if phase=='upload.artists.batch']
        self.assertEqual([(x['count'],x['total'],x['more']) for x in batches],[(200,200,True),(25,225,False)])
        normalized=[data for phase,data in records(stream) if phase=='upload.artists.items']
        self.assertEqual(normalized[-1]['total'],225)
        self.assertNotIn('Private artist',stream.getvalue())
        self.assertNotIn('continuation=one',stream.getvalue())

    def test_failure_after_225_is_reported_with_total_and_response_shape_not_hidden(self):
        api=self.api([
            test_browsing.LibraryArtistPagesTests.initial(shelf([artist(i) for i in range(200)],'one')),
            {'continuationContents':{'musicShelfContinuation':shelf([artist(i) for i in range(200,225)],'two')}},
            {'responseContext':{'private':'SECRET_RESPONSE'}}])
        pager=LibraryCollectionPages(api,'upload_artists')
        stream=io.StringIO()
        with contextlib.redirect_stderr(stream):
            self.assertEqual(len(pager.next_page()[0]),200)
            self.assertEqual(len(pager.next_page()[0]),25)
            with self.assertRaises(KeyError):pager.next_page()
        failure=dict(records(stream))['upload.artists.page.failed']
        self.assertEqual((failure['page'],failure['total']),(3,225))
        shape=[data for phase,data in records(stream) if phase=='upload.artists.response'][-1]
        self.assertTrue(shape['has_context'])
        self.assertFalse(shape['has_error'])
        self.assertFalse(shape['has_continuation_contents'])
        self.assertNotIn('SECRET_RESPONSE',stream.getvalue())

    def test_model_total_is_deduplicated_across_pages(self):
        rows=[{'browseId':library.UPLOAD_ARTIST+'_a','artist':'A'},
              {'browseId':library.UPLOAD_ARTIST+'_b','artist':'B'}]
        pager=Mock();pager.next_page.side_effect=[([rows[0]],True),(rows,False)]
        stream=io.StringIO()
        with contextlib.redirect_stderr(stream),patch('felismusic.paging.LibraryCollectionPages',return_value=pager):
            pages=list(browsing.catalog_pages(Mock(),'upload_artists',lambda:False))
        self.assertEqual([len(page['items']) for page in pages],[1,1])
        self.assertEqual(dict(records(stream))['upload.artists.items']['total'],2)

    def test_catalog_controller_enables_diagnostics_only_for_uploaded_artist_list(self):
        controller=Controller.__new__(Controller);controller._start_browse=Mock()
        controller.load_catalog('upload_artists',12,'recently_added')
        args,kwargs=controller._start_browse.call_args
        self.assertEqual(args[:2],('catalog',12))
        self.assertEqual(kwargs['diagnostic'],{'category':'upload_artists','order':'recently_added'})
        controller.load_catalog('albums',13)
        self.assertIsNone(controller._start_browse.call_args.kwargs['diagnostic'])

    def test_headerless_terminal_shelf_matches_desktop_and_finishes_at_225(self):
        api=self.api([
            test_browsing.LibraryArtistPagesTests.initial(shelf([artist(i) for i in range(25)],'one')),
            *[{'continuationContents':{'musicShelfContinuation':shelf([artist(i) for i in range(start,start+50)],str(start))}}
              for start in (25,75,125,175)],
            {'responseContext':{},'continuationContents':{'musicShelfContinuation':{}}}])
        stream=io.StringIO()
        with contextlib.redirect_stderr(stream):
            pages=list(browsing.catalog_pages(api,'upload_artists',lambda:False))
        self.assertEqual(sum(len(page['items']) for page in pages),225)
        self.assertEqual([page['more'] for page in pages],[True]*5+[False])
        self.assertEqual(pages[-1]['items'],[])
        self.assertEqual(api._send_request.call_count,6)
        batches=[data for phase,data in records(stream) if phase=='upload.artists.batch']
        self.assertEqual(batches[-1],{'page':6,'count':0,'total':225,'more':False})
        self.assertNotIn('.failed',stream.getvalue())

    def test_alternative_items_field_is_not_mistaken_for_empty_end(self):
        api=self.api([
            test_browsing.LibraryArtistPagesTests.initial(shelf([artist(1)],'one')),
            {'continuationContents':{'musicShelfContinuation':{'items':[artist(2)]}}}])
        with contextlib.redirect_stderr(io.StringIO()):
            pages=list(browsing.catalog_pages(api,'upload_artists',lambda:False))
        self.assertEqual([len(page['items']) for page in pages],[1,1])
        self.assertFalse(pages[-1]['more'])

    def test_error_and_malformed_shelf_are_not_accepted_as_end(self):
        for response in (
                {'error':{'code':500},'continuationContents':{'musicShelfContinuation':{}}},
                {'continuationContents':{'musicShelfContinuation':None}},
                {'continuationContents':{'musicShelfContinuation':{'items':None}}}):
            with self.subTest(response=response):
                api=self.api([test_browsing.LibraryArtistPagesTests.initial(shelf([artist(1)],'one')),response])
                pager=LibraryCollectionPages(api,'upload_artists')
                with contextlib.redirect_stderr(io.StringIO()):
                    pager.next_page()
                    with self.assertRaises((ValueError,TypeError)):pager.next_page()

    def test_strict_reader_still_rejects_missing_contents(self):
        api=self.api([test_browsing.LibraryArtistPagesTests.initial(shelf([artist(1)],'one')),
                      {'continuationContents':{'musicShelfContinuation':{}}}])
        pager=LibraryCollectionPages(api,'upload_artists',strict=True)
        with contextlib.redirect_stderr(io.StringIO()):
            pager.next_page()
            with self.assertRaises(KeyError):pager.next_page()
