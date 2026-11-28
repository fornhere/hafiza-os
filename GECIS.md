# Eski Hafıza OS kasasından AvenoxBeyin V3'e geçiş

Bu rehber, bizim kendi kasamızı taşırken izlediğimiz yolun genelleştirilmiş halidir.
Her adım geri alınabilir. Eski kasa salt okunur arşiv olarak kalır.

## Ne değişiyor?

| | Eski Hafıza OS | AvenoxBeyin V3 + bu katman |
|---|---|---|
| Kayıt | Saatlik model koşusu oturumları inceler, adayları kataloğa terfi ettirir | Ajan notu o turda yazar (`note-create`), makbuz bırakır (`receipt`) |
| Arama | Katalog sıralaması, isteğe bağlı Mem0 (anlamsal) | BM25 + Türkçe kök budama (sözcüksel) |
| Hook'lar | Global; her klasörde, her mesajda | Kasa içinde tam; köprüyle seçili klasörlerde yalnız açılış ve oturum sonu |
| Kimlik | `zihin/ruh.md`, `zihin/çekirdek.md` | `🔮 850-Companion/Core.md`, `Kurallar.md`, `Threads.md` |
| Bağımlılık | Python, isteğe bağlı Mem0/Jev | Python 3.11+ standart kütüphane |

İki karar senin:

- **Yazma modeli.** V3'te "aday öner, ayrı yazıcı yazsın" diye bir adım yok. Bunu
  istiyorsan V3'ün `learn --candidate` aday defterini kullan.
- **Kasa dışı oturumlar.** Her mesajda hafıza gelmesini istiyorsan oturumu kasa
  klasöründen aç, proje klasörlerini ek dizin olarak ver. Köprü yalnız açılışta
  proje etiketi ve CLI yolunu verir.

## 0. Hazırlık

- Eski kasada commit edilmemiş değişiklik varsa commit et. Bu sana dönüş noktası olur.
- Eski kasada kendin bir zamanlayıcı kurduysan (systemd, cron, launchd, Görev
  Zamanlayıcı) adını not et. Eski kurucu zamanlayıcı kurmaz, ama sen kurmuş olabilirsin.
- Bu depoyu klonla: `git clone https://github.com/fornhere/hafiza-os && cd hafiza-os`

## 1. V3'ü yeni bir klasöre kur

```bash
bash install.sh ~/Beyin --plan
bash install.sh ~/Beyin
```

Yeni bir klasör kullan. V3'ü eski kasanın içine kurma, iki sistemin hook'ları çakışır.
Kurucu resmi son sürümü indirir, SHA-256'yı doğrular ve Avenox'un kendi
`install_v3.py` betiğini çalıştırır. Global ayarlarına dokunmaz.

## 2. İçeriği aktar

```bash
python3 gecis/aktar.py hepsi --eski ~/Hafıza --yeni ~/Beyin \
  --arama-disi arşiv --arama-disi tavsiyeler --arama-disi görüşler        # plan
python3 gecis/aktar.py hepsi --eski ~/Hafıza --yeni ~/Beyin \
  --arama-disi arşiv --arama-disi tavsiyeler --arama-disi görüşler --apply
```

| Adım | Ne yapar |
|---|---|
| `katalog` | `zihin/hafıza-kataloğu.jsonl` içindeki etkin kayıtları `knowledge/hafiza/<kimlik>.md` notlarına çevirir. Kimlik korunur. `sensitivity` alanı `normal` değilse not `private` olur |
| `companion` | `ruh.md` ve `çekirdek.md` dosyalarını `Core.md` içine koyar. Yalnız `Core.md` hâlâ V3 şablonuysa çalışır |
| `isler` | `açık-işler.md` içindeki açık başlıkları `Threads.md`'ye yazar, dosyanın tamamını `projeler/hafiza-os/` altına kopyalar |
| `klasor` | Varsayılan olarak `projeler bilgi araştırmalar sesli-notlar failed-projects` klasörlerini kopyalar. `--arama-disi` ile verilen klasörler kopyalanır ama aramaya girmez. Gizli dosyalar, `.ozet.md` ve `__pycache__` atlanır |

Taşınmayanlar: `gelen-kutusu/`, `günlük/` makbuzları, `zihin/*.jsonl` defterleri
(katalog hariç), `araclar/` ve eski motorun ürettiği görünümler. Bunlar eski kasada
kalır.

`agents.md` içindeki kalıcı çalışma kurallarını `Kurallar.md`'ye elle taşı. Her kural
bir iki satır olsun. Örnek: [sablonlar/Kurallar.md](sablonlar/Kurallar.md).
Kırpılmaması gereken maddelere `<!-- beyin:pin -->` ekle.

## 3. Sözcüksel arama için anahtar sözcükler

V3 notu yalnız içindeki kelimelerle bulur. Kısa tercih notları, farklı kelimeyle
sorulunca kaçabilir. Bunu kapatmanın yolu, her nota bir arama satırı eklemek. Bu adımı
bir alt ajana ver. Ajan test sorularını görmesin, yoksa teste göre yazar:

> `~/Beyin/knowledge/hafiza/` içindeki her notun sonuna, önce boş satır bırakıp tek satır
> ekle: `Anahtar sözcükler: ...`. 8–15 Türkçe sözcük ya da kısa ifade yaz: nottaki
> kavramların eş anlamlıları ve birinin bu konuyu sorarken kullanacağı günlük kelimeler.
> Frontmatter'a, başlığa ve cümleye dokunma, yeni iddia ekleme. Satır zaten varsa o notu
> atla. Bitince `python3 ~/Beyin/beyin.py --vault ~/Beyin sync --human` çalıştır.

## 4. Kabul testi

```bash
python3 gecis/kabul_testi.py --yeni ~/Beyin \
  --testler ~/Hafıza/araclar/hafıza-testleri.json \
  --katalog ~/Hafıza/zihin/hafıza-kataloğu.jsonl --esik 0.9
```

Soru dosyan yoksa 10–20 soruyu bu biçimde kendin yaz (açıklama `kabul_testi.py`
içinde). En değerli sorular, notta geçmeyen kelimelerle sorulanlardır. Eşik geçilmezse
geçişi durdur: başarısız notlara anahtar sözcük ekle, gerekirse `--arama-disi` ile
aramayı kalabalıklaştıran klasörleri çıkar, testi yeniden koş.

## 5. Eski motoru kapat, V3'ü aç

```bash
python3 gecis/eski_motoru_kapat.py --eski ~/Hafıza            # plan
python3 gecis/eski_motoru_kapat.py --eski ~/Hafıza --apply
```

Betik eski kasanın kendi kurucusunu çalıştırır:
`araclar/ajan_kur.py --agent all --remove --with-hooks`. Bu kurucu yalnız kendi yazdığı
yönerge bloğunu ve sahiplik kaydı olan hook'ları çıkarır. Değiştirdiği her dosyanın
yedeğini alır.

Hook'u elle düzenlediysen eski kurucu "Edited or missing owned hook" diyerek durur.
O durumda betik yalnız yönerge bloklarını kaldırır ve eski kasa yolunu hâlâ anan
dosyaları listeler. O girdileri elle sil.

Sonra:

- **Kendi zamanlayıcıların:** betik adında "hafiza" geçenleri listeler, onları kapat.
- **Köprü:** başka klasörlerde de çalışıyorsan
  `beyin.py bridge --harness claude|codex|antigravity --project-root <klasör> --install`.
- **Global blok:** `python3 gecis/global_blok.py --kasa ~/Beyin --apply`. Kasa dışındaki
  oturumlar kasanın yerini, CLI'yi ve yazma kuralını bu bloktan öğrenir.
- **Mem0:** artık okunmaz. MCP bağlantısını kaldırabilirsin. Uzaktaki kayıtlar silinmez.
- **İşçi koşuları:** `codex exec` ile çalışan işçi süreçlerini `BEYIN_V3_SKIP=1` ile
  başlat, yoksa köprü onlardan da makbuz ister.
- **Arşiv notu:** eski kasanın `agents.md` dosyasının başına "salt okunur arşiv,
  kanonik kasa ~/Beyin" notu ekle.

## 6. Doğrula

1. Kasaya geçici bir not yaz (`note-create`). İçine uydurma bir kelime koy, ör.
   "mor-zürafa-31".
2. Kasa klasöründe yeni bir oturum aç ve ajana araç kullanmadan bu kelimeyi sor. Hook
   çalışıyorsa bağlamdan bulur.
3. Köprü kurduğun bir klasörde oturum aç. Açılış bağlamında Beyin CLI yolu ve proje
   etiketi görünmeli.
4. Test notunu sil, `sync` çalıştır.

`beyin.py doctor --human` hook'ların görülüp görülmediğini söyler. Gerçek bir istemci
oturumu açılmadan "sağlıklı" sayma.

## Geri alma

- V3 kurulumunu kaldırmak için: `python3 <V3 paketi>/scripts/install_v3.py --vault ~/Beyin --uninstall`.
  Köprüyü kaldırmak için: `beyin.py bridge --harness <istemci> --uninstall`.
- Eski bağlantıları geri getirmek için eski kasada kurucuyu yeniden çalıştır:
  `python3 ~/Hafıza/araclar/ajan_kur.py --vault ~/Hafıza --agent all --with-hooks --apply`.
  Ya da betiklerin bıraktığı `.backup-*` / `.bak` yedeklerini geri koy.
- Eski kasaya hiç yazılmadığı için veri kaybı olmaz.
