// Draws the banner from what capture.sh saved: a still (banner.png) and the frames
// of the moving one, listed in frames.txt for ffmpeg.
// usage: node draw.js <capture dir>
const fs = require('fs');
const path = require('path');
const { pathToFileURL } = require('url');
const puppeteer = require('puppeteer-core');

const dir = path.resolve(process.argv[2]);
const asset = f => pathToFileURL(path.join(__dirname, 'assets', f)).href;
const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const read = f => fs.readFileSync(path.join(dir, f), 'utf8').trimEnd().split('\n');

// The scraper prints its own errors and still exits 0, so a failed fetch has to be
// found in the text.
function output(file) {
  const lines = read(file);
  const failed = lines.find(l => /error|exception|not found|max retries/i.test(l));
  if (failed) throw new Error(`${file}: ${failed}`);
  return lines;
}

function found(lines, pattern, file) {
  const match = lines.join('\n').match(pattern);
  if (!match) throw new Error(`${file} has no ${pattern}`);
  return match;
}

// Everything above the first separator is the random lettering, the name and the
// author line; the window starts at the name and leaves the author out. Lines
// about official solutions are left out: the scraper does not save them yet.
function transcript(file) {
  const lines = output(file);
  const separator = lines.findIndex(l => /^=+$/.test(l));
  const name = lines.findIndex(l => /^leetcode-scraper v/.test(l));
  if (name < 0 || separator < name) throw new Error(`${file} has no header`);
  found(lines, /Using Non-Premium LeetCode account/, file);
  return lines
    .slice(name)
    .filter(l => !/^Author\(s\):|official solution|solution for problem/i.test(l))
    // The scraper's separators are wider than the window.
    .map(l => (/^=+$/.test(l) ? l.slice(0, 78) : l));
}

const one = transcript('problem.txt');
found(one, /^Problem\(id=\d+, title=Two Sum, difficulty=Easy\)$/m, 'problem.txt');

const plan = transcript('plan.txt');
const [summary, inPlan, categories] = found(plan, /StudyPlan\(name=LeetCode 75, problems=(\d+), categories=(\d+)\)/, 'plan.txt');
// Counted in the database: threads print onto each other's lines.
const expected = found(read('expected.txt'), /^\d+$/m, 'expected.txt')[0];
if (inPlan !== expected) throw new Error(`plan.txt saved ${inPlan} of ${expected} problems`);
const header = plan.filter(l => /^(leetcode-scraper v|Fetch and store|Fetching study plan|Using \d+ threads)/.test(l));
// Only whole lines: a line two threads wrote into would read as a broken message.
const tail = plan.filter(l => /^(Fetched problem Problem\([^\n]*difficulty=\w+\)|Added problem [\w-]+ to study plan leetcode-75)$/.test(l)).slice(-6);

const saved = read('saved.txt');
const stored = found(saved, /saved_problems\s*\n-+\n\s*(\d+)/, 'saved.txt')[1];
found(saved, /\(6 rows\)/, 'saved.txt');
// psql prints an empty line after each result; the window has no room for the last.
const table = saved.map(l => (l.startsWith('select ') ? l.replace(' order by', '\n  order by') : l)).join('\n').split('\n');

const items = [
  { label: 'One problem', command: 'python main.py --problems two-sum', lines: one,
    caption: 'Fetches a problem by its name, without signing in' },
  { label: 'A whole study plan', command: 'python main.py --plans leetcode-75',
    lines: [...header, '⋮', ...tail, summary],
    caption: `Fetches all ${inPlan} problems of LeetCode 75, in ${categories} categories` },
  { label: 'Saved in PostgreSQL', command: 'psql --echo-queries --file saved.sql', lines: table,
    caption: `All ${stored} fetched problems, saved and ready to query` },
];

const paint = line => {
  const text = esc(line);
  if (/^(=+|⋮|[-+]+)$/.test(line)) return `<span class="dim">${text}</span>`;
  if (/^(Problem|StudyPlan)\(/.test(line)) return `<span class="hi">${text}</span>`;
  return text;
};

const css = `
@font-face{font-family:LibreFranklin;src:url(${asset('LibreFranklin.ttf')});font-weight:100 900}
@font-face{font-family:GM;src:url(${asset('GeistMono-Variable.woff2')});font-weight:100 900}
*{box-sizing:border-box;margin:0;padding:0}
body{width:1600px;height:800px;background:#FFCDB8;color:#17121F;font-family:LibreFranklin;overflow:hidden;position:relative;-webkit-font-smoothing:antialiased}
.box{position:absolute;inset:0;border:4px solid #17121F}
.left{position:absolute;left:56px;top:48px;width:392px;bottom:108px}
.org{display:flex;align-items:center;gap:20px;font-size:22px;font-weight:500}
.org img{width:58px;height:58px;display:block;margin:-7px}
.name{font-size:58px;font-weight:800;letter-spacing:-.035em;line-height:1.08;margin-top:22px}
.sub{font-size:26px;line-height:1.25;color:#17121F;margin-top:12px;text-wrap:balance}
.rule{height:4px;background:#17121F;margin:22px 0 18px}
.item{height:62px;display:flex;align-items:center;font-size:31px;font-weight:500;color:#17121F;padding-left:20px;margin-left:-4px;white-space:nowrap}
.item.on{background:#5145DD;color:#fff;font-weight:700;box-shadow:inset 0 0 0 4px #17121F}
.win{position:absolute;left:484px;top:40px;width:1076px;height:644px;overflow:hidden;border:2px solid #17121F;background:#17121F}
.bar{height:60px;display:flex;align-items:center;padding:0 28px;font:500 21px GM;border-bottom:2px solid #3B3366;color:#fff;white-space:pre}
.bar b{color:#A79FF8;font-weight:600}
.body{padding:18px 18px 0;font:400 21.8px/32px GM;white-space:pre-wrap;overflow-wrap:anywhere;color:#EDEAFB}
.dim{color:#9A93BE}.hi{color:#A79FF8}
.entry{position:absolute;left:56px;bottom:48px;display:flex}
.entry i{width:46px;height:46px;margin:0 -4px 0 0;border:4px solid #17121F;background:#fff;font:800 29px/38px LibreFranklin;text-align:center}
.entry i:last-child{background:linear-gradient(#fff,#fff) 50% 78%/52% 4px no-repeat #5145DD}
.cap{position:absolute;left:484px;width:1076px;top:706px;text-align:center;font-size:31px;font-weight:500;letter-spacing:-.005em}
`;

const page = (index, shown) => {
  const item = items[index];
  return `<!doctype html><meta charset=utf8><style>${css}</style><div class="box"></div>
<div class="left"><div class="org"><img src="${asset('avatar.png')}">Daily Coding Problem</div><div class="name">LeetCode<br>Scraper</div><div class="sub">LeetCode problems and study plans, kept in your database</div><div class="rule"></div>${items.map((x, j) => `<div class="item${j === index ? ' on' : ''}">${x.label}</div>`).join('')}</div><div class="entry"><i>L</i><i>E</i><i>E</i><i>T</i><i>C</i><i>O</i><i>D</i><i></i></div>
<div class="win"><div class="bar"><b>$ </b>${esc(item.command)}</div><div class="body">${item.lines.slice(0, Math.ceil(item.lines.length * shown)).map(paint).join('\n')}</div></div>
<div class="cap">${item.caption}</div>`;
};

// CHROME names the browser; otherwise the headless shell Playwright installed is used.
function chrome() {
  if (process.env.CHROME) return process.env.CHROME;
  const home = process.env.HOME;
  for (const cache of [`${home}/Library/Caches/ms-playwright`, `${home}/.cache/ms-playwright`]) {
    if (!fs.existsSync(cache)) continue;
    for (const build of fs.readdirSync(cache).filter(d => d.startsWith('chromium_headless_shell-')).sort().reverse()) {
      for (const sub of fs.readdirSync(path.join(cache, build))) {
        const exe = path.join(cache, build, sub, 'chrome-headless-shell');
        if (fs.existsSync(exe)) return exe;
      }
    }
  }
  throw new Error('no headless Chrome found: set CHROME to its path');
}

(async () => {
  const browser = await puppeteer.launch({ executablePath: chrome(), headless: 'shell', args: ['--hide-scrollbars', '--allow-file-access-from-files'] });
  try {
    const tab = await browser.newPage();
    await tab.setViewport({ width: 1600, height: 800 });
    const html = path.join(dir, 'banner.html');
    const shot = async (index, shown, name) => {
      fs.writeFileSync(html, page(index, shown));
      await tab.goto(pathToFileURL(html).href, { waitUntil: 'load' });
      await tab.evaluate(() => document.fonts.ready);
      // Output taller than the window would be silently cut off.
      const faults = await tab.evaluate(() => {
        const out = [];
        const body = document.querySelector('.body');
        const win = document.querySelector('.win').getBoundingClientRect();
        const left = document.querySelector('.left');
        if (body.scrollWidth > body.clientWidth) out.push('window text too wide');
        if (body.getBoundingClientRect().bottom > win.bottom) out.push('window text too tall');
        if (left.scrollWidth > left.clientWidth) out.push('left column too wide');
        const bar = document.querySelector('.bar');
        if (bar.scrollWidth > bar.clientWidth) out.push('command too wide');
        if (document.querySelector('.cap').scrollHeight > 60) out.push('caption wraps');
        return out;
      });
      if (faults.length) throw new Error(`${items[index].label}: ${faults.join(', ')}`);
      await tab.screenshot({ path: path.join(dir, name) });
    };

    await shot(0, 1, 'banner.png');
    let frames = '';
    let total = 0;
    let n = 0;
    let last;
    for (let i = 0; i < items.length; i++) {
      for (const [shown, seconds] of [[0.12, 0.35], [0.4, 0.3], [0.7, 0.3], [1, 2.1]]) {
        last = `frame-${String(n++).padStart(2, '0')}.png`;
        await shot(i, shown, last);
        frames += `file '${last}'\nduration ${seconds}\n`;
        total += seconds;
      }
    }
    // ffmpeg's concat list ignores the last duration unless the file is named again,
    // and then holds it twice: build.sh cuts the movie at the summed durations.
    fs.writeFileSync(path.join(dir, 'frames.txt'), `${frames}file '${last}'\n`);
    fs.writeFileSync(path.join(dir, 'seconds.txt'), total.toFixed(2));
  } finally {
    await browser.close();
  }
})().catch(error => {
  console.error(error.message);
  process.exit(1);
});
