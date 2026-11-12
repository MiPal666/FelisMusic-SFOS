"""Playlist models preserve account data order, duplicates and unavailable rows."""

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from felismusic import library


class LibraryModelsTests(unittest.TestCase):
    def test_library_keeps_order_and_filters_non_playlists_and_duplicates(self):
        result = library.playlists([
            {"playlistId": "PL_second", "title": "Second"},
            {"title": "No playlist ID"},
            {"playlistId": "PL_first", "title": "First", "thumbnails": [{"url": "https://example.test/cover"}]},
            {"playlistId": "PL_second", "title": "Duplicate"},
        ])
        self.assertEqual([p["playlistId"] for p in result], ["PL_second", "PL_first"])
        self.assertEqual(result[0]["thumbnail"], "")
        self.assertEqual(result[1]["thumbnail"], "https://example.test/cover")

    def test_playlist_keeps_duplicate_ids_and_unavailable_positions(self):
        result = library.playlist({"title": "Example", "tracks": [
            {"videoId": "ojvldIzbaMo", "title": "One"},
            {"videoId": None, "title": "Deleted track"},
            {"videoId": "abcdefghijk", "title": "Blocked", "isAvailable": False},
            {"videoId": "ojvldIzbaMo", "title": "One again", "artists": [{"name": "Artist"}]},
        ]})
        self.assertEqual([s["title"] for s in result["songs"]], ["One", "Deleted track", "Blocked", "One again"])
        self.assertEqual([s["playable"] for s in result["songs"]], [True, False, False, True])
        self.assertEqual(result["songs"][2]["videoId"], "")
        self.assertEqual(result["songs"][3]["subtitle"], "Artist")

    def test_empty_playlist_is_a_successful_empty_model(self):
        self.assertEqual(library.playlist({"title": "Empty", "tracks": []}), {"title": "Empty", "songs": [], "header": library.collection_header({})})


    def test_track_metadata_keeps_album_rating_and_radio_duration(self):
        track = library.song({"videoId": "ojvldIzbaMo", "album": {"name": "Album"},
                              "likeStatus": "LIKE", "length": "4:05"})
        self.assertEqual(track["album"], "Album")
        self.assertEqual(track["likeStatus"], "LIKE")
        self.assertEqual(track["duration"], "4:05")
        self.assertEqual(library.song({})["likeStatus"], "UNKNOWN")
        self.assertEqual(library.song({"videoId": 123})["playable"], False)

    def test_radio_artwork_supports_singular_key_and_endpoint_shapes(self):
        url = "https://example.test/radio-cover.jpg"
        for value in [[{"url": url}], {"url": url}, url]:
            with self.subTest(value=value):
                songs = library.radio_tracks({"tracks": [
                    {"videoId": "abcdefghijk", "thumbnail": value}
                ]}, "ojvldIzbaMo")
                self.assertEqual(songs[0]["thumbnail"], url)

    def test_artwork_uses_valid_library_image_or_falls_back_to_radio_key(self):
        self.assertEqual(library.song({
            "thumbnails": [{"url": "https://example.test/large"}, {"url": " "}],
            "thumbnail": "https://example.test/radio",
        })["thumbnail"], "https://example.test/large")
        self.assertEqual(library.song({
            "thumbnails": [{"url": None}], "thumbnail": " https://example.test/radio "
        })["thumbnail"], "https://example.test/radio")
        for value in [None, 123, {}, [{"url": None}], [""]]:
            self.assertEqual(library.thumbnail(value), "")
