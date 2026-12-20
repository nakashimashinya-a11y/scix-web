// 検査が開いた画面なしの Chrome を、検査がどう終わっても（途中で止められた・落ちた時も）一緒に閉じて、一時の置き場を消す。
// 12/20: 途中で止められた検査の Chrome が3本、動いたまま残っていた。
import fs from 'node:fs';

// 組に分けて走る検査は、組の子（node）も同じ口で閉じる: closeWithMe(子, '', 'SIGTERM') ＝子が自分の Chrome を閉じて終わる
export function closeWithMe(child, udir = '', sig = 'SIGKILL') {
  let done = false;
  const off = () => {
    if (done) return;
    done = true;
    try { child.kill(sig); } catch { /* もう無い */ }
    if (udir) try { fs.rmSync(udir, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 }); } catch { /* 一時の置き場 */ }
  };
  process.on('exit', off);
  for (const s of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(s, () => { off(); process.exit(1); });
}
