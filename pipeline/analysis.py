"""The Couch Was Right: data pipeline.

Downloads five seasons of nflverse play-by-play, trains a win-probability model
(distilled from nflverse's vegas_wp), a 4th-down conversion model, a field-goal
model and empirical punt/kickoff outcomes, then grades every current-season
fourth down (go / punt / field goal) and writes public/data/story.json.

Run:  python3 pipeline/analysis.py
Env:  PBP_CACHE  where downloads are cached (default /tmp/pbp)
      STORY_OUT  output path (default public/data/story.json)
      REFRESH=1  re-download even if cached

Docs: docs/methodology.md (the model), docs/data-schema.md (the output).
"""
import pandas as pd, numpy as np, json, warnings, os, urllib.request, sys
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss, brier_score_loss
warnings.filterwarnings('ignore')

import datetime
_today = datetime.date.today()
CUR = _today.year if _today.month >= 9 else _today.year - 1   # NFL season year
YRS = list(range(CUR - 4, CUR + 1))
CACHE = os.environ.get('PBP_CACHE', '/tmp/pbp')
OUT = os.environ.get('STORY_OUT', 'public/data/story.json')
os.makedirs(CACHE, exist_ok=True)
COLS = ['game_id', 'play_id', 'season', 'season_type', 'week', 'game_date', 'posteam', 'defteam', 'home_team', 'away_team',
        'spread_line', 'qtr', 'down', 'ydstogo', 'yardline_100', 'score_differential', 'game_seconds_remaining',
        'half_seconds_remaining', 'posteam_timeouts_remaining', 'defteam_timeouts_remaining', 'result', 'vegas_wp',
        'play_type', 'first_down', 'touchdown', 'td_team', 'yards_gained', 'kick_distance', 'field_goal_result',
        'home_coach', 'away_coach', 'desc', 'time', 'home_score', 'away_score', 'posteam_score', 'defteam_score']
def load(y):
    p = f'{CACHE}/pbp_{y}.parquet'
    if not os.path.exists(p) or os.environ.get('REFRESH') == '1':
        url = f'https://github.com/nflverse/nflverse-data/releases/download/pbp/play_by_play_{y}.parquet'
        print('downloading', url, flush=True)
        urllib.request.urlretrieve(url, p)
    return pd.read_parquet(p, columns=COLS)
frames = []
for y in YRS:
    try:
        frames.append(load(y))
    except Exception as e:  # current season file may not exist yet in early September
        print('skipping', y, e, flush=True)
D = pd.concat(frames, ignore_index=True)
SEASON = int(D.season.max())
print('grading season', SEASON, flush=True)
D = D.sort_values(['game_id', 'play_id']).reset_index(drop=True)
D['home'] = (D.posteam == D.home_team).astype(int)
D['spread'] = np.where(D.home == 1, D.spread_line, -D.spread_line)
D['sh'] = (D.qtr >= 3).astype(int)
train_years = [y for y in YRS if y < SEASON]

# ---------------- Win probability model ----------------
FEATS = ['sd', 'gsr', 'hsr', 'sh', 'yl', 'down', 'ttg', 'pto_l', 'dto_l', 'spread', 'home', 'sd_time', 'spread_time']
MONO = [1, 0, 0, 0, -1, -1, -1, 1, -1, 1, 0, 1, 1]

def feats(s):
    s = s.copy()
    s['sd_time'] = s.sd / np.sqrt(s.gsr / 60.0 + 1.0)
    s['spread_time'] = s.spread * s.gsr / 3600.0
    # timeouts only matter for the game late in the 2nd half; elsewhere treat as full
    late = (s.sh == 1) & (s.hsr <= 600)
    s['pto_l'] = np.where(late, s.pto, 3)
    s['dto_l'] = np.where(late, s.dto, 3)
    return s[FEATS]

P = D[D.posteam.notna() & D.down.notna() & (D.qtr <= 4) & D.result.notna() & D.yardline_100.notna()].copy()
P = P.rename(columns={'score_differential': 'sd', 'game_seconds_remaining': 'gsr', 'half_seconds_remaining': 'hsr',
                      'yardline_100': 'yl', 'ydstogo': 'ttg', 'posteam_timeouts_remaining': 'pto',
                      'defteam_timeouts_remaining': 'dto'})
P = P[P.sd.notna() & P.spread.notna()]
P['margin'] = np.where(P.home == 1, P.result, -P.result)
P = P[P.margin != 0]
P['win'] = (P.margin > 0).astype(int)
from sklearn.ensemble import HistGradientBoostingRegressor
# Distill nflverse's pre-play vegas_wp into a model we can evaluate at hypothetical states.
# Targets are pre-play estimates (no outcomes), so 2026 plays can be included without leakage.
Pw = P[P.vegas_wp.between(0.005, 0.995)]
tr = Pw.sample(n=min(len(Pw), 260000), random_state=7)
te = P[P.season == SEASON]
lg = np.log(tr.vegas_wp / (1 - tr.vegas_wp))
wpm = HistGradientBoostingRegressor(max_iter=500, learning_rate=0.08, max_leaf_nodes=48, min_samples_leaf=200,
                                    monotonic_cst=MONO, random_state=7)
wpm.fit(feats(tr), lg)
ph = 1 / (1 + np.exp(-wpm.predict(feats(te))))
val = {
    'ours_logloss': round(log_loss(te.win, ph), 4),
    'nflverse_vegas_logloss': round(log_loss(te.win, te.vegas_wp.clip(1e-4, 1 - 1e-4).fillna(0.5)), 4),
    'ours_brier': round(brier_score_loss(te.win, ph), 4),
    'nflverse_vegas_brier': round(brier_score_loss(te.win, te.vegas_wp.fillna(0.5)), 4),
    'mean_abs_gap_vs_nflverse': round(float(np.nanmean(np.abs(ph - te.vegas_wp))), 4),
    'n_plays_2026': int(len(te)),
}
print('WP validation on 2026 (held out):', val)

def wp(states):
    return 1 / (1 + np.exp(-wpm.predict(feats(states))))

# ---------------- Conversion model ----------------
C = D[D.down.isin([3, 4]) & D.play_type.isin(['run', 'pass']) & (D.ydstogo <= 20) & (D.qtr <= 4)
      & D.season.isin(train_years) & D.vegas_wp.between(0.05, 0.95) & (D.half_seconds_remaining > 120)].copy()
C['succ'] = ((C.first_down == 1) | ((C.touchdown == 1) & (C.td_team == C.posteam))).astype(int)

def cfeat(ttg, yl, down4, spread):
    ttg = np.asarray(ttg, float); yl = np.asarray(yl, float)
    return np.column_stack([np.log(ttg), (ttg <= 1).astype(float), yl / 100, (yl / 100) ** 2,
                            (ttg >= yl).astype(float), np.asarray(down4, float), np.asarray(spread, float) / 10])

cm = LogisticRegression(max_iter=2000).fit(cfeat(C.ydstogo, C.yardline_100, C.down == 4, C.spread.fillna(0)), C.succ)
def p_conv(ttg, yl, spread):
    return cm.predict_proba(cfeat(ttg, yl, np.ones(len(np.atleast_1d(ttg))), spread))[:, 1]

# gain beyond the line to gain on successful conversions
Cs = C[C.succ == 1].copy()
Cs['extra'] = (Cs.yards_gained - Cs.ydstogo).clip(lower=0)
QS = np.linspace(0.05, 0.95, 19)
def bucket(t):
    return np.select([t <= 1, t <= 2, t <= 3, t <= 6, t <= 10], [0, 1, 2, 3, 4], 5)
Cs['b'] = bucket(Cs.ydstogo.values)
EXTRA = {b: np.quantile(g.extra, QS) for b, g in Cs.groupby('b')}

# ---------------- Field goal model ----------------
F = D[(D.play_type == 'field_goal') & D.season.isin(train_years) & D.kick_distance.notna()]
fm = LogisticRegression(max_iter=2000).fit(np.column_stack([F.kick_distance / 10, (F.kick_distance / 10) ** 2]),
                                           (F.field_goal_result == 'made').astype(int))
def p_fg(dist):
    dist = np.asarray(dist, float)
    p = fm.predict_proba(np.column_stack([dist / 10, (dist / 10) ** 2]))[:, 1]
    return np.where(dist > 68, 0.0, p)

# ---------------- Punt & kickoff outcomes ----------------
S = D[(D.posteam.notna()) & (D.down.notna() | D.play_type.isin(['kickoff']))].copy()
S['n_pos'] = S.groupby('game_id').posteam.shift(-1)
S['n_down'] = S.groupby('game_id').down.shift(-1)
S['n_yl'] = S.groupby('game_id').yardline_100.shift(-1)
pu = S[(S.play_type == 'punt') & S.season.isin(train_years) & (S.n_pos == S.defteam) & (S.n_down == 1)]
pu = pu.assign(b=(pu.yardline_100 // 5).clip(6, 19))
PUNT = {b: np.quantile(g.n_yl, np.linspace(0.05, 0.95, 10)) for b, g in pu.groupby('b')}
ko = S[(S.play_type == 'kickoff') & (S.season == SEASON) & (S.n_pos == S.posteam) & (S.n_down == 1)]
KO_YL = float(ko.n_yl.median()) if len(ko) else 70.0
print('kickoff start yl', KO_YL, 'punt bins', sorted(PUNT))

# ---------------- Decision evaluation ----------------
def evaluate(base):
    """base: DataFrame with sd,gsr,hsr,sh,yl,ttg,pto,dto,spread,home. Returns wp_go, wp_fg, wp_punt."""
    n = len(base)
    rows, tags = [], []
    def add(st, idx, kind, w):
        st = st.copy(); st['gsr'] = st.gsr.clip(lower=1); st['hsr'] = st.hsr.clip(lower=1)
        rows.append(st); tags.append(pd.DataFrame({'i': idx, 'kind': kind, 'w': w}))
    idx = np.arange(n)
    b = base.reset_index(drop=True)
    def flip(src, new_yl, sd_new, t):
        return pd.DataFrame({'sd': -sd_new, 'gsr': src.gsr - t, 'hsr': src.hsr - t, 'sh': src.sh,
                             'yl': new_yl, 'down': 1, 'ttg': np.minimum(10, new_yl), 'pto': src.dto, 'dto': src.pto,
                             'spread': -src.spread, 'home': 1 - src.home})
    pc = p_conv(b.ttg.values, b.yl.values, b.spread.fillna(0).values)
    # GO success: quantiles of extra yards
    bk = bucket(b.ttg.values)
    for qi in range(len(QS)):
        extra = np.array([EXTRA[k][qi] for k in bk])
        new_yl = b.yl.values - (b.ttg.values + extra)
        td = new_yl <= 0
        ny = np.clip(new_yl, 1, 99)
        same = pd.DataFrame({'sd': b.sd, 'gsr': b.gsr - 6, 'hsr': b.hsr - 6, 'sh': b.sh, 'yl': ny, 'down': 1,
                             'ttg': np.minimum(10, ny), 'pto': b.pto, 'dto': b.dto, 'spread': b.spread, 'home': b.home})
        tdst = flip(b, np.full(n, KO_YL), b.sd + 7, 12)
        st = same.copy(); st.loc[td, :] = tdst.loc[td, :].values
        add(st, idx, np.where(td, 'go_s_flip', 'go_s'), pc / len(QS))
    # GO fail
    add(flip(b, 100 - b.yl.values, b.sd, 6), idx, 'go_f_flip', 1 - pc)
    # FG
    dist = b.yl.values + 17
    pf = p_fg(dist)
    add(flip(b, np.full(n, KO_YL), b.sd + 3, 10), idx, 'fg_m_flip', pf)
    add(flip(b, np.minimum(80, 100 - (b.yl.values + 7)), b.sd, 5), idx, 'fg_x_flip', 1 - pf)
    # PUNT
    pb = np.clip(b.yl.values // 5, 6, 19)
    for qi in range(10):
        opp = np.array([PUNT[k][qi] for k in pb])
        add(flip(b, np.clip(opp, 1, 99), b.sd, 8), idx, 'punt_flip', np.full(n, 0.1))
    ST = pd.concat(rows, ignore_index=True); TG = pd.concat(tags, ignore_index=True)
    w = wp(ST.astype(float))
    TG['v'] = np.where(TG.kind.str.endswith('flip'), 1 - w, w) * TG.w
    TG['opt'] = TG.kind.str.split('_').str[0]
    out = TG.groupby(['i', 'opt']).v.sum().unstack()
    res = pd.DataFrame({'wp_go': out['go'].values, 'wp_fg': out['fg'].values, 'wp_punt': out['punt'].values})
    res['p_conv'] = pc; res['p_fg'] = pf
    return res

# ---------------- All 4th downs 2022-2026 ----------------
Q = D[(D.season_type == 'REG') & (D.down == 4) & D.play_type.isin(['run', 'pass', 'punt', 'field_goal']) & (D.qtr <= 4)
      & (D.game_seconds_remaining > 120) & (D.half_seconds_remaining > 20)].copy()
Q = Q[Q.score_differential.notna() & Q.spread.notna() & Q.vegas_wp.between(0.02, 0.98)]
Q['choice'] = Q.play_type.map({'run': 'go', 'pass': 'go', 'punt': 'punt', 'field_goal': 'fg'})
base = pd.DataFrame({'sd': Q.score_differential, 'gsr': Q.game_seconds_remaining, 'hsr': Q.half_seconds_remaining,
                     'sh': Q.sh, 'yl': Q.yardline_100, 'ttg': Q.ydstogo, 'pto': Q.posteam_timeouts_remaining,
                     'dto': Q.defteam_timeouts_remaining, 'spread': Q.spread, 'home': Q.home}).astype(float)
R = evaluate(base)
bw = wp(base.assign(down=4.0))
print('mean |our wp - nflverse vegas_wp| on graded 4th downs:', round(float(np.mean(np.abs(bw - Q.vegas_wp.values))), 4), flush=True)
Q = Q.reset_index(drop=True)
Q = pd.concat([Q, R], axis=1)
# a field goal from beyond ~63 yards is not a real option
Q.loc[Q.yardline_100 + 17 > 63, 'wp_fg'] = np.nan
Q.loc[Q.yardline_100 < 30, 'wp_punt'] = np.nan
opts = Q[['wp_go', 'wp_fg', 'wp_punt']]
Q['best'] = opts.idxmax(axis=1).str.replace('wp_', '')
Q['wp_best'] = opts.max(axis=1)
Q['wp_choice'] = np.select([Q.choice == 'go', Q.choice == 'fg', Q.choice == 'punt'], [Q.wp_go, Q.wp_fg, Q.wp_punt])
Q['wp_choice'] = Q.wp_choice.fillna(Q[['wp_go', 'wp_fg', 'wp_punt']].min(axis=1))
Q['cost'] = (Q.wp_best - Q.wp_choice).clip(lower=0)
Q['go_edge'] = Q.wp_go - Q[['wp_fg', 'wp_punt']].max(axis=1)
Q['coach'] = np.where(Q.posteam == Q.home_team, Q.home_coach, Q.away_coach)

# sanity checks at neutral states
def neutral(yl, ttg, sd=0, gsr=2700, hsr=900):
    return pd.DataFrame({'sd': [sd], 'gsr': [gsr], 'hsr': [hsr], 'sh': [0], 'yl': [yl], 'ttg': [ttg], 'pto': [3],
                         'dto': [3], 'spread': [0], 'home': [1]}).astype(float)
for yl, t in [(50, 1), (70, 1), (60, 4), (75, 10), (35, 4), (5, 2), (30, 8), (45, 2)]:
    r = evaluate(neutral(yl, t)).iloc[0]
    print(f'4th&{t} at yl{yl}: go {r.wp_go:.3f} fg {r.wp_fg:.3f} punt {r.wp_punt:.3f} pconv {r.p_conv:.2f}')

# ---------------- Story outputs (2026) ----------------
Y = Q[Q.season == SEASON].copy()
CLEAR = 0.02
_arr = np.where(np.isnan(Y[['wp_go', 'wp_fg', 'wp_punt']].values), -1.0, Y[['wp_go', 'wp_fg', 'wp_punt']].values)
_srt = np.sort(_arr, axis=1)
Y['clarity'] = _srt[:, -1] - _srt[:, -2]

def fieldtxt(r):
    yl = int(r.yardline_100)
    if yl == 50: return 'midfield'
    return f'own {100 - yl}' if yl > 50 else f'{r.defteam} {yl}'
def clock(r):
    return f"Q{int(r.qtr)} {r.time}"
def scoretxt(sd):
    sd = int(sd)
    return 'Tied' if sd == 0 else (f'Up {sd}' if sd > 0 else f'Down {-sd}')
def short_desc(s):
    s = str(s)
    return s[:170] + ('…' if len(s) > 170 else '')

def rec(r):
    return {
        'id': f"{r.game_id}_{int(r.play_id)}", 'week': int(r.week), 'team': r.posteam, 'opp': r.defteam,
        'coach': r.coach, 'home': bool(r.home), 'clock': clock(r), 'qtr': int(r.qtr), 'score': scoretxt(r.score_differential),
        'sd': int(r.score_differential),
        'ps': None if pd.isna(r.posteam_score) else int(r.posteam_score),
        'ds': None if pd.isna(r.defteam_score) else int(r.defteam_score), 'ttg': int(r.ydstogo), 'yl': int(r.yardline_100), 'field': fieldtxt(r),
        'choice': r.choice, 'best': r.best,
        'go': None if pd.isna(r.wp_go) else round(float(r.wp_go), 4),
        'fg': None if pd.isna(r.wp_fg) else round(float(r.wp_fg), 4),
        'punt': None if pd.isna(r.wp_punt) else round(float(r.wp_punt), 4),
        'pconv': round(float(r.p_conv), 3), 'cost': round(float(r.cost), 4), 'desc': short_desc(r.desc),
        'converted': None if r.choice != 'go' else bool((r.first_down == 1) or (r.touchdown == 1 and r.td_team == r.posteam)),
    }

# Final scores per game (completed)
G = D[D.season == SEASON].groupby('game_id').agg(home=('home_team', 'first'), away=('away_team', 'first'),
                                               week=('week', 'first'), hs=('home_score', 'max'), as_=('away_score', 'max'),
                                               result=('result', 'first')).reset_index()
G = G[G.result.notna()]
rows = []
for g in G.itertuples():
    rows.append({'team': g.home, 'game_id': g.game_id, 'week': g.week, 'opp': g.away, 'pf': g.hs, 'pa': g.as_})
    rows.append({'team': g.away, 'game_id': g.game_id, 'week': g.week, 'opp': g.home, 'pf': g.as_, 'pa': g.hs})
TG = pd.DataFrame(rows)
TG['res'] = np.select([TG.pf > TG.pa, TG.pf < TG.pa], ['W', 'L'], 'T')
gt = Y.groupby(['posteam', 'game_id']).cost.sum().rename('tax').reset_index().rename(columns={'posteam': 'team'})
TG = TG.merge(gt, on=['team', 'game_id'], how='left').fillna({'tax': 0})

teams = {}
for t, g in Y.groupby('posteam'):
    tg = TG[TG.team == t].sort_values('week')
    w = int((tg.res == 'W').sum()); l = int((tg.res == 'L').sum()); ti = int((tg.res == 'T').sum())
    clear_go = g[g.go_edge >= CLEAR]
    worst = g.sort_values('cost', ascending=False).head(5)
    bold = g[(g.choice == 'go') & (g.go_edge >= CLEAR)].sort_values('go_edge', ascending=False).head(3)
    given = tg[(tg.res != 'W') & (tg.tax >= 0.08)].sort_values('tax', ascending=False)
    teams[t] = {
        'team': t, 'coaches': g.coach.value_counts().index.tolist(), 'decisions': int(len(g)),
        'tax': round(float(g.cost.sum()), 3), 'wins': w, 'losses': l, 'ties': ti,
        'clear_go': int(len(clear_go)), 'went_clear': int((clear_go.choice == 'go').sum()),
        'go_attempts': int((g.choice == 'go').sum()),
        'right_calls': int((g.cost < 0.005).sum()),
        'weekly': [{'week': int(r.week), 'opp': r.opp, 'res': r.res, 'pf': int(r.pf), 'pa': int(r.pa), 'tax': round(float(r.tax), 4)}
                   for r in tg.itertuples()],
        'worst': [rec(r) for r in worst.itertuples()],
        'pool': [rec(r) for r in g[(g.clarity >= 0.015) & (g.clarity < 0.5)].sort_values('clarity', ascending=False).head(12).itertuples()],
        'bold': [rec(r) for r in bold.itertuples()],
        'given': [{'week': int(r.week), 'opp': r.opp, 'pf': int(r.pf), 'pa': int(r.pa), 'res': r.res, 'tax': round(float(r.tax), 4)}
                  for r in given.itertuples()],
    }

# Coaches (a coach may span teams; keep by team primary coach)
coach_rows = []
for c, g in Y.groupby('coach'):
    cg = g[g.go_edge >= CLEAR]
    coach_rows.append({'coach': c, 'team': g.posteam.mode()[0], 'decisions': int(len(g)), 'tax': round(float(g.cost.sum()), 3),
                       'clear_go': int(len(cg)), 'went_clear': int((cg.choice == 'go').sum()),
                       'go_attempts': int((g.choice == 'go').sum())})

# Couch stats: situations where the math said GO clearly and coach kicked
yell = Y[(Y.go_edge >= CLEAR)]
couch = {
    'clear_go_spots': int(len(yell)),
    'coach_kicked': int((yell.choice != 'go').sum()),
    'wins_left': round(float(Y.cost.sum()), 2),
    'wins_left_kicking': round(float(Y[Y.choice != 'go'].cost.sum()), 2),
    'wins_left_going': round(float(Y[Y.choice == 'go'].cost.sum()), 2),
    'decisions': int(len(Y)), 'weeks': int(Y.week.max()),
    'games_given': int(((TG.res != 'W') & (TG.tax >= 0.08)).sum()),
    'avg_edge_when_kicked': round(float(yell[yell.choice != 'go'].go_edge.mean()), 4),
}
# Quiz: memorable, clear-cut 2026 moments
cand = Y[(Y.qtr >= 2) & (Y.score_differential.abs() <= 10)].copy()
cand['clarity'] = cand.wp_best - cand[['wp_go', 'wp_fg', 'wp_punt']].apply(lambda r: sorted([x for x in r if pd.notna(x)])[-2] if r.notna().sum() > 1 else 0, axis=1)
qz = pd.concat([
    cand[(cand.choice != cand.best) & (cand.clarity >= 0.03)].sort_values('cost', ascending=False).head(14),
    cand[(cand.choice == 'go') & (cand.best == 'go') & (cand.clarity >= 0.03)].sort_values('clarity', ascending=False).head(6),
    cand[(cand.choice == 'punt') & (cand.best == 'punt') & (cand.clarity >= 0.05)].sample(n=2, random_state=3) if len(cand[(cand.choice == 'punt') & (cand.best == 'punt') & (cand.clarity >= 0.05)]) >= 2 else cand.head(0),
])
quiz = [rec(r) for r in qz.drop_duplicates('play_id').itertuples()]

# Field map: neutral game state, recommendation per yardline x distance; plus actual league go rate 2026
grid = []
gb = []
for yl in range(1, 100):
    for t in range(1, 11):
        if t > yl: continue
        gb.append((yl, t))
GB = pd.DataFrame(gb, columns=['yl', 'ttg'])
nb = pd.DataFrame({'sd': 0, 'gsr': 2400, 'hsr': 600, 'sh': 0, 'yl': GB.yl, 'ttg': GB.ttg, 'pto': 3, 'dto': 3, 'spread': 0, 'home': 1}).astype(float)
GR = evaluate(nb)
GR.loc[GB.yl + 17 > 63, 'wp_fg'] = np.nan
GR.loc[GB.yl < 30, 'wp_punt'] = np.nan
GB = pd.concat([GB, GR], axis=1)
GB['best'] = GB[['wp_go', 'wp_fg', 'wp_punt']].idxmax(axis=1).str.replace('wp_', '')
GB['edge'] = GB.wp_go - GB[['wp_fg', 'wp_punt']].max(axis=1)
Yn = Y.assign(ylb=(Y.yardline_100 // 5) * 5, tb=Y.ydstogo.clip(upper=10))
act = Yn.groupby(['ylb', 'tb']).agg(n=('choice', 'size'), go=('choice', lambda s: (s == 'go').mean())).reset_index()
fieldmap = {
    'cells': [{'yl': int(r.yl), 'ttg': int(r.ttg), 'best': r.best, 'edge': round(float(r.edge), 4)} for r in GB.itertuples()],
    'actual': [{'ylb': int(r.ylb), 'ttg': int(r.tb), 'n': int(r.n), 'go': round(float(r.go), 3)} for r in act.itertuples()],
}

# Trend: share of clear-go spots where teams went, by season
trend = []
for s_, g in Q.groupby('season'):
    cg = g[g.go_edge >= CLEAR]
    team_games = 2 * g.game_id.nunique()
    trend.append({'season': int(s_), 'clear_go': int(len(cg)), 'went': round(float((cg.choice == 'go').mean()), 3),
                  'tax_per_team_season': round(float(g.cost.sum() / team_games * 17), 3)})

LW = int(Y.week.max())
_lw = Y[Y.week == LW]
latest = {'week': LW,
          'worst': [rec(r) for r in _lw.sort_values('cost', ascending=False).head(3).itertuples()],
          'brave': [rec(r) for r in _lw[(_lw.choice == 'go') & (_lw.go_edge >= CLEAR)].sort_values('go_edge', ascending=False).head(1).itertuples()]}

def next_games():
    # Free nflverse schedule data (Lee Sharpe's nfldata). Never fail the build over it.
    try:
        p = f'{CACHE}/games.csv'
        urllib.request.urlretrieve('https://github.com/nflverse/nfldata/raw/master/data/games.csv', p)
        S_ = pd.read_csv(p)
        S_ = S_[(S_.season == SEASON) & (S_.game_type == 'REG') & S_.result.isna()].sort_values(['week', 'gameday'])
        res = {}
        for t in teams:
            g_ = S_[(S_.home_team == t) | (S_.away_team == t)]
            if len(g_):
                r = g_.iloc[0]
                res[t] = {'week': int(r.week), 'opp': r.away_team if r.home_team == t else r.home_team,
                          'home': bool(r.home_team == t), 'date': str(r.gameday),
                          'time': None if pd.isna(r.gametime) else str(r.gametime)}
        print('next games for', len(res), 'teams', flush=True)
        return res
    except Exception as e:
        print('schedule unavailable:', e, flush=True)
        return {}

out = {'season': SEASON, 'latest': latest, 'next': next_games(), 'updated': str(D[D.season == SEASON].game_date.max()), 'validation': val, 'couch': couch, 'teams': teams,
       'coaches': coach_rows, 'quiz': quiz, 'fieldmap': fieldmap, 'trend': trend,
       'worst_league': [rec(r) for r in Y.sort_values('cost', ascending=False).head(12).itertuples()],
       'bravest': [rec(r) for r in Y[(Y.choice == 'go')].sort_values('go_edge', ascending=False).head(8).itertuples()],
       'ko_yl': KO_YL}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(out, open(OUT, 'w'), separators=(',', ':'), default=lambda o: None if pd.isna(o) else str(o))
print('couch', couch)
print('trend', trend)
cr = sorted(coach_rows, key=lambda r: -r['tax'])
for r in cr[:6] + cr[-6:]: print(r)
print('quiz n', len(quiz))
for r in out['worst_league'][:6]: print(r['week'], r['team'], r['opp'], r['clock'], r['score'], r['ttg'], r['field'], r['choice'], r['best'], r['cost'])
