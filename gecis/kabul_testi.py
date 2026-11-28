#!/usr/bin/env python3
"""Geri çağırma kabul testi: eski kasanın soru listesini AvenoxBeyin V3 kasasında koşar.

Soru dosyası (JSON liste) her vakada şunları taşır:
  {"id": "...", "query": "...", "scope": "user" | "project:<ad>",
   "expected_memory_ids": ["..."], "forbidden_memory_ids": [], "top_k": 5}
Eski Hafıza OS'ta bu dosya araclar/hafıza-testleri.json idi. Yoksa kendi
sorularını bu biçimde yaz: notta geçmeyen kelimelerle sorulan sorular en değerlisidir.

Beklenen kimliklerden biri eski katalogda etkin değilse vaka ölçülemez sayılır.
Eşiğin altında çıkış kodu 1'dir. Hiçbir şey yazmaz (beyin.py context --no-sync).
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path


def active_ids(katalog):
    if not katalog or not katalog.is_file():
        return None
    ids = set()
    for line in katalog.read_text(encoding='utf-8').splitlines():
        if line.strip():
            r = json.loads(line)
            if r.get('status') == 'active':
                ids.add(r.get('memory_id'))
    return ids


def run(cases, yeni, active=None, runner=subprocess.run):
    results, skipped = [], []
    for c in cases:
        expected = set(c.get('expected_memory_ids', []))
        if active is not None and expected - active:
            skipped.append(c['id']); continue
        k = int(c.get('top_k', 5))
        cmd = [sys.executable, str(yeni / 'beyin.py'), '--vault', str(yeni), '--json', 'context',
               c['query'], '--limit', str(k), '--no-sync', '--strip-fillers']
        scope = c.get('scope', 'user')
        if scope.startswith('project:'):
            cmd += ['--project', scope.split(':', 1)[1]]
        out = runner(cmd, capture_output=True, text=True, encoding='utf-8')
        try:
            found = [r['id'] for r in json.loads(out.stdout or '{}').get('records', [])][:k]
        except (json.JSONDecodeError, KeyError, TypeError):
            found = []
        ok = expected.issubset(found) and not set(c.get('forbidden_memory_ids', [])) & set(found)
        results.append({'id': c['id'], 'passed': ok, 'missing': sorted(expected - set(found))})
    return results, skipped


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--yeni', required=True, type=Path, help='AvenoxBeyin V3 kasası')
    ap.add_argument('--testler', required=True, type=Path, help='Soru dosyası (JSON liste)')
    ap.add_argument('--katalog', type=Path, help='Eski zihin/hafıza-kataloğu.jsonl (etkin olmayanı ölçme dışı bırakır)')
    ap.add_argument('--esik', type=float, default=0.9, help='Geçme oranı (varsayılan 0.9)')
    a = ap.parse_args(argv)
    yeni = a.yeni.expanduser().resolve()
    if not (yeni / 'beyin.py').is_file():
        ap.error(f'{yeni}/beyin.py yok')
    subprocess.run([sys.executable, str(yeni / 'beyin.py'), '--vault', str(yeni), 'sync'],
                   check=True, capture_output=True)
    cases = json.loads(a.testler.read_text(encoding='utf-8'))
    results, skipped = run(cases, yeni, active_ids(a.katalog))
    passed = sum(r['passed'] for r in results)
    total = len(results)
    print(f'Geçen: {passed}/{total}' + (f' · ölçülemeyen: {len(skipped)}' if skipped else ''))
    for r in results:
        if not r['passed']:
            print(f"  KALDI {r['id']}: bulunamadı {r['missing']}")
    if not total or passed / total < a.esik:
        print(f'Eşik ({a.esik:.0%}) geçilmedi.')
        return 1
    print(f'Eşik ({a.esik:.0%}) geçildi.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
