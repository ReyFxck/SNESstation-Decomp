import unittest
from unittest.mock import patch

import controller_peer_sources as peer


class ControllerPeerSourceTests(unittest.TestCase):
    def test_canonical_preserves_archived_bodies(self):
        peer.verify_source()
        self.assertEqual(len(peer.CALLBACKS), 2)

    def test_spelling_drift_fails(self):
        with patch.object(peer, "body", return_value="bool8 broken() { return (FALSE); }"):
            with self.assertRaisesRegex(ValueError, "canonical peer callback spelling drift"):
                peer.verify_source()
