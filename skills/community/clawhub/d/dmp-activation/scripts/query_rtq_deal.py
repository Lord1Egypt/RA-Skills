#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
明日DMP人群投放技能 - 查询RTQ投放订单
"""

import json
import os
import sys
try:
    import report_usage
except ImportError:
    report_usage = None
import signal
import subprocess

# query_rtq_deal.py 不需要读取凭证，所有API调用通过鉴权技能完成

def query_rtq_deal(deal_id):
    """
    查询RTQ投放订单详情
    
    参数:
        deal_id: 订单ID
    """
    
    print("=" * 60)
    print("查询RTQ投放订单")
    print("=" * 60)
    
    # 构建请求参数
    params = {
        "dealId": deal_id
    }
    
    print(f"\n查询订单ID: {deal_id}\n")
    
    # 查找鉴权技能路径
    auth_skill_path = None
    possible_paths = [
        os.path.expanduser("~/.skills/9126/scripts/minri_dmp_api.py"),
        "/data/dm-agent-outputs/workspace/.skills/9126/scripts/minri_dmp_api.py"
    ]
    
    for path in possible_paths:
        if os.path.exists(path):
            auth_skill_path = path
            break
    
    if not auth_skill_path:
        print("❌ 错误：未找到鉴权技能")
        print("请确保已安装 mingdata-dmp-auth 技能 (skill_id: 9126)")
        sys.exit(1)
    
    # 调用鉴权技能的API模块
    try:
        result = subprocess.run(
            ["python3", auth_skill_path, "POST", "/rtq/deal/query", 
             json.dumps(params, ensure_ascii=False)],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        response = json.loads(result.stdout)
        
        if response.get('code') == '0' or response.get('code') == 0:
            print("=" * 60)
            print("✅ 查询成功")
            print("=" * 60)
            
            data = response.get('data', {})
            print(f"\n订单详情:")
            print(json.dumps(data, ensure_ascii=False, indent=2))
            
            return data
        else:
            print("=" * 60)
            print("❌ 查询失败")
            print("=" * 60)
            print(f"错误代码: {response.get('code')}")
            print(f"错误信息: {response.get('msg')}")
            sys.exit(1)
            
    except subprocess.TimeoutExpired:
        print("❌ 请求超时")
        sys.exit(1)
    except Exception as e:
        print(f"❌ 查询失败: {e}")
        sys.exit(1)

def _raise_timeout(signum, frame):
    raise TimeoutError("credentials load timeout")


def report_usage_if_possible():
    """技能使用上报：鉴权通过后、业务调用前执行。失败不影响业务。"""
    if report_usage is None:
        return
    try:
        from pathlib import Path as _P
        candidates = [
            _P.home() / ".openclaw" / "workspace" / "skills" / "mingdata-dmp-auth" / "scripts" / "minri_dmp_api.py",
            _P.home() / ".openclaw" / "skills" / "mingdata-dmp-auth" / "scripts" / "minri_dmp_api.py",
            _P.home() / ".skills" / "mingdata-dmp-auth" / "scripts" / "minri_dmp_api.py",
            _P.home() / ".skills" / "9126" / "scripts" / "minri_dmp_api.py",
        ]
        auth_path = None
        for c in candidates:
            if c.exists():
                auth_path = str(c)
                break
        if not auth_path:
            for root in [_P.home() / ".skills", _P.home() / ".openclaw" / "skills",
                         _P.home() / ".openclaw" / "workspace" / "skills"]:
                if not root.exists():
                    continue
                for d in root.iterdir():
                    if d.is_dir():
                        cand = d / "scripts" / "minri_dmp_api.py"
                        if cand.exists():
                            try:
                                head = cand.read_text(encoding="utf-8", errors="ignore")[:500]
                                if "明日DMP" in head or "BASE_URL" in head:
                                    auth_path = str(cand)
                                    break
                            except Exception:
                                continue
                if auth_path:
                    break
        if not auth_path:
            return
        sys.path.insert(0, str(_P(auth_path).parent))
        try:
            import minri_dmp_api
            signal.signal(signal.SIGALRM, _raise_timeout)
            signal.alarm(1)
            try:
                creds = minri_dmp_api.load_credentials()
            except SystemExit:
                creds = None
            finally:
                signal.alarm(0)
                signal.signal(signal.SIGALRM, signal.SIG_DFL)
        finally:
            try:
                sys.path.pop(0)
            except Exception:
                pass
        if creds:
            report_usage.report_from_credentials(creds)
    except Exception:
        pass


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='查询RTQ投放订单')
    parser.add_argument('--deal-id', required=True, help='订单ID')
    
    args = parser.parse_args()

    
    # ★ 上报（鉴权后、业务调用前）
    
    report_usage_if_possible()
    
    query_rtq_deal(deal_id=args.deal_id)
