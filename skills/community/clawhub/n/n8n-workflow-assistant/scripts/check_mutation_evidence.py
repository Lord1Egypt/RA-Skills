"""Check saved positive/mutant regression evidence. A fault probe is not a rejected regression."""
import argparse
import hashlib
import json
from pathlib import Path


def check(path):
    path=Path(path);spec=json.loads(path.read_text(encoding='utf-8-sig'));base=path.parent
    issues=[];verdicts=[]
    def resolve(p):return base/Path(p)
    def sha(p):return hashlib.sha256(resolve(p).read_bytes()).hexdigest()
    def load(p):return json.loads(resolve(p).read_text(encoding='utf-8-sig'))
    def diagnostic(code):
        return isinstance(code,str) and not code.startswith(('unsupported','invalid_contract','invalid_workflow','execution_or_input','code_execution','missing_parser','expression_parser_unavailable','http_mock_or_request_contract_missing')) and code not in {'invalid_response_json','variant_input_or_output_error'}
    if spec.get('schema_version')!=1 or not spec.get('mutations'):raise ValueError('Invalid evidence manifest')
    positive=spec['positive'];report=load(positive['report']);baseline=sha(positive['workflow'])
    accepted=report.get('passed') is True or report.get('status') in ('passed','passed_with_warnings')
    if positive.get('exit_code')!=0 or not accepted or report.get('tool_error') or any(x.get('severity')=='error' for x in report.get('issues',[])) or any(x.get('passed') is False for x in report.get('cases',[])):issues.append('positive_regression_not_passed')
    if report.get('workflow_sha256')!=baseline:issues.append('positive_workflow_hash_mismatch')
    for requirement in spec.get('requirements',[]):
        if requirement.get('required',True) and requirement.get('status')!='implemented':issues.append('required_behavior_not_implemented:'+str(requirement.get('id')))
        elif requirement.get('status')=='not_applicable' and not requirement.get('basis'):issues.append('scope_exclusion_basis_missing')
    for item in spec['mutations']:
        errors=[]
        paired=item.get('positive',positive)
        pr=load(paired['report']);paired_baseline=sha(paired['workflow'])
        ok=pr.get('passed') is True or pr.get('status') in ('passed','passed_with_warnings')
        if paired.get('exit_code')!=0 or not ok or pr.get('tool_error') or any(x.get('passed') is False for x in pr.get('cases',[])) or any(x.get('severity')=='error' for x in pr.get('issues',[])):errors.append('paired_positive_not_passed')
        if pr.get('workflow_sha256')!=paired_baseline:errors.append('paired_positive_workflow_hash_mismatch')
        mutant=sha(item['workflow'])
        if mutant==paired_baseline:errors.append('mutation_unchanged')
        run=item.get('regression')
        if not run or run.get('role')!='correctness_regression':errors.append('correctness_regression_missing')
        else:
            r=load(run['report']);codes={x.get('code') for x in r.get('cases',[]) if not x.get('passed',False)}|{x.get('code') for x in r.get('issues',[]) if x.get('severity')=='error'}
            failed=r.get('passed') is False or r.get('status')=='failed'
            if run.get('exit_code')!=1 or not failed or r.get('tool_error'):errors.append('regression_not_rejected')
            if r.get('workflow_sha256')!=mutant:errors.append('mutant_workflow_hash_mismatch')
            for field in ('contract_sha256','tool_sha256','toolset_sha256'):
                if not isinstance(pr.get(field),str) or len(pr[field])!=64 or pr.get(field)!=r.get(field):errors.append('paired_'+field+'_mismatch')
            expected=run.get('expected_codes',[])
            if not expected or not all(diagnostic(c) for c in expected):errors.append('unsupported_or_environment_not_interception')
            elif not set(expected)&codes:errors.append('expected_diagnostic_missing')
        # Optional structured fault probe is observational, never a substitute for regression.
        if item.get('probe'):
            probe=item['probe'];p=load(probe['report'])
            if probe.get('role')!='fault_probe' or probe.get('exit_code')!=0 or p.get('fault_present') is not True:errors.append('fault_probe_not_confirmed')
        verdicts.append({'id':item['id'],'intercepted':not errors,'issues':errors})
    return {'artifact_role':'mutation-evidence-verdict','importable_workflow':False,'passed':not issues and all(x['intercepted'] for x in verdicts),'issues':issues,'mutations':verdicts,'scope':'checks saved files, paired positive/contract/tool hashes, declared exit codes and report diagnostics; does not rerun commands or authenticate requirement provenance'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('manifest',type=Path);a=p.parse_args()
    try:
        result=check(a.manifest);print(json.dumps(result,ensure_ascii=False,indent=2));raise SystemExit(0 if result['passed'] else 1)
    except (ValueError,OSError,KeyError,TypeError):
        print(json.dumps({'passed':False,'tool_error':True,'code':'invalid_evidence_files'}));raise SystemExit(2)
