"""Offline points contract tests: synthetic ledger, mock HTTP/CLI, no live network."""
import contextlib
import copy
import datetime as dt
import importlib.util
import io
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import points_query as p
import qianlima_skill as r
NOW = dt.datetime(2026, 11, 27, 15, 32, 30, tzinfo=p.TZ)
A, B = 'qlm_fixture_key_A0001', 'qlm_fixture_key_B0002'
CAPS = ['BID_FULL_TEXT', 'BID_ATTACHMENTS']
LEDGER = [(A,'2026-08-15',CAPS[0],80),(A,'2026-08-15',CAPS[1],20),
          (A,'2026-09-15',CAPS[0],70),(A,'2026-09-15',CAPS[1],30),
          (B,'2026-08-15',CAPS[0],60),(B,'2026-08-15',CAPS[1],40),
          (B,'2026-09-15',CAPS[0],90),(B,'2026-09-15',CAPS[1],10)]


def filtered(q):
    return [x for x in LEDGER if (not q.get('apiKeys') or x[0] in q['apiKeys'])
            and (not q.get('capabilityCodes') or x[2] in q['capabilityCodes'])
            and q.get('beginTime','0000') <= x[1] <= q.get('endTime','9999')]


def response(q):
    rows = filtered(q)
    def aggregate(rows):
        months = sorted({x[1][:7] for x in rows})
        return {'consumedPoints': sum(x[3] for x in rows),
                'monthDetails':[{'month':m, 'consumedPoints':sum(x[3] for x in rows if x[1].startswith(m))} for m in months]}
    expanded = bool(q.get('apiKeys') or q.get('allKeys'))
    def keys(rows):
        return [{'apiKey':k, **aggregate([x for x in rows if x[0] == k])} for k in q.get('apiKeys') or [A,B]]
    result = {'consumedPoints':sum(x[3] for x in rows), 'capabilityDetails':[]}
    for c in CAPS:
        selected = [x for x in rows if x[2] == c]
        if selected:
            item = {'capabilityCode':c, 'capabilityName':p.CAPABILITIES[c], **aggregate(selected)}
            if expanded:item['keyDetails'] = keys(selected)
            result['capabilityDetails'].append(item)
    result['capabilityDetails'].sort(key=lambda x:(-x['consumedPoints'],x['capabilityCode']))
    if expanded:result['keyDetails'] = keys(rows)
    return result


def detail(count=31, page=1):
    rows=[{'callTime': '2026-11-27 10:32:01', 'capabilityName':'标讯正文', 'apiKey':A,
           'callStatus':['SUCCESS','SUCCESS','FAILED','FAILED'][i%4],
           'changePoints':[-2,0,0,-1][i%4]} for i in range(count)]
    return {'consumedPoints':-sum(x['changePoints'] for x in rows),'rowCount':count,
            'pageCount':(count+29)//30, 'currentPage':page,
            'list':rows[(page-1)*30:page*30], 'nextToken':'fixture-next' if page*30<count else None}


class QueryTests(unittest.TestCase):
    def prepare(self, q, detailed=False, key=None):return p.prepare_query(q,detailed,key,NOW)

    def test_statistics_24_filter_combinations_and_requests(self):
        for keys,caps,dates in itertools.product([None,'CURRENT',[B],[A,B]], [None,[CAPS[0]],CAPS],
                [('2026-08-10','2026-09-20'),('2026-08-01','2026-09-30')]):
            with self.subTest(keys=keys,caps=caps,dates=dates):
                q={'beginTime':dates[0],'endTime':dates[1]}
                if keys is not None and keys != 'CURRENT':q['apiKeys']=keys
                if caps is not None:q['capabilityCodes']=caps
                query,_=self.prepare(q,key=A if keys == 'CURRENT' else None)
                args=r.build_parser().parse_args(['points-consumption','--query-json',json.dumps(q)])
                args.current_key = keys == 'CURRENT'
                with patch.dict(os.environ,{'QIANLIMA_API_KEY':A}), patch.object(r.ApiClient,'_request',return_value=response(query)) as request:
                    result=r.cmd_points(args)
                request.assert_called_once_with('POST',p.STAT_PATH,query)
                self.assertTrue(result['presentation_available'])
                self.assertEqual(result['view']['consumedPoints'],sum(x[3] for x in filtered(query)))

    def test_all_eight_views_from_ledger(self):
        data=response({'allKeys':True});v=p.statistics_views(data,True)
        self.assertEqual(v['consumedPoints'],400)
        self.assertEqual([x['consumedPoints'] for x in v['byKey']],[200,200])
        self.assertEqual([x['consumedPoints'] for x in v['byCapability']],[300,100])
        self.assertEqual([x['consumedPoints'] for x in v['byMonth']],[200,200])
        self.assertEqual([x['consumedPoints'] for x in v['byKeyCapability']],[150,150,50,50])
        self.assertEqual([x['consumedPoints'] for x in v['byKeyMonth']],[100]*4)
        self.assertEqual([x['consumedPoints'] for x in v['byCapabilityMonth']],[140,160,60,40])
        actual={(x['apiKey'],x['month'],x['capabilityCode']):x['consumedPoints'] for x in v['byKeyCapabilityMonth']}
        self.assertEqual(actual,{(k,d[:7],c):amount for k,d,c,amount in LEDGER})
        for name,rows in v.items():
            if isinstance(rows,list):self.assertEqual(sum(x['consumedPoints'] for x in rows),400,name)

    def test_current_key_injected_no_all_key_confusion(self):
        q,_=self.prepare({},key=A);self.assertEqual(q,{'apiKeys':[A]})
        self.assertEqual(p.statistics_views(response(q),True)['consumedPoints'],200)
        with self.assertRaises(ValueError):self.prepare({'allKeys':True},key=A)
        with self.assertRaises(ValueError):self.prepare({'apiKeys':[B]},key=A)

    def test_details_24_filter_combinations(self):
        for keys,caps,times in itertools.product([None,'CURRENT',[B],[A,B]], [None,[CAPS[0]],CAPS],
                [('2026-11-26','2026-11-26'),('2026-11-26 10:00','2026-11-26 10:30')]):
            with self.subTest(keys=keys,caps=caps,times=times):
                q={'beginTime':times[0],'endTime':times[1]}
                if keys is not None and keys != 'CURRENT':q['apiKeys']=keys
                if caps is not None:q['capabilityCodes']=caps
                query,_=self.prepare(q,True,A if keys == 'CURRENT' else None)
                args=r.build_parser().parse_args(['points-details','--query-json',json.dumps(q)])
                args.current_key = keys == 'CURRENT'
                with patch.dict(os.environ,{'QIANLIMA_API_KEY':A}), patch.object(r.ApiClient,'_request',return_value=detail()) as request:
                    result=r.cmd_points(args)
                request.assert_called_once_with('POST',p.DETAIL_PATH,query)
                self.assertTrue(result['presentation_available'])

    def test_default_single_sided_and_partial_dates(self):
        for q,expected in [({},('2026-11-21','2026-11-27')),({'beginTime':'2026-09-01'},('2026-09-01','2026-09-08')),
             ({'endTime':'2026-09-07'},('2026-09-01','2026-09-08')),
             ({'beginTime':'2026-09-01','endTime':'2026-09-07'},('2026-09-01','2026-09-08')),
             ({'beginTime':None,'endTime':None},('2026-11-21','2026-11-27'))]:
            _,w=self.prepare(q);self.assertEqual((w['beginTime'][:10],w['endExclusive'][:10]),expected)
        _,w=self.prepare({},True);self.assertTrue(w['beginTime'].startswith('2026-11-27T00:00'))
        self.assertEqual(w['endExclusive'],NOW.isoformat())
        for q in [{'beginTime':'2026-11-26 23:00'}, {'endTime':'2026-11-26 01:00'}]:self.prepare(q,True)

    def test_year_leap_and_boundaries(self):
        for begin,end in [('2025-11-01','2026-10-31'),('2024-02-29','2025-02-27')]:
            self.prepare({'beginTime':begin,'endTime':end})
        for q in [{'beginTime':'2025-11-01','endTime':'2026-11-01'},
                  {'beginTime':'2024-02-29','endTime':'2025-02-28'},
                  {'beginTime':'2026-11-28','endTime':'2026-11-29'},
                  {'beginTime':'2026-11-25','endTime':'2027-12-01'},
                  {'beginTime':'2026-11-25','endTime':'2026-11-24'}]:
            with self.subTest(q=q),self.assertRaises(ValueError):self.prepare(q)
        _,w=self.prepare({'beginTime':'2026-11-01','endTime':'2026-12-01'})
        self.assertEqual(w['endExclusive'],NOW.isoformat())

    def test_minute_and_cross_day_exact_24h(self):
        for begin,end,seconds in [('2026-11-25 10:32','2026-11-25 10:32',60),
             ('2026-11-25 12:00','2026-11-26 11:59',86400),
             ('2026-11-25 23:00','2026-11-26 00:59',7200),
             ('2026-11-25','2026-11-25',86400)]:
            _,w=self.prepare({'beginTime':begin,'endTime':end},True)
            self.assertEqual((dt.datetime.fromisoformat(w['endExclusive'])-dt.datetime.fromisoformat(w['beginTime'])).total_seconds(),seconds)
        for begin,end in [('2026-11-25 12:00','2026-11-26 12:00'),('2026-11-25 12:00','2026-11-25 11:59'),('2026-11-28','2026-11-28')]:
            with self.assertRaises(ValueError):self.prepare({'beginTime':begin,'endTime':end},True)
        self.prepare({'beginTime':'2026-11-27 15:32','endTime':'2026-11-27 15:32'},True)

    def test_invalid_types_and_limits_are_not_dropped(self):
        invalid=[{'capabilityCodes':['ENTITLEMENT_QUERY']},{'capabilityCodes':['bid_search']},
                 {'capabilityCodes':[None]},{'capabilityCodes':[1]},{'capabilityCodes':[' ']},
                 {'capabilityCodes':['BID_SEARCH']*21},{'apiKeys':[A]*101},
                 {'apiKeys':'abc'},{'apiKeys':[None]},{'apiKeys':['a'*65]},
                 {'allKeys':'true'},{'allKeys':1},{'beginTime':''},{'beginTime':'2026-02-30'},
                 {'beginTime':'2026-11-01 10:00'},{'callStatus':'SUCCESS'},{'groupBy':'MONTH'}]
        for q in invalid:
            with self.subTest(q=q),self.assertRaises(ValueError):self.prepare(q)
        for q in [{'allKeys':True},{'currentPage':1},{'pageSize':30},{'beginTime':'2026-11-26 10:00:01'},{'pageToken':''}]:
            with self.subTest(q=q),self.assertRaises(ValueError):self.prepare(q,True)
        q,_=self.prepare({'apiKeys':[' '+A,A], 'capabilityCodes':[CAPS[0],CAPS[0]],'allKeys':None})
        self.assertEqual(q,{'apiKeys':[A],'capabilityCodes':[CAPS[0]]})
        self.assertEqual(len(p.CAPABILITIES),20)

    def test_empty_zero_key_historical_null_and_incomplete(self):
        zero=response({'beginTime':'2026-10-01','endTime':'2026-10-31','allKeys':True})
        v=p.statistics_views(zero,True)
        self.assertEqual(v['consumedPoints'],0);self.assertEqual(len(v['byKey']),2)
        self.assertFalse(p.statistics_views(response({}))['keyBreakdownAvailable'])
        historical=response({'allKeys':True})
        for parent in [historical,*historical['capabilityDetails']]:parent['keyDetails'][0]['apiKey']=None
        v=p.statistics_views(historical,True)
        self.assertIn('无法还原',v['byKey'][0]['keyDisplay'])
        for change in ('missing','wrong'):
            data=response({})
            if change=='missing':del data['capabilityDetails'][0]['monthDetails']
            else:data['consumedPoints']=399
            with self.assertRaises(ValueError):p.statistics_views(data)

    def test_paging_counts_high_frequency_and_amount_signs(self):
        for count in [0,1,30,31,95]:
            seen=[]
            for page in range(1,max(1,(count+29)//30)+1):
                data=detail(count,page);v=p.detail_view(data)
                self.assertEqual(len(v['rows']),len(data['list']))
                self.assertEqual(v,p.detail_view(data)) # same token replay does not advance
                seen+=v['rows']
                self.assertEqual(v['consumedPoints'],detail(count)['consumedPoints'])
            self.assertEqual(len(seen),count)
            self.assertIsNone(v['nextToken'])
        v=p.detail_view(detail(4));self.assertEqual([x['changePoints'] for x in v['rows']],[-2,0,0,-1])
        self.assertEqual(v['rows'][-1]['callStatus'],'调用失败')
        self.assertNotIn(A,json.dumps(v['rows']))
        q,w=self.prepare({'pageToken':'opaque-next'},True)
        self.assertEqual(q,{'pageToken':'opaque-next'});self.assertIsNone(w)
        for missing in ['nextToken','consumedPoints','rowCount']:
            data=detail();del data[missing]
            with self.assertRaises(ValueError):p.detail_view(data)

    def test_api_errors_and_success_incomplete_preserve_truth(self):
        args=r.build_parser().parse_args(['points-details'])
        for code,message in [('500','积分消耗明细尚未就绪，请稍后重新查询。'),('10004','本次查询已失效'),('429','请求过于频繁'),('10001','API Key 无效')]:
            def request(*_args,**_kwargs):return r.accept_api_response(p.DETAIL_PATH,{'code':int(code),'msg':message,'data':None})
            with patch.object(r.ApiClient,'_request',side_effect=request):out=r.cmd_points(args)
            self.assertFalse(out['ok']);self.assertEqual(out['message'],message)
            self.assertNotIn('consumedPoints',out)
            self.assertEqual(out['api_responses'][0]['response']['data'],None)
        with patch.object(r.ApiClient,'_request',return_value={'consumedPoints':12}):out=r.cmd_points(args)
        self.assertTrue(out['ok']);self.assertFalse(out['presentation_available'])
        self.assertNotIn('view',out)

    def test_cli_mock_stdin_and_no_network(self):
        with tempfile.TemporaryDirectory() as tmp:
            fixtures=Path(tmp)
            for filename,data in [('points_consumption.json',response({'allKeys':True})),('points_details.json',detail()),('points_details_next.json',detail(31,2))]:
                (fixtures/filename).write_text(json.dumps({'code':200,'msg':'','data':data,'success':True}))
            env={**os.environ,'QIANLIMA_API_KEY':A}
            for cmd,q in [('points-consumption',{'allKeys':True}),('points-details',{}),('points-details',{'pageToken':'fixture-next'})]:
                run=subprocess.run([sys.executable,str(ROOT/'scripts/qianlima_skill.py'),'--mock-dir',tmp,cmd,'--query-json','-'],input=json.dumps(q),env=env,text=True,capture_output=True,check=True)
                out=json.loads(run.stdout);self.assertTrue(out['ok']);self.assertTrue(out['presentation_available'])
                self.assertEqual(out['request_query'],q)
                self.assertEqual(len(out['api_responses']),1)

if __name__ == '__main__':unittest.main()
