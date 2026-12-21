import unittest
from ai_lab.output_normalization import InvalidOutput, normalize_output


class NormalizationBoundaryTests(unittest.TestCase):
    def test_exact_input_limit(self):
        raw = '{"status":"ok","count":1}'
        raw = raw.ljust(16384)
        self.assertEqual(normalize_output(raw), {'status': 'ok', 'count': 1})
        with self.assertRaisesRegex(InvalidOutput, '^invalid tool output$'):
            normalize_output(raw + ' ')

    def test_maximum_count(self):
        self.assertEqual(normalize_output('{"status":"ok","count":10000}'),
                         {'status': 'ok', 'count': 10000})

    def test_parser_and_optional_field_rejections(self):
        cases = [
            '{"status":"ok","count":1,"token":"a","token":"b"}',
            r'{"status":"ok","count":1,"\u0063ount":2}',
            '{"status":"ok","count":1,"email":42}',
            '[' * 2000 + '0' + ']' * 2000,
        ]
        for raw in cases:
            with self.subTest(length=len(raw)):
                with self.assertRaisesRegex(InvalidOutput, '^invalid tool output$'):
                    normalize_output(raw)
