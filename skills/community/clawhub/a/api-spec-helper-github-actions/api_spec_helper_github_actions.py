import re
import json
import math
import datetime as _dt
from datetime import datetime, date

import json

def run(input_data: str) -> dict:
    try:
        config_data = json.loads(input_data)
    except json.JSONDecodeError as e:
        return {'error': str(e)}

    if 'name' not in config_data or 'on' not in config_data:
        return {'error': 'Missing required keys in config data'}

    if not isinstance(config_data['name'], str) or not isinstance(config_data['on'], dict):
        return {'error': 'Invalid types for required keys in config data'}

    normalized_config = {
        'name': config_data['name'],
        'on': config_data['on']
    }

    return normalized_config

def self_test() -> bool:
    sample = '{"name": "example", "on": {"push": {"branches": ["main"]}}}'
    res = run(sample)
    print('SELF_TEST_OUT:', res)
    expected_keys = {'name', 'on'}
    if not isinstance(res, dict) or not expected_keys.issubset(res.keys()):
        return False
    return True

if __name__ == "__main__":
    assert self_test() is True
    sample = '{"name": "example", "on": {"push": {"branches": ["main"]}}}'
    print(json.dumps({'ok': True, 'sample': run(sample)}))
