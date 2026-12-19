"""Search limits apply to complete requests, including compiled and refined ones."""
import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import qianlima_skill as runtime
from complex_query_plan import preflight_complex_plan


def query(groups=5, words=20, excludes=10):
    return {
        'keywordGroups': [
            {'keywords': [f'设备{i}-{j}' for j in range(words)], 'matchScopes': [2, 9]}
            for i in range(groups)
        ],
        'excludeWords': [f'排除{i}' for i in range(excludes)],
    }


class KeywordLimitTests(unittest.TestCase):
    def test_maximum_request_preserves_all_conditions(self):
        raw = query()
        normalized, _ = runtime.normalize_query(raw)
        for field in raw:
            self.assertEqual(normalized[field], raw[field])
        runtime.validate_endpoint_request('POST', '/api/search', normalized)

    def test_each_exceeded_limit_is_rejected_without_mutation(self):
        for raw, message in [(query(groups=6), '5 个'),
                             (query(words=21), '20 个'),
                             (query(excludes=11), '10 个')]:
            original = copy.deepcopy(raw)
            for validate in (runtime.normalize_query,
                             lambda q: runtime.validate_endpoint_request('POST', '/api/search', q)):
                with self.subTest(message=message, validate=validate):
                    with self.assertRaises(runtime.SkillError) as caught:
                        validate(raw)
                    self.assertEqual(caught.exception.code, 'INVALID_QUERY')
                    self.assertIn(message, str(caught.exception))
                    self.assertEqual(raw, original)

    def test_every_group_is_checked(self):
        raw = query()
        raw['keywordGroups'][-1]['keywords'].append('额外词')
        with self.assertRaisesRegex(runtime.SkillError, '第 5 个关键词组'):
            runtime.normalize_query(raw)

    def test_compiled_plan_cannot_approve_exceeded_limits(self):
        for raw in (query(groups=6), query(words=21), query(excludes=11)):
            conditions = [
                {'id': f'group{i}', 'type': 'keyword_group', 'value': group}
                for i, group in enumerate(raw['keywordGroups'])
            ]
            conditions.append({'id': 'exclude', 'type': 'exclude_words',
                               'value': raw['excludeWords']})
            result = preflight_complex_plan({
                'conditions': conditions,
                'operations': [{'id': 'search', 'action': 'search', 'data_source': 'project'}],
            }, runtime.normalize_complex_operation)
            self.assertFalse(result['ok'], result)
            self.assertFalse(result['approved_operations'], result)

    def test_refine_validates_complete_merged_query(self):
        previous, _ = runtime.normalize_query(query())
        snapshot = {'result_type': 'project', 'effective_query': previous}
        operation = {'result_set_id': str(uuid.uuid4())}
        with patch.object(runtime, 'load_snapshot', return_value=snapshot):
            for raw in (query(groups=6), query(words=21), query(excludes=11)):
                with self.assertRaises(runtime.SkillError):
                    runtime.normalize_complex_operation('project', 'refine', raw, operation)


if __name__ == '__main__':
    unittest.main()
