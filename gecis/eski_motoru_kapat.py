#!/usr/bin/env python3
"""Eski Hafıza OS motorunun ajan bağlantılarını kaldırır (yönerge blokları + hook'lar).

Kaldırmayı eski kasanın kendi kurucusu yapar: araclar/ajan_kur.py --remove --with-hooks.
O kurucu yalnız kendi yazdığı bloğu ve sahiplik kaydı olan hook'ları çıkarır, her
değişen dosyanın yedeğini alır. Bu betik onu çağırır, sonra eski kasa yolunu hâlâ
anan ayar dosyalarını listeler. Varsayılan kipte yalnız plan gösterir.

Eski kurucu zamanlayıcı kurmaz. Kendin bir zamanlayıcı (systemd, cron, launchd,
Görev Zamanlayıcı) kurduysan onu ayrıca kapat; betik bulduğu adayları yalnız listeler.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


def ayar_dosyalari(home, codex_home=None):
    codex = Path(codex_home or os.environ.get('CODEX_HOME') or home / '.codex')
    return [home / '.claude' / 'settings.json', home / '.claude' / 'CLAUDE.md',
            codex / 'hooks.json', codex / 'AGENTS.md',
            home / '.gemini' / 'config' / 'hooks.json', home / '.gemini' / 'GEMINI.md']


def kalan_izler(eski, home, codex_home=None, *, yazilislar=()):
    # Aynı klasörün birden çok yazılışı olabilir (/var ↔ /private/var, RUNNER~1 ↔ runneradmin);
    # JSON ayarları yolu kaçışlı da saklayabilir: "Haf\u0131za", "C:\\Users".
    needles = set()
    for yol in {str(eski), *map(str, yazilislar)}:
        needles |= {yol, json.dumps(yol)[1:-1], json.dumps(yol, ensure_ascii=False)[1:-1]}
    found = []
    for p in ayar_dosyalari(home, codex_home):
        try:
            text = p.read_text(encoding='utf-8')
        except (OSError, UnicodeError):
            continue
        n = sum(text.count(needle) for needle in needles)
        if n:
            found.append((p, n))
    return found


def zamanlayici_adaylari():
    if sys.platform.startswith('linux') and shutil.which('systemctl'):
        out = subprocess.run(['systemctl', '--user', 'list-timers', '--all', '--no-legend'],
                             capture_output=True, text=True)
        return [line.split()[-2] for line in out.stdout.splitlines() if 'hafiza' in line.lower() and len(line.split()) > 2]
    return []


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--eski', required=True, type=Path, help='Eski Hafıza OS kasası')
    ap.add_argument('--home', type=Path, default=Path.home())
    ap.add_argument('--codex-home', type=Path)
    ap.add_argument('--hook-shell', choices=('posix', 'cmd'), help="Windows'ta eski kurucu bunu isteyebilir")
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args(argv)
    eski = a.eski.expanduser().resolve()
    kurucu = eski / 'araclar' / 'ajan_kur.py'
    if not kurucu.is_file():
        ap.error(f'{kurucu} yok: bu bir eski Hafıza OS kasası değil ya da kurucu silinmiş')
    cmd = [sys.executable, '-X', 'utf8', str(kurucu), '--vault', str(eski), '--home', str(a.home),
           '--agent', 'all', '--remove', '--with-hooks']
    if a.codex_home:
        cmd += ['--codex-home', str(a.codex_home)]
    if a.hook_shell:
        cmd += ['--hook-shell', a.hook_shell]
    cmd.append('--apply' if a.apply else '--dry-run')
    print('Çalıştırılıyor:', ' '.join(cmd[3:]))
    rc = subprocess.run(cmd).returncode
    if rc:
        # Kullanıcı hook'u elle düzenlemiş/silmişse eski kurucu sahiplik kaydı yüzünden tümden durur
        # ("Edited or missing owned hook"). O durumda yalnız yönerge bloğunu kaldır; hook'ları listele.
        print('\nEski kurucu hook kaldırmayı reddetti (büyük olasılıkla elle düzenlenmiş hook).'
              f' Yalnız yönerge blokları {"kaldırılıyor" if a.apply else "kaldırılacak (plan)"};'
              ' hook girdilerini aşağıdaki listeden elle kontrol et.')
        block_only = [arg for arg in cmd if arg not in ('--with-hooks',)]
        if '--hook-shell' in block_only:
            i = block_only.index('--hook-shell'); del block_only[i:i + 2]
        rc = subprocess.run(block_only).returncode
        if rc:
            print('Eski kurucu blok kaldırmada da hata verdi; hiçbir şey yapılmamış sayılmalı.', file=sys.stderr)
            return rc
        sidecars = [p.with_name(p.name + '.hafiza-os.json') for p in ayar_dosyalari(a.home, a.codex_home)]
        for s in sidecars:
            if s.exists():
                print(f'  Sahiplik kaydı (hook temizlendikten sonra silinebilir): {s}')
    izler = kalan_izler(eski, a.home, a.codex_home,
                        yazilislar=(os.path.abspath(a.eski.expanduser()), a.eski.expanduser()))
    if izler:
        print('\nEski kasa yolu hâlâ geçiyor (kurucunun sahiplenmediği, elle eklenmiş girdiler olabilir):')
        for p, n in izler:
            print(f'  {p}: {n} yer')
    elif a.apply:
        print('\nAyar dosyalarında eski kasa yolu kalmadı.')
    timers = zamanlayici_adaylari()
    if timers:
        print('\nAdı "hafiza" geçen zamanlayıcılar (kendin kurduysan kapat):')
        for t in timers:
            print(f'  systemctl --user disable --now {t}')
    if not a.apply:
        print('\nPlan kipi: hiçbir şey değişmedi. Uygulamak için --apply ekle.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
