(() => {
'use strict';

const TEAMS = {
  ARI: 'Arizona Cardinals', ATL: 'Atlanta Falcons', BAL: 'Baltimore Ravens', BUF: 'Buffalo Bills',
  CAR: 'Carolina Panthers', CHI: 'Chicago Bears', CIN: 'Cincinnati Bengals', CLE: 'Cleveland Browns',
  DAL: 'Dallas Cowboys', DEN: 'Denver Broncos', DET: 'Detroit Lions', GB: 'Green Bay Packers',
  HOU: 'Houston Texans', IND: 'Indianapolis Colts', JAX: 'Jacksonville Jaguars', KC: 'Kansas City Chiefs',
  LA: 'Los Angeles Rams', LAC: 'Los Angeles Chargers', LV: 'Las Vegas Raiders', MIA: 'Miami Dolphins',
  MIN: 'Minnesota Vikings', NE: 'New England Patriots', NO: 'New Orleans Saints', NYG: 'New York Giants',
  NYJ: 'New York Jets', PHI: 'Philadelphia Eagles', PIT: 'Pittsburgh Steelers', SEA: 'Seattle Seahawks',
  SF: 'San Francisco 49ers', TB: 'Tampa Bay Buccaneers', TEN: 'Tennessee Titans', WAS: 'Washington Commanders'
};
const COLORS = {
  ARI: '#97233F', ATL: '#A71930', BAL: '#241773', BUF: '#00338D', CAR: '#0085CA', CHI: '#0B162A', CIN: '#FB4F14',
  CLE: '#311D00', DAL: '#003594', DEN: '#FB4F14', DET: '#0076B6', GB: '#203731', HOU: '#03202F', IND: '#002C5F',
  JAX: '#006778', KC: '#E31837', LA: '#003594', LAC: '#0080C6', LV: '#000000', MIA: '#008E97', MIN: '#4F2683',
  NE: '#002244', NO: '#D3BC8D', NYG: '#0B2265', NYJ: '#125740', PHI: '#004C54', PIT: '#FFB612', SEA: '#002244',
  SF: '#AA0000', TB: '#D50A0A', TEN: '#0C2340', WAS: '#5A1414'
};
const lum = h => { const c = [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255).map(x => x <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4); return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]; };
const tc = t => COLORS[t] || '#1B1464';
const onTc = t => (lum(tc(t)) > .2 ? '#1B1464' : '#FFFDF5');
const first = n => String(n || 'The coach').split(' ')[0];
const NAME = { go: 'Go for it', punt: 'Punt', fg: 'Field goal' };
const DO = { go: 'go for it', punt: 'punt', fg: 'kick the field goal' };
const VERB = { go: 'went for it', punt: 'punted', fg: 'kicked the field goal' };
const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const $ = (s, el = document) => el.querySelector(s);
const pct = x => (x == null ? '—' : Math.round(x * 100) + '%');
const pts = x => (x * 100).toFixed(1);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const shuffle = a => { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
const nick = t => (TEAMS[t] || t).split(' ').slice(-1)[0];
const svgEl = (tag, attrs = {}) => { const e = document.createElementNS('http://www.w3.org/2000/svg', tag); for (const k in attrs) e.setAttribute(k, attrs[k]); return e; };

let D;

fetch('/data/story.json', { cache: 'no-cache' })
  .then(r => { if (!r.ok) throw new Error(r.status); return r.json(); })
  .then(d => { D = d; init(); })
  .catch(() => { $('#situation').textContent = 'The season data didn\'t load. Refresh the page to try again.'; $('#yell').hidden = true; });

function init() {
  document.querySelectorAll('[data-season]').forEach(e => { e.textContent = D.season; });
  document.title = document.title.replace(/\d{4}/, D.season);
  game();
  invisible();
  teamPicker();
  standings();
  fearMap();
  trend();
  method();
  motion();
}

/* ------------------------------------------------------------------ */
/* The game: yell your call                                            */
/* ------------------------------------------------------------------ */
function game() {
  let rounds, i, you, coach;
  const start = () => {
    rounds = shuffle(D.quiz).slice(0, 5); i = 0; you = 0; coach = 0;
    $('#final').hidden = true; show();
  };
  const show = () => {
    const q = rounds[i];
    $('#reveal').hidden = true;
    $('#yell').hidden = false;
    drawField(q);
    const hasScore = q.ps != null && q.ds != null;
    $('#scorebug').innerHTML =
      `<span class="sb-team" style="background:${tc(q.team)};color:${onTc(q.team)}"><b>${esc(q.team)}</b>${hasScore ? `<em>${q.ps}</em>` : ''}</span>` +
      `<span class="sb-team" style="background:${tc(q.opp)};color:${onTc(q.opp)}"><b>${esc(q.opp)}</b>${hasScore ? `<em>${q.ds}</em>` : ''}</span>` +
      `<span class="sb-clock">${esc(q.clock.replace(/^Q(\d) 0?/, 'Q$1 '))}</span><span class="sb-down">4th &amp; ${q.ttg}</span><span class="sb-wk">Wk ${q.week}</span>`;
    const where = q.field === 'midfield' ? 'at midfield' : (q.field.startsWith('own') ? `on your own ${q.field.slice(4)}` : `at the ${q.field}`);
    const score = q.score === 'Tied' ? 'Tied game' : q.score.replace('Up', 'Up').replace('Down', 'Down');
    $('#situation').innerHTML = `4th &amp; ${q.ttg}, ${where}. ${esc(score)}.<small>You're ${/^[AEIOU]/.test(nick(q.team)) ? 'an' : 'a'} ${esc(nick(q.team))} fan. ${esc(q.clock.replace(/^Q(\d) 0?/, 'Quarter $1, '))} left. Round ${i + 1} of 5. What are you yelling?</small>`;
    for (const b of document.querySelectorAll('.yell-btn')) {
      const k = b.dataset.pick;
      const avail = q[k] != null;
      b.hidden = !avail && k !== 'go';
      b.disabled = !avail;
    }
  };
  const pick = k => {
    const q = rounds[i];
    if (q[k] == null) return;
    shout(k === 'go' ? 'GO FOR IT!' : k === 'punt' ? 'PUNT IT!' : 'KICK IT!');
    const youRight = k === q.best, coachRight = q.choice === q.best;
    if (youRight) you++;
    if (coachRight) coach++;
    const opts = ['go', 'punt', 'fg'].filter(o => q[o] != null).sort((a, b) => q[b] - q[a]);
    const edge = q[q.best] - q[opts.find(o => o !== q.best)];
    let v;
    if (youRight && !coachRight) v = `The couch was right. ${first(q.coach)} ${VERB[q.choice]}.`;
    else if (youRight && coachRight) v = `You and ${first(q.coach)} both got it right.`;
    else if (!youRight && coachRight) v = `${first(q.coach)} had this one. ${NAME[q.best]} was the call.`;
    else v = `You and ${first(q.coach)} both blinked. ${NAME[q.best]} was the call.`;
    const verdict = $('#verdict');
    verdict.textContent = v;
    verdict.className = 'verdict ' + (youRight ? 'right' : 'wrong');
    const m = $('#meters');
    m.innerHTML = opts.map(o => `
      <div class="meter ${o === q.best ? 'best' : ''}">
        <span class="meter-label">${NAME[o]}${o === q.choice ? `<span class="tag coach">${esc(first(q.coach))}</span>` : ''}${o === k ? '<span class="tag you">you</span>' : ''}
          <small>${o === 'go' ? `converts ${pct(q.pconv)} of the time` : o === 'fg' ? `${q.yl + 17}-yard try` : 'their ball, deep'}</small></span>
        <span class="meter-track"><span class="meter-fill ${o}" data-w="${q[o]}"></span></span>
        <span class="meter-num">${pct(q[o])}</span>
      </div>`).join('');
    requestAnimationFrame(() => requestAnimationFrame(() => m.querySelectorAll('.meter-fill').forEach(f => { f.style.width = (f.dataset.w * 100) + '%'; })));
    const cost = q.choice === q.best ? `The best call was worth ${pts(edge)} points of win chance over the next option.` : `Choosing to ${DO[q.choice]} cost ${pts(q.cost)} points of win chance.`;
    const result = q.choice === 'go' ? (q.converted ? ' They converted.' : ' They came up short.') : '';
    $('#happened').innerHTML = `<strong>Chance to win for each choice.</strong> ${cost}${result} <br>From the play-by-play: “${esc(q.desc)}”`;
    $('#tally').textContent = `Score so far: you ${you}, coaches ${coach}`;
    $('#yell').hidden = true;
    $('#reveal').hidden = false;
    $('#next').textContent = i === rounds.length - 1 ? 'See your score' : 'Next fourth down';
    $('#next').focus({ preventScroll: true });
    $('#reveal').scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'nearest' });
  };
  const next = () => {
    i++;
    if (i < rounds.length) { show(); return; }
    $('#reveal').hidden = true; $('#yell').hidden = true;
    $('#situation').innerHTML = you > coach ? 'You out-coached the coaches.' : you === coach ? 'Dead even with the pros.' : 'The coaches got you this time.';
    $('#scorebug').innerHTML = `<span class="sb-team" style="background:#00804F;color:#FFFDF5"><b>COUCH</b><em>${you}</em></span><span class="sb-team" style="background:#1B1464;color:#FFFDF5"><b>COACHES</b><em>${coach}</em></span><span class="sb-down">FINAL</span>`;
    drawField(null);
    $('#finalScore').textContent = `You ${you} of 5. Coaches ${coach} of 5.`;
    $('#finalLine').textContent = `These were real calls from this season. Coaches chose the best option ${pct(1 - D.couch.coach_kicked / D.couch.clear_go_spots)} of the time when the math clearly said go. Here's what that cost.`;
    $('#final').hidden = false;
    $('#final').scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'nearest' });
  };
  document.querySelectorAll('.yell-btn').forEach(b => b.addEventListener('click', () => pick(b.dataset.pick)));
  $('#next').addEventListener('click', next);
  $('#again').addEventListener('click', () => { start(); $('#game').scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth' }); });
  start();
}

function shout(text) {
  if (reduceMotion) return;
  const s = $('#shout');
  s.textContent = text;
  s.classList.remove('on'); void s.offsetWidth; s.classList.add('on');
  const g = $('#game');
  g.classList.remove('shake'); void g.offsetWidth; g.classList.add('shake');
}

function drawField(q) {
  const svg = $('#field');
  svg.innerHTML = '';
  const W = 1200, H = 220, ez = 100, yd = (W - 2 * ez) / 100;
  svg.appendChild(svgEl('rect', { x: 0, y: 0, width: W, height: H, fill: '#00A86B' }));
  for (let s = 0; s < 10; s++) svg.appendChild(svgEl('rect', { x: ez + s * 10 * yd, y: 0, width: 5 * yd, height: H, fill: '#009A62' }));
  svg.appendChild(svgEl('rect', { x: 0, y: 0, width: ez, height: H, fill: q ? tc(q.team) : '#1B1464' }));
  svg.appendChild(svgEl('rect', { x: W - ez, y: 0, width: ez, height: H, fill: q ? tc(q.opp) : '#1B1464' }));
  for (let y = 0; y <= 100; y += 5) {
    svg.appendChild(svgEl('line', { x1: ez + y * yd, x2: ez + y * yd, y1: 0, y2: H, stroke: 'rgba(255,253,245,.75)', 'stroke-width': y % 10 ? 1.5 : 3 }));
  }
  for (let y = 10; y < 100; y += 10) {
    const n = y <= 50 ? y : 100 - y;
    const t = svgEl('text', { x: ez + y * yd, y: H - 18, 'text-anchor': 'middle', fill: 'rgba(255,253,245,.9)', 'font-family': 'Bungee', 'font-size': 26 });
    t.textContent = n; svg.appendChild(t);
  }
  const label = (x, txt, col) => { const t = svgEl('text', { x, y: H / 2, 'text-anchor': 'middle', fill: col || '#FFD43B', 'font-family': 'Bungee', 'font-size': 30, transform: `rotate(-90 ${x} ${H / 2})` }); t.textContent = txt; svg.appendChild(t); };
  if (!q) { label(ez / 2, 'COUCH'); label(W - ez / 2, 'COACH'); return; }
  label(ez / 2, q.team, onTc(q.team)); label(W - ez / 2, q.opp, onTc(q.opp));
  const los = ez + (100 - q.yl) * yd;
  const fdl = ez + Math.min(100, 100 - q.yl + q.ttg) * yd;
  svg.appendChild(svgEl('rect', { x: Math.min(los, fdl), y: 18, width: Math.abs(fdl - los), height: H - 36, fill: 'rgba(255,212,59,.18)' }));
  svg.appendChild(svgEl('line', { x1: fdl, x2: fdl, y1: 0, y2: H, stroke: '#FFD43B', 'stroke-width': 7 }));
  svg.appendChild(svgEl('line', { x1: los, x2: los, y1: 0, y2: H, stroke: '#7CC6FE', 'stroke-width': 5 }));
  const ball = svgEl('ellipse', { cx: los, cy: H / 2 - 10, rx: 20, ry: 12, fill: '#7A3E1D', stroke: '#FFFDF5', 'stroke-width': 3 });
  svg.appendChild(ball);
  svg.appendChild(svgEl('line', { x1: los - 7, x2: los + 7, y1: H / 2 - 10, y2: H / 2 - 10, stroke: '#FFFDF5', 'stroke-width': 2.5 }));
  const tag = svgEl('text', { x: (los + fdl) / 2, y: 40, 'text-anchor': 'middle', fill: '#FFFDF5', 'font-family': 'Bungee', 'font-size': 22 });
  tag.textContent = q.ttg === 1 ? '1 yard' : `${q.ttg} yards`;
  svg.appendChild(tag);
  svg.setAttribute('aria-label', `${q.team} ball, fourth and ${q.ttg} at ${q.field}`);
}

/* ------------------------------------------------------------------ */
/* Chapter: the invisible stat                                         */
/* ------------------------------------------------------------------ */
function invisible() {
  const c = D.couch;
  $('#weeksN').textContent = c.weeks;
  $('#decN').textContent = c.decisions.toLocaleString();
  const el = $('#winsLeft');
  const target = c.wins_left;
  const ghosts = $('#ghosts');
  const full = Math.floor(target), part = target - full;
  for (let k = 0; k < Math.ceil(target); k++) {
    const frac = k < full ? 1 : part;
    const g = document.createElement('div');
    g.className = 'ghost';
    g.innerHTML = `<svg viewBox="0 0 54 54"><defs><clipPath id="gc${k}"><rect x="0" y="${54 - 54 * frac}" width="54" height="54"/></clipPath></defs>
      <path d="M14 6h26v10c0 9-6 15-13 15S14 25 14 16z M27 31v9 M18 46h18 M21 40h12v6H21z" fill="none" stroke="#1B1464" stroke-width="3" stroke-linejoin="round" stroke-dasharray="4 3" opacity=".35"/>
      <g clip-path="url(#gc${k})"><path d="M14 6h26v10c0 9-6 15-13 15S14 25 14 16z" fill="#E8114B"/><path d="M27 31v9" stroke="#E8114B" stroke-width="4"/><rect x="21" y="40" width="12" height="6" fill="#E8114B"/><path d="M18 46h18" stroke="#E8114B" stroke-width="4"/></g>
      <text x="27" y="22" text-anchor="middle" font-family="Bungee" font-size="11" fill="#FFFDF5">W</text></svg>`;
    ghosts.appendChild(g);
  }
  const run = () => {
    if (reduceMotion) { el.textContent = target.toFixed(1); return; }
    const t0 = performance.now(), dur = 1400;
    const step = t => { const p = Math.min(1, (t - t0) / dur); el.textContent = (target * (1 - Math.pow(1 - p, 3))).toFixed(1); if (p < 1) requestAnimationFrame(step); };
    requestAnimationFrame(step);
  };
  const io = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) { run(); io.disconnect(); } }, { threshold: .5 });
  io.observe(el);

  const kickShare = c.wins_left_kicking / c.wins_left;
  $('#facts').innerHTML = [
    `<li><b>${pct(kickShare)}</b> of it came from kicking when the math said go. Being too bold barely shows up.</li>`,
    `<li><b>${c.coach_kicked}</b> times out of ${c.clear_go_spots}, the numbers clearly said go for it and the coach kicked anyway.</li>`,
    `<li>When they kicked in those spots, going for it was worth an average of <b>${pts(c.avg_edge_when_kicked)}</b> points of win chance. Small on one play. It adds up over a season.</li>`
  ].join('');
}

/* ------------------------------------------------------------------ */
/* Chapter: pick your team                                             */
/* ------------------------------------------------------------------ */
let selectedTeam = null;
function gradeFor(team) {
  const order = Object.values(D.teams).sort((a, b) => a.tax - b.tax).map(t => t.team);
  const r = order.indexOf(team) + 1;
  return r <= 4 ? 'A' : r <= 10 ? 'B' : r <= 20 ? 'C' : r <= 27 ? 'D' : 'F';
}
function teamPicker() {
  const grid = $('#teamGrid');
  Object.keys(D.teams).sort().forEach(t => {
    const b = document.createElement('button');
    b.className = 'team-btn'; b.textContent = t; b.setAttribute('aria-pressed', 'false'); b.setAttribute('role', 'listitem');
    b.title = TEAMS[t] || t;
    b.style.background = tc(t); b.style.color = onTc(t);
    b.addEventListener('click', () => selectTeam(t, true));
    grid.appendChild(b);
  });
}
function selectTeam(t, scroll) {
  selectedTeam = t;
  document.querySelectorAll('.team-btn').forEach(b => b.setAttribute('aria-pressed', String(b.textContent === t)));
  document.querySelectorAll('.bar').forEach(b => b.classList.toggle('sel', b.dataset.team === t));
  const d = D.teams[t];
  const g = gradeFor(t);
  const rank = Object.values(D.teams).sort((a, b) => a.tax - b.tax).findIndex(x => x.team === t) + 1;
  const games = d.wins + d.losses + d.ties;
  const exW = d.wins + d.tax, exL = Math.max(0, d.losses - d.tax);
  const maxTax = Math.max(0.04, ...d.weekly.map(w => w.tax));
  const moment = (m, good) => `
    <div class="moment ${good ? 'good' : ''}">
      <p class="moment-top">Week ${m.week} vs ${esc(m.opp)}, ${esc(m.clock.replace(/^Q(\d) 0?/, 'Q$1 '))}</p>
      <p class="moment-sit">4th &amp; ${m.ttg} at ${esc(m.field)}, ${esc(m.score.toLowerCase())}. ${good ? `${esc(first(m.coach))} went for it${m.converted ? ' and converted' : ', came up short'}.` : `${esc(first(m.coach))} chose to ${DO[m.choice]}.`}</p>
      <p class="moment-cost">${good ? `Smart call: <b>+${pts(m.go - Math.max(m.punt ?? 0, m.fg ?? 0))}</b> points of win chance over kicking.` : `Should have: ${DO[m.best]}. Cost <b>${pts(m.cost)}</b> points of win chance.`}</p>
    </div>`;
  const given = d.weekly.filter(w => w.res !== 'W' && w.tax >= 0.04 && Math.abs(w.pf - w.pa) <= 8);
  const coachLine = d.coaches.length > 1 ? `${d.coaches[0]} (and ${d.coaches.slice(1).join(', ')})` : d.coaches[0];
  $('#report').innerHTML = `
    <div class="rp-head">
      <div class="grade ${g}" aria-label="Grade ${g}">${g}</div>
      <div>
        <p class="rp-name">${esc(TEAMS[t] || t)}</p>
        <p class="rp-coach">Head coach ${esc(coachLine)}. ${rank === 1 ? 'smartest fourth-down team in the league' : `#${rank} of 32 on fourth down`}</p>
      </div>
    </div>
    <div class="rp-stats">
      <div class="rp-stat"><span class="n">${d.tax.toFixed(2)}</span><span class="l">wins left on the table in ${games} games</span></div>
      <div class="rp-stat"><span class="n">${d.wins}–${d.losses}${d.ties ? '–' + d.ties : ''}</span><span class="l">actual record. Making the best call every time is worth about ${exW.toFixed(1)}–${exL.toFixed(1)}.</span></div>
      <div class="rp-stat"><span class="n">${d.went_clear} of ${d.clear_go}</span><span class="l">times they went for it when the math clearly said go</span></div>
      <div class="rp-stat"><span class="n">${d.go_attempts}</span><span class="l">fourth-down attempts out of ${d.decisions} fourth downs graded</span></div>
    </div>
    <p class="rp-h">Win chance given away, game by game</p>
    <div class="weeks">${d.weekly.map(w => `
      <div class="wk" title="Week ${w.week} vs ${w.opp}: ${pts(w.tax)} points given away">
        <div class="wk-bar"><i style="height:${Math.max(2, (w.tax / maxTax) * 100)}%"></i></div>
        <span class="wk-res ${w.res}">${w.res}</span>
        <span class="wk-opp">${esc(w.opp)}</span>
      </div>`).join('')}</div>
    ${given.length ? `<p class="rp-h">One-score games they didn't win, with at least 4 points of win chance given away on fourth down</p>
      <ul class="given">${given.map(w => `<li>Week ${w.week} vs ${esc(w.opp)}, ${w.res === 'T' ? 'tied' : 'lost'} ${w.pf}–${w.pa}: ${pts(w.tax)} points of win chance given away</li>`).join('')}</ul>` : ''}
    <p class="rp-h">The calls you were right to yell about</p>
    <div class="moments">${d.worst.filter(m => m.cost > 0.005).slice(0, 3).map(m => moment(m, false)).join('') || '<p>No costly calls. Rare air.</p>'}</div>
    ${d.bold.length ? `<p class="rp-h">The calls the couch should applaud</p><div class="moments">${d.bold.slice(0, 3).map(m => moment(m, true)).join('')}</div>` : ''}
  `;
  $('#report').style.setProperty('--team', tc(t));
  $('#report').hidden = false;
  if (scroll) $('#report').scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'start' });
}

/* ------------------------------------------------------------------ */
/* Chapter: standings                                                  */
/* ------------------------------------------------------------------ */
function standings() {
  const rows = Object.values(D.teams).sort((a, b) => a.tax - b.tax);
  const max = Math.max(...rows.map(r => r.tax));
  $('#bars').innerHTML = rows.map(r => `
    <button class="bar" data-team="${r.team}" title="${esc(TEAMS[r.team] || r.team)}: ${r.tax.toFixed(2)} wins">
      <span class="bar-team"><i class="sw" style="background:${tc(r.team)}"></i>${r.team}</span>
      <span class="bar-track"><span class="bar-fill" style="display:block;width:${(r.tax / max) * 100}%"></span></span>
      <span class="bar-num">${r.tax.toFixed(2)} W</span>
    </button>`).join('');
  document.querySelectorAll('.bar').forEach(b => b.addEventListener('click', () => { selectTeam(b.dataset.team, true); }));
}

/* ------------------------------------------------------------------ */
/* Chapter: fear map                                                   */
/* ------------------------------------------------------------------ */
function fearMap() {
  const svg = $('#fearmap');
  const L = 70, T = 14, W = 1000 - L - 10, H = 300 - T - 44;
  const cw = W / 20, ch = H / 10;   // 20 five-yard columns x 10 distances
  // aggregate model cells into 5-yard buckets measured from own goal line
  const cells = {};
  for (const c of D.fieldmap.cells) {
    const fromOwn = 100 - c.yl; const col = Math.min(19, Math.floor(fromOwn / 5));
    const key = col + '_' + c.ttg;
    (cells[key] ||= []).push(c);
  }
  const act = {};
  for (const a of D.fieldmap.actual) {
    const fromOwn = 100 - a.ylb - 2; const col = Math.min(19, Math.max(0, Math.floor(fromOwn / 5)));
    act[col + '_' + a.ttg] = a;
  }
  const mathColor = e => {
    if (e == null) return 'rgba(255,255,255,.04)';
    if (e > 0) { const k = Math.min(1, e / 0.06); return `rgba(0,168,107,${0.25 + 0.75 * k})`; }
    const k = Math.min(1, -e / 0.06); return `rgba(124,198,254,${0.2 + 0.7 * k})`;
  };
  const coachColor = a => {
    if (!a || a.n < 3) return 'rgba(255,255,255,.04)';
    return a.go >= 0.5 ? `rgba(0,168,107,${0.25 + 0.75 * Math.min(1, (a.go - .5) / .5)})` : `rgba(124,198,254,${0.2 + 0.7 * Math.min(1, (.5 - a.go) / .5)})`;
  };
  const rects = [];
  for (let col = 0; col < 20; col++) {
    for (let t = 1; t <= 10; t++) {
      const list = cells[col + '_' + t];
      const edge = list ? list.reduce((s, c) => s + c.edge, 0) / list.length : null;
      const r = svgEl('rect', { class: 'cell', x: L + col * cw, y: T + (t - 1) * ch, width: cw, height: ch, rx: 3, tabindex: 0 });
      r.dataset.col = col; r.dataset.t = t; r.dataset.edge = edge ?? '';
      rects.push({ r, col, t, edge, a: act[col + '_' + t] });
      svg.appendChild(r);
    }
  }
  for (let t = 1; t <= 10; t += 3) {
    const tx = svgEl('text', { x: L - 10, y: T + (t - .5) * ch + 4, 'text-anchor': 'end' }); tx.textContent = t === 10 ? '10+ to go' : `${t} to go`; svg.appendChild(tx);
  }
  const marks = [[0, 'Own goal'], [5, 'Own 25'], [10, 'Midfield'], [15, 'Opp 25'], [20, 'Opp goal']];
  for (const [col, lab] of marks) {
    const tx = svgEl('text', { x: L + col * cw, y: T + H + 26, 'text-anchor': col === 0 ? 'start' : col === 20 ? 'end' : 'middle' }); tx.textContent = lab; svg.appendChild(tx);
  }
  let view = 'math';
  const paint = () => rects.forEach(o => o.r.setAttribute('fill', view === 'math' ? mathColor(o.edge) : coachColor(o.a)));
  paint();
  const legend = () => {
    $('#legend').innerHTML = view === 'math'
      ? `<span><i style="background:#00A86B"></i>Go for it is the best call</span><span><i style="background:rgba(124,198,254,.9)"></i>Kicking is the best call</span><span>Brighter means a bigger edge</span>`
      : `<span><i style="background:#00A86B"></i>Coaches went for it most of the time</span><span><i style="background:rgba(124,198,254,.9)"></i>Coaches mostly kicked</span><span><i style="background:rgba(255,255,255,.04)"></i>Too few plays this season</span>`;
  };
  legend();
  const read = o => {
    const fromOwn = o.col * 5;
    const spot = fromOwn < 50 ? `your own ${fromOwn}–${fromOwn + 5}` : fromOwn === 50 ? 'midfield to their 45' : `their ${100 - fromOwn - 5}–${100 - fromOwn}`;
    const dist = o.t === 10 ? '10+ yards' : `${o.t} yard${o.t > 1 ? 's' : ''}`;
    const m = o.edge == null ? 'no data' : o.edge > 0 ? `going for it is worth +${pts(o.edge)} points of win chance` : `kicking is better by ${pts(-o.edge)} points`;
    const c = o.a && o.a.n >= 3 ? `Coaches went for it ${pct(o.a.go)} of the time (${o.a.n} plays).` : 'Too few plays this season to say what coaches do.';
    $('#mapRead').textContent = `4th and ${dist} at ${spot}: ${m}. ${c}`;
  };
  rects.forEach(o => { o.r.addEventListener('mouseenter', () => read(o)); o.r.addEventListener('focus', () => read(o)); o.r.addEventListener('click', () => read(o)); });
  document.querySelectorAll('.toggle button').forEach(b => b.addEventListener('click', () => {
    view = b.dataset.view;
    document.querySelectorAll('.toggle button').forEach(x => { x.classList.toggle('on', x === b); x.setAttribute('aria-selected', String(x === b)); });
    paint(); legend();
  }));
  // pre-read a telling square: 4th & 2 near midfield
  const demo = rects.find(o => o.col === 9 && o.t === 2); if (demo) read(demo);
}

/* ------------------------------------------------------------------ */
/* Chapter: the flinch                                                 */
/* ------------------------------------------------------------------ */
function trend() {
  const tr = D.trend;
  const svg = $('#trend');
  const L = 60, R = 30, T = 30, B = 50, W = 800 - L - R, H = 340 - T - B;
  const lo = 0.3, hi = 0.75;
  const x = i => L + (i / (tr.length - 1)) * W;
  const y = v => T + H - ((v - lo) / (hi - lo)) * H;
  for (const v of [0.3, 0.4, 0.5, 0.6, 0.7]) {
    svg.appendChild(svgEl('line', { x1: L, x2: L + W, y1: y(v), y2: y(v), stroke: 'rgba(27,20,100,.12)' }));
    const t = svgEl('text', { x: L - 10, y: y(v) + 5, 'text-anchor': 'end', 'font-size': 14 }); t.textContent = pct(v); svg.appendChild(t);
  }
  const peak = tr.reduce((m, r, i) => (r.went > tr[m].went ? i : m), 0);
  const last = tr.length - 1;
  const d = tr.map((r, i) => `${i ? 'L' : 'M'}${x(i)},${y(r.went)}`).join(' ');
  const path = svgEl('path', { class: 'trend-line', d, fill: 'none', stroke: '#1B1464', 'stroke-width': 5, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' });
  svg.appendChild(path);
  if (tr[last].went < tr[peak].went) {
    svg.appendChild(svgEl('path', { d: `M${x(last - 1)},${y(tr[last - 1].went)} L${x(last)},${y(tr[last].went)}`, stroke: '#E8114B', 'stroke-width': 6, 'stroke-linecap': 'round', fill: 'none' }));
  }
  tr.forEach((r, i) => {
    const isLast = i === last;
    svg.appendChild(svgEl('circle', { class: 'trend-pt', style: `--i:${i}`, cx: x(i), cy: y(r.went), r: isLast ? 10 : 7, fill: isLast ? '#E8114B' : '#FFD43B', stroke: '#1B1464', 'stroke-width': 3 }));
    const v = svgEl('text', { class: 'trend-pt', style: `--i:${i}`, x: x(i), y: y(r.went) - 18, 'text-anchor': 'middle', 'font-size': 18, 'font-weight': 800 }); v.textContent = pct(r.went); svg.appendChild(v);
    const s = svgEl('text', { x: x(i), y: T + H + 32, 'text-anchor': 'middle', 'font-size': 15 }); s.textContent = r.season + (isLast ? ' (so far)' : ''); svg.appendChild(s);
  });
  const first = tr[0];
  const dropped = tr[last].went < tr[peak].went;
  if (!dropped) $('#flinchTitle').textContent = 'Coaches are getting braver.';
  $('#flinchLede').textContent = dropped
    ? `In spots where going for it was clearly the best call, teams went for it ${pct(first.went)} of the time in ${first.season}. That climbed ${tr.slice(0, peak + 1).every((r, i) => !i || r.went >= tr[i - 1].went) ? 'every year' : ''} to ${pct(tr[peak].went)} in ${tr[peak].season}. This season it slid back to ${pct(tr[last].went)}.`
    : `In spots where going for it was clearly the best call, teams went for it ${pct(first.went)} of the time in ${first.season} and ${pct(tr[last].went)} this season.`;
}

/* ------------------------------------------------------------------ */
/* Motion: replay wipes, slanted edges, stamped headlines, drive bar   */
/* ------------------------------------------------------------------ */
function motion() {
  const chapters = [...document.querySelectorAll('.chapter')];
  driveTracker(chapters);
  if (reduceMotion) return;
  document.documentElement.classList.add('motion');

  chapters.forEach(ch => {
    const st = document.createElement('div');
    st.className = 'stinger'; st.setAttribute('aria-hidden', 'true');
    st.innerHTML = '<i></i><i></i><i></i>';
    ch.prepend(st);
    const h2 = ch.querySelector('h2');
    if (h2 && !h2.dataset.split) {
      h2.dataset.split = '1';
      const words = h2.textContent.trim().split(/\s+/);
      h2.setAttribute('aria-label', h2.textContent.trim());
      h2.innerHTML = words.map((w, i) => `<span class="w" aria-hidden="true" style="--i:${i}">${esc(w)}</span>`).join(' ');
    }
  });

  // prepare data reveals
  document.querySelectorAll('.bar-fill').forEach((f, i) => { f.dataset.w = f.style.width; f.style.width = '0'; f.style.transitionDelay = (i * 28) + 'ms'; });
  document.querySelectorAll('#fearmap rect.cell').forEach(r => { r.style.setProperty('--d', (r.dataset.col * 45 + (10 - r.dataset.t) * 12) + 'ms'); });
  document.querySelectorAll('.ghost').forEach((g, i) => g.style.setProperty('--d', (i * 120) + 'ms'));
  const tl = document.querySelector('.trend-line');
  if (tl) { const L = tl.getTotalLength(); tl.style.strokeDasharray = L; tl.style.strokeDashoffset = L; }

  const play = ch => {
    ch.classList.add('in');
    ch.querySelectorAll('.bar-fill').forEach(f => { f.style.width = f.dataset.w; });
    if (tl && ch.contains(tl)) tl.style.strokeDashoffset = '0';
    setTimeout(() => ch.classList.add('done'), 1500);
  };
  const io = new IntersectionObserver(es => es.forEach(e => {
    if (e.isIntersecting) { play(e.target); io.unobserve(e.target); }
  }), { rootMargin: '0px 0px -50% 0px', threshold: 0 });
  chapters.forEach(ch => io.observe(ch));
}

function driveTracker(chapters) {
  const bar = $('#drive'), field = $('#driveField'), ball = $('#driveBall'), pop = $('#drivePop');
  const PAD = 5; // end zones take 5% each side
  const marks = chapters.map(ch => {
    const m = document.createElement('button');
    m.className = 'drive-mark'; m.type = 'button';
    m.title = ch.dataset.chapter; m.setAttribute('aria-label', 'Jump to ' + ch.dataset.chapter);
    m.addEventListener('click', () => ch.scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth' }));
    field.appendChild(m);
    return { ch, m, passed: false };
  });
  let range = 1, top0 = 0;
  const layout = () => {
    top0 = $('#story').offsetTop - innerHeight * 0.3;
    range = Math.max(1, document.documentElement.scrollHeight - innerHeight - top0);
    marks.forEach(o => { o.pos = Math.min(1, Math.max(0, (o.ch.offsetTop - innerHeight * 0.3 - top0) / range)); o.m.style.left = (PAD + o.pos * (100 - 2 * PAD)) + '%'; });
  };
  let popTimer;
  const flash = text => {
    if (reduceMotion) return;
    pop.textContent = text;
    pop.classList.remove('on'); void pop.offsetWidth; pop.classList.add('on');
    clearTimeout(popTimer); popTimer = setTimeout(() => pop.classList.remove('on'), 1300);
  };
  let ticking = false, wasTD = false;
  const update = () => {
    ticking = false;
    const y = scrollY;
    const p = Math.min(1, Math.max(0, (y - top0) / range));
    bar.classList.toggle('show', y > $('#story').offsetTop - innerHeight * 0.5);
    const left = PAD + p * (100 - 2 * PAD);
    ball.style.left = left + '%'; pop.style.left = left + '%';
    marks.forEach((o, i) => {
      const now = p >= o.pos - 0.002;
      if (now && !o.passed && i > 0) flash('First down!');
      o.passed = now; o.m.classList.toggle('passed', now);
    });
    const td = p > 0.995;
    if (td && !wasTD) flash('Touchdown!');
    wasTD = td;
  };
  addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(update); } }, { passive: true });
  addEventListener('resize', () => { layout(); update(); });
  layout();
  marks.forEach(o => { o.passed = (scrollY - top0) / range >= o.pos; });
  update();
  // relayout after the team report opens/closes and fonts settle
  new ResizeObserver(() => layout()).observe($('#story'));
}

function method() {
  const v = D.validation;
  $('#valText').textContent = `On 2026 plays, it lands within ${pts(v.mean_abs_gap_vs_nflverse)} points of nflverse's estimate on average.`;
  $('#updated').textContent = new Date(D.updated + 'T12:00:00').toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' });
}
})();
