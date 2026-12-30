#!/bin/bash
# sync_projects_json.sh — 公開案件一覧を毎朝ライブDR2に合わせる（launchd ai.scix.projects-json から実行）
#
# 2026-09-05 新設。代表判断①「公開項目の拡張と再生成の定期化＝そうする」に基づく。
# それまでは手で回す運用で、実際には46日間止まり、売却済みの案件が載り続けていた。
#
# やること: D1から再生成 → 変化が無ければ無音で終わる → 変化があれば main へ commit/push（Vercelが公開）
#   「変化」は案件の出入りだけでなく、既存案件の公開項目（連系の見込み・月数・進み具合・規模など）の変更も含む
#   （2026-09-20 まで ID の集合しか比べておらず、DR2 で連系時期を直しても次に案件が出入りする日まで出なかった）。
#   変化が無い日も静的一覧だけは焼き直す（月が替わると「◯年◯月ごろ」の出し分けが変わるため）。
# やらないこと: 壊れた一覧の公開。D1が引けない・差分が異常に大きいときは触らずに止める。
#
# 手で回すとき:  bash scripts/sync_projects_json.sh
# 変更せず確認:  DRY_RUN=1 bash scripts/sync_projects_json.sh
# 外すだけの速い回: FAST_REMOVE=1 bash scripts/sync_projects_json.sh（launchd ai.scix.projects-json-fast が10分おきに回す）。
#   DR2 で売却済み・非表示・販売中以外にした案件が公開一覧に残っているときだけ公開する（2026-10-31: 公開一覧から速やかに外すため）。
#   外す物が無ければ何もせず黙って終わる（追加・項目の変更・焼き直しは毎朝の回に任せる）。外す回は、その時点の追加・変更も一緒に出る。

set -uo pipefail

REPO="${SCIX_WEB_REPO:-$HOME/projects/scix-web}"
WR="$HOME/.config/scix-cockpit/wr"
TMP="$(mktemp -t projects_new)".json
DRY_RUN="${DRY_RUN:-0}"
FAST_REMOVE="${FAST_REMOVE:-0}"
# 一覧がこの割合より大きく減ったら、事故を疑って公開しない（D1の部分読みなど）
MAX_SHRINK_RATIO="${MAX_SHRINK_RATIO:-0.30}"

# 朝のまとめ（openclaw_daily_bundle ⑦）は記録の最後の行だけを見るので、途中の NG が後の OK に隠れないように数える（2026-12-30）。
NG_N=0; NG_FIRST=""; NG_LAST=0
log() {
  echo "$(date '+%F %T') $*"
  case "$*" in
    "NG "*) NG_N=$((NG_N+1)); NG_LAST=1; [ -n "$NG_FIRST" ] || { NG_FIRST="$*"; NG_FIRST="${NG_FIRST#NG }"; } ;;
    *) NG_LAST=0 ;;
  esac
}
ng_summary() { [ "$NG_N" -gt 0 ] && [ "$NG_LAST" = "0" ] && log "NG この回の途中に失敗が ${NG_N} 件（最初: ${NG_FIRST}）"; return 0; }
fail() { log "NG $*"; exit 1; }

cd "$REPO" || fail "リポジトリが無い: $REPO"
# 朝の回と速い回（FAST_REMOVE）が同じ作業ツリーで重ならないように鍵を取る。取れなければ今回は見送る（次の回が拾う）。
LOCK="${TMPDIR:-/tmp}/scix-projects-sync.lock"
if ! mkdir "$LOCK" 2>/dev/null; then
  if [ -n "$(find "$LOCK" -maxdepth 0 -mmin +30 2>/dev/null)" ]; then rmdir "$LOCK" 2>/dev/null; mkdir "$LOCK" 2>/dev/null || exit 0
  else [ "$FAST_REMOVE" = "1" ] || log "別の同期が走っている。今回は見送る。"; exit 0; fi
fi
release_lock() { rmdir "$LOCK" 2>/dev/null; }
trap 'ng_summary; release_lock' EXIT
[ -x "$WR" ] || fail "wrangler ラッパーが無い: $WR"

# 本体の作業ツリーが main 以外の枝のままだと、下の月報・市場ノートの頁の焼きを黙って飛ばす（2026-12-06 07:51 に合併済みの枝へ
# 切り替わったまま、08:10・09:10 の回が /research/flash を焼かなかった＝中島「毎日同じことしか書いてない」）。
# 手元に変更が無く、その枝が変えたファイルが今の origin/main と同じ（＝マージ済み・squash でも）なら main に戻して続ける。
# そうでなければ NG を残し、行動ログにも1行書く（黙って止めない＝共通ルール O17-48）。
CUR_BRANCH="$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo '?')"
if [ "$DRY_RUN" != "1" ] && [ "$CUR_BRANCH" != "main" ]; then
  git fetch -q origin main 2>/dev/null || true
  BASE="$(git merge-base HEAD origin/main 2>/dev/null || true)"
  CHANGED="$( [ -n "$BASE" ] && git diff --name-only "$BASE" HEAD 2>/dev/null || true)"
  if [ -n "$BASE" ] && git diff --quiet && git diff --cached --quiet \
     && { [ -z "$CHANGED" ] || git diff --quiet HEAD origin/main -- $CHANGED; }; then
    git checkout -q main && log "本体の作業ツリーが枝 $CUR_BRANCH のままだった（その枝の中身は main に入り済み）。main に戻した。"
  else
    MSG="会社サイトの本体の作業ツリー（~/projects/scix-web）が枝 $CUR_BRANCH のまま（手元に変更があるか、まだ main に入っていない）。main に戻るまで、月報と市場ノートの頁を焼かない。"
    log "NG $MSG"
    "$HOME/.openclaw/bin/python3" "$HOME/.openclaw/workspace/bin/action_log.py" append --job projects-json --text "$MSG" >/dev/null 2>&1 || true
  fi
fi

# 手元の main を本番（origin/main）に合わせてから始める。週次自動更新や PR のマージで origin が先へ進んでいると、
# 手元で commit しても push が non-fast-forward で弾かれる。未 push の commit が手元に残っている場合は載せ直す。
# どうしても合わせられないときは黙って進めない: 比較相手が古い手元の projects.json になり、
# 「OK 変化なし」と記録しながら本番が古いまま、という静かな陳腐化になる。
if [ "$DRY_RUN" != "1" ] && [ "$(git rev-parse --abbrev-ref HEAD)" = "main" ]; then
  if git fetch -q origin 2>/dev/null; then
    if [ "$(git rev-list --count main..origin/main)" != "0" ] || [ "$(git rev-list --count origin/main..main)" != "0" ]; then
      git -c user.name="Shinya Nakashima" -c user.email="nakashima.shinya@me.com" pull -q --rebase --autostash origin main \
        || { git rebase --abort >/dev/null 2>&1; fail "手元の main を origin/main に合わせられない（分岐している）。git status を見て手で直す。"; }
      # autostash の復元が衝突しても pull は 0 を返す。未マージのファイルが残っていたら進めない
      [ -z "$(git ls-files -u)" ] || fail "手元の未コミット変更を戻すときに衝突した（変更は git stash に残っている）。git status を見て手で直す。"
      log "手元の main を origin/main に合わせた"
      # 前回 push できずに手元へ残った同期 commit があれば、ここで出す（出せなければ止まる＝黙って本番が古いままにしない）
      if [ "$(git rev-list --count origin/main..main)" != "0" ]; then
        git push -q origin main || fail "手元に残っていた未 push の commit を出せない"
        log "手元に残っていた未 push の commit を出した"
      fi
      # pull でこのスクリプト自身が新しくなったら、古い判定のまま進めずに読み直す（1回だけ）
      if [ -z "${SCIX_SYNC_REEXEC:-}" ] && ! git diff --quiet "ORIG_HEAD" HEAD -- scripts/sync_projects_json.sh 2>/dev/null; then
        log "同期スクリプトが更新された。読み直す。"
        rm -f "$TMP"; ng_summary; release_lock; SCIX_SYNC_REEXEC=1 FAST_REMOVE="$FAST_REMOVE" exec bash "$REPO/scripts/sync_projects_json.sh"   # 鍵は読み直す前に外す
      fi
    fi
  else
    log "git fetch に失敗（続行。push で弾かれたら下で止まる）"
  fi
fi

# 月報（Drive の _作成物/<YYYYMM>_月報/）を /research に焼く。月報が出た月にだけ差分が出る（2026-11-01）。
# 公開してはいけない語が月報にあれば build_reports.py が何も書かずに止まる（rc 2）。止まっても案件の同期は続ける。
if [ "$DRY_RUN" != "1" ] && [ "$FAST_REMOVE" != "1" ] && [ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] \
   && git diff --quiet -- sitemap.xml research en/research && git diff --cached --quiet && [ -z "$(git ls-files -o --exclude-standard research en/research)" ]; then
  # 月報の置き場（マイドライブ）は 2026-12-24 から外付けの SSD。/usr/bin/python3 には launchd から SSD を読む許可が無く、号が1本も見えなかった（rc 3）＝入口の Python で焼く。
  "$HOME/.openclaw/bin/python3" scripts/build_reports.py; RC=$?
  if [ "$RC" = "2" ]; then
    log "NG 月報に公開してはいけない語がある。/research は更新しない（月報を直すまで毎朝ここで止まる）"
  elif [ "$RC" = "0" ] && { ! git diff --quiet -- sitemap.xml research en/research || [ -n "$(git ls-files -o --exclude-standard research en/research)" ]; }; then
    git add research en/research sitemap.xml \
      && git -c user.name="Shinya Nakashima" -c user.email="nakashima.shinya@me.com" \
           commit -q -m "chore(report): 月報を /research に反映（scripts/build_reports.py による自動発行）" \
      && git push -q origin main && log "OK 月報を /research に公開した" \
      || log "NG 月報の commit/push に失敗（commit が手元に残っていれば次回の冒頭で出し直す）"
  elif [ "$RC" = "3" ]; then
    # 号が1本も見えない＝置き場（外付けの Drive）を読めていない。黙って前の版のままにしない（2026-12-25: 前の日の引っ越しの後、朝の3回とも素通りした）
    MSG="会社サイトの同期が、市場ノートの月号（Drive の _作成物/<YYYYMM>_月報/）を1本も読めない。/research の月号とエリアの頁は前の版のまま。"
    log "NG $MSG"
    "$HOME/.openclaw/bin/python3" "$HOME/.openclaw/workspace/bin/action_log.py" append --job projects-json --text "$MSG" >/dev/null 2>&1 || true
  elif [ "$RC" != "0" ]; then
    # 例外で落ちた時（rc 1 など）も黙らない（2026-12-01: 号の一覧の変数の衝突で落ちたのに、記録に1行も残らなかった）
    log "NG 月報を焼けなかった（build_reports.py rc=${RC}・/tmp/ai.scix.projects-json.err を見る）。/research は前の版のまま"
  fi
fi

# 市場ノートの速報（/research/flash・毎日更新・2026-11-23 中島「毎日最新データを落として速報」）。数字は作業域の bin/market_flash.py が
# 同じ朝に公表データを取り直して state/market_flash/latest.json に書く（旗 state/market_flash_daily_enabled の後ろ）。ここは焼いて出すだけ。
# 同じ回に、他のサイトに貼る図の頁（/embed/flash/・/en/embed/flash/）と貼り方の頁（/research/embed）も焼き直して出す（2026-12-04）。
# 入力が無い・前の版より古い・公開してはいけない語がある＝build_flash.py が何も書かずに rc 2（頁は前の日の版のまま＝日付も前のまま）。止まっても案件の同期は続ける。
if [ "$DRY_RUN" != "1" ] && [ "$FAST_REMOVE" != "1" ] && [ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] \
   && git diff --quiet -- sitemap.xml research/flash en/research/flash research/embed.html en/research/embed.html embed en/embed && git diff --cached --quiet \
   && [ -z "$(git ls-files -o --exclude-standard research/flash en/research/flash research/embed.html en/research/embed.html embed en/embed)" ]; then
  # 焼くのは入口の Python（~/.openclaw/bin/python3）。「1日と今月の動き」の段は外付けの SSD の市場データの棚を読み、Mac に元からある
  # /usr/bin/python3 には launchd から SSD を読む許可が無い（2026-12-25 15:15 に authorization denied で段が丸ごと抜けた）。latest.json を作るのも同じ Python。
  BF_OUT="$("$HOME/.openclaw/bin/python3" scripts/build_flash.py)"; RC=$?; printf '%s\n' "$BF_OUT"
  case "$BF_OUT" in *"NG 埋め込み"*)   # 他のサイトに貼る図の頁は、焼けなくても rc 0 で返る（頁は前の版のまま）＝黙らない
    MSG="他のサイトに貼る図の頁（/embed/flash/）を焼き直せず、前の版のまま: $(printf '%s\n' "$BF_OUT" | grep -m1 'NG 埋め込み' | cut -c1-300)"
    log "NG $MSG"; "$HOME/.openclaw/bin/python3" "$HOME/.openclaw/workspace/bin/action_log.py" append --job projects-json --text "$MSG" >/dev/null 2>&1 || true;;
  esac
  # 段が抜けた頁は、焼けていても黙らない（共通ルール O17-48）
  for F in research/flash/index.html en/research/flash/index.html; do
    if [ "$RC" = "0" ] && ! grep -q 'id="fl-mid"' "$F"; then
      MSG="市場ノートの頁（${F}）に「1日と今月の動きを、図で見る」の段が無いまま焼けた（市場データの棚を読めない／古い。/tmp/ai.scix.projects-json.out の「注:」を見る）。"
      log "NG $MSG"
      "$HOME/.openclaw/bin/python3" "$HOME/.openclaw/workspace/bin/action_log.py" append --job projects-json --text "$MSG" >/dev/null 2>&1 || true
    fi
  done
  if [ "$RC" != "0" ]; then
    log "NG 速報を焼けなかった（rc=${RC}）。/research/flash は前の版のまま"
  elif ! git diff --quiet -- sitemap.xml research/flash en/research/flash research/embed.html en/research/embed.html embed en/embed || [ -n "$(git ls-files -o --exclude-standard research/flash en/research/flash research/embed.html en/research/embed.html embed en/embed)" ]; then
    git add research/flash en/research/flash research/embed.html en/research/embed.html embed en/embed sitemap.xml \
      && git -c user.name="Shinya Nakashima" -c user.email="nakashima.shinya@me.com" \
           commit -q -m "chore(report): 市場ノートの速報を更新（scripts/build_flash.py による自動発行）" \
      && git push -q origin main && log "OK 速報を /research/flash に公開した" \
      || log "NG 速報の commit/push に失敗（commit が手元に残っていれば次回の冒頭で出し直す）"
  fi
fi

# 管区ごとの、蓄電所の日ごとの売上と、その日の天気・太陽光（/research/bess-day/・COLUMN 56-2 の図3 と /research/flash の地図の「1日」が読む）。
# 2026-12-17 中島「先月いくら売り上げたかだけじゃなく、昨日の売上を出して」「全部の日にちを出す。…その日の天気・気温・太陽光の発電量・曜日とかだす。
# これって先月じゃなくて昨日まで出せるよね毎日。」。数は作業域の launchd ai.scix.market-day（bin/market_day_context.py・market_day_earnings.py）が
# 毎朝と昼すぎに state/market_day/ に昨日の分まで作る。ここは JSON に書き出して出すだけ（月の売上の数と合わない月があれば書き出しが止まる＝前の版のまま）。
BD_TOOL="$HOME/.openclaw/workspace/bin/market_day_export.py"
if [ "$DRY_RUN" != "1" ] && [ "$FAST_REMOVE" != "1" ] && [ -f "$BD_TOOL" ] && [ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] \
   && git diff --quiet -- research/bess-day && git diff --cached --quiet && [ -z "$(git ls-files -o --exclude-standard research/bess-day)" ]; then
  BD_OUT="$("$HOME/.openclaw/bin/python3" "$BD_TOOL" --out research/bess-day 2>&1)"; RC=$?
  printf '%s\n' "$BD_OUT" >>/tmp/ai.scix.projects-json.out
  # 売上の道具の「1日」の画面の数（research/bess-day/sim/・同じ道具が書く）だけが出せなかった時は、日ごとの売上は出して、こちらは前の版のまま残る
  case "$BD_OUT" in *"NG 1日の道具"*) log "NG 1日の道具の数（/research/bess-day/sim）を出せなかった。前の版のまま: $(printf '%s\n' "$BD_OUT" | grep -m1 'NG 1日の道具' | cut -c1-300)";; esac
  if [ "$RC" != "0" ]; then
    git checkout -q -- research/bess-day 2>/dev/null
    log "NG 日ごとの売上の JSON を書き出せなかった（market_day_export.py rc=${RC}・/tmp/ai.scix.projects-json.out）。/research/bess-day は前の版のまま"
  elif ! git diff --quiet -- research/bess-day || [ -n "$(git ls-files -o --exclude-standard research/bess-day)" ]; then
    git add research/bess-day \
      && git -c user.name="Shinya Nakashima" -c user.email="nakashima.shinya@me.com" \
           commit -q -m "chore(report): 管区ごとの日ごとの売上を更新（market_day_export.py による自動発行）" \
      && git push -q origin main && log "OK 日ごとの売上を /research/bess-day に公開した" \
      || log "NG 日ごとの売上の commit/push に失敗（commit が手元に残っていれば次回の冒頭で出し直す）"
  fi
fi

# 「1日の動き」の頁（/column-bess-earnings-day・日英中）に焼いてある絵を、いちばん新しい日にそろえる（2026-12-30）。前は手で焼いた日が残り、
# 開いた瞬間だけ前の日の額が出て、台本が動くと新しい日に替わっていた。日が替わっていない回は何も書かない。
DY_PATHS="column-bess-earnings-day.html en/column-bess-earnings-day.html zh-column-bess-earnings-day.html sitemap.xml"
if [ "$DRY_RUN" != "1" ] && [ "$FAST_REMOVE" != "1" ] && [ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] && git diff --quiet -- $DY_PATHS research/bess-day && git diff --cached --quiet; then
  "$HOME/.openclaw/bin/python3" scripts/sim_earn.py day >>/tmp/ai.scix.projects-json.out 2>&1; RC=$?
  if [ "$RC" != "0" ]; then
    git checkout -q -- $DY_PATHS 2>/dev/null
    log "NG 「1日の動き」の頁を焼き直せなかった（sim_earn.py day rc=${RC}・/tmp/ai.scix.projects-json.out）。頁は前の版のまま"
  elif ! git diff --quiet -- $DY_PATHS; then
    git add $DY_PATHS \
      && git -c user.name="Shinya Nakashima" -c user.email="nakashima.shinya@me.com" \
           commit -q -m "chore(report): 「1日の動き」の頁の絵をいちばん新しい日に（sim_earn.py day による自動発行）" \
      && git push -q origin main && log "OK 「1日の動き」の頁をいちばん新しい日で出した" \
      || log "NG 「1日の動き」の頁の commit/push に失敗（commit が手元に残っていれば次回の冒頭で出し直す）"
  fi
fi

# 管区ごとの、蓄電所の毎月の売上（「売上ラボ」の道具の元 research/earnings/data.json・2026-12-13 中島「各管区で毎月の平均的な売上を確認・比較できるところを作って」）。
# 頁 /research/earnings は 2026-12-27 に /column-bess-earnings へ送った（頁は無い）。ここで出すのは data.json の1つだけ。
# 作業域の area_benchmark.py が毎朝 08:20 に前の月の控え（state/area_benchmark/<月>.json）を作る。ここでは、控えがあって頁の data.json に
# まだ無い月だけを area_earnings_combos.py で作って足し（道具の控えと一致しない月は足さない＝rc 1）、検査を通して出す。
# 旗 state/area_earnings_publish_enabled がある時だけ動く（旗を置くのは親・中島さんの決め）。止まっても案件の同期は続ける。
ER_FLAG="$HOME/.openclaw/workspace/state/area_earnings_publish_enabled"
ER_TOOL="$HOME/.openclaw/workspace/bin/area_earnings_combos.py"
ER_PATHS="research/earnings/data.json"
if [ "$DRY_RUN" != "1" ] && [ "$FAST_REMOVE" != "1" ] && [ -f "$ER_FLAG" ] && [ -f "$ER_TOOL" ] && [ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] \
   && git diff --quiet -- $ER_PATHS && git diff --cached --quiet && [ -z "$(git ls-files -o --exclude-standard research/earnings)" ]; then
  "$HOME/.openclaw/bin/python3" "$ER_TOOL" --missing --out research/earnings/data.json >>/tmp/ai.scix.projects-json.out 2>&1; RC=$?
  if [ "$RC" != "0" ]; then
    git checkout -q -- research/earnings/data.json 2>/dev/null
    log "NG 管区ごとの毎月の売上の新しい月を作れなかった（area_earnings_combos.py rc=${RC}・/tmp/ai.scix.projects-json.out）。research/earnings/data.json は前の版のまま"
  elif ! git diff --quiet -- research/earnings/data.json; then
    if python3 scripts/build_earnings.py && python3 scripts/selftest_earnings.py; then
      git add $ER_PATHS \
        && git -c user.name="Shinya Nakashima" -c user.email="nakashima.shinya@me.com" \
             commit -q -m "chore(report): 管区ごとの、蓄電所の毎月の売上に新しい月を足す（area_earnings_combos.py による自動発行）" \
        && git push -q origin main && log "OK 管区ごとの毎月の売上に新しい月を足して公開した" \
        || log "NG 管区ごとの毎月の売上の commit/push に失敗（commit が手元に残っていれば次回の冒頭で出し直す）"
    else
      git checkout -q -- $ER_PATHS 2>/dev/null
      log "NG 管区ごとの毎月の売上の新しい月が検査に落ちた。前の版のまま（手で python3 scripts/selftest_earnings.py を見る）"
    fi
  fi
fi

# 生成。D1が引けなければ build 側が非ゼロで止まる（部分的な一覧を書かない）。
# トークン更新の直後に1回だけ失敗することがある（2026-09-05 実測）ので、間を置いて3回まで試す。
GEN_OK=0
for attempt in 1 2 3; do
  # 速い回（10分おき）は、生成の内訳を失敗した時だけ記録に出す（毎回出すと記録が膨らむ）
  if [ "$FAST_REMOVE" = "1" ]; then
    GEN_LOG="$(SCIX_WRANGLER="$WR" python3 scripts/build_projects_json.py --out "$TMP" --prev "$REPO/projects.json" 2>&1)" && { GEN_OK=1; break; }
    printf '%s\n' "$GEN_LOG"
  elif SCIX_WRANGLER="$WR" python3 scripts/build_projects_json.py --out "$TMP" --prev "$REPO/projects.json"; then
    GEN_OK=1; break
  fi
  log "再生成の試行 $attempt が失敗。20秒待って再試行する。"
  sleep 20
done
[ "$GEN_OK" = "1" ] || {
  rm -f "$TMP"; fail "再生成に3回とも失敗した（D1を読めていない）。projects.json は触っていない。"
}

# 差分判定と安全弁
VERDICT="$(python3 - "$REPO/projects.json" "$TMP" "$MAX_SHRINK_RATIO" <<'PY'
import json, sys
cur_path, new_path, max_shrink = sys.argv[1], sys.argv[2], float(sys.argv[3])
def load(p):
    with open(p, encoding="utf-8") as f:
        d = json.load(f)
    return d.get("schema", 1), {x.get("id"): x for x in d.get("projects", [])}
(cs, cur), (ns, new) = load(cur_path), load(new_path)
added, removed = sorted(set(new) - set(cur)), sorted(set(cur) - set(new))
# 既存案件の公開項目の変更。掲載日・更新日そのものの違いは数えない（中身が変われば生成側が更新日を動かす）
SKIP = {"firstSeen", "updatedAt"}
changed = []
for i in sorted(set(cur) & set(new)):
    keys = sorted(k for k in (set(cur[i]) | set(new[i])) - SKIP if cur[i].get(k) != new[i].get(k))
    if keys:
        changed.append(f"{i}({'/'.join(keys)})")
if not added and not removed and not changed and cs == ns:
    print("SAME")
elif cur and (len(cur) - len(new)) / len(cur) > max_shrink:
    print(f"SHRINK\t{len(cur)}\t{len(new)}\t{','.join(removed)}")
else:
    delta = f"+{len(added)}/-{len(removed)}" + (f"・項目変更{len(changed)}件" if changed else "")
    # 移行の回は全件が変わる。commit 文が長くなりすぎないよう 30 件で切る
    ch = ",".join(changed[:30]) + (f" ほか{len(changed)-30}件" if len(changed) > 30 else "")
    print(f"DIFF\t{len(cur)}\t{len(new)}\t{delta}\t{','.join(added)}\t{','.join(removed)}\t{ch}")
PY
)" || { rm -f "$TMP"; fail "差分判定に失敗した"; }

KIND="$(printf '%s' "$VERDICT" | cut -f1)"

case "$KIND" in
  SAME)
    rm -f "$TMP"
    [ "$FAST_REMOVE" = "1" ] && exit 0   # 速い回は外す物が無ければ黙って終わる
    # 中身は同じでも、月が替わると静的一覧の「◯年◯月ごろ」と件数の出し分けが変わる。ずれていたら焼き直して出す。
    if [ "$DRY_RUN" != "1" ] && [ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] \
       && git diff --quiet -- index.html en/index.html zh.html company.html en/company.html zh-company.html sitemap.xml feed.xml projects-feed.xml smartnews.xml market-data.html en/market-data.html zh-market-data.html files/market-data llms.txt && git diff --cached --quiet \
       && { ! python3 scripts/inject_stats.py --check >/dev/null 2>&1 || ! python3 scripts/build_feed.py --check >/dev/null 2>&1 || ! python3 scripts/build_market_data.py --check --fetch-needs >/dev/null 2>&1 || ! python3 scripts/build_llms_txt.py --check >/dev/null 2>&1; }; then
      python3 scripts/inject_stats.py >/dev/null || fail "静的一覧の焼き直しに失敗"
      python3 scripts/build_feed.py >/dev/null || fail "フィードの焼き直しに失敗"
      python3 scripts/build_market_data.py --fetch-needs >/dev/null || fail "市場データの焼き直しに失敗"
      # 機械向けの案内 /llms.txt は市場データの頁の題（件数入り）を写すので、同じ回に焼き直す（2026-11-27）
      python3 scripts/build_llms_txt.py >/dev/null || fail "llms.txt の焼き直しに失敗"
      git add index.html en/index.html zh.html company.html en/company.html zh-company.html feed.xml projects-feed.xml smartnews.xml market-data.html en/market-data.html zh-market-data.html files/market-data llms.txt || fail "git add に失敗"
      git -c user.name="Shinya Nakashima" -c user.email="nakashima.shinya@me.com" \
          commit -q -m "chore(projects): 静的一覧を焼き直し（案件の中身は変化なし・日付の出し分けだけ）" || fail "commit に失敗"
      git push -q origin main || fail "push に失敗（commit は手元に残っている。次回の冒頭で出し直す）"
      log "OK 変化なし。静的一覧だけ焼き直して公開した"; exit 0
    fi
    log "OK 変化なし（公開一覧は最新）"; exit 0 ;;
  SHRINK)
    OLD="$(printf '%s' "$VERDICT" | cut -f2)"; NEW="$(printf '%s' "$VERDICT" | cut -f3)"
    cp "$TMP" /tmp/projects_json_shrink.json; rm -f "$TMP"
    fail "件数が急に減った（${OLD}→${NEW}）ので公開しない。/tmp/projects_json_shrink.json を見て、
      正しければ MAX_SHRINK_RATIO=1 で手動実行する。" ;;
  DIFF) : ;;
  *) rm -f "$TMP"; fail "差分判定の出力が想定外: $VERDICT" ;;
esac

OLD="$(printf '%s' "$VERDICT" | cut -f2)"
NEW="$(printf '%s' "$VERDICT" | cut -f3)"
DELTA="$(printf '%s' "$VERDICT" | cut -f4)"
ADDED="$(printf '%s' "$VERDICT" | cut -f5)"
REMOVED="$(printf '%s' "$VERDICT" | cut -f6)"
CHANGED="$(printf '%s' "$VERDICT" | cut -f7)"
if [ "$FAST_REMOVE" = "1" ] && [ -z "$REMOVED" ]; then
  rm -f "$TMP"; exit 0   # 外す物が無い＝追加・項目の変更は毎朝の回に任せる
fi

if [ "$DRY_RUN" = "1" ]; then
  log "DRY_RUN ${OLD}→${NEW}（${DELTA}） 追加=${ADDED:-なし} 削除=${REMOVED:-なし} 項目変更=${CHANGED:-なし}"
  rm -f "$TMP"; exit 0
fi

# 作業ツリーを汚さない。下で git add する3ファイルのどれかに未コミットの変更があれば、人の作業中とみなして見送る。
# （projects.json だけを見ていた頃は、書きかけの index.html / が同期の commit に混ざって本番に出る穴があった）
if ! git diff --quiet -- projects.json index.html en/index.html zh.html company.html en/company.html zh-company.html sitemap.xml feed.xml projects-feed.xml smartnews.xml market-data.html en/market-data.html zh-market-data.html files/market-data llms.txt || ! git diff --cached --quiet; then
  rm -f "$TMP"; fail "projects.json / index.html / en/index.html / zh.html / company.html / en/company.html / zh-company.html / sitemap.xml に未コミットの変更がある。人の作業中とみなして見送る。"
fi
BRANCH="$(git rev-parse --abbrev-ref HEAD)"
[ "$BRANCH" = "main" ] || { rm -f "$TMP"; fail "main 以外（${BRANCH}）なので見送る。"; }

# ここから先は作業ツリーに生成物を書く。途中で落ちたら必ず元に戻す（残骸が残ると、翌朝はそれと比べて
# 「変化なし」と記録しながら本番は古いまま、になる）。commit まで行けば解除する。
AREA_ADD=""   # 管区の頁を焼き直した回だけ research en/research が入る
rollback_generated() {
  [ -z "$AREA_ADD" ] || { git reset -q HEAD -- $AREA_ADD; git checkout -q -- $AREA_ADD; } >/dev/null 2>&1
  git reset -q HEAD -- projects.json index.html en/index.html zh.html company.html en/company.html zh-company.html sitemap.xml feed.xml projects-feed.xml smartnews.xml market-data.html en/market-data.html zh-market-data.html files/market-data llms.txt >/dev/null 2>&1
  git checkout -q -- projects.json index.html en/index.html zh.html company.html en/company.html zh-company.html sitemap.xml feed.xml projects-feed.xml smartnews.xml market-data.html en/market-data.html zh-market-data.html files/market-data llms.txt >/dev/null 2>&1
}
trap 'rollback_generated; ng_summary; release_lock' EXIT
cp "$TMP" projects.json && rm -f "$TMP"
# トップに焼き込んである件数・MW・都道府県数も一緒に更新する（JSでは描かない）
python3 scripts/inject_stats.py || fail "件数の焼き込みに失敗"
# 市場データと管内別の一覧も同じ projects.json から焼き直す（2026-10-29）。英語の市場データ・集計の CSV・
# 買主のリクエストの選択肢ごとの数（蓄電所マーケットの公開の口を読む。読めなければ前の控えのまま）も同じ回に（2026-11-22）
python3 scripts/build_market_data.py --fetch-needs || fail "市場データの焼き直しに失敗"
MD_FILES="market-data.html en/market-data.html zh-market-data.html files/market-data"
python3 scripts/build_feed.py || fail "フィードの生成に失敗"
# 機械向けの案内 /llms.txt は市場データの頁の題（件数入り）を写すので、同じ回に焼き直す（2026-11-27）
python3 scripts/build_llms_txt.py >/dev/null || fail "llms.txt の焼き直しに失敗"
# 管区の頁（/research/area/）も projects.json の件数を写す。冒頭の焼きは一覧を替える前なので、ここでもう一度焼く（2026-12-30）。
# research に手元の変更がある時は触らない。焼けない時は戻して、一覧の公開は続ける（次の回の冒頭でまた焼く）。
if git diff --quiet -- research en/research && [ -z "$(git ls-files -o --exclude-standard research en/research)" ]; then
  if "$HOME/.openclaw/bin/python3" scripts/build_reports.py >/dev/null; then
    AREA_ADD="research en/research"
  else
    RC=$?; git checkout -q -- research en/research >/dev/null 2>&1
    log "NG 管区の頁（/research/area/）を焼き直せなかった（build_reports.py rc=${RC}）。件数は前の版のまま"
  fi
fi
# 毎朝更新していることを検索エンジンに伝える（Google は sitemap の lastmod を見る。Bing 等は push 時の Action が IndexNow）。
# 実際に変わった HTML だけ。失敗しても同期は止めない。
STAMP=""
git diff --quiet -- index.html || STAMP="$STAMP index.html"
git diff --quiet -- en/index.html || STAMP="$STAMP en/index.html"
git diff --quiet -- zh.html || STAMP="$STAMP zh.html"
git diff --quiet -- company.html || STAMP="$STAMP company.html"
git diff --quiet -- en/company.html || STAMP="$STAMP en/company.html"
git diff --quiet -- zh-company.html || STAMP="$STAMP zh-company.html"
for f in $MD_FILES; do git diff --quiet -- "$f" || STAMP="$STAMP $f"; done
# shellcheck disable=SC2086
[ -n "$STAMP" ] && { python3 scripts/seo/stamp_sitemap.py $STAMP >/dev/null 2>&1 || log "sitemap の lastmod 更新に失敗（続行）"; }
# 作り手が頁を焼き直すと頁の dateModified は作り手の日に戻り、手で進めた sitemap の lastmod だけが先の日で残る。頁の日に揃える（日付の在る頁だけ・2026-12-27）
python3 scripts/sync_sitemap_lastmod.py --dated --write >/dev/null 2>&1 || log "sitemap の日付を頁に揃える段に失敗（続行）"
# shellcheck disable=SC2086
git add projects.json index.html en/index.html zh.html company.html en/company.html zh-company.html sitemap.xml feed.xml projects-feed.xml smartnews.xml $MD_FILES llms.txt $AREA_ADD || fail "git add に失敗"
# 公開リポジトリのコミット文には案件ID・件数の増減・項目名を書かない（共通ルール サイトの決まり・2026-11-20 点検 W-01）。
# 内訳（追加・削除・項目変更）は下の log（手元のログ）にだけ残す。
git -c user.name="Shinya Nakashima" -c user.email="nakashima.shinya@me.com" \
    commit -q -m "chore(projects): 公開一覧を更新

scripts/sync_projects_json.sh による自動同期。"  || fail "commit に失敗"
trap 'ng_summary; release_lock' EXIT   # commit できた。ここから先で落ちても commit は手元に残り、次回の冒頭で出し直す

if ! git push -q origin main 2>/dev/null; then
  # 生成している数十秒の間に origin が進んだ。1回だけ載せ直して出し直す。
  log "push が弾かれた。origin/main に載せ直して出し直す。"
  git -c user.name="Shinya Nakashima" -c user.email="nakashima.shinya@me.com" pull -q --rebase --autostash origin main \
    || { git rebase --abort >/dev/null 2>&1; fail "push に失敗し、載せ直しもできなかった（commit は手元に残っている。次回の冒頭で出し直す）"; }
  [ -z "$(git ls-files -u)" ] || fail "載せ直しのあと、手元の未コミット変更を戻すときに衝突した（変更は git stash に残っている）"
  git push -q origin main || fail "push に失敗（commit は手元に残っている。次回の冒頭で出し直す）"
fi

# 管区の頁（/research/area）の公開案件の件数は projects.json から数える。上の月報の焼きは書き直す前の一覧を数えるので、
# 一覧を公開した同じ回に、そこだけを焼き直す（2026-12-30: 九州の頁が72件、一覧は71件のまま残っていた）。一覧の公開は先に済んでいるので、ここで落ちても戻さない。
AREA_NOTE=""
if git diff --quiet -- research/area && [ -z "$(git ls-files -o --exclude-standard research/area)" ]; then
  if ! "$HOME/.openclaw/bin/python3" scripts/build_reports.py --area-only >/dev/null 2>&1; then
    git checkout -q -- research/area 2>/dev/null
    AREA_NOTE="管区の頁の件数の焼き直しに失敗（python3 scripts/build_reports.py --area-only）"
  elif ! git diff --quiet -- research/area; then
    { git add research/area \
        && git -c user.name="Shinya Nakashima" -c user.email="nakashima.shinya@me.com" \
             commit -q -m "chore(report): 管区の頁の公開案件の件数を今の一覧に合わせる（自動発行）" \
        && git push -q origin main; } || AREA_NOTE="管区の頁の commit/push に失敗（commit が手元に残っていれば次回の冒頭で出し直す）"
  fi
else
  AREA_NOTE="research/area に未コミットの変更があるので、管区の頁の件数は焼き直していない"
fi
# 朝のまとめは記録の最後の行だけを見るので、管区の頁の NG は一覧の OK より後ろに出す
log "OK$([ "$FAST_REMOVE" = "1" ] && echo '（速い回）') ${OLD}→${NEW}件（${DELTA}）を公開した。追加=${ADDED:-なし} 削除=${REMOVED:-なし} 項目変更=${CHANGED:-なし}"
[ -z "$AREA_NOTE" ] || log "NG $AREA_NOTE"
