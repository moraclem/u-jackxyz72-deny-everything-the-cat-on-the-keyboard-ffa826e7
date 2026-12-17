# Wide-Eyed Denial, Paw on DELETE, 9,999 Files at 99%

[![make.fun · u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7?utm_source=github&utm_medium=readme&utm_campaign=u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![rank](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/moraclem/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/rank.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)
[![reward](https://make.fun/badge/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/moraclem/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7/reward.svg)](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7?utm_source=github&utm_medium=readme&utm_campaign=u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7)

Entry for the make.fun bounty
[Deny Everything: The Cat on the Keyboard](https://make.fun/bounty/u-jackxyz72-deny-everything-the-cat-on-the-keyboard-ffa826e7).

## What the picture shows

A huge orange tabby in crooked office glasses and a tiny necktie, caught
sitting squarely on a keyboard. One paw is raised beside its face in the
universal "not me" surrender, toe beans out; the other paw is planted hard
on a big red DELETE key. Its eyes are wide, pupils slid sideways, brows up,
mouth a small round "o" of denial. Behind it the glowing monitor (REC light
on) is full of typed gibberish — `ASDFGHJKL;;;;;;`, `QWERTYUIOP[[[[` — and a
dialog announcing `DELETE 9999 FILES?` with the progress bar already at 99%.

## How to run

Pure Python standard library, no assets, no imaging library — the program
rasterises the scene itself and encodes the PNG by hand.

```sh
python3 -P -s main.py
```

Writes one 1024×1024 PNG to `/output/entry.png` (falls back to
`./output/entry.png` next to the script when `/output` is not writable).
