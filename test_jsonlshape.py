import json
import subprocess
import sys
import unittest

from jsonlshape import compare, summarize


class ShapeTests(unittest.TestCase):
    def test_nested_and_escaped_pointer(self):
        data = summarize(['{"a":{"a/b~c":1},"/":true}'])
        self.assertEqual({'integer': 1}, data['fields']['/a/a~1b~0c']['types'])
        self.assertIn('/~1', data['fields'])

    def test_null_and_missing_are_different(self):
        data = summarize(['{"x":null}', '{}', '{"x":3}'])
        self.assertEqual({'missing': 1, 'types': {'integer': 1, 'null': 1}}, data['fields']['/x'])

    def test_types_and_array_boundary(self):
        data = summarize(['{"x":[{"hidden":5}],"y":false,"z":3.2}'])
        self.assertEqual({'/x', '/y', '/z'}, set(data['fields']))
        self.assertEqual({'array': 1}, data['fields']['/x']['types'])
        self.assertEqual({'boolean': 1}, data['fields']['/y']['types'])
        self.assertEqual({'number': 1}, data['fields']['/z']['types'])

    def test_blank_records(self):
        self.assertEqual({'records': 0, 'fields': {}}, summarize([' ', '\n']))

    def test_reports_physical_line(self):
        with self.assertRaisesRegex(ValueError, 'line 3: expected a JSON object'):
            summarize(['{}', '', '[]'])

    def test_duplicate_keys_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'line 1: duplicate object key'):
            summarize(['{"a":{"x":1,"x":2}}'])

    def test_rejects_non_standard_constants(self):
        with self.assertRaisesRegex(ValueError, 'line 1: non-standard numeric constant'):
            summarize(['{"x":NaN}'])

    def test_compare_types_optional_and_paths(self):
        before = summarize(['{"x":1,"a":false}', '{"x":2}'])
        after = summarize(['{"x":"one","z":1}', '{"z":2}'])
        change = compare(before, after)
        self.assertEqual(['/z'], change['added_fields'])
        self.assertEqual(['/a'], change['removed_fields'])
        self.assertEqual({'types_added': ['string'], 'types_removed': ['integer'],
                          'optional_before': False, 'optional_after': True}, change['changed_fields']['/x'])

    def test_compare_ignores_frequency_drift(self):
        d = compare(summarize(['{"x":1}']), summarize(['{"x":1}', '{"x":2}']))
        self.assertEqual({}, d['changed_fields'])

    def test_cli_stdin(self):
        result = subprocess.run([sys.executable, 'jsonlshape.py'], input='{"a":"b"}\n',
                                text=True, capture_output=True, check=True)
        self.assertEqual(1, json.loads(result.stdout)['records'])

    def test_cli_bad_input_exits_without_output(self):
        result = subprocess.run([sys.executable, 'jsonlshape.py'], input='{}\n{bad}',
                                text=True, capture_output=True)
        self.assertEqual(2, result.returncode)
        self.assertEqual('', result.stdout)
        self.assertIn('line 2:', result.stderr)


if __name__ == '__main__':
    unittest.main()
