#!/usr/bin/env python3
"""Eski Hafıza OS kasasının içeriğini AvenoxBeyin V3 kasasına aktarır.

Yalnız standart kütüphane. Varsayılan kipte hiçbir şey yazmaz, planı gösterir;
yazmak için --apply gerekir. Eski kasaya hiçbir zaman yazmaz. Yeni kasada var
olan ve içeriği farklı olan dosyayı ezmez.

Adımlar:
  katalog   zihin/hafıza-kataloğu.jsonl içindeki etkin kayıtlar -> knowledge/hafiza/<id>.md
  companion zihin/ruh.md + zihin/çekirdek.md -> 🔮 850-Companion/Core.md (yalnız şablon haliyse)
  isler     zihin/açık-işler.md -> Threads.md başlık listesi + tam kopya
  klasor    seçilen klasörleri kopyalar; --arama-disi olanları V3 indeksinden çıkarır
  hepsi     hepsini bu sırayla çalıştırır, sonda beyin.py sync
"""
import argparse
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

COMPANION = '🔮 850-Companion'
VARSAYILAN_KLASORLER = ('projeler', 'bilgi', 'araştırmalar', 'sesli-notlar', 'failed-projects')
ATLANAN_ADLAR = {'.ozet.md', '__pycache__', 'node_modules'}
# V3 şablonlarının "henüz doldurulmadı" cümleleri: dosya bunları taşıyorsa kullanıcıya ait içerik yoktur.
CORE_SABLON_IZI = 'Henüz kişiselleştirilmedi'
THREADS_SABLON_IZI = 'Henüz açık bir konu kaydedilmedi'


class Plan:
    def __init__(self, apply):
        self.apply = apply
        self.rows = []

    def write(self, path, text):
        data = text.encode('utf-8')
        if path.exists():
            if path.read_bytes() == data:
                self.rows.append(('aynı', path)); return
            self.rows.append(('ATLANDI (var, farklı)', path)); return
        self.rows.append(('yazılacak' if not self.apply else 'yazıldı', path))
        if self.apply:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)

    def replace_template(self, path, text, iz):
        """Yalnız V3'ün dokunulmamış şablonunu değiştirir; kullanıcı içeriğine dokunmaz."""
        current = path.read_text(encoding='utf-8') if path.exists() else ''
        if current == text:
            self.rows.append(('aynı', path)); return
        if current and iz not in current:
            self.rows.append(('ATLANDI (şablon değil, elle düzenlenmiş)', path)); return
        self.rows.append(('yazılacak' if not self.apply else 'yazıldı', path))
        if self.apply:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding='utf-8')

    def report(self):
        for status, path in self.rows:
            print(f'{status:<42} {path}')
        if not self.apply:
            print('\nPlan kipi: hiçbir şey yazılmadı. Yazmak için --apply ekle.')


def katalog(eski, yeni, plan):
    src = eski / 'zihin' / 'hafıza-kataloğu.jsonl'
    if not src.is_file():
        print(f'katalog: {src} yok, atlandı'); return
    for n, line in enumerate(src.read_text(encoding='utf-8').splitlines(), 1):
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            print(f'katalog: satır {n} okunamadı, atlandı'); continue
        if r.get('status') != 'active' or not r.get('memory_id') or not r.get('statement'):
            continue
        ident = str(r['memory_id'])
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,127}', ident):
            print(f'katalog: geçersiz kimlik {ident!r}, atlandı'); continue
        scope = r.get('scope') or 'user'
        meta = {'id': ident,
                'kind': 'procedure' if r.get('kind') == 'procedural' else 'preference',
                'status': 'active',
                'visibility': 'internal' if r.get('sensitivity', 'normal') == 'normal' else 'private'}
        if r.get('valid_from') or r.get('observed_at'):
            meta['updated_at'] = r.get('valid_from') or r.get('observed_at')
        if scope.startswith('project:'):
            meta['project'] = scope.split(':', 1)[1]
        if r.get('supersedes'):
            meta['supersedes'] = r['supersedes'] if isinstance(r['supersedes'], list) else [r['supersedes']]
        body = f"# {r.get('subject_key') or ident}\n\n{r['statement']}\n"
        if r.get('source_path'):
            body += f"\nKaynak (eski kasa): `{r['source_path']}` ({r.get('observed_at') or 'tarih yok'})\n"
        text = '---\n' + json.dumps(meta, ensure_ascii=False, indent=2) + '\n---\n' + body
        plan.write(yeni / 'knowledge' / 'hafiza' / f'{ident}.md', text)


def companion(eski, yeni, plan):
    parts = []
    for name, title in (('ruh.md', 'Kimliğim'), ('çekirdek.md', 'Kullanıcı')):
        p = eski / 'zihin' / name
        if p.is_file():
            text = p.read_text(encoding='utf-8').strip()
            if text and not re.search(r'<[A-ZÇĞİÖŞÜ_ ]{2,}>', text):  # doldurulmamış şablonu (<TARİH> gibi) taşıma
                parts.append(f'## {title} (eski kasa: zihin/{name})\n\n' + re.sub(r'(?m)^#', '###', text))
    if not parts:
        print('companion: dolu ruh.md/çekirdek.md yok, atlandı'); return
    core = '# Düşünme ortağı\n\n' + '\n\n'.join(parts) + '\n'
    plan.replace_template(yeni / COMPANION / 'Core.md', core, CORE_SABLON_IZI)


def isler(eski, yeni, plan):
    src = eski / 'zihin' / 'açık-işler.md'
    if not src.is_file():
        print('isler: zihin/açık-işler.md yok, atlandı'); return
    text = src.read_text(encoding='utf-8')
    stamp = dt.date.today().isoformat()
    kopya = f'projeler/hafiza-os/acik-isler-{stamp}.md'
    plan.write(yeni / kopya, text)
    acik = text.split('## Kapanan', 1)[0]
    basliklar = [h.strip() for h in re.findall(r'(?m)^### (.+)$', acik)]
    lines = ['# Threads', '', '## Active Threads',
             f'Eski Hafıza OS kasasından aktarıldı ({stamp}); durumlar eski özetlere dayanır, teyit et.',
             f'Ayrıntı: [[{kopya[:-3]}]].', '']
    lines += [f'- {h}' for h in basliklar] or ['- (açık iş yok)']
    lines += ['', '## Closed Threads', '']
    plan.replace_template(yeni / COMPANION / 'Threads.md', '\n'.join(lines), THREADS_SABLON_IZI)


def _files(root):
    for p in sorted(root.rglob('*')):
        rel = p.relative_to(root)
        if any(part.startswith('.') or part in ATLANAN_ADLAR for part in rel.parts):
            continue
        if p.is_file() and not p.is_symlink():
            yield p


def klasor(eski, yeni, plan, klasorler, arama_disi):
    for name in list(klasorler) + list(arama_disi):
        src = eski / name
        if not src.is_dir():
            continue
        for f in _files(src):
            dst = yeni / name / f.relative_to(src)
            if dst.exists():
                plan.rows.append(('aynı' if dst.read_bytes() == f.read_bytes() else 'ATLANDI (var, farklı)', dst)); continue
            plan.rows.append(('kopyalanacak' if not plan.apply else 'kopyalandı', dst))
            if plan.apply:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, dst)
    for name in arama_disi:
        if plan.apply:
            beyin(yeni, 'preferences', '--index-exclude-dir', name, quiet=True)
        plan.rows.append(('aramadan hariç' + ('' if plan.apply else ' (plan)'), yeni / name))


def beyin(yeni, *args, quiet=False):
    cli = yeni / 'beyin.py'
    if not cli.is_file():
        raise SystemExit(f'{cli} yok: önce AvenoxBeyin V3 kurulumunu yap (install.sh veya GECIS.md adım 1)')
    return subprocess.run([sys.executable, str(cli), '--vault', str(yeni), *args], check=True,
                          stdout=subprocess.DEVNULL if quiet else None)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('adim', choices=('katalog', 'companion', 'isler', 'klasor', 'hepsi'))
    ap.add_argument('--eski', required=True, type=Path, help='Eski Hafıza OS kasası (salt okunur kullanılır)')
    ap.add_argument('--yeni', required=True, type=Path, help='AvenoxBeyin V3 kasası (önce kurulmuş olmalı)')
    ap.add_argument('--klasor', action='append', help=f'Kopyalanıp aranacak klasör (varsayılan: {" ".join(VARSAYILAN_KLASORLER)})')
    ap.add_argument('--arama-disi', action='append', default=[], help='Kopyalanıp aramadan çıkarılacak klasör (tekrarlanabilir)')
    ap.add_argument('--apply', action='store_true')
    a = ap.parse_args(argv)
    eski, yeni = a.eski.expanduser().resolve(), a.yeni.expanduser().resolve()
    if not eski.is_dir() or not yeni.is_dir():
        ap.error('--eski ve --yeni var olan klasörler olmalı')
    if eski == yeni or eski in yeni.parents or yeni in eski.parents:
        ap.error('Eski ve yeni kasa ayrı klasörler olmalı, biri diğerinin içinde olamaz')
    if not (yeni / '.beyin-version').is_file():
        ap.error(f'{yeni} bir AvenoxBeyin V3 kasası değil (.beyin-version yok); önce V3 kurulumunu yap')
    plan = Plan(a.apply)
    if a.adim in ('katalog', 'hepsi'):
        katalog(eski, yeni, plan)
    if a.adim in ('companion', 'hepsi'):
        companion(eski, yeni, plan)
    if a.adim in ('isler', 'hepsi'):
        isler(eski, yeni, plan)
    if a.adim in ('klasor', 'hepsi'):
        klasor(eski, yeni, plan, a.klasor or VARSAYILAN_KLASORLER, a.arama_disi)
    plan.report()
    if a.apply:
        beyin(yeni, 'sync', '--human')


if __name__ == '__main__':
    main()
