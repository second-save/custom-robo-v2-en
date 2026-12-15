# Glossary - Custom Robo V2 (N64)

Binding for every translator and reviewer. Agents propose additions in reports; only the controller edits this file.

## Rulings (pre-approved 2026-12-14; details in docs/decisions.md)
- Honorifics: Drop all Japanese honorifics (`-san`, `-kun`, `-chan`, `-sama`, `-sensei`, etc.). Name order: Western. Genuine titles (`Prof.`, `Dr.`, `Chief`, `Chairman`, `Commander`, `Officer`) translated naturally.
- Romanisation source: Official *Custom Robo* English localization (*Custom Robo* Battle Revolution GC / *Custom Robo Arena* DS / N64 *Custom Robo* conventions).
- Credits: Translate into English (Western name order).
- Graphics text: Translate ALL text drawn as graphics (title/subtitles, menus, battle HUD/banners, controls diagram, endings, field signs).
- Abbreviations: Prefer clean full names and terms via engine/VWF fitting; never use ugly abbreviations to force a fit.
- Variables: Copy `$A00`, `$B00`, `$A`, `$B`, `%s`, `%d` verbatim; never attach ordinal suffixes (`No. ...`, never `$A00th`); never place `a`/`an` immediately before `$A00`/`$B00`.

## Style rules
- Punctuation map: `「」` -> `"..."`, `『』` -> `'...'`, `・・・` -> `...`, `！？` -> `!?`, `～` -> `~` (or `-`/`...` in dialogue prose).
- Remove furigana annotations `〔...〕` completely in English (translate the base Japanese meaning naturally).
- Preserve all engine tokens verbatim (`$Fxx`, `$Cxx`, `$Sxx`, `$Vxx`, `$W`, `$D`, `#A..#z`, `{col:X}`, `{esc:XX}`). Adjust line breaks (`$R`, `{br}`) and pagination (`$P` outside fixed-route `ch_01`/`ch_02`) so every line fits the pixel bounds in `docs/re/boxes.json`.

## Characters
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| フタバ | Futaba | | Hero's little sister; cute lisp (`でしゅ` -> playful childlike cadence); calls Hero `$A00` / `Big Bro` | Hutaba |
| フーちゃん | Fufu | | Futaba's nickname for herself (or third-person "Futaba") | Fu-chan |
| ゲンタ | Genta | | Hero's brash best friend; boastful, loyal | |
| ゲンちゃん | Gen | | Taihei's affectionate nickname for Genta | Gen-chan |
| タイヘイ | Taihei | | Hero's cautious, polite friend | |
| ママ | Mom | | Hero & Futaba's mother | Mama |
| ユリエ | Yurie | | Mamoru's younger sister; playful, observant (hide relation to Mamoru until revealed) | |
| プロフェッサー・クサマ / 博士 / ロボ博士 | Prof. Kusama / the Professor / Professor / Robo Doctor / Doc | | Lab Director & Robo scientist | Dr. Kusama, Hakase |
| ジロウ | Jiro | | Wandering veteran Commander from *Custom Robo* (uses Metal Bear + Rayfall) | Jirou |
| マモル | Mamoru | | Returning 3-time champion, now Robo Police officer & Yurie's brother | Mason |
| タクマ | Takuma | | Founder/master of Takuma Academy; stern mentor | |
| ナナセ | Nanase | | Senior Commander at Takuma Academy; revealed in `ch_30` as the daughter of Goliath's leader Rokudo | |
| ケンゴ | Kengo | | Eldest brother of Tsurugi & Yaiba; thought vanished, alive underground | |
| ツルギ | Tsurugi | | Yaiba's twin, Kengo's younger brother; cool, infiltrates Goliath undercover (keep ambiguous early) | |
| ヤイバ | Yaiba | | Tsurugi's twin, Kengo's younger brother; hot-blooded, trash-talks | |
| カリン | Karin | | Aerial Beauty commander (`Flare`) | Carin |
| シンイチ | Shinichi | | Little Raider commander (`Robin`) | |
| フカシ | Fukashi | | Boastful Fatty Vice commander (`Dodecane`); later trains Cleopatra | Hukasi, Hukashi |
| トラジ | Toraji | | Cheerful senior disciple / tournament ally | Torazi |
| リヒト | Licht | | Cool, aloof rival (`Strike Vanisher`) | Riht, Liht |
| ジェイク | Jake | | Flamboyant foreigner (`Jane`); playful broken-English flair (`...dees` -> energetic cadence/interjections, no racial caricature) | |
| カトレア | Cattleya | | Wealthy Lambda Corp. heiress | Catherine, Katorea |
| シーザー | Caesar | | Fukashi's pet monkey (cries plus parenthesized thoughts). Cattleya's butler is never named: `じい` | Shiza, Ceasar |
| クレオパトラ | Cleopatra | | Fukashi's Robo-diving dolphin (`Kyui!` / parenthesized thought translation) | |
| ロボキチ | Robokichi | | Eccentric old man (`Funny Old Man` enthusiast; `ワシ`/`じゃ`) | |
| ハヤオ | Hayao | | Wandering martial rival in training | |
| ゴロー | Goro | | Supporting NPC / Commander | Gorou |
| ペペ | Pepe | | Supporting NPC / Commander | |
| ピータロウ | Pitaro | | Supporting NPC / Commander | Pitarou |
| パンチ | Punch | | Supporting NPC / Commander | |
| ロディ | Rody | | Supporting NPC / Commander | Rodi, Lody |
| ラムダ会長 | Chairman Lambda | | Head of Lambda Corporation | President Lambda |
| イク / ナオキ / マリ / セイジ / ジュウゾウ / サチコ / ミツル | Iku / Naoki / Mari / Seiji / Juzo / Sachiko / Mitsuru | | Minor Commanders / tournament opponents | |
| サルムラ / サルヅカ / サルエ | Sarumura / Saruzuka / Sarue | | Trio of monkey-themed Commanders in `u13` Mansion of Monkeys | |
| マサアキ / コウジ | Masaaki / Koji | | Developer shoutout NPCs (`Fukunaga` / `Kenjo`) | |
| ロクドウ | Rokudo | | Supreme Commander of Goliath (`総統ロクドウ`) | Rokudou |
| ボロンジ | Borongi | | Goliath Top Three monk-themed officer | Boronji |
| コテング | Kotengu | | Goliath Top Three cheeky officer | |
| ロウガ | Roga | | Goliath Top Three fierce warrior | Rouga |
| シノノメ | Shinonome | | Supreme Commander of Dread | |
| ミナモ | Minamo | | Dread Four commander (sharp-tongued woman) | |
| ゴウセツ | Gosetsu | | Dread Four heavy-set commander (`ズラ` rural accent -> hearty/folksy cadence) | |
| スバル | Subaru | | Dread Four polite/cold commander ("Kamaitachi" alias) | |
| ホムラ | Homura | | Dread Four suave escaped convict / commander | |

## Places, Organizations & Modes
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| カスタムロボ | Custom Robo | | Game & robot series name | Custom Robots |
| カスタムロボＶ２ | Custom Robo V2 | | Full title | Custom Robo 2 |
| 旅立ち編 | A New Journey | | Main campaign | Journey Mode, Departure Chapter |
| 激闘編 | The Grand Battle / Grand Battle | | Post-game campaign (no article only in the menu item `Grand Battle Rules`) | Fierce Battle Mode |
| ゴライアス | Goliath | | Main antagonist syndicate in V2 | |
| ゴライアス三人衆 | Goliath Top Three | | Kotengu, Borongi, Roga | Goliath Trio |
| ドレッド | Dread | | Returning syndicate from CR1 | |
| ドレッド四天王 | Dread Four | | Gosetsu, Minamo, Homura, Subaru | Four Kings of Dread |
| やみ戦士 / やみコマンダー | Dark Commander | | Syndicate foot soldiers/officers | Dark Warrior |
| コマンダー | Commander | | Robo pilot/player | |
| Ｖコマンダー | V-Commander | | Veteran Commander rank | |
| ホロセウム | Holosseum | | Holographic battle arena | Holoseum |
| ポータブル・ホロセウム | Portable Holosseum | | Handheld/portable arena unit | |
| ダイブ | Dive | | Neural link into a Custom Robo | |
| デュアル・ダイブ | Dual Dive | | 2-on-2 linked battle dive | |
| ロボキューブ | Robo Cube | | Compact cube form before launch | |
| パーツ・ジェネレータ | Parts Generator | | Device that materializes part data | Part Generator |
| ロボ・リジェネレータ | Robo Regenerator | | Post-battle repair/recharge station | |
| キャノボット | Cannobot | | Background system/manufacturer banner | Canobot |
| さいみんチップ | Hypno Chip | | Goliath mind-control chip | Hypnosis Chip |
| 違法パーツ | Illegal Parts | | Banned `#I` parts | Evil Parts |
| オーバーロード | Overload | | Critical energy overload state | |
| アイ・コンタクト・レジスター | Eye Contact Register | | Sight-line challenge system | Eye Contact Log |
| ロボステーション | Robo Station | | Main town research & battle hub | |
| バトルスクウェア | Battle Square | | City battle plaza | |
| サンデー・マッチ | Sunday Match | | Weekly local tournament | |
| タクマ塾 | Takuma Academy | | Takuma's martial training school | Takuma Dojo |
| マリンパーク | Marine Park | | Coastal theme park & tournament venue | |
| マリンパーク・フェスティバル | Marine Park Festival | | Post-game festival event | |
| グレート・ロボカップ | Great Robo Cup | | Championship tournament | Grand Robo Cup |
| ラムダ・コーポレーション | Lambda Corp. | | Megacorporation led by Chairman Lambda (short: `Lambda`) | |
| ポリス隊 | Robo Police | | Peacekeeping Robo force | Police Squad |
| ブロンズ・タワー | Bronze Tower | | Tower 1 | |
| シルバー・タワー | Silver Tower | | Tower 2 | |
| ゴールド・タワー | Gold Tower | | Tower 3 | |

## Battle Rules & System
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| ノンリミット・バトル | No-Limit Battle | | Any parts allowed | Non-Limit Battle |
| パーツとりあげバトル | Parts Forfeit Battle | | Parts used in a win are lost for the rest of the set | |
| パーツレンタル・バトル | Parts Rental Battle | | Uses parts supplied by the guide | |
| プログラム・バトル | Program Battle | | Opponent is a program | |
| ロボバトル | Robo Battle | | | |
| やみバトル | Dark Battle | | Illegal underground battles | |
| ステルスきのう | Stealth Function / Stealth | | Some Robos vanish while dashing or attacking | |
| ダウン・システム | Down System | | | |
| スコア・システム | Score System | | | |
| ノルマスコア | Target Score | | | Quota Score |
| バトルフォート | Battle Fort / Fort | | `Fort` only in `Tsurugi & Yaiba's Fort` (width) | |
| ロボ・ショップ | Robo Shop | | | |
| カスタムロボ・ワールド | Custom Robo World | | | |
| メイジェル | Majell | | Illegal Robo | |
| ジェイムスン | Jameson | | Rokudo's illegal Robo | |
| ベイオネット | Bayonet | | Illegal Robo | |
| レイⅡダーク / レイＩＩダーク | Ray Mk II Dark | | `$B00`'s Robo | |
| ヒロシ | Hiroshi | | Boy Commander | |
| ヨシオ | Yoshio | | Boy Commander | |

## Terms settled after the first translation wave
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 自律機動ロボ | autonomous / automated | | `automated` only in `ch17_02FF9`, a choice row too narrow for `autonomous` | |
| 合体ロボ | Fusion Robo | | Bayonet | |
| 試し撃ち | Test Range | | Menu name | Test Fire |
| シナリオモード | Story Mode | | Matches the title-screen button | Scenario Mode |
| 攻略アドバイス | Strategy Tips | | Menu name | |
| 用語解説 | Glossary | | Menu name | |
| コテング殺法 | Kotengu Killer Technique | | Running gag | Killer Combo |
| 多段ジャンプ | air jump / air-jump / extra jump / jump over and over | | | multi-jump |
| 攻撃系 / 対空系 / 移動系 / 回避系 | Assault / Anti-Air / Movement / Evasion | | Attack types | |
| ノーマル・チェンジ | Normal Change | | 2-on-2 | |
| ダウン中チェンジ | Down Change | | 2-on-2 | |
| 五重の塔 | Five-Story Pagoda | | | |
| 総統 | Supreme Commander | | Rokudo | |
| ビクトリー・ウェイ | Victory Way | | | |
| ヘッドクラッシャー・コンボ | Head Crusher Combo | | | |

Takuma Academy's `幹部` are `officers`. Blast types: Normal, Geyser, Horizon, Burst, Destroy, Flipper, Pillar, Stun, Traction, Cyclone.

## General terms (advisory: use these unless the sentence needs another word)
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| 少年 | Boy | | As a speaker label: always `Boy:` | |
| 少女 | Girl | | As a speaker label: always `Girl:` | |
| 青年 | Young Man | | Speaker label | |
| 大男 | Big Man | | Speaker label | |
| 男 | Man | | Speaker label | |
| 女の人 / 女 | Woman | | Speaker label | |
| 老人 / じい | Old Man | | Speaker label | |
| 父おや | Father | | Speaker label | |
| 小さな子 | Little Kid | | Speaker label | |
| 係員 | Attendant | | Speaker label | |
| 門番 | Gatekeeper | | Speaker label | |
| 番人 | Guard | | Speaker label | |
| 団員 | Henchman | | Speaker label; syndicate member | |
| 研究員 | Researcher | | Speaker label | |
| 会長 | Chairman | | Speaker label | |
| チャンピオン | Champion | | | |
| キャップ | Cap | | Speaker label | |
| ？？？ | ??? | | Speaker label | |
| デッキ / ホロセウム・デッキ | deck / Holosseum deck | | The machine you stand at to battle | |
| バトル | battle | | Lowercase in prose | |
| カスタマイズ | customize / customization | | | |
| ガン / ボム / ポッド / レッグ | Gun / Bomb / Pod / Legs | | Parts; capitalized | |
| ロボ | Robo | | Plural `Robos`; never `robot` for a Custom Robo | |
| サザエのつぼやき | grilled turban shell | | Seafood snack; Yurie's craving is a running gag | |
| ダッシュ / 空中ダッシュ | dash / air dash | | | |
| アタック | attack | | The Robo's dash attack | |
| ダウン | knockdown / down | | | |
| ホーミング | homing | | | |
| ホログラム | hologram | | | |
| さいみん | hypnosis | | | |
| コテージ | Cottage | | | |
| 激闘編ルール | Grand Battle Rules | | | |
| 巻 | Volume | | | |
| アニキ | Bro / Big Bro | | Yaiba to Tsurugi: `Bro`; Kengo: `Kengo` | Aniki |

Sex of recurring characters (for pronouns). Women and girls: Futaba, Mom, Yurie, Karin, Nanase, Cattleya, Minamo, Mari, Sachiko, Sarue, Iku. Men and boys: the hero, Genta, Taihei, Kusama, Jiro, Mamoru, Takuma, Kengo, Tsurugi, Yaiba, Shinichi, Fukashi, Toraji, Licht, Jake, Caesar, Robokichi, Hayao, Goro, Lambda, Rokudo, Borongi, Kotengu, Roga, Shinonome, Gosetsu, Subaru, Homura, Hiroshi, Yoshio. If the script contradicts this list, follow the script and report it.

## Robo Model Families
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| シャイニングファイター | Shining Fighter | | Ray Mk II, Shade, Ray, Sol, Dim, Planetta | |
| エアリアルビューティ | Aerial Beauty | | Comet, Flare, Stella, Corona | |
| ワイルドソルジャー | Wild Soldier | | Wilson, Zeed, Carlyle, Schmidt, Zora | |
| メタルグラップラー | Metal Grappler | | Polar Bear, Tiger Roar, Metal Bear, Bullhorn, Crazy Baboon | |
| ストライクバニッシャー | Strike Vanisher | | Lance, Axe, Javelin, Spear, Cutlass | |
| セクシースタンナー | Sexy Stunner | | Annie, Pamela, Jane, Amy, Vanessa | |
| リトルレイダー | Little Raider | | Parrot, Luke, Robin, Dicky, Drake | |
| リトルスプリンター | Little Sprinter | | Permil, Lux, Belle, Pico, Bit | |
| ファニーオールドマン | Funny Old Man | | Oolongsai, Komuso, Dokuganjii, Togensai, Ginpatsuo | |
| ファッティバイス | Fatty Vice | | Halogen, Heptane, Dodecane, Propane, Butyl | |
| トリックフライヤー | Trick Flyer | | Hawkman, Gorion, Dolphy, Wolfen, Tricera-O | |
| バーニングビースト | Burning Beast | | Wild beast model class (`ov10` label) | |
| トリプルヘッド | Triple Head | | Triple-horn class (`Kaiser/Stinger/Oracle/Keen/Joker Head`? Wait: verify model in-game) | |
| ヒヨコリーダー | Chick Leader | | `#YChick Robo` family | |

## Story Arenas (`ov11_arenas`, max 160 px)
| JP | EN | max | notes | Avoid |
|---|---|---|---|---|
| ゲンタのバトルフォート | Genta's Battle Fort | 160px | Synced ov4/ov10/ov11 | |
| シンイチのコテージ | Shinichi's Cottage | 160px | Synced | |
| タイヘイのコテージ | Taihei's Cottage | 160px | Synced | |
| 決戦！　バトルスクウェア | Battle Square Showdown | 160px | Synced | |
| カリンのコテージ | Karin's Cottage | 160px | Synced | |
| リヒトのちょうせん | Licht's Challenge | 160px | Synced | |
| ジェイクのバトルフォート | Jake's Battle Fort | 160px | Synced | |
| 研究所をねらうカゲ | Shadow Over the Lab | 160px | Synced | |
| フカシハウス | Fukashi House | 160px | Synced | |
| ツルギとヤイバのバトルフォート | Tsurugi & Yaiba's Fort | 160px | Fits 160px | |
| トラジの修行場 | Toraji's Training Ground | 160px | Synced | |
| ナナセの修行場 | Nanase's Training Ground | 160px | Synced | |
| おサルのやかた | Mansion of Monkeys | 160px | Synced | |
| タクマ塾ふたたび | Takuma Academy Returns | 160px | Synced | |
| ジロウのバトルフォート | Jiro's Battle Fort | 160px | Synced | |
| ロボキチのコテージ | Robokichi's Cottage | 160px | Synced | |
| マリンパーク・フェスティバル | Marine Park Festival | 160px | Synced | |
| ユリエのバトルフォート | Yurie's Battle Fort | 160px | Synced | |
| カトレアの園遊会 | Cattleya's Garden Party | 160px | Synced | |
| ロボ博士の課題パート１ | Robo Doctor's Trial Pt. 1 | 160px | Note official U20 title | |
| グレート・ロボカップ予選 | Great Robo Cup Qualifiers | 160px | Fits 160px | |
| ロボ博士の課題パート２ | Robo Doctor's Trial Pt. 2 | 160px | Note official U22 title | |
| ケンゴのバトルフォート | Kengo's Battle Fort | 160px | Synced | |
| ドッペルゲンガー | Doppelganger | 160px | Synced | |
| グレート・ロボカップ本選 | Great Robo Cup Finals | 160px | Fits 160px | |
| フタバの時計塔 | Futaba's Clock Tower | 160px | Synced | |
| マモルの修行どうくつ | Mamoru's Training Cave | 160px | Synced | |
| はいビルにひそむ悪 | Ruined Building Evil | 160px | Synced | |
| スバルのバトルフォート | Subaru's Battle Fort | 160px | Synced | |
| ドレッドのやかた | Dread Mansion | 160px | Synced | |
| ボロンジの老人力 | Borongi's Elder Might | 160px | Synced | |
| ゴライアスのやかた | Goliath Mansion | 160px | Synced | |
| ブロンズ・タワー | Bronze Tower | 160px | Synced | |
| シルバー・タワー | Silver Tower | 160px | Synced | |
| ゴールド・タワー | Gold Tower | 160px | Synced | |

## Parts (`parts.json` - 231 items, max 112 px / 31 B)
### Robos (66)
| JP | EN |
|---|---|
| レイⅡ | Ray Mk II |
| シェイド | Shade |
| レイ | Ray |
| ソル | Sol |
| ディム | Dim |
| プラネッタ | Planetta |
| コメット | Comet |
| フレア | Flare |
| ステラ | Stella |
| コロナ | Corona |
| ウィルソン | Wilson |
| ジード | Zeed |
| カーライル | Carlyle |
| シュミット | Schmidt |
| ゾラ | Zora |
| ポーラベアー | Polar Bear |
| タイガーロア | Tiger Roar |
| メタルベアー | Metal Bear |
| ブルホーン | Bullhorn |
| クレイジーバブーン | Crazy Baboon |
| カイザーヘッド | Kaiser Head |
| スティンガーヘッド | Stinger Head |
| オラクルヘッド | Oracle Head |
| キーンヘッド | Keen Head |
| ジョーカーヘッド | Joker Head |
| アニー | Annie |
| パメラ | Pamela |
| ジェーン | Jane |
| エイミー | Amy |
| バネッサ | Vanessa |
| パロット | Parrot |
| ルーク | Luke |
| ロビン | Robin |
| ディッキー | Dicky |
| ドレイク | Drake |
| パーミル | Permil |
| ルクス | Lux |
| ベル | Belle |
| ピコ | Pico |
| ビット | Bit |
| 武龍斎 | Oolongsai |
| 虚無僧 | Komuso |
| 独眼爺 | Dokuganjii |
| 頭源斎 | Togensai |
| 銀髪翁 | Ginpatsuo |
| ハロゲン | Halogen |
| ヘプタン | Heptane |
| ドデカン | Dodecane |
| プロパン | Propane |
| ブチル | Butyl |
| ランス | Lance |
| アクス | Axe |
| ジャベリン | Javelin |
| スピア | Spear |
| カトラス | Cutlass |
| ホークマン | Hawkman |
| ゴリオン | Gorion |
| ドルフィー | Dolphy |
| ウルフェン | Wolfen |
| トリケラオー | Tricera-O |
| #Yヒヨコロボ | #YChick Robo |
| #Iベイオネット | #IBayonet |
| #Iメイジェル | #IMajell |
| #IレイⅡダーク | #IRay Mk II Dark |
| #Iジェイムスン | #IJameson |
| デク | Decoy |

### Guns (47)
| JP | EN |
|---|---|
| ベーシックガン | Basic Gun |
| ３ウェイガン | 3-Way Gun |
| ガトリングガン | Gatling Gun |
| バーティカルガン | Vertical Gun |
| スナイパーガン | Sniper Gun |
| スタンガン | Stun Gun |
| ホーネットガン | Hornet Gun |
| フレイムガン | Flame Gun |
| ドラゴンガン | Dragon Gun |
| スプラッシュガン | Splash Gun |
| レフトアークガン | Left Arc Gun |
| ライトアークガン | Right Arc Gun |
| ショットガン | Shotgun |
| レイフォールガン | Rayfall Gun |
| バブルガン | Bubble Gun |
| イーグルガン | Eagle Gun |
| Ｖレーザーガン | V-Laser Gun |
| マグナムガン | Magnum Gun |
| ニードルガン | Needle Gun |
| スターレイヤーガン | Starlayer Gun |
| グライダーガン | Glider Gun |
| マルチプルガン | Multiple Gun |
| トラップガン | Trap Gun |
| ドリルガン | Drill Gun |
| ジャイアントガン | Giant Gun |
| キャッチガン | Catch Gun |
| ナックルガン | Knuckle Gun |
| アクセルガン | Accel Gun |
| ブレードガン | Blade Gun |
| スターダストガン | Stardust Gun |
| ファングガン | Fang Gun |
| グラビティガン | Gravity Gun |
| フェニックスガン | Phoenix Gun |
| #Yヒヨコガン | #YChick Gun |
| #Iゴウセツガン | #IGosetsu Gun |
| #Iミナモガン | #IMinamo Gun |
| #Iホムラガン | #IHomura Gun |
| #Iスバルガン | #ISubaru Gun |
| #Iシノノメガン | #IShinonome Gun |
| #Iコテングガン | #IKotengu Gun |
| #Iボロンジガン | #IBorongi Gun |
| #Iロウガガン | #IRoga Gun |
| #Iツインズガン | #ITwins Gun |
| #Iナナセガン | #INanase Gun |
| #Iナイトメアガン | #INightmare Gun |
| #Iロクドウガン | #IRokudo Gun |
| #Iデクガン | #IDecoy Gun |

### Bombs (45)
| JP | EN |
|---|---|
| スタンダードボム | Standard Bomb |
| スタンダードボム#F | Standard Bomb#F |
| スタンダードボム#S | Standard Bomb#S |
| ウェーブボム | Wave Bomb |
| ストレートボム#G | Straight Bomb#G |
| ストレートボム#S | Straight Bomb#S |
| ストレートボム#U | Straight Bomb#U |
| ライトシュートボム#H | Right Shoot#H |
| レフトシュートボム#H | Left Shoot#H |
| ライトウェーブボム | Right Wave Bomb |
| レフトウェーブボム | Left Wave Bomb |
| アイドリングボム#D | Idling Bomb#D |
| アイドリングボム#P | Idling Bomb#P |
| フリーズボム | Freeze Bomb |
| トマホークボム#B | Tomahawk#B |
| トマホークボム#G | Tomahawk#G |
| ジェミニボム#B | Gemini Bomb#B |
| ジェミニボム#P | Gemini Bomb#P |
| サブマリンボム#D | Submarine Bomb#D |
| サブマリンボム#P | Submarine Bomb#P |
| クレセントボム#P | Crescent Bomb#P |
| クレセントボム#C | Crescent Bomb#C |
| ディレイボム | Delay Bomb |
| ディレイボム#C | Delay Bomb#C |
| アクロバットボム | Acrobat Bomb |
| デルタボム | Delta Bomb |
| ウォールボム | Wall Bomb |
| スマッシュボム | Smash Bomb |
| ダブルマインボム | Double Mine Bomb |
| ジオトラップボム | Geo Trap Bomb |
| ジャイアントボム | Giant Bomb |
| #Yヒヨコボム | #YChick Bomb |
| #Iゴウセツボム | #IGosetsu Bomb |
| #Iミナモボム | #IMinamo Bomb |
| #Iホムラボム | #IHomura Bomb |
| #Iスバルボム | #ISubaru Bomb |
| #Iシノノメボム | #IShinonome |
| #Iコテングボム | #IKotengu Bomb |
| #Iボロンジボム | #IBorongi Bomb |
| #Iロウガボム | #IRoga Bomb |
| #Iツインズボム | #ITwins Bomb |
| #Iナナセボム | #INanase Bomb |
| #Iジェノサイドボム | #IGenocide Bomb |
| #Iロクドウボム | #IRokudo Bomb |
| #Iデクボム | #IDecoy Bomb |

### Pods (49)
| JP | EN |
|---|---|
| スタンダードポッド | Standard Pod |
| シーカーポッド#F | Seeker Pod#F |
| シーカーポッド#G | Seeker Pod#G |
| スピードポッド#D | Speed Pod#D |
| スピードポッド#P | Speed Pod#P |
| コックローチポッド#G | Cockroach Pod#G |
| コックローチポッド#H | Cockroach Pod#H |
| ドルフィンポッド | Dolphin Pod |
| ドルフィンポッド#G | Dolphin Pod#G |
| スパイダーポッド | Spider Pod |
| スパイダーポッド#G | Spider Pod#G |
| スカイフリーズポッド | Sky Freeze Pod |
| グランドフリーズポッド | Ground Freeze |
| フェイントポッド#F | Feint Pod#F |
| フェイントポッド#G | Feint Pod#G |
| フロートポッド#F | Float Pod#F |
| ジャンピングポッド#B | Jumping Pod#B |
| ジャンピングポッド#G | Jumping Pod#G |
| ダイビングポッド | Diving Pod |
| ウェーブポッド | Wave Pod |
| サテライトポッド | Satellite Pod |
| サテライトポッド#H | Satellite Pod#H |
| ヤジューポッド#F | Beast Pod#F |
| トリプルポッド#H | Triple Pod#H |
| ウォールポッド | Wall Pod |
| リフレクションポッド | Reflection Pod |
| リアシュートポッド#C | Rear Shoot#C |
| リアシュートポッド#U | Rear Shoot#U |
| サイドウェイポッド#F | Sideway Pod#F |
| サイドウェイポッド#G | Sideway Pod#G |
| アンブレラポッド | Umbrella Pod |
| スローイングポッド#D | Throwing Pod#D |
| スローイングポッド#P | Throwing Pod#P |
| ダブルウェーブポッド | Double Wave Pod |
| ジャイアントポッド | Giant Pod |
| #Yヒヨコポッド | #YChick Pod |
| #Iゴウセツポッド | #IGosetsu Pod |
| #Iミナモポッド | #IMinamo Pod |
| #Iホムラポッド | #IHomura Pod |
| #Iスバルポッド | #ISubaru Pod |
| #Iシノノメポッド | #IShinonome Pod |
| #Iコテングポッド | #IKotengu Pod |
| #Iボロンジポッド | #IBorongi Pod |
| #Iロウガポッド | #IRoga Pod |
| #Iツインズポッド | #ITwins Pod |
| #Iナナセポッド | #INanase Pod |
| #Iケルベロスポッド | #ICerberus Pod |
| #Iロクドウポッド | #IRokudo Pod |
| #Iデクポッド | #IDecoy Pod |

### Legs (24)
| JP | EN |
|---|---|
| スタンダードレッグ | Standard Legs |
| ハイジャンプレッグ | High Jump Legs |
| グランダーレッグ | Grounder Legs |
| フォーミュラーレッグ | Formula Legs |
| スタビライザーレッグ | Stabilizer Legs |
| ショートバーニアレッグ | Short Vernier |
| ロングバーニアレッグ | Long Vernier |
| クイックジャンプレッグ | Quick Jump Legs |
| フェザーレッグ | Feather Legs |
| ワイドジャンプレッグ | Wide Jump Legs |
| #Yヒヨコレッグ | #YChick Legs |
| #Iゴウセツレッグ | #IGosetsu Legs |
| #Iスバルレッグ | #ISubaru Legs |
| #Iホムラレッグ | #IHomura Legs |
| #Iミナモレッグ | #IMinamo Legs |
| #Iシノノメレッグ | #IShinonome Legs |
| #Iコテングレッグ | #IKotengu Legs |
| #Iボロンジレッグ | #IBorongi Legs |
| #Iロウガレッグ | #IRoga Legs |
| #Iツインズレッグ | #ITwins Legs |
| #Iナナセレッグ | #INanase Legs |
| #Iファントムレッグ | #IPhantom Legs |
| #Iロクドウレッグ | #IRokudo Legs |
| #Iデクレッグ | #IDecoy Legs |

## Stages (`stages.json` - 52 items, max 120 px / 31 B)
| JP | EN |
|---|---|
| ベーシックステージＶ２ | Basic Stage V2 |
| クレバスコート | Crevasse Court |
| カプセルデッキＡ | Capsule Deck A |
| カプセルデッキＢ | Capsule Deck B |
| カプセルジェイルＡ | Capsule Jail A |
| カプセルジェイルＢ | Capsule Jail B |
| フローズンフィールド | Frozen Field |
| マグマインフェルノ | Magma Inferno |
| ゴライアスベーシック | Goliath Basic |
| ゴライアスグレート | Goliath Great |
| 岩山ステージ | Rocky Mountain |
| 男子トイレ | Boys' Restroom |
| プラクティスステージ | Practice Stage |
| サドンデスステージ | Sudden Death |
| ギガンティックステージ | Gigantic Stage |
| プレーンステージ | Plain Stage |
| ベーシックステージ | Basic Stage |
| アスレチックパーク | Athletic Park |
| 土管広場 | Pipe Plaza |
| タートルアイランド | Turtle Island |
| アイスバーン | Ice Burn |
| ブルーオーシャン | Blue Ocean |
| マウンテンストリーム | Mountain Stream |
| シルバーランド | Silver Land |
| マグマカタストロフィ | Magma Cataclysm |
| プレアデスインパクト | Pleiades Impact |
| フューチャーコロシアム | Future Colosseum |
| チェックメイトエッジ | Checkmate Edge |
| スパークリングアリーナ | Sparkling Arena |
| Ｌフォーメーション | L-Formation |
| グレイブヤード | Graveyard |
| マグマホール | Magma Hole |
| 王家の石室 | Royal Chamber |
| 王家の城塞 | Royal Fortress |
| クレイジー飛行艇 | Crazy Airship |
| リトル空母 | Little Carrier |
| 回転寿司 | Sushi Conveyor |
| バースデイケーキ | Birthday Cake |
| 積み木列車 | Block Train |
| パニックキューブ | Panic Cube |
| 機械塔 | Machine Tower |
| ドレッドベーシック | Dread Basic |
| デッドライン | Dead Line |
| ローリングウォール | Rolling Wall |
| 体育倉庫 | Gym Storage |
| メディカルセンター | Medical Center |
| ノジマビル裏 | Nojima Backlot |
| スフィアステーション | Sphere Station |
| ダークスター | Dark Star |
| ローアングルステージＡ | Low-Angle Stage A |
| ローアングルステージＢ | Low-Angle Stage B |
| ローアングルステージＣ | Low-Angle Stage C |

## Decisions from earlier batches
- (Stage 6A seeded all 231 parts, 52 stages, 35 story arenas, 67 opponents, 84 credits; shortened `Tomahawk#B`/`Tomahawk#G`, `Ground Freeze`, `#IShinonome`, `Magma Cataclysm`, and `Nojima Backlot` cleanly without abbreviations to satisfy `112 px` part / `120 px` stage bounds.)
