# Graphics text survey

Japanese drawn as tiles. Sources: a menu and race tour, and a static 4bpp sweep of the whole ROM plus all 372 LZ blocks (437
sheets, read by eye). Most headings (MODE SELECT, PLAYER SELECT, RESULT, RANKING, QUALIFY...) are already English.

"Seen" = seen on screen; "sweep" = found in the block only, its screen not reached. Names in `code style` are warp scenes (`tools/debug/scenes.tsv`).

| # | Japanese | English (draft) | Screen | Source block | Found |
|---|---|---|---|---|---|
| 1 | SD F-1グランプリ logo | SD F-1 Grand Prix | title | tiles `1498C0` `14A25E` `14AEBA` `14BCA1` `14C773` `14C939` `14D199` `14DAD2` (shared with the characters), maps `0x14E3BD`, `0x14EBBD`, `0x14F3BD` | seen |
| 2 | 1プレイ, 2プレイ, ベストタイム, オプション | 1 Player, 2 Players, Best Time, Options | title popup | `14E046`, `14E2C2` (frame and text); cursor `14DC0F` | seen |
| 3 | フジテレビジョン (OFFICIAL) logo | Fuji Television | boot logos | `1005C6`, map `0x1013F5` | seen |
| 4 | らくらく, わくわく, どきどき; ・ゲームのレベル; ・ボタンのわりふり; アクセル, ブレーキ, アイテム, ブースト, バルカン; ・ぜんデータをけす; よろしいですか?, はい, いいえ; ・ステレオかモノラル; ステレオ, モノラル; ・おんがくをきく; ・タイトルにもどる | level names; what each option does; Accelerate, Brake, Item, Boost, Vulcan; ... | options | tiles `13C280`, map `0x13D284` | seen |
| 5 | こうそくタイプ, バランスタイプ, かそくタイプ, よくまがれてはやい, よく まがれる, よく すべる, かるいけどよわい, ちゅうくらい, おもいけどつよい | part descriptions | shop | tiles `10E100` (its own small kana set), map `10F8E2` | seen |
| 6 | いらっしゃいませ, ありがとうございました | Welcome!, Thank you! | shop speech bubble | `10F465` | seen (`shop_hello`; second one on leaving) |
| 7 | リタイア | Retire | race pause | `12E8B6` | seen |
| 8 | 予選落ち | Did not qualify | after qualifying 9th or lower | `12D997` | seen (`grid_out`) |
| 9 | 勝, 敗, 分 | Win, Loss, Draw | 2P match score | `12D997` | seen (`vs_result`) |
| 10 | ハンデ なし and lap/handicap labels; ドライバーチェンジ; レース : ; コースチェンジ; フィールドチェンジ; リトライ; おわり; アイテムショップへいきますか?; はい; いいえ | Handicap: None ...; Change Driver; Race: ; Change Course; Change Field; Retry; Quit; Go to the item shop?; Yes; No | 2P setup, race-end menus | `12D997`, tiles from `$C0` | seen (`field`, `vs_setup`, `vs_menu`, `dog_menu`, `time_menu`); the shop question, はい and いいえ (tiles `$150`-`$173`) are probably unused: no sprite layout in `$02:AA00`-`$B400` has them |
| 11 | おしまい (wooden sign, three copies, one loose) | The End | after おわり in a race-end menu (table `C6B2`) | `05CAC0` | seen (`the_end`: a sign held up at frame 480-520, then the word alone) |
| 13 | 逆走 | Wrong Way | sign in place of the portrait when driving the wrong way | raw picture `05EAE6` (no block) | seen (playtest `a_america` 0067) |
| 12 | The menu font's kana and block `11DA13`'s kanji | (letters exist) | all | `0082A0`, `11DA13` | text work, see `text.md` |

**State (2026-12-23):** row 1 is kept Japanese (decision D5: the game has no official English logo). Rows 2-11 and 13 are drawn in English by
`tools/graphics.py`, which the build runs, and were looked at in the emulator, except the shop question, "Race:" and "Lap" in row 10,
which no screen was found to use.

How the words got their room:
- Set-up and score labels: `sprite_lists()` adds sprites to the 9-byte records in bank `$02` (x, y, tile word, size, address of the next;
  `$80` = 32x32), kept in the filler at `$02:F46A`. タイム and ファイト are two rows of the dog fight set-up: the seconds, and the start. ラウンド (tiles `$C8`-`$CB`), which no list uses, gave its tiles.
- Wins, Losses, Draws: in tiles `$180`-`$19B`, added to block `12D997`. Its own blank tiles are no good: the Relay's portraits lie over `$100`-`$17F`.
- Raw pictures of 32x32 pixels (faces, position numbers, lap signs, flags) stand outside the blocks as a length word `00 02` and 512 bytes, one after
  the other: 9 from `05EAE4`, 10 from `102C36`, 11 a driver from `120034` on. The first sweep looked at multiples of 32 only and missed row 13.
  All were looked at since; no other has Japanese.
- Shop: the tile block grew past `$EF`. Its first word is the length the loader sends, and video memory is empty there.
- The maps of the options (`0x13D284`) and of the Fuji logo (`0x1013F5`) are raw, 32 words a row. The survey first gave `0x100BF5` for the
  logo; that is the VIDEO SYSTEM logo's.

Already English, no work: `143900` `143F2A` `1446F5` `144FF5` (F-1 Grand Prix splash), `100000` (VIDEO SYSTEM), `14DDA3` (licence line),
`13CBC7` (OPTION), `110DC6` (DATA FILES, name-entry letters), `13E7DA` `104ED9` (PLAYER SELECT), `1046F2` `1041AE` `104B0A` `10527B` (headings), `11AD74` (RESULT, RANKING),
`107AE1` (podium), `108251` `11D770` (WINNER), `129A4D` (QUALIFY, ACCEL ON!), `105680` (licence card, class names), `12CFE2` (race HUD), `140000` `1420DA` (mode cards).

Not covered by the sweep: 2bpp and 8bpp or Mode 7 pictures (none looked like text in the 4bpp view), and lettering split over
sprites in an order that no longer reads as a word. The marker tour in phase 5 was the second check: on all 81 scenes only rows 1-11 were still Japanese.

## How a screen gets its pictures - verified

`tools/debug/lzlog.lua` logs each decompressor call and the VRAM transfers after it; `tools/debug/lzsum.py LOG` prints
`block>buffer VRAM/bytes`. Rows 1-7 marked "seen" come from those logs.

| Screen | Font at VRAM (word) | Text map |
|---|---|---|
| mode select | `$5000` | BG1 `$7000`, from block `14373E` |
| data files | `$4000` | names `1127F7`, `112A1B` |
| course and round select | `$5000`, kanji over tiles `$00-$3F` | BG map `$7400` or `$7800` |
| race | none: letters copied one by one to `$6400` | - |
