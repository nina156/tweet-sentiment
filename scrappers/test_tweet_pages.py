import csv
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import hashtags
import replies
import tweet_pages


def page(post_id):
    post = {"id": post_id, "text": "first\nline", "author": {"userName": "demo"}}
    return Mock(status_code=200, json=Mock(return_value={
        "tweets": [post], "has_next_page": True, "next_cursor": "a+/=",
    }))


@patch.dict(os.environ, {"TWEET_SCRAPER_PROVIDER": "blipbird", "BLIPBIRD_API_KEY": "new"}, clear=True)
@patch.object(tweet_pages.requests, "get")
class CollectionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.output = Path(tmp.name, "results", "posts.csv")

    def test_hashtag_csv_defaults_to_one_paid_page(self, get):
        get.return_value = page("10")
        with patch.object(hashtags, "output_file", self.output):
            hashtags.main()
        get.assert_called_once()
        self.assertEqual(get.call_args.args[0], "https://api.blipbird.com/twitter/tweet/advanced_search")
        self.assertEqual(get.call_args.kwargs["params"]["query"], hashtags.query)
        self.assertEqual(get.call_args.kwargs["headers"], {"X-API-Key": "new"})
        self.assertFalse(get.call_args.kwargs["allow_redirects"])
        with self.output.open(encoding="utf-8") as f:
            row = next(csv.DictReader(f))
        self.assertEqual((row["content"], row["author"]), ("first line", "demo"))

    def test_reply_cursor_is_local_and_cannot_loop(self, get):
        get.side_effect = [page("10"), page("11")]
        with patch.object(replies, "output_file", self.output), patch.dict(os.environ, BLIPBIRD_MAX_PAGES="5"):
            replies.main()
        self.assertEqual(get.call_count, 2)
        self.assertEqual(get.call_args.args[0], "https://api.blipbird.com/twitter/tweet/replies")
        self.assertEqual(get.call_args.kwargs["params"], {"tweetId": replies.tweet_id, "cursor": "a+/="})
        self.assertEqual(replies.params["cursor"], "")

    def test_legacy_failure_does_not_truncate_output(self, get):
        get.return_value = Mock(status_code=410)
        with patch.dict(os.environ, TWEET_SCRAPER_PROVIDER=""), \
                patch.object(replies, "API_KEY", "legacy"), patch.object(replies, "output_file", self.output):
            with self.assertRaisesRegex(RuntimeError, "410"):
                replies.main()
        self.assertEqual(get.call_args.kwargs["headers"], {"X-API-Key": "legacy"})
        self.assertEqual(get.call_args.args[0], "https://api.twitterapi.io/twitter/tweet/replies")
        self.assertFalse(self.output.exists())

    def test_invalid_settings_make_no_request(self, get):
        for settings in ({"BLIPBIRD_API_KEY": ""}, {"BLIPBIRD_MAX_PAGES": "0"}):
            with patch.dict(os.environ, settings), self.assertRaises(ValueError):
                next(tweet_pages.pages(replies.endpoint, replies.params, "old", 999))
        get.assert_not_called()
