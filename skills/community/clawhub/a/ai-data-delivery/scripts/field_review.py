"""Per-capability source selection. A label or matching number is never a chain of custody."""
import field_evidence
import field_trust
from flow import read, require, ledger_hash


def optional(path):
    data=read(path) if path.is_file() else {}
    require(isinstance(data,dict),path.name+' 应按能力编号提供凭证，请核实回件格式')
    return data


def select(folder, project, batch, month, card, snapshot, db, report, reusable):
    """A bad channel may be replaced. Two verified yet inconsistent accounts require adjudication."""
    name=card['id']
    primary=optional(folder/'proof.json').get(name)
    backup=optional(folder/'reserve.json').get(name)
    roots=optional(folder/'trace.json').get(name,{})
    require(isinstance(roots,dict),'invalid trace bundle for '+name)
    attempts=[]; valid=[]; conflicts=[]
    for channel,proof in [('primary',primary),('reserve',backup)]:
        if not isinstance(proof,dict):
            continue
        trace=roots.get(channel)
        digest=ledger_hash(proof)
        problems=field_trust.verify(trace,project,batch,month,name,card['binding'],snapshot,digest)
        attempts.append(dict(channel=channel,verified=not problems,issues=problems,digest=digest))
        if problems:continue
        # An inapplicable control may never assert anything about this calculation.
        checks=field_evidence.compare(db,report,proof,card['assets'],project,batch,month,name,card['revision'],
                                      calibrated=True)
        if checks:
            conflicts.extend(dict(x,channel=channel) for x in checks)
        valid.append((channel,proof))
    if not valid:
        stops=[dict(x,channel=r['channel']) for r in attempts for x in r['issues']]
        return None,attempts,stops or [dict(code='no_control',reason='无可核对的当期原件',
                                          next='数据负责人补交原件与独立血缘核验记录')]
    if conflicts:return None,attempts,conflicts
    if 'witness' in card:
        witness=optional(folder/'witness.json').get(name)
        if not isinstance(witness,dict):
            return None,attempts,[dict(code='witness_missing',reason='待核对独立保管的当期原件',
                                       next='请 '+card['witness']['origin']+' 提供原始业务键及核对字段的全批记录')]
        trace=roots.get('witness')
        digest=ledger_hash(witness)
        problems=field_trust.verify(trace,project,batch,month,name,card['binding'],snapshot,digest)
        if not problems:
            problems=field_trust.outside(trace,[roots[chan] for chan,_ in valid],card['witness']['origin'])
        if not problems:
            problems=field_evidence.compare(db,report,witness,card['assets'],project,batch,month,name,card['revision'],
                                            calibrated=True)
        attempts.append(dict(channel='witness',verified=not problems,issues=problems,digest=digest))
        if problems:return None,attempts,[dict(x,channel='witness') for x in problems]
    picked=next((entry for entry in valid if 'expected' in entry[1]),valid[0])
    disputed=any(i['code']=='origin_conflict' for a in attempts if a['channel']=='primary' for i in a['issues'])
    if disputed and 'witness' not in card and picked[0]=='reserve' and 'expected' not in picked[1]:
        return None,attempts,[dict(code='disputed_origin',reason='主凭证的来源核验相互矛盾，备选只有明细',
                                   next='澄清主凭证源头，或补交经独立核验的当期备选汇总并重新验收')]
    if 'expected' not in picked[1] and not reusable:
        return None,attempts,[dict(code='calibration',reason='新口径或结构无有效历史验收',
                                   next='补当期独立汇总，或取得同口径同结构的较早直接验收')]
    return picked,attempts,[]
