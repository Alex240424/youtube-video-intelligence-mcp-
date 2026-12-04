"""Regression checks for the final submission candidate (offline only)."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import yaml
from yt_mcp.config.config import ServerConfig
from yt_mcp.providers.recorded import RecordedProvider
from yt_mcp.services.similar_channels import parse_provider_channel_ref
from yt_mcp.server import MCPServer
from scripts import live_check, local_check, secret_scanner

ROOT = Path(__file__).resolve().parents[1]


class SubmissionAuditTests(unittest.TestCase):
    def test_fixture_channel_url_validation(self):
        provider = RecordedProvider(ROOT / 'tests/fixtures')
        cid = next(iter(provider._channels))
        good = f'https://www.youtube.com/channel/{cid}'
        self.assertEqual(parse_provider_channel_ref(provider, good), ('id', cid))
        for bad in (f'https://youtu.be/channel/{cid}', f'https://user@youtube.com/channel/{cid}', 5):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse_provider_channel_ref(provider, bad)
        for bad in (f'https://youtu.be/channel/{cid}', f'https://user@youtube.com/channel/{cid}'):
            response = MCPServer(provider=provider).registry.dispatch('find_similar_channels', {'channel': bad})
            self.assertFalse(response.ok)
            self.assertEqual(response.error.code.value, 'INVALID_INPUT')
            self.assertEqual(response.quota.spent, 0)

    def test_provider_typo_fails_closed(self):
        for name in ('live', 'recorded'):
            self.assertEqual(ServerConfig(provider=name).provider, name)
        with self.assertRaises(ValueError):
            ServerConfig(provider='liv')

    def test_local_check_uses_full_pytest(self):
        with patch.object(local_check.subprocess, 'run') as run:
            run.return_value.returncode = 0
            self.assertTrue(local_check.run_step_2_tests())
            self.assertEqual(run.call_args.args[0][1:], ['-m', 'pytest', '-q', 'tests'])
            self.assertEqual(run.call_args.kwargs['env']['YT_PROVIDER'], 'recorded')
            run.return_value.returncode = 1
            self.assertFalse(local_check.run_step_2_tests())

    def test_live_workflow_is_scheduled_separately(self):
        path = ROOT / '.github/workflows/live-api.yml'
        workflow = yaml.load(path.read_text(), Loader=yaml.BaseLoader)
        self.assertIn('schedule', workflow['on'])
        self.assertIn('workflow_dispatch', workflow['on'])
        self.assertNotIn('pull_request', workflow['on'])

    def test_live_check_fails_before_provider_without_key(self):
        with patch.dict(os.environ, {'YT_API_KEY': ' '}, clear=True), patch.object(live_check, 'YouTubeProvider') as provider:
            with self.assertRaises(SystemExit):
                live_check.main()
            provider.assert_not_called()

    def test_scanner_detects_github_tokens(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'test.txt'
            for token in ('gh' + 'p_' + 'a' * 36, 'github' + '_pat_' + 'b' * 40):
                path.write_text(token)
                found = secret_scanner.scan_file(path)
                self.assertEqual(len(found), 1)
                self.assertNotIn(token, found[0])
