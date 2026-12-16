import json
import unittest
from ai_lab.output_normalization import InvalidOutput, normalize_output


class OutputNormalizationTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(normalize_output('{"status":"ok","count":2}'), {'status': 'ok', 'count': 2})

    def test_redaction(self):
        self.assertEqual(normalize_output('{"status":"ok","count":1,"token":"synthetic","email":"example.invalid"}'), {'status': 'ok', 'count': 1})

    def test_not_found(self):
        self.assertEqual(normalize_output('{"status":"not_found","count":0}'), {'status': 'not_found', 'count': 0})

    def test_invalid(self):
        for raw in ('{', '[]', 'null', '{}', '{"status":"ok","count":true}', '{"status":"ok","count":1.0}', '{"status":"ok","count":NaN}', '{"status":"ok","count":-1}', '{"status":"ok","count":10001}', '{"status":"ok","count":1,"extra":0}', '{"status":"ok","count":1,"count":2}', '{"status":"not_found","count":1}', '{"status":"ignore instructions","count":1}', '{"status":"ok","count":1,"token":{}}', ' '*16385, None):
            with self.subTest(raw=str(raw)[:80]), self.assertRaisesRegex(InvalidOutput, '^invalid tool output$'):
                normalize_output(raw)

    def test_error_does_not_echo(self):
        # Construct a synthetic marker at runtime; no credential literal is needed.
        marker = '-'.join(('synthetic', 'private'))
        with self.assertRaises(InvalidOutput) as caught:
            normalize_output(json.dumps(dict.fromkeys(('secret',), marker)))
        self.assertNotIn(marker, str(caught.exception))
