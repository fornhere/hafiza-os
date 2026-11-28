#!/usr/bin/env bash
# Hafıza OS -> AvenoxBeyin V3 kurulumu (Linux/macOS).
# Resmi avenoxai/avenoxbeyin son kararlı sürümünü indirir, SHA-256 doğrular, açar
# ve kendi kurucusunu verilen kasaya çalıştırır. Global ayar değiştirmez.
# Kullanım: bash install.sh /yeni/kasa/yolu [--plan]
set -euo pipefail

vault="${1:-}"
mode="${2:-}"
[ -n "$vault" ] || { echo "Kullanım: bash install.sh /yeni/kasa/yolu [--plan]" >&2; exit 2; }
for tool in curl python3; do command -v "$tool" >/dev/null || { echo "$tool gerekli." >&2; exit 1; }; done
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' \
  || { echo "Python 3.11 veya yenisi gerekli." >&2; exit 1; }

repo="avenoxai/avenoxbeyin"
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT

if [ -n "${HAFIZA_OS_PAKET:-}" ]; then  # test: yerel ZIP + yanındaki .sha256, ağ yok
  zip="$(basename "$HAFIZA_OS_PAKET")"; tag="yerel"
  cp "$HAFIZA_OS_PAKET" "$HAFIZA_OS_PAKET.sha256" "$tmp/"
else
tag="$(curl -fsSL "https://api.github.com/repos/$repo/releases/latest" \
  | python3 -c 'import json,sys; d=json.load(sys.stdin); assert not d["draft"] and not d["prerelease"]; print(d["tag_name"])' 2>/dev/null || true)"
if [ -z "$tag" ]; then  # API sınırı (403/429): yönlendirmeden etiketi oku, tahmin etme
  tag="$(curl -fsSLI -o /dev/null -w '%{url_effective}' "https://github.com/$repo/releases/latest" | sed 's#.*/tag/##')"
fi
case "$tag" in v[0-9]*.[0-9]*.[0-9]*) ;; *) echo "Kararlı sürüm etiketi bulunamadı: '$tag'" >&2; exit 1;; esac
ver="${tag#v}"
zip="beyin-v3-$ver.zip"
base="https://github.com/$repo/releases/download/$tag"
echo "AvenoxBeyin $tag indiriliyor..."
curl -fsSL "$base/$zip" -o "$tmp/$zip"
curl -fsSL "$base/$zip.sha256" -o "$tmp/$zip.sha256"
fi
python3 - "$tmp/$zip" "$tmp/$zip.sha256" <<'PY'
import hashlib, sys
want = open(sys.argv[2], encoding='utf-8').read().split()[0].lower()
got = hashlib.sha256(open(sys.argv[1], 'rb').read()).hexdigest()
sys.exit(0 if got == want else f'SHA-256 eşleşmedi: {got} != {want}')
PY
python3 - "$tmp/$zip" "$tmp/paket" <<'PY'
import os, sys, zipfile
src, dst = sys.argv[1], os.path.realpath(sys.argv[2])
with zipfile.ZipFile(src) as z:
    for m in z.infolist():
        target = os.path.realpath(os.path.join(dst, m.filename))
        if m.filename.startswith(('/', '\\')) or not (target == dst or target.startswith(dst + os.sep)):
            sys.exit(f'Güvensiz arşiv üyesi: {m.filename}')
        if (m.external_attr >> 16) & 0o170000 == 0o120000:
            sys.exit(f'Arşivde sembolik bağ var: {m.filename}')
    z.extractall(dst)
PY
pkg="$tmp/paket"
[ -f "$pkg/scripts/install_v3.py" ] || pkg="$(dirname "$(find "$tmp/paket" -path '*/scripts/install_v3.py' | head -1)")/.."
[ -f "$pkg/manifest.json" ] && [ -f "$pkg/scripts/install_v3.py" ] || { echo "Paket yapısı beklenmedik." >&2; exit 1; }

mkdir -p "$vault"
vault="$(cd "$vault" && pwd)"
if [ "$mode" = "--plan" ]; then
  python3 "$pkg/scripts/install_v3.py" --vault "$vault" --plan
  echo "Plan kipi: hiçbir şey yazılmadı."
  exit 0
fi
python3 "$pkg/scripts/install_v3.py" --vault "$vault"
python3 "$vault/beyin.py" --vault "$vault" doctor --human || true
cat <<EOF

Kuruldu: $vault (AvenoxBeyin $tag)
Sonraki adımlar (GECIS.md):
  1. Eski Hafıza OS kasan varsa içeriği aktar:
     python3 gecis/aktar.py hepsi --eski ESKI_KASA --yeni "$vault"          # önce plan
  2. Kasa klasöründe yeni Claude/Codex oturumu aç; Codex'te /hooks ile yeni hook'ları onayla.
EOF
