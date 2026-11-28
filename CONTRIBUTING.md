# Katkı rehberi

Bu depo, AvenoxBeyin V3 üstündeki ince Hafıza OS katmanıdır: geçiş kiti (`gecis/`),
şablonlar (`sablonlar/`) ve kurucu (`install.sh`).

- AvenoxBeyin kodunu bu depoya kopyalama. Motor hataları ve özellik istekleri
  [avenoxai/avenoxbeyin](https://github.com/avenoxai/avenoxbeyin/issues) deposuna gider.
- Yalnız Python standart kütüphanesi. Betikler varsayılan olarak plan kipinde çalışır,
  yazmak için `--apply` ister, eski kasaya yazmaz, var olan dosyayı ezmez.
- Testler geçici klasörlerde koşar; gerçek kasaya, ev dizinine veya ağa dokunmaz:
  `python3 -X utf8 -m unittest discover -s gecis -p "test_*.py"`
- Kişisel veri, gerçek kasa içeriği, kişisel yollar ve sırlar commit'e girmez.
  `.githooks/pre-commit` için: `git config core.hooksPath .githooks`
- Eski motorda düzeltme gerekiyorsa `eski-motor` dalına PR aç.
