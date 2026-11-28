"""Geçiş kiti testleri: yalnız standart kütüphane, ağ yok, gerçek ev dizinine dokunmaz."""
import io
import json
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import aktar  # noqa: E402
import eski_motoru_kapat  # noqa: E402
import global_blok  # noqa: E402
import kabul_testi  # noqa: E402

CORE_SABLON = '# Düşünme ortağı\n\n## Kullanıcı\nHenüz kişiselleştirilmedi. Bilinmeyen geçmişi uydurma.\n'
THREADS_SABLON = '# Threads\n\n## Active Threads\nHenüz açık bir konu kaydedilmedi.\n\n## Closed Threads\n'
FAKE_BEYIN = textwrap.dedent('''\
    import json, sys, pathlib
    log = pathlib.Path(__file__).with_name('calls.jsonl')
    with log.open('a', encoding='utf-8') as f: f.write(json.dumps(sys.argv[1:]) + '\\n')
    if 'context' in sys.argv:
        print(json.dumps({"records": [{"id": "a"}, {"id": "b"}]}))
''')


def quiet(fn, *a, **k):
    with redirect_stdout(io.StringIO()) as out:
        result = fn(*a, **k)
    return result, out.getvalue()


class Kasalar(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.eski, self.yeni = root / 'eski', root / 'yeni'
        (self.eski / 'zihin').mkdir(parents=True)
        (self.yeni / aktar.COMPANION).mkdir(parents=True)
        (self.yeni / '.beyin-version').write_text('3.18.0\n')
        (self.yeni / 'beyin.py').write_text(FAKE_BEYIN, encoding='utf-8')
        (self.yeni / aktar.COMPANION / 'Core.md').write_text(CORE_SABLON, encoding='utf-8')
        (self.yeni / aktar.COMPANION / 'Threads.md').write_text(THREADS_SABLON, encoding='utf-8')

    def tearDown(self):
        self.tmp.cleanup()

    def katalog(self, *records):
        (self.eski / 'zihin' / 'hafıza-kataloğu.jsonl').write_text(
            ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in records), encoding='utf-8')


class AktarTest(Kasalar):
    def test_katalog_yalniz_etkin_ve_gizlilik(self):
        self.katalog(
            {'memory_id': 'a-1', 'status': 'active', 'statement': 'Kısa cevap.', 'scope': 'project:yt',
             'kind': 'semantic', 'subject_key': 'ton', 'sensitivity': 'normal', 'valid_from': '2026-01-02'},
            {'memory_id': 'gizli-1', 'status': 'active', 'statement': 'X', 'sensitivity': 'personal'},
            {'memory_id': 'eski-1', 'status': 'quarantined', 'statement': 'Y'},
            {'memory_id': '../kacis', 'status': 'active', 'statement': 'Z'})
        quiet(aktar.main, ['katalog', '--eski', str(self.eski), '--yeni', str(self.yeni), '--apply'])
        out = self.yeni / 'knowledge' / 'hafiza'
        self.assertEqual(sorted(p.name for p in out.iterdir()), ['a-1.md', 'gizli-1.md'])
        meta = json.loads((out / 'a-1.md').read_text(encoding='utf-8').split('---\n')[1])
        self.assertEqual((meta['id'], meta['project'], meta['visibility']), ('a-1', 'yt', 'internal'))
        self.assertIn('"visibility": "private"', (out / 'gizli-1.md').read_text(encoding='utf-8'))

    def test_plan_kipi_yazmaz_ve_var_olani_ezmez(self):
        self.katalog({'memory_id': 'a-1', 'status': 'active', 'statement': 'Yeni.'})
        quiet(aktar.main, ['katalog', '--eski', str(self.eski), '--yeni', str(self.yeni)])
        self.assertFalse((self.yeni / 'knowledge').exists())
        target = self.yeni / 'knowledge' / 'hafiza' / 'a-1.md'
        target.parent.mkdir(parents=True)
        target.write_text('kullanıcının notu', encoding='utf-8')
        _, out = quiet(aktar.main, ['katalog', '--eski', str(self.eski), '--yeni', str(self.yeni), '--apply'])
        self.assertEqual(target.read_text(encoding='utf-8'), 'kullanıcının notu')
        self.assertIn('ATLANDI', out)

    def test_companion_yalniz_sablonu_degistirir(self):
        (self.eski / 'zihin' / 'ruh.md').write_text('# Ruh\n\nNet konuşurum.\n', encoding='utf-8')
        (self.eski / 'zihin' / 'çekirdek.md').write_text('# Çekirdek\n\nAdı: <AD>\n', encoding='utf-8')
        quiet(aktar.main, ['companion', '--eski', str(self.eski), '--yeni', str(self.yeni), '--apply'])
        core = (self.yeni / aktar.COMPANION / 'Core.md').read_text(encoding='utf-8')
        self.assertIn('Net konuşurum.', core)
        self.assertNotIn('<AD>', core)  # doldurulmamış şablon taşınmaz
        (self.yeni / aktar.COMPANION / 'Core.md').write_text('# Elle yazdım\n', encoding='utf-8')
        quiet(aktar.main, ['companion', '--eski', str(self.eski), '--yeni', str(self.yeni), '--apply'])
        self.assertEqual((self.yeni / aktar.COMPANION / 'Core.md').read_text(encoding='utf-8'), '# Elle yazdım\n')

    def test_isler_kapananlari_almaz(self):
        (self.eski / 'zihin' / 'açık-işler.md').write_text(
            '# Açık İşler\n\n## Aktif İşler\n\n### Video çek\n- x\n\n## Kapanan işler\n\n### Eski iş\n', encoding='utf-8')
        quiet(aktar.main, ['isler', '--eski', str(self.eski), '--yeni', str(self.yeni), '--apply'])
        threads = (self.yeni / aktar.COMPANION / 'Threads.md').read_text(encoding='utf-8')
        self.assertIn('- Video çek', threads)
        self.assertNotIn('Eski iş', threads)

    def test_klasor_gizli_ve_onbellek_atlanir(self):
        for rel in ('projeler/a.md', 'projeler/.ozet.md', 'projeler/__pycache__/x.pyc', 'projeler/.git/HEAD', 'arşiv/b.md'):
            p = self.eski / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text('x', encoding='utf-8')
        quiet(aktar.main, ['klasor', '--eski', str(self.eski), '--yeni', str(self.yeni),
                           '--klasor', 'projeler', '--arama-disi', 'arşiv', '--apply'])
        self.assertTrue((self.yeni / 'projeler' / 'a.md').is_file())
        self.assertTrue((self.yeni / 'arşiv' / 'b.md').is_file())
        for rel in ('projeler/.ozet.md', 'projeler/__pycache__', 'projeler/.git'):
            self.assertFalse((self.yeni / rel).exists(), rel)
        calls = [json.loads(l) for l in (self.yeni / 'calls.jsonl').read_text(encoding='utf-8').splitlines()]
        self.assertIn(['--index-exclude-dir', 'arşiv'], [c[-2:] for c in calls])

    def test_ic_ice_kasa_ve_v3_olmayan_hedef_reddedilir(self):
        with self.assertRaises(SystemExit):
            quiet(aktar.main, ['hepsi', '--eski', str(self.eski), '--yeni', str(self.eski / 'zihin')])
        (self.yeni / '.beyin-version').unlink()
        with self.assertRaises(SystemExit):
            quiet(aktar.main, ['hepsi', '--eski', str(self.eski), '--yeni', str(self.yeni)])


class KabulTest(Kasalar):
    def test_esik_ve_olculemeyen(self):
        cases = [{'id': '1', 'query': 'q', 'expected_memory_ids': ['a']},
                 {'id': '2', 'query': 'q', 'scope': 'project:yt', 'expected_memory_ids': ['c']},
                 {'id': '3', 'query': 'q', 'expected_memory_ids': ['b'], 'forbidden_memory_ids': ['a']},
                 {'id': '4', 'query': 'q', 'expected_memory_ids': ['yok']}]
        results, skipped = kabul_testi.run(cases, self.yeni, active={'a', 'b', 'c'})
        self.assertEqual(skipped, ['4'])
        self.assertEqual([r['passed'] for r in results], [True, False, False])
        calls = [json.loads(l) for l in (self.yeni / 'calls.jsonl').read_text(encoding='utf-8').splitlines()]
        self.assertIn(['--project', 'yt'], [c[-2:] for c in calls])
        self.assertTrue(all('--no-sync' in c for c in calls))


class GlobalBlokTest(unittest.TestCase):
    def test_idempotent_ve_kaldirma(self):
        with tempfile.TemporaryDirectory() as t:
            home, kasa = Path(t) / 'ev', Path(t) / 'Beyin'
            kasa.mkdir()
            (kasa / '.beyin-version').write_text('3.18.0\n')
            claude = home / '.claude' / 'CLAUDE.md'
            claude.parent.mkdir(parents=True)
            claude.write_text('# Benim kurallarım\n', encoding='utf-8')
            args = ['--kasa', str(kasa), '--home', str(home), '--codex-home', str(home / 'cx'), '--apply']
            quiet(global_blok.main, args)
            once = claude.read_text(encoding='utf-8')
            self.assertIn(global_blok.START, once)
            self.assertIn(str(kasa.resolve()), once)
            self.assertIn('# Benim kurallarım', once)
            quiet(global_blok.main, args)
            self.assertEqual(claude.read_text(encoding='utf-8'), once)
            self.assertTrue((home / 'cx' / 'AGENTS.md').is_file())
            quiet(global_blok.main, args + ['--remove'])
            self.assertEqual(claude.read_text(encoding='utf-8'), '# Benim kurallarım\n')


class EskiMotorTest(unittest.TestCase):
    def test_eski_kurucuyu_remove_ile_cagirir_ve_izleri_bulur(self):
        with tempfile.TemporaryDirectory() as t:
            eski, home = Path(t) / 'Hafıza', Path(t) / 'ev'
            (eski / 'araclar').mkdir(parents=True)
            log = Path(t) / 'argv.json'
            (eski / 'araclar' / 'ajan_kur.py').write_text(
                f'import json,sys; open({str(log)!r},"w").write(json.dumps(sys.argv[1:]))', encoding='utf-8')
            s = home / '.claude' / 'settings.json'
            s.parent.mkdir(parents=True)
            s.write_text(json.dumps({'hooks': {'Stop': [{'command': str(eski / 'araclar/x.py')}]}}), encoding='utf-8')
            rc, out = quiet(eski_motoru_kapat.main, ['--eski', str(eski), '--home', str(home)])
            self.assertEqual(rc, 0)
            argv = json.loads(log.read_text())
            for flag in ('--remove', '--with-hooks', '--dry-run'):
                self.assertIn(flag, argv)
            self.assertNotIn('--apply', argv)
            self.assertIn(str(s), out)


class KurulumBetigiTest(unittest.TestCase):
    @unittest.skipIf(os.name == 'nt', 'install.sh POSIX içindir')
    def test_bozuk_saglama_reddedilir(self):
        import zipfile
        with tempfile.TemporaryDirectory() as t:
            z = Path(t) / 'beyin-v3-9.9.9.zip'
            with zipfile.ZipFile(z, 'w') as f:
                f.writestr('manifest.json', '{}')
            Path(str(z) + '.sha256').write_text('0' * 64 + '  beyin-v3-9.9.9.zip\n')
            script = Path(__file__).resolve().parent.parent / 'install.sh'
            r = subprocess.run(['bash', str(script), str(Path(t) / 'kasa'), '--plan'],
                               env={**os.environ, 'HAFIZA_OS_PAKET': str(z)}, capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn('SHA-256', r.stderr)
            self.assertFalse((Path(t) / 'kasa').exists())


if __name__ == '__main__':
    unittest.main()
