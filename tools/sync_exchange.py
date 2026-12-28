#!/usr/bin/env python3
# 星轮猎手 · 星轮交易所全服成交记录落盘
# 从公共消息通道(xl6_ex_v1)拉取全服成交 → 去重合并 → 写入 data/exchange_trades.json（只保留最近 100 条）
import json, os, sys, time, urllib.request

TOPIC = 'xl6_ex_v1_9w3k7m2p5q8'
HOSTS = ['https://ntfy.envs.net', 'https://ntfy.mzte.de']
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'data', 'exchange_trades.json')
MAXN = 100

def fetch(host):
    req = urllib.request.Request(host + '/' + TOPIC + '/json?poll=1&since=24h', headers={'User-Agent': 'StarwheelHunter-ExchangeSync/1.0', 'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.read().decode('utf-8', 'ignore').splitlines()

def parse(lines, acc):
    for line in lines:
        if not line.strip(): continue
        try: ev = json.loads(line)
        except Exception: continue
        if ev.get('event') != 'message': continue
        m = ev.get('message')
        try: d = json.loads(m) if isinstance(m, str) else m
        except Exception: continue
        if not isinstance(d, dict) or not d.get('c') or not d.get('q'): continue
        ts = int(d.get('ts') or 0) or int(ev.get('time') or 0) * 1000
        if ts <= 0: continue
        _id = '%d_%s_%s_%s_%d_%d' % (ts, d.get('u') or '', d.get('c'), d.get('k') or '', int(d.get('q') or 0), int(d.get('p') or 0))
        acc[_id] = {'id': _id, 'k': str(d.get('k') or 'buy')[:6], 'n': str(d.get('n') or '猎手')[:12],
                    'c': str(d.get('c'))[:8], 'nm': str(d.get('nm') or d.get('c'))[:16],
                    'q': int(d.get('q') or 0), 'p': int(d.get('p') or 0), 'amt': int(d.get('amt') or 0), 'ts': ts}

def main():
    acc = {}
    if os.path.exists(OUT):
        try:
            old = json.load(open(OUT, encoding='utf-8'))
            for x in (old.get('trades') if isinstance(old, dict) else old) or []:
                if isinstance(x, dict) and x.get('id'): acc[x['id']] = x
        except Exception: pass
    got = 0
    for h in HOSTS:
        try:
            got += len(fetch_lines := fetch(h)); parse(fetch_lines, acc)
        except Exception as e:
            print('host fail', h, e, file=sys.stderr)
        if got: break
    arr = sorted(acc.values(), key=lambda x: (-x['ts'], x['id']))[:MAXN]
    out = {'updatedAt': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'count': len(arr), 'trades': arr}
    old_s = open(OUT, encoding='utf-8').read() if os.path.exists(OUT) else ''
    try: old_obj = json.loads(old_s) if old_s else None
    except Exception: old_obj = None
    same = old_obj and old_obj.get('trades') == arr
    if not same:
        json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('exchange trades=%d changed=%s' % (len(arr), (not same)))

if __name__ == '__main__':
    main()
