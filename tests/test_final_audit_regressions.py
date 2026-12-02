"""Offline regression tests for final integration audit findings."""
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from yt_mcp.core.identifiers import parse_channel_ref, parse_video_ref
from yt_mcp.providers.recorded import RecordedProvider
from yt_mcp.server import MCPServer


class FinalAuditTests(unittest.TestCase):
    def setUp(self):
        self.server = MCPServer(provider=RecordedProvider())

    def test_invalid_request_objects(self):
        for request in (None, [], 42, {}, {'jsonrpc': '1.0', 'id': 1, 'method': 'ping'},
                        {'jsonrpc': '2.0', 'id': [], 'method': 'ping'},
                        {'jsonrpc': '2.0', 'id': True, 'method': 'ping'},
                        {'jsonrpc': '2.0', 'id': 1, 'method': 3}):
            with self.subTest(request=request):
                self.assertEqual(self.server.handle_jsonrpc(request)['error']['code'], -32600)

    def test_numeric_request_ids(self):
        for req_id in (0, -7, 1.5, -2.25, 0.0, 2.0, 'request-1', None):
            with self.subTest(req_id=req_id):
                response = self.server.handle_jsonrpc({'jsonrpc': '2.0', 'id': req_id,
                                                       'method': 'ping'})
                self.assertEqual(response, {'jsonrpc': '2.0', 'id': req_id, 'result': {}})
                self.assertIs(type(response['id']), type(req_id))
        for req_id in (True, False, float('nan'), float('inf'), -float('inf')):
            with self.subTest(req_id=req_id):
                response = self.server.handle_jsonrpc({'jsonrpc': '2.0', 'id': req_id,
                                                       'method': 'ping'})
                self.assertEqual(response['error']['code'], -32600)
                self.assertIsNone(response['id'])

    def test_numeric_ids_stdio_success_and_error(self):
        requests = [json.dumps({'jsonrpc': '2.0', 'id': 1.5, 'method': 'ping'}),
                    json.dumps({'jsonrpc': '2.0', 'id': -2.25, 'method': 'tools/list'}),
                    json.dumps({'jsonrpc': '2.0', 'id': False, 'method': 'ping'})]
        stdout = io.StringIO()
        with patch('sys.stdin', io.StringIO('\n'.join(requests))), redirect_stdout(stdout), redirect_stderr(io.StringIO()), \
             patch.object(self.server.registry, 'get_tool_definitions', side_effect=RuntimeError('private error')):
            self.server.run_stdio()
        responses = [json.loads(line) for line in stdout.getvalue().splitlines()]
        self.assertEqual(len(responses), 3)
        self.assertEqual(responses[0], {'jsonrpc': '2.0', 'id': 1.5, 'result': {}})
        self.assertEqual(responses[1]['id'], -2.25)
        self.assertEqual(responses[1]['error']['code'], -32603)
        self.assertIsNone(responses[2]['id'])
        self.assertEqual(responses[2]['error']['code'], -32600)

    def test_invalid_params(self):
        for method, params in [('ping', []), ('resources/read', {'uri': None}),
                               ('resources/read', {'uri': 42}), ('resources/read', {}),
                               ('tools/call', {'name': [], 'arguments': {}})]:
            with self.subTest(method=method, params=params):
                response = self.server.handle_jsonrpc({'jsonrpc': '2.0', 'id': 7,
                                                       'method': method, 'params': params})
                self.assertEqual(response['id'], 7)
                self.assertEqual(response['error']['code'], -32602)

    def test_repeated_skill_prefix_rejected(self):
        response = self.server.handle_jsonrpc({'jsonrpc': '2.0', 'id': 7, 'method': 'resources/read',
                                               'params': {'uri': 'skill://skill://brain-query'}})
        self.assertIn('error', response)

    def test_stdio_error_distinction_and_recovery(self):
        requests = ['{', 'null', json.dumps({'jsonrpc': '2.0', 'id': 8, 'method': 'tools/list'}),
                    json.dumps({'jsonrpc': '2.0', 'method': 'notifications/initialized'}),
                    json.dumps({'jsonrpc': '2.0', 'id': 9, 'method': 'ping'})]
        stdout = io.StringIO()
        with patch('sys.stdin', io.StringIO('\n'.join(requests))), redirect_stdout(stdout), redirect_stderr(io.StringIO()), \
             patch.object(self.server.registry, 'get_tool_definitions', side_effect=RuntimeError('private error')):
            self.server.run_stdio()
        responses = [json.loads(line) for line in stdout.getvalue().splitlines()]
        self.assertEqual(len(responses), 4)
        self.assertEqual([r['error']['code'] for r in responses[:3]], [-32700, -32600, -32603])
        self.assertEqual(responses[2]['id'], 8)
        self.assertNotIn('private error', stdout.getvalue())
        self.assertEqual(responses[3]['result'], {})

    def test_channel_requires_official_host(self):
        for reference in ('https:/@example', 'https:///user/example', 'https://youtu.be/@example'):
            with self.subTest(reference=reference), self.assertRaises(ValueError):
                parse_channel_ref(reference)
        self.assertEqual(parse_channel_ref('https://www.youtube.com/@example/videos'), ('handle', '@example'))

    def test_video_query_rejects_encoded_newline(self):
        with self.assertRaises(ValueError):
            parse_video_ref('https://www.youtube.com/watch?v=synth_vid01%0A')
        self.assertEqual(parse_video_ref('https://www.youtube.com/watch?v=synth_vid01'), 'synth_vid01')

    def test_identifier_type_validation(self):
        for parser in (parse_channel_ref, parse_video_ref):
            for value in (42, ['synth_vid01']):
                with self.subTest(parser=parser.__name__, value=value), self.assertRaises(ValueError):
                    parser(value)


if __name__ == '__main__':
    unittest.main()
