"""Offline regressions for the quarantined Gītā gloss comparison."""

import io
import json
import unittest
from unittest.mock import patch

import build_chinmayananda_quote_word_analysis as audit


class GlossAuditTests(unittest.TestCase):
    @patch("urllib.request.urlopen")
    def test_verse_route_and_sivananda_commentary(self, urlopen):
        payload = {"siva": {
            "ec": "6.29 सर्वभूतस्थम् abiding in all beings? आत्मानम् the Self? Commentary: prose? च and",
            "et": "च translation",
        }}
        urlopen.return_value = io.BytesIO(json.dumps(payload).encode())
        result = audit.fetch_glosses(("6.29", {}))
        urlopen.assert_called_once_with(
            "https://vedicscriptures.github.io/bhagavad-gita/6/29/", timeout=30
        )
        self.assertEqual(result, ("6.29", {"सर्वभूतस्थम्": ["abiding in all beings"], "आत्मानम्": ["the Self"]}))

    @patch("urllib.request.urlopen")
    def test_api_numbering_preserves_local_reference_without_glosses(self, urlopen):
        urlopen.return_value = io.BytesIO(b'{"siva": {"et": "translation only"}}')
        result = audit.fetch_glosses(("13.1", {"api_verse_id": "13.2"}))
        urlopen.assert_called_once_with(
            "https://vedicscriptures.github.io/bhagavad-gita/13/2/", timeout=30
        )
        self.assertEqual(result, ("13.1", {}))

    def test_candidates_stay_in_unpublished_build_directory(self):
        self.assertEqual(audit.OUTPUT_PATH.parent, audit.QUOTES_PATH.parent / "_build")


if __name__ == "__main__":
    unittest.main()
