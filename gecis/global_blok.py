#!/usr/bin/env python3
"""Ajanların global yönerge dosyasına kısa bir Beyin bloğu yazar (ya da --remove ile çıkarır).

AvenoxBeyin V3 hook'ları kasa içinde çalışır; köprü (beyin.py bridge) seçtiğin
proje klasörlerinde yalnız açılış bilgisi verir. Bu blok, kasa dışındaki her
oturumda ajana kasanın yerini, CLI'yi ve yazma kuralını söyler. Hook kurmaz.

Hedefler: ~/.claude/CLAUDE.md, $CODEX_HOME/AGENTS.md (~/.codex), ~/.gemini/GEMINI.md.
Yalnız <!-- BEYIN-V3:SHARED:START/END --> arasını yönetir; geri kalan metne dokunmaz,
değiştirdiği dosyanın yanına .beyin-blok-yedek-<zaman> yedeği bırakır.
"""
import argparse
import datetime as dt
import os
import re
import sys
from pathlib import Path

START, END = '<!-- BEYIN-V3:SHARED:START -->', '<!-- BEYIN-V3:SHARED:END -->'
SABLON = Path(__file__).resolve().parent.parent / 'sablonlar' / 'global-blok.md'


def blok(vault):
    text = SABLON.read_text(encoding='utf-8').strip()
    cli = f'python3 "{vault / "beyin.py"}" --vault "{vault}"'
    return f'{START}\n' + text.replace('{{KASA}}', str(vault)).replace('{{CLI}}', cli) + f'\n{END}'


def rewrite(current, new_block, remove=False):
    pattern = re.compile(re.escape(START) + r'.*?' + re.escape(END), re.S)
    if remove:
        return pattern.sub('', current).strip('\n') + ('\n' if current.strip() else '')
    if pattern.search(current):
        return pattern.sub(lambda m: new_block, current)
    return (new_block + '\n\n' + current.lstrip('\n')) if current.strip() else new_block + '\n'


def targets(home, agents, codex_home=None):
    codex = Path(codex_home or os.environ.get('CODEX_HOME') or home / '.codex')
    m = {'claude': home / '.claude' / 'CLAUDE.md', 'codex': codex / 'AGENTS.md', 'antigravity': home / '.gemini' / 'GEMINI.md'}
    return [m[a] for a in agents]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--kasa', required=True, type=Path, help='AvenoxBeyin V3 kasası')
    ap.add_argument('--agent', action='append', choices=('claude', 'codex', 'antigravity'),
                    help='Tekrarlanabilir; verilmezse claude ve codex')
    ap.add_argument('--home', type=Path, default=Path.home())
    ap.add_argument('--codex-home', type=Path)
    ap.add_argument('--remove', action='store_true')
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args(argv)
    vault = a.kasa.expanduser().resolve()
    if not a.remove and not (vault / '.beyin-version').is_file():
        ap.error(f'{vault} bir AvenoxBeyin V3 kasası değil (.beyin-version yok)')
    new_block = '' if a.remove else blok(vault)
    for path in targets(a.home, a.agent or ['claude', 'codex'], a.codex_home):
        current = path.read_text(encoding='utf-8') if path.exists() else ''
        updated = rewrite(current, new_block, a.remove)
        if updated == current:
            print(f'aynı        {path}'); continue
        print(f'{"yazıldı" if a.apply else "yazılacak":<11} {path}')
        if a.apply:
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.exists():
                stamp = dt.datetime.now().strftime('%Y%m%dT%H%M%S')
                path.with_name(path.name + f'.beyin-blok-yedek-{stamp}').write_text(current, encoding='utf-8')
            path.write_text(updated, encoding='utf-8')
    if not a.apply:
        print('\nPlan kipi: hiçbir şey yazılmadı. Yazmak için --apply ekle.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
