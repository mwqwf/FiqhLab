#!/usr/bin/env node
/**
 * مذكّر وثيقة الحالة — SessionStart + Stop.
 *
 * قاعدة المستودع: «بعد كل عمل مهمّ حدّث وثيقة الحالة قبل إنهاء الجلسة».
 * والقاعدة المكتوبة تُنسى؛ فهذا الخطاف يجعلها آليّة:
 *   start  ← يحفظ رأس git عند بدء الجلسة.
 *   stop   ← إن تغيّرت ملفّاتٌ خارج `.claude/` منذ البدء (إيداعاً أو في الشجرة)
 *            ولم تُمسّ وثيقة الحالة، يُعاد Claude مرّةً واحدةً ليحدّثها.
 * الوسيط الأوّل: start|stop، والثاني: مسار وثيقة الحالة نسبةً إلى الجذر.
 * لا يعيد مرّتين (`stop_hook_active`) ولا يعطّل العمل عند أيّ خلل.
 */
const fs = require('fs');
const os = require('os');
const path = require('path');
const { execSync } = require('child_process');

const [mode, doc] = process.argv.slice(2);
const root = process.env.CLAUDE_PROJECT_DIR || process.cwd();

function git(args) {
  return execSync(`git ${args}`, { cwd: root, stdio: ['ignore', 'pipe', 'ignore'] }).toString();
}

let input = '';
process.stdin.on('data', (c) => (input += c));
process.stdin.on('end', () => {
  let p = {};
  try {
    p = JSON.parse(input || '{}');
  } catch {
    process.exit(0);
  }
  const sid = String(p.session_id || 'nosession').replace(/[^\w-]/g, '');
  const mark = path.join(os.tmpdir(), `claude-state-start-${path.basename(root)}-${sid}`);

  try {
    if (mode === 'start') {
      if (!fs.existsSync(mark)) fs.writeFileSync(mark, git('rev-parse HEAD').trim());
      process.exit(0);
    }
    if (mode !== 'stop' || !doc || p.stop_hook_active) process.exit(0);
    const base = fs.existsSync(mark) ? fs.readFileSync(mark, 'utf8').trim() : 'HEAD';

    const files = new Set();
    for (const l of git(`diff --name-only ${base}`).split('\n')) if (l) files.add(l);
    for (const l of git('ls-files --others --exclude-standard').split('\n')) if (l) files.add(l);

    const work = [...files].filter((f) => !f.startsWith('.claude/'));
    if (!work.length || files.has(doc)) process.exit(0);

    // تذكيرٌ واحدٌ لكلّ مجموعة تغييرات: إن حُكم بتفاهتها لا يُعاد في كلّ دور.
    const sig = work.sort().join('\n');
    const last = `${mark}.reminded`;
    if (fs.existsSync(last) && fs.readFileSync(last, 'utf8') === sig) process.exit(0);
    fs.writeFileSync(last, sig);

    console.error(
      `مذكّر وثيقة الحالة: تغيّر في هذه الجلسة ${work.length} ملفّاً ولم تُحدَّث \`${doc}\`.\n` +
        'إن كان العمل مهمّاً فأضف إليها سطراً بما قِيس وما تغيّر وما بقي، وأودِعه وادفعه.\n' +
        'وإن كان تافهاً (تنسيقٌ أو تجربةٌ مُلغاة) فقل ذلك في سطرٍ وأنهِ.',
    );
    process.exit(2);
  } catch {
    process.exit(0);
  }
});
