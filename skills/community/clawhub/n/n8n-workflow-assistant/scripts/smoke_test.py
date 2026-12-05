"""Test an extracted package with safe synthetic workflows; no live calls."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    version = json.loads((ROOT / 'assets/skill-version.json').read_text(encoding='utf-8'))
    assert version['skill_name'] == 'n8n-workflow-assistant' and not version['external_skill_dependencies']
    assert 'v' + version['version'] in (ROOT / 'SKILL.md').read_text(encoding='utf-8')
    node = os.environ.get('N8N_SKILL_NODE') or shutil.which('node')
    if not node:
        raise RuntimeError('Node.js >=18 is required for this JavaScript validation smoke test')
    for script in ['run_data_contract.mjs', 'run_graph_contract.mjs', 'validate_workflow.mjs']:
        subprocess.run([node, str(ROOT / 'scripts' / script), '--help'], check=True, capture_output=True, timeout=20)
    for script in ['verify_install.py','prepare_config_variant.py','check_mutation_evidence.py']:
        subprocess.run([sys.executable, str(ROOT / 'scripts' / script), '--help'], check=True, capture_output=True, timeout=20)
    with tempfile.TemporaryDirectory() as tmp:
        variant=Path(tmp)/'configured-example'
        subprocess.run([sys.executable,str(ROOT/'scripts/prepare_config_variant.py'),str(ROOT/'assets/template-config-test.json'),
                        str(ROOT/'assets/config-variant.example.json'),str(variant)],check=True,capture_output=True,timeout=20)
        configured=subprocess.run([node,str(ROOT/'scripts/run_graph_contract.mjs'),str(variant/'configured-workflow.json'),str(ROOT/'assets/config-graph.example.json')],
                                  check=True,capture_output=True,text=True,encoding='utf-8',timeout=20)
        assert json.loads(configured.stdout)['passed'] is True
        for pattern in ['manual', 'webhook']:
            workflow = Path(tmp) / (pattern + '.json')
            subprocess.run([sys.executable, str(ROOT / 'scripts/create_workflow.py'), str(workflow), '--pattern', pattern], check=True, capture_output=True, timeout=30)
            result = subprocess.run([node, str(ROOT / 'scripts/validate_workflow.mjs'), str(workflow)], check=True, capture_output=True, text=True, encoding='utf-8', timeout=30)
            report = json.loads(result.stdout)
            assert not [i for i in report['issues'] if i['severity'] == 'error']
            assert report['live_imported'] is False and report['live_executed'] is False
            result = subprocess.run([sys.executable, str(ROOT / 'scripts/compare_workflows.py'), str(workflow), str(workflow)], check=True, capture_output=True, text=True, encoding='utf-8', timeout=30)
            assert json.loads(result.stdout)['changedNodes'] == []
            if pattern == 'webhook':
                contract = Path(tmp) / 'data-cases.json'
                contract.write_text(json.dumps({'schema_version': 1, 'cases': [{
                    'id': 'bound-webhook-response', 'seeds': {'Webhook': [{'json': {'body': {'value': 0, 'enabled': False}}}]},
                    'steps': [{'node': 'Build Response', 'from': 'Webhook'}, {'node': 'Respond', 'from': 'Build Response'}],
                    'expected': {'ok': True, 'received': {'value': 0, 'enabled': False}}}]}), encoding='utf-8')
                bound = subprocess.run([node, str(ROOT / 'scripts/run_data_contract.mjs'), str(workflow), str(contract)],
                                       capture_output=True, text=True, encoding='utf-8', check=True, timeout=20)
                assert json.loads(bound.stdout)['passed'] is True
                for tool, cases_name in [('run_data_contract.mjs','data-contract.example.json'),('run_graph_contract.mjs','graph-contract.example.json')]:
                    result = subprocess.run([node, str(ROOT/'scripts'/tool), str(ROOT/'assets/template-webhook.json'), str(ROOT/'assets'/cases_name)],
                                            capture_output=True, text=True, encoding='utf-8', check=True, timeout=20)
                    assert json.loads(result.stdout)['passed'] is True
    print(json.dumps({'skill': version['skill_name'], 'version': version['version'], 'smoke_test': 'passed', 'live_calls': False}))


if __name__ == '__main__':
    main()
