"""NetPulse: monitor explicitly configured network services."""
import argparse
import csv
import json
import socket
import time
import statistics
from datetime import datetime, timezone
from urllib.request import urlopen
from urllib.error import HTTPError
from concurrent.futures import ThreadPoolExecutor


def probe(target, attempts=3, timeout=2):
    host, port = target['host'], target['port']
    result = dict(timestamp=datetime.now(timezone.utc).isoformat(), host=host, port=port)
    start = time.perf_counter()
    try:
        result['addresses'] = sorted({a[4][0] for a in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)})
        result['dns_error'] = None
    except OSError as exc:
        result['addresses'], result['dns_error'] = [], str(exc)
    result['dns_ms'] = round((time.perf_counter()-start)*1000, 2)
    times, errors = [], []
    if result['addresses']:
        for _ in range(attempts):
            start = time.perf_counter()
            try:
                with socket.create_connection((host, port), timeout=timeout):
                    times.append((time.perf_counter()-start)*1000)
            except OSError as exc:
                errors.append(str(exc))
    result.update(attempts=attempts, successes=len(times), failure_pct=round(100*(attempts-len(times))/attempts,2), mean_connect_ms=round(statistics.mean(times),2) if times else None, errors=errors)
    result['status'] = 'UP' if len(times)==attempts else 'DEGRADED' if times else 'DOWN'
    result['http_status'] = None
    result['http_error'] = None
    if target.get('url'):
        try:
            with urlopen(target['url'], timeout=timeout) as response:
                result['http_status'] = response.status
        except HTTPError as exc:
            result['http_status'] = exc.code
            result['http_error'] = str(exc)
            exc.close()
        except (OSError, ValueError) as exc:
            result['http_error'] = str(exc)
        if result['http_error'] and result['status']=='UP':
            result['status']='DEGRADED'
    return result


def run(targets, attempts=3, timeout=2):
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(lambda t: probe(t, attempts, timeout), targets))


def save(rows, prefix):
    with open(prefix+'.json', 'w', encoding='utf-8') as f:
        json.dump(rows,f,indent=2)
    with open(prefix+'.csv','w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config',default='targets.json')
    p.add_argument('--attempts',type=int,default=3)
    p.add_argument('--timeout',type=float,default=2)
    p.add_argument('--rounds',type=int,default=1)
    p.add_argument('--interval',type=float,default=5)
    p.add_argument('--output',default='report')
    a=p.parse_args()
    if not (1<=a.attempts<=20 and 0<a.timeout<=60 and 1<=a.rounds<=100 and a.interval>=1):
        p.error('Invalid attempts, timeout, rounds or interval')
    try:
        with open(a.config,encoding='utf-8') as f: targets=json.load(f)
        if not isinstance(targets,list) or not 1<=len(targets)<=50: raise ValueError('Expected 1–50 targets')
        for t in targets:
            if not isinstance(t['host'],str) or not t['host'] or type(t['port']) is not int or not 1<=t['port']<=65535: raise ValueError('Invalid target')
            if 'url' in t and not t['url'].startswith(('http://','https://')): raise ValueError('Invalid URL')
    except (OSError,ValueError,KeyError,TypeError,AttributeError) as exc: p.error(str(exc))
    rows=[]
    for i in range(a.rounds):
        batch=run(targets,a.attempts,a.timeout)
        rows.extend(batch)
        for r in batch: print(f"{r['host']}:{r['port']} {r['status']} | {r['successes']}/{r['attempts']} | connect ms: {r['mean_connect_ms']} | HTTP: {r['http_status']}")
        if i+1<a.rounds: time.sleep(a.interval)
    save(rows,a.output)

if __name__=='__main__': main()
