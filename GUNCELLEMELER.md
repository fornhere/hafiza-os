# Güncelleme notları

## 2026.11.28 — AvenoxBeyin V3'e geçiş

- Hafıza OS kendi motorunu bıraktı; kasa artık [AvenoxBeyin V3](https://github.com/avenoxai/avenoxbeyin) üzerinde çalışır.
- `install.sh`: resmi son AvenoxBeyin sürümünü indirir, SHA-256 doğrular, güvenli açar ve kurar (`--plan` ile önizleme).
- `gecis/aktar.py`: eski kasadan katalog, kimlik, açık iş ve klasör aktarımı; varsayılan plan kipi, eski kasaya yazmaz, var olanı ezmez.
- `gecis/kabul_testi.py`: eski geri çağırma sorularını V3'te koşar, eşik altında 1 döner.
- `gecis/eski_motoru_kapat.py`: eski bağlantıları eski kasanın kendi kurucusuyla kaldırır; elle düzenlenmiş hook'ta yalnız blokları kaldırıp kalanları listeler.
- `gecis/global_blok.py`: kasa dışı oturumlar için global yönerge bloğu (Claude, Codex, Antigravity).
- `install.ps1` artık Windows'ta resmi Avenox rehberine yönlendirir.
- Eski motor ve eski notlar: [`eski-motor`](https://github.com/fornhere/hafiza-os/tree/eski-motor) dalı, `eski-motor-2026.11.16` etiketi.
