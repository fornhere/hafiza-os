# Hafıza OS

**Ajanlar değişsin, hafızan aynı yerde kalsın.**

Hafıza OS artık kendi motorunu taşımıyor. Kasan
[AvenoxBeyin V3](https://github.com/avenoxai/avenoxbeyin) üzerinde çalışıyor. Bu
depo onun üstüne üç şey ekliyor:

- eski Hafıza OS kasasını V3'e taşıyan bir **geçiş kiti** (`gecis/`),
- taşımanın hafızayı bozmadığını ölçen bir **kabul testi**,
- kasa dışındaki oturumlar için Türkçe **varsayılanlar** (`sablonlar/`).

Avenox'un kodu bu depoya kopyalanmıyor. Kurucu her seferinde resmi son sürümü
indiriyor ve SHA-256 ile doğruluyor.

## Neden taşındı?

Eski motor, oturumları saatlik bir model koşusuyla inceleyip kayda çeviriyordu.
Bizim kasamızda bu kuyruk sessizce tıkandı: haftalarca hiçbir kayıt eklenmedi,
sağlık raporu ise "sağlıklı" demeye devam etti. Aynı bilgi de altı ayrı yerde
tutuluyordu.

AvenoxBeyin V3 aynı işi daha sade ve iyi bakılan bir şekilde yapıyor:

- **Basit depolama:** düz Markdown notlar, yanında kasa dışında tutulan bir SQLite
  indeksi. Daemon, Mem0, embedding ya da otomatik model çağrısı yok.
- **Hook'lar:** oturum başında kurallar ve son oturum gelir. Her mesajda en fazla
  5000 karakter ilgili not eklenir. Düzenleme yapılan tur, makbuz yazılmadan bitmez.
- **Yazma:** notu ajanın kendisi o turda yazar. "Kaydet" dediğinde ayrıca beklemez.
- **Bakım:** yaklaşık 4.500 test, Linux, macOS ve Windows'ta CI, sık sürüm.
  Güncelleme, elle değiştirdiğin dosyayı ezmez ve geri alınabilir.

**Bedeli:** V3'ün araması sözcükseldir (BM25 ve Türkçe kök budama). Notta geçmeyen
bir kelimeyle sorduğunda bulamayabilir. Bizim kasamızdaki 38 soruluk testte ilk
sonuç 31/38 oldu. Notlara "anahtar sözcükler" satırı eklenince 35/38'e çıktı.
Eski Mem0 tabanlı arama 36/38 alıyordu. Ayrıntısı [GECIS.md](GECIS.md) içinde.

## Kurulum (yeni kasa)

Linux / macOS, Python 3.11+:

```bash
curl -fsSLO https://raw.githubusercontent.com/fornhere/hafiza-os/main/install.sh
bash install.sh ~/Beyin --plan     # önce ne yazacağını gör
bash install.sh ~/Beyin
```

Windows için resmi rehberi kullan:
[SETUP-WINDOWS](https://github.com/avenoxai/avenoxbeyin/blob/main/SETUP-WINDOWS.md).

Ajana yapıştırarak da kurabilirsin. Avenox'un tek mesajlık tarifi
[beyin.md](https://github.com/avenoxai/avenoxbeyin/blob/main/beyin.md) içinde.

Kurulumdan sonra:

1. Kasa klasöründe yeni bir Claude Code ya da Codex oturumu aç. Codex'te `/hooks`
   ekranından yeni hook'ları onayla.
2. Başka klasörlerde de çalışıyorsan köprüyü kur:
   `python3 ~/Beyin/beyin.py --vault ~/Beyin bridge --harness claude --project-root ~/Projeler --install`
   (`codex` ve `antigravity` için de aynı komut çalışır).
3. İstersen global yönerge bloğunu ekle (plan için `--apply` olmadan çalıştır):
   `python3 gecis/global_blok.py --kasa ~/Beyin --apply`

## Eski Hafıza OS kasandan geçiş

Adım adım rehber: **[GECIS.md](GECIS.md)**. Kısaca:

```bash
git clone https://github.com/fornhere/hafiza-os && cd hafiza-os
bash install.sh ~/Beyin
python3 gecis/aktar.py hepsi --eski ~/Hafıza --yeni ~/Beyin --arama-disi arşiv           # plan
python3 gecis/aktar.py hepsi --eski ~/Hafıza --yeni ~/Beyin --arama-disi arşiv --apply
python3 gecis/kabul_testi.py --yeni ~/Beyin --testler ~/Hafıza/araclar/hafıza-testleri.json \
  --katalog ~/Hafıza/zihin/hafıza-kataloğu.jsonl
python3 gecis/eski_motoru_kapat.py --eski ~/Hafıza            # plan; sonra --apply
```

- Eski kasana hiçbir şey yazılmaz.
- Yeni kasada var olan ve içeriği farklı olan dosya ezilmez.
- Her betik varsayılan olarak yalnız plan gösterir.

## Eski motor

Eski motor değişmeden [`eski-motor`](https://github.com/fornhere/hafiza-os/tree/eski-motor)
dalında ve `eski-motor-2026.11.16` etiketinde duruyor. Kurulu kasalar kendi
kopyalarıyla çalışmaya devam eder, bu değişiklik onları bozmaz. Yeni geliştirme
ise yalnız bu katmanda yapılacak.

## Lisans

MIT. AvenoxBeyin de MIT lisanslıdır ve ayrı bir projedir; bkz. [NOTICE.md](NOTICE.md).
