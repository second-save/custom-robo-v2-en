"""Deterministic Step 4 seeder for parts, stages, battles, credits, core overlays, arenas, and .act stamps."""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT_DIR = ROOT / "text"

PARTS_MAP: dict[str, str] = {
    # Robos (66)
    "レイⅡ": "Ray Mk II", "シェイド": "Shade", "レイ": "Ray", "ソル": "Sol", "ディム": "Dim",
    "プラネッタ": "Planetta", "コメット": "Comet", "フレア": "Flare", "ステラ": "Stella", "コロナ": "Corona",
    "ウィルソン": "Wilson", "ジード": "Zeed", "カーライル": "Carlyle", "シュミット": "Schmidt", "ゾラ": "Zora",
    "ポーラベアー": "Polar Bear", "タイガーロア": "Tiger Roar", "メタルベアー": "Metal Bear",
    "ブルホーン": "Bullhorn", "クレイジーバブーン": "Crazy Baboon",
    "カイザーヘッド": "Kaiser Head", "スティンガーヘッド": "Stinger Head", "オラクルヘッド": "Oracle Head",
    "キーンヘッド": "Keen Head", "ジョーカーヘッド": "Joker Head",
    "アニー": "Annie", "パメラ": "Pamela", "ジェーン": "Jane", "エイミー": "Amy", "バネッサ": "Vanessa",
    "パロット": "Parrot", "ルーク": "Luke", "ロビン": "Robin", "ディッキー": "Dicky", "ドレイク": "Drake",
    "パーミル": "Permil", "ルクス": "Lux", "ベル": "Belle", "ピコ": "Pico", "ビット": "Bit",
    "武龍斎": "Buryusai", "虚無僧": "Komuso", "独眼爺": "Dokuganjii", "頭源斎": "Togensai", "銀髪翁": "Ginpatsuo",
    "ハロゲン": "Halogen", "ヘプタン": "Heptane", "ドデカン": "Dodecane", "プロパン": "Propane", "ブチル": "Butyl",
    "ランス": "Lance", "アクス": "Axe", "ジャベリン": "Javelin", "スピア": "Spear", "カトラス": "Cutlass",
    "ホークマン": "Hawkman", "ゴリオン": "Gorion", "ドルフィー": "Dolphy", "ウルフェン": "Wolfen", "トリケラオー": "Tricera-O",
    "#Yヒヨコロボ": "#YChick Robo", "#Iベイオネット": "#IBayonet", "#Iメイジェル": "#IMajell",
    "#IレイⅡダーク": "#IRay Mk II Dark", "#Iジェイムスン": "#IJameson", "デク": "Decoy",
    # Guns (47)
    "ベーシックガン": "Basic Gun", "３ウェイガン": "3-Way Gun", "ガトリングガン": "Gatling Gun",
    "バーティカルガン": "Vertical Gun", "スナイパーガン": "Sniper Gun", "スタンガン": "Stun Gun",
    "ホーネットガン": "Hornet Gun", "フレイムガン": "Flame Gun", "ドラゴンガン": "Dragon Gun",
    "スプラッシュガン": "Splash Gun", "レフトアークガン": "Left Arc Gun", "ライトアークガン": "Right Arc Gun",
    "ショットガン": "Shotgun", "レイフォールガン": "Rayfall Gun", "バブルガン": "Bubble Gun",
    "イーグルガン": "Eagle Gun", "Ｖレーザーガン": "V-Laser Gun", "マグナムガン": "Magnum Gun",
    "ニードルガン": "Needle Gun", "スターレイヤーガン": "Starlayer Gun", "グライダーガン": "Glider Gun",
    "マルチプルガン": "Multiple Gun", "トラップガン": "Trap Gun", "ドリルガン": "Drill Gun",
    "ジャイアントガン": "Giant Gun", "キャッチガン": "Catch Gun", "ナックルガン": "Knuckle Gun",
    "アクセルガン": "Accel Gun", "ブレードガン": "Blade Gun", "スターダストガン": "Stardust Gun",
    "ファングガン": "Fang Gun", "グラビティガン": "Gravity Gun", "フェニックスガン": "Phoenix Gun",
    "#Yヒヨコガン": "#YChick Gun", "#Iゴウセツガン": "#IGosetsu Gun", "#Iミナモガン": "#IMinamo Gun",
    "#Iホムラガン": "#IHomura Gun", "#Iスバルガン": "#ISubaru Gun", "#Iシノノメガン": "#IShinonome Gun",
    "#Iコテングガン": "#IKotengu Gun", "#Iボロンジガン": "#IBorongi Gun", "#Iロウガガン": "#IRoga Gun",
    "#Iツインズガン": "#ITwins Gun", "#Iナナセガン": "#INanase Gun", "#Iナイトメアガン": "#INightmare Gun",
    "#Iロクドウガン": "#IRokudo Gun", "#Iデクガン": "#IDecoy Gun",
    # Bombs (45)
    "スタンダードボム": "Standard Bomb", "スタンダードボム#F": "Standard Bomb#F", "スタンダードボム#S": "Standard Bomb#S",
    "ウェーブボム": "Wave Bomb", "ストレートボム#G": "Straight Bomb#G", "ストレートボム#S": "Straight Bomb#S",
    "ストレートボム#U": "Straight Bomb#U", "ライトシュートボム#H": "Right Shoot#H", "レフトシュートボム#H": "Left Shoot#H",
    "ライトウェーブボム": "Right Wave Bomb", "レフトウェーブボム": "Left Wave Bomb",
    "アイドリングボム#D": "Idling Bomb#D", "アイドリングボム#P": "Idling Bomb#P", "フリーズボム": "Freeze Bomb",
    "トマホークボム#B": "Tomahawk#B", "トマホークボム#G": "Tomahawk#G",
    "ジェミニボム#B": "Gemini Bomb#B", "ジェミニボム#P": "Gemini Bomb#P",
    "サブマリンボム#D": "Submarine Bomb#D", "サブマリンボム#P": "Submarine Bomb#P",
    "クレセントボム#P": "Crescent Bomb#P", "クレセントボム#C": "Crescent Bomb#C",
    "ディレイボム": "Delay Bomb", "ディレイボム#C": "Delay Bomb#C", "アクロバットボム": "Acrobat Bomb",
    "デルタボム": "Delta Bomb", "ウォールボム": "Wall Bomb", "スマッシュボム": "Smash Bomb",
    "ダブルマインボム": "Double Mine Bomb", "ジオトラップボム": "Geo Trap Bomb", "ジャイアントボム": "Giant Bomb",
    "#Yヒヨコボム": "#YChick Bomb", "#Iゴウセツボム": "#IGosetsu Bomb", "#Iミナモボム": "#IMinamo Bomb",
    "#Iホムラボム": "#IHomura Bomb", "#Iスバルボム": "#ISubaru Bomb", "#Iシノノメボム": "#IShinonome",
    "#Iコテングボム": "#IKotengu Bomb", "#Iボロンジボム": "#IBorongi Bomb", "#Iロウガボム": "#IRoga Bomb",
    "#Iツインズボム": "#ITwins Bomb", "#Iナナセボム": "#INanase Bomb", "#Iジェノサイドボム": "#IGenocide Bomb",
    "#Iロクドウボム": "#IRokudo Bomb", "#Iデクボム": "#IDecoy Bomb",
    # Pods (49)
    "スタンダードポッド": "Standard Pod", "シーカーポッド#F": "Seeker Pod#F", "シーカーポッド#G": "Seeker Pod#G",
    "スピードポッド#D": "Speed Pod#D", "スピードポッド#P": "Speed Pod#P",
    "コックローチポッド#G": "Cockroach Pod#G", "コックローチポッド#H": "Cockroach Pod#H",
    "ドルフィンポッド": "Dolphin Pod", "ドルフィンポッド#G": "Dolphin Pod#G",
    "スパイダーポッド": "Spider Pod", "スパイダーポッド#G": "Spider Pod#G",
    "スカイフリーズポッド": "Sky Freeze Pod", "グランドフリーズポッド": "Ground Freeze",
    "フェイントポッド#F": "Feint Pod#F", "フェイントポッド#G": "Feint Pod#G",
    "フロートポッド#F": "Float Pod#F", "ジャンピングポッド#B": "Jumping Pod#B", "ジャンピングポッド#G": "Jumping Pod#G",
    "ダイビングポッド": "Diving Pod", "ウェーブポッド": "Wave Pod", "サテライトポッド": "Satellite Pod",
    "サテライトポッド#H": "Satellite Pod#H", "ヤジューポッド#F": "Beast Pod#F", "トリプルポッド#H": "Triple Pod#H",
    "ウォールポッド": "Wall Pod", "リフレクションポッド": "Reflection Pod",
    "リアシュートポッド#C": "Rear Shoot#C", "リアシュートポッド#U": "Rear Shoot#U",
    "サイドウェイポッド#F": "Sideway Pod#F", "サイドウェイポッド#G": "Sideway Pod#G",
    "アンブレラポッド": "Umbrella Pod", "スローイングポッド#D": "Throwing Pod#D", "スローイングポッド#P": "Throwing Pod#P",
    "ダブルウェーブポッド": "Double Wave Pod", "ジャイアントポッド": "Giant Pod",
    "#Yヒヨコポッド": "#YChick Pod", "#Iゴウセツポッド": "#IGosetsu Pod", "#Iミナモポッド": "#IMinamo Pod",
    "#Iホムラポッド": "#IHomura Pod", "#Iスバルポッド": "#ISubaru Pod", "#Iシノノメポッド": "#IShinonome Pod",
    "#Iコテングポッド": "#IKotengu Pod", "#Iボロンジポッド": "#IBorongi Pod", "#Iロウガポッド": "#IRoga Pod",
    "#Iツインズポッド": "#ITwins Pod", "#Iナナセポッド": "#INanase Pod", "#Iケルベロスポッド": "#ICerberus Pod",
    "#Iロクドウポッド": "#IRokudo Pod", "#Iデクポッド": "#IDecoy Pod",
    # Legs (24)
    "スタンダードレッグ": "Standard Legs", "ハイジャンプレッグ": "High Jump Legs", "グランダーレッグ": "Grounder Legs",
    "フォーミュラーレッグ": "Formula Legs", "スタビライザーレッグ": "Stabilizer Legs",
    "ショートバーニアレッグ": "Short Vernier", "ロングバーニアレッグ": "Long Vernier",
    "クイックジャンプレッグ": "Quick Jump Legs", "フェザーレッグ": "Feather Legs", "ワイドジャンプレッグ": "Wide Jump Legs",
    "#Yヒヨコレッグ": "#YChick Legs", "#Iゴウセツレッグ": "#IGosetsu Legs", "#Iスバルレッグ": "#ISubaru Legs",
    "#Iホムラレッグ": "#IHomura Legs", "#Iミナモレッグ": "#IMinamo Legs", "#Iシノノメレッグ": "#IShinonome Legs",
    "#Iコテングレッグ": "#IKotengu Legs", "#Iボロンジレッグ": "#IBorongi Legs", "#Iロウガレッグ": "#IRoga Legs",
    "#Iツインズレッグ": "#ITwins Legs", "#Iナナセレッグ": "#INanase Legs", "#Iファントムレッグ": "#IPhantom Legs",
    "#Iロクドウレッグ": "#IRokudo Legs", "#Iデクレッグ": "#IDecoy Legs",
}

STAGES_MAP: dict[str, str] = {
    "ベーシックステージＶ２": "Basic Stage V2", "クレバスコート": "Crevasse Court",
    "カプセルデッキＡ": "Capsule Deck A", "カプセルデッキＢ": "Capsule Deck B",
    "カプセルジェイルＡ": "Capsule Jail A", "カプセルジェイルＢ": "Capsule Jail B",
    "フローズンフィールド": "Frozen Field", "マグマインフェルノ": "Magma Inferno",
    "ゴライアスベーシック": "Goliath Basic", "ゴライアスグレート": "Goliath Great",
    "岩山ステージ": "Rocky Mountain", "男子トイレ": "Boys' Restroom",
    "プラクティスステージ": "Practice Stage", "サドンデスステージ": "Sudden Death",
    "ギガンティックステージ": "Gigantic Stage", "プレーンステージ": "Plain Stage",
    "ベーシックステージ": "Basic Stage", "アスレチックパーク": "Athletic Park",
    "土管広場": "Pipe Plaza", "タートルアイランド": "Turtle Island",
    "アイスバーン": "Ice Burn", "ブルーオーシャン": "Blue Ocean",
    "マウンテンストリーム": "Mountain Stream", "シルバーランド": "Silver Land",
    "マグマカタストロフィ": "Magma Cataclysm", "プレアデスインパクト": "Pleiades Impact",
    "フューチャーコロシアム": "Future Colosseum", "チェックメイトエッジ": "Checkmate Edge",
    "スパークリングアリーナ": "Sparkling Arena", "Ｌフォーメーション": "L-Formation",
    "グレイブヤード": "Graveyard", "マグマホール": "Magma Hole",
    "王家の石室": "Royal Chamber", "王家の城塞": "Royal Fortress",
    "クレイジー飛行艇": "Crazy Airship", "リトル空母": "Little Carrier",
    "回転寿司": "Sushi Conveyor", "バースデイケーキ": "Birthday Cake",
    "積み木列車": "Block Train", "パニックキューブ": "Panic Cube",
    "機械塔": "Machine Tower", "ドレッドベーシック": "Dread Basic",
    "デッドライン": "Dead Line", "ローリングウォール": "Rolling Wall",
    "体育倉庫": "Gym Storage", "メディカルセンター": "Medical Center",
    "ノジマビル裏": "Nojima Backlot", "スフィアステーション": "Sphere Station",
    "ダークスター": "Dark Star",
    "ローアングルステージＡ": "Low-Angle Stage A", "ローアングルステージＢ": "Low-Angle Stage B",
    "ローアングルステージＣ": "Low-Angle Stage C",
}

BATTLES_MAP: dict[str, str] = {
    "$A": "$A", "$B": "$B", "ーーー": "---", "？？？": "???",
    "あやしい大男": "Suspicious Bruiser", "あやしい少女": "Suspicious Girl", "あやしい少年": "Suspicious Boy",
    "あやつられ少女": "Hypnotized Girl", "あやつられ少年": "Hypnotized Boy",
    "じいや": "Old Butler", "やみ戦士": "Dark Commander", "友情コンビ": "Best Friend Duo",
    "少女": "Girl", "少年": "Boy", "スタッフ": "Staff", "チャンピオン": "Champion",
    "タクマ塾少女": "Takuma Girl", "タクマ塾少年": "Takuma Boy",
    "イク": "Iku", "カトレア": "Cattleya", "カリン": "Karin", "クレオパトラ": "Cleopatra",
    "ケンゴ": "Kengo", "ゲンタ": "Genta", "コテング": "Kotengu", "ゴウセツ": "Gosetsu",
    "ゴロー": "Goro", "サチコ": "Sachiko", "サルエ": "Sarue", "サルヅカ": "Saruzuka",
    "サルムラ": "Sarumura", "シノノメ": "Shinonome", "シンイチ": "Shinichi", "シーザー": "Caesar",
    "ジェイク": "Jake", "ジュウゾウ": "Juzo", "ジロウ": "Jiro", "スバル": "Subaru",
    "セイジ": "Seiji", "タイヘイ": "Taihei", "タクマ": "Takuma", "ツルギ": "Tsurugi",
    "ツルギ・ヤイバ": "Tsurugi & Yaiba", "ツルギ＆ヤイバ": "Tsurugi & Yaiba",
    "トラジ": "Toraji", "ナオキ": "Naoki", "ナナセ": "Nanase", "ハヤオ": "Hayao",
    "パンチ": "Punch", "ピータロウ": "Pitaro", "フカシ": "Fukashi", "フタバ": "Futaba",
    "ペペ": "Pepe", "ホムラ": "Homura", "ボロンジ": "Borongi", "マモル": "Mamoru",
    "マリ": "Mari", "ミツル": "Mitsuru", "ミナモ": "Minamo", "ヤイバ": "Yaiba",
    "ユリエ": "Yurie", "リヒト": "Licht", "ロウガ": "Roga", "ロクドウ": "Rokudo",
    "ロディ": "Rody", "ロボキチ": "Robokichi", "ロボ博士": "Robo Doctor",
}

CREDITS_MAP: dict[str, str] = {
    "　": " ",
    "カスタムロボＶ２スタッフ": "Custom Robo V2 Staff",
    "ディレクション　＆　シナリオ": "Direction & Scenario",
    "見城　こうじ": "Koji Kenjo",
    "メインプログラム": "Main Programmer",
    "福永　正明": "Masaaki Fukunaga",
    "プログラム　＆　スクリプトエディット": "Program & Script Edit",
    "守屋　清実": "Kiyomi Moriya",
    "ＣＰＵロボプログラム": "CPU Robo Programmer",
    "加藤　工明": "Komei Kato",
    "デザイン　＆　バトルシステムディレクション": "Design & Battle System Direction",
    "ささき　しげお": "Shigeo Sasaki",
    "水島　祥隆": "Yoshitaka Mizushima",
    "デザイン": "Design",
    "　小森谷　勇一郎　": "Yuichiro Komoriya",
    "サカキバラ　ヨシハル": "Yoshiharu Sakakibara",
    "神戸　純子": "Junko Kanbe",
    "サウンド": "Sound",
    "細江　慎治": "Shinji Hosoe",
    "佐宗　綾子": "Ayako Saso",
    "渡部　恭久": "Yasuhisa Watanabe",
    "安井　洋介": "Yosuke Yasui",
    "マネジメント": "Management",
    "マリーガルマネジメント": "Marigul Management",
    "香山　哲": "Satoshi Kayama",
    "内山　雅志": "Masashi Uchiyama",
    "伊藤　陽子": "Yoko Ito",
    "杉本　敦司": "Atsushi Sugimoto",
    "テクニカルサポート": "Technical Support",
    "小金沢　力": "Tsutomu Koganezawa",
    "西沢　健治": "Kenji Nishizawa",
    "プロモーション": "Promotion",
    "池亀　千佳": "Chika Ikegame",
    "平峰　斉": "Hitoshi Hiramine",
    "ゲームチューニングサポート": "Game Tuning Support",
    "松本　登": "Noboru Matsumoto",
    "浅野　準": "Jun Asano",
    "鶴岡　勇輔": "Yusuke Tsuruoka",
    "煤田　宏敦": "Hironobu Susuda",
    "多田　功一": "Koichi Tada",
    "萩原　正和": "Masakazu Hagiwara",
    "渡辺　厚仁": "Atsuhito Watanabe",
    "渡辺　秀信": "Hidenobu Watanabe",
    "佐藤　博志": "Hiroshi Sato",
    "デバッグ　＆　サポート": "Debug & Support",
    "猿楽庁": "Sarugaku-cho",
    "橋本　徹": "Toru Hashimoto",
    "スペシャルサンクス": "Special Thanks",
    "任天堂スタッフ": "Nintendo Staff",
    "株式会社ＨＡＬ研究所": "HAL Laboratory, Inc.",
    "スーパーマリオクラブ": "Super Mario Club",
    "関川　雅道": "Masamichi Sekikawa",
    "川口　孝司": "Takashi Kawaguchi",
    "川村　久仁美": "Kunimi Kawamura",
    "風間　英樹": "Hideki Kazama",
    "川嶋　潤一": "Junichi Kawashima",
    "中山　明": "Akira Nakayama",
    "スーパーバイズ": "Supervisor",
    "石原　恒和": "Tsunekazu Ishihara",
    "©２０００　ＮＯＩＳＥ（Ｍａｒｉｇｕｌ）": "©2000 NOISE (Marigul)",
}

ARENAS_MAP: dict[str, str] = {
    "おサルのやかた": "Mansion of Monkeys",
    "はいビルにひそむ悪": "Ruined Building Evil",
    "カトレアの園遊会": "Cattleya's Garden Party",
    "カリンのコテージ": "Karin's Cottage",
    "グレート・ロボカップ予選": "Great Robo Cup Qualifiers",
    "グレート・ロボカップ本選": "Great Robo Cup Finals",
    "ケンゴのバトルフォート": "Kengo's Battle Fort",
    "ゲンタのバトルフォート": "Genta's Battle Fort",
    "ゴライアスのやかた": "Goliath Mansion",
    "ゴールド・タワー": "Gold Tower",
    "シルバー・タワー": "Silver Tower",
    "シンイチのコテージ": "Shinichi's Cottage",
    "ジェイクのバトルフォート": "Jake's Battle Fort",
    "ジロウのバトルフォート": "Jiro's Battle Fort",
    "スバルのバトルフォート": "Subaru's Battle Fort",
    "タイヘイのコテージ": "Taihei's Cottage",
    "タクマ塾ふたたび": "Takuma Academy Returns",
    "ツルギとヤイバのバトルフォート": "Tsurugi & Yaiba's Fort",
    "トラジの修行場": "Toraji's Training Ground",
    "ドッペルゲンガー": "Doppelganger",
    "ドレッドのやかた": "Dread Mansion",
    "ナナセの修行場": "Nanase's Training Ground",
    "フカシハウス": "Fukashi House",
    "フタバの時計塔": "Futaba's Clock Tower",
    "ブロンズ・タワー": "Bronze Tower",
    "ボロンジの老人力": "Borongi's Elder Might",
    "マモルの修行どうくつ": "Mamoru's Training Cave",
    "マリンパーク・フェスティバル": "Marine Park Festival",
    "ユリエのバトルフォート": "Yurie's Battle Fort",
    "リヒトのちょうせん": "Licht's Challenge",
    "ロボキチのコテージ": "Robokichi's Cottage",
    "ロボ博士の課題パート１": "Robo Doctor's Trial Pt. 1",
    "ロボ博士の課題パート２": "Robo Doctor's Trial Pt. 2",
    "決戦！　バトルスクウェア": "Battle Square Showdown",
    "研究所をねらうカゲ": "Shadow Over the Lab",
}

OVERLAY_FIXED_MAP: dict[str, str] = {
    "ov00_8006F1E8": "Masaaki",
    "ov00_8006F3D0": "Koji",
    "ov00_80074724": "Erase Shared Data",
    "ov00_80074C38": "Yes",
    "ov00_80074C40": "No",
    "ov00_80074C48": "No",
    "ov00_80074C94": "INFORMATION",
    "ov00_80074CC0": "1",
    "ov00_80074CC4": "0",
    "ov05_80140AD4": "CONTROL",
    "ov06_80167E10": "No comment",
    "ov07_801CF5A0": "Quit Battle?",
    "ov07_801CF5B4": "Player Wins!",
    "ov07_801CF5C8": "Player Loses...",
    "ov07_801CF5DC": "Return to Battle",
    "ov07_801CF5EC": "View Controls",
    "ov07_801CF5FC": "Leave Battle",
    "ov07_801CF60C": "Retire",
    "ov07_801CF61C": "PAUSE",
    "ov07_801CF660": "Return to Battle",
    "ov07_801CF670": "Return to Customize",
    "ov07_801CF688": "Return to Stage Select",
    "ov07_801CF6A0": "Quit Free Battle",
    "ov07_801CF6B8": "View Controls",
    "ov07_801CF6C8": "PAUSE",
}

CHAPTER_STAMP_MAP: dict[str, str] = {
    'ｔｗｏｎｔｗｏ\u3000「２ｏｎ２解説」': 'twontwo "2on2 Info"',
    'ｕ００\u3000「道場全体街」': 'u00 "Hub Town"',
    'ｕ０１\u3000「ゲンタのバトルフォート」': 'u01 "Genta\'s Battle Fort"',
    'ｕ０２\u3000「シンイチのコテージ」': 'u02 "Shinichi\'s Cottage"',
    'ｕ０３\u3000「タイヘイのコテージ」': 'u03 "Taihei\'s Cottage"',
    'ｕ０４\u3000「決戦！\u3000バトルスクウェア」': 'u04 "Battle Square"',
    'ｕ０５\u3000「カリンのコテージ」': 'u05 "Karin\'s Cottage"',
    'ｕ０６\u3000「リヒトのちょうせん」': 'u06 "Licht\'s Challenge"',
    'ｕ０７\u3000「ジェイクのバトルフォート」': 'u07 "Jake\'s Battle Fort"',
    'ｕ０８\u3000「研究所をねらうカゲ」': 'u08 "Shadow Over Lab"',
    'ｕ０９\u3000「フカシハウス」': 'u09 "Fukashi House"',
    'ｕ１０\u3000「ツルギとヤイバのバトルフォート」': 'u10 "Tsurugi&Yaiba Fort"',
    'ｕ１１\u3000「トラジの修行場」': 'u11 "Toraji\'s Dojo"',
    'ｕ１２\u3000「ナナセの修行場」': 'u12 "Nanase\'s Dojo"',
    'ｕ１３\u3000「おサルのやかた」': 'u13 "Monkey Mansion"',
    'ｕ１４\u3000「タクマ塾ふたたび」': 'u14 "Takuma Academy 2"',
    'ｕ１５\u3000「ジロウのバトルフォート」': 'u15 "Jiro\'s Battle Fort"',
    'ｕ１６\u3000「ロボキチのコテージ」': 'u16 "Robokichi Cottage"',
    'ｕ１７\u3000「マリンパーク・フェスティバル」': 'u17 "Marine Park Fest"',
    'ｕ１８\u3000「ユリエのバトルフォート」': 'u18 "Yurie\'s Battle Fort"',
    'ｕ１９\u3000「カトレアの園遊会」': 'u19 "Cattleya Party"',
    'ｕ２０\u3000「ロボ博士の課題パート１」': 'u20 "Doc\'s Trial Pt.1"',
    'ｕ２１\u3000「グレート・ロボカップ予選」': 'u21 "Robo Cup Qualifiers"',
    'ｕ２２\u3000「ロボ博士の課題パート２」': 'u22 "Doc\'s Trial Pt.2"',
    'ｕ２３\u3000「ケンゴのバトルフォート」': 'u23 "Kengo\'s Battle Fort"',
    'ｕ２４\u3000「ドッペルゲンガー」': 'u24 "Doppelganger"',
    'ｕ２５\u3000「グレート・ロボカップ本選」': 'u25 "Robo Cup Finals"',
    'ｕ２６\u3000「フタバの時計塔」': 'u26 "Futaba Clock Tower"',
    'ｕ２７\u3000「マモルの修行どうくつ」': 'u27 "Mamoru\'s Cave"',
    'ｕ２８\u3000「はいビルにひそむ悪」': 'u28 "Ruined Building"',
    'ｕ２９\u3000「スバルのバトルフォート」': 'u29 "Subaru\'s Fort"',
    'ｕ３０\u3000「ドレッドのやかた」': 'u30 "Dread Mansion"',
    'ｕ３１\u3000「ボロンジの老人力」': 'u31 "Borongi\'s Might"',
    'ｕ３２\u3000「ゴライアスのやかた」': 'u32 "Goliath Mansion"',
    'ｕ３３\u3000「ブロンズ・タワー」': 'u33 "Bronze Tower"',
    'ｕ３４\u3000「シルバー・タワー」': 'u34 "Silver Tower"',
    'ｕ３５\u3000「ゴールド・タワー」': 'u35 "Gold Tower"',
    'ｖ０１\u3000「レイＩＩきたる」': 'v01 "Enter Ray Mk II"',
    'ｖ０２\u3000「凸凹コンビあらわる」': 'v02 "Odd Duo Appears"',
    'ｖ０３\u3000「バトルスクウェア」': 'v03 "Battle Square"',
    'ｖ０４\u3000「闇バトル会場あと」': 'v04 "Dark Hall Ruins"',
    'ｖ０５\u3000「おばけロボ事件」': 'v05 "Ghost Robo"',
    'ｖ０６ａ\u3000「サンデー・マッチ」': 'v06a "Sunday Match"',
    'ｖ０６ｂ\u3000「サンデー・マッチ試合編」': 'v06b "Sunday Matches"',
    'ｖ０６ｃ\u3000「サンデー・マッチ表彰式」': 'v06c "Sunday Awards"',
    'ｖ０７\u3000「なぞの少女」': 'v07 "Mystery Girl"',
    'ｖ０８\u3000「すごうでの風来坊」': 'v08 "Wandering Ace"',
    'ｖ０９\u3000「入門試験」': 'v09 "Entrance Exam"',
    'ｖ１０ａ\u3000「タクマ塾２日目」': 'v10a "Takuma Day 2"',
    'ｖ１０ｂ\u3000「タクマ塾２日目．夜」': 'v10b "Takuma Night 2"',
    'ｖ１１ａ\u3000「タクマ塾３日目」': 'v11a "Takuma Day 3"',
    'ｖ１１ｂ\u3000「タクマ塾３日目．夜」': 'v11b "Takuma Night 3"',
    'ｖ１２\u3000「卒業試験」': 'v12 "Graduation Exam"',
    'ｖ１３\u3000「大会へのパスポート」': 'v13 "Cup Passport"',
    'ｖ１４ａ\u3000「マリンパーク大会」': 'v14a "Marine Park Cup"',
    'ｖ１４ｂ\u3000「マリンパーク大会試合編」': 'v14b "Marine Park Bouts"',
    'ｖ１５\u3000「タイヘイをすくえ！」': 'v15 "Save Taihei!"',
    'ｖ１６\u3000「きょうふのさいみんチップ」': 'v16 "Hypno Chip Fear"',
    'ｖ１７ａ\u3000「狂気のうたげＡ」': 'v17a "Mad Banquet A"',
    'ｖ１７ｂ\u3000「狂気のうたげＢ」': 'v17b "Mad Banquet B"',
    'ｖ１８\u3000「ユリエをおって」': 'v18 "After Yurie"',
    'ｖ２０\u3000「わなに落ちる」': 'v20 "Into the Trap"',
    'ｖ２１\u3000「基地Ｂ１」': 'v21 "Base B1"',
    'ｖ２２\u3000「基地Ｂ２」': 'v22 "Base B2"',
    'ｖ２３\u3000「基地Ｂ３」': 'v23 "Base B3"',
    'ｖ２４\u3000「基地闘技場」': 'v24 "Base Arena"',
    'ｖ２５\u3000「決戦！五重の塔」': 'v25 "Pagoda Showdown"',
}


def save_json(path: Path, data: object) -> None:
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    # 1. parts
    p_path = TEXT_DIR / "parts.json"
    parts = json.loads(p_path.read_text(encoding="utf-8"))
    for p in parts:
        p["en"] = PARTS_MAP[p["jp"]]
    save_json(p_path, parts)

    # 2. stages
    s_path = TEXT_DIR / "stages.json"
    stages = json.loads(s_path.read_text(encoding="utf-8"))
    for st in stages:
        st["en"] = STAGES_MAP[st["jp"]]
    save_json(s_path, stages)

    # 3. battles
    b_path = TEXT_DIR / "battles.json"
    battles = json.loads(b_path.read_text(encoding="utf-8"))
    for bt in battles:
        bt["en"] = BATTLES_MAP[bt["jp"]]
    save_json(b_path, battles)

    # 4. credits
    c_path = TEXT_DIR / "credits.json"
    creds = json.loads(c_path.read_text(encoding="utf-8"))
    for c in creds:
        c["en"] = CREDITS_MAP[c["jp"]]
    save_json(c_path, creds)

    # 5. overlays fixed + ov11_arenas sync across ov04/ov10/ov11
    for ov_idx in range(13):
        ov_p = TEXT_DIR / "overlays" / f"ov{ov_idx:02d}.json"
        rows = json.loads(ov_p.read_text(encoding="utf-8"))
        changed = False
        for r in rows:
            if r.get("dev_only"):
                continue
            if r["id"] in OVERLAY_FIXED_MAP:
                r["en"] = OVERLAY_FIXED_MAP[r["id"]]
                changed = True
            elif r.get("sync_group") == "ov11_arenas":
                r["en"] = ARENAS_MAP[r["jp"]]
                changed = True
        if changed:
            save_json(ov_p, rows)

    # 6. .act developer stamps across ch_01..ch_78
    stamp_count = 0
    for bi in range(80):
        ch_p = TEXT_DIR / "story" / f"ch_{bi:02d}.json"
        rows = json.loads(ch_p.read_text(encoding="utf-8"))
        changed = False
        for r in rows:
            if r["kind"] == "dual_key":
                continue
            jp = r["jp"]
            if ".act" in jp or "．ａｃｔ" in jp:
                m = re.match(r"^#t([^#]+)#t(.*)$", jp)
                if m:
                    title_en = CHAPTER_STAMP_MAP[m.group(1)]
                    rest_en = unicodedata.normalize("NFKC", m.group(2))
                    r["en"] = f"#t{title_en}#t{rest_en}"
                    changed = True
                    stamp_count += 1
        if changed:
            save_json(ch_p, rows)

    print(
        f"Seeded {len(parts)} parts, {len(stages)} stages, {len(battles)} battles, "
        f"{len(creds)} credits, {len(OVERLAY_FIXED_MAP)} core overlays, "
        f"35 arenas, and {stamp_count} .act chapter stamps."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
