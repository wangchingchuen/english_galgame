// app.js — game client for "Study Abroad" (campus menu + supermarket / classroom scenes)
import { renderNpc, renderBackground, renderCounter, renderGroup, GROUP_CAST, leafIcon, setScenePerson } from './art.js';

const $ = (s) => document.querySelector(s);
const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const money = (n) => `$${(Number(n) || 0).toFixed(2)}`;
const signed = (n) => `${n > 0 ? '+' : n < 0 ? '−' : '±'}${Math.abs(n)}`;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const store = {
  get(k) { try { return localStorage.getItem(k); } catch { return null; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch {} },
};

/** "離開超市 End scene" → ["離開超市", "End scene"]; pure English → ["", "End scene"]. */
function splitLabel(label) {
  const s = String(label ?? '').trim();
  const m = s.match(/^(.*?[^\x00-\x7f][^A-Za-z]*?)\s+([A-Za-z].*)$/);
  return m ? [m[1].trim(), m[2].trim()] : (/[^\x00-\x7f]/.test(s) ? [s, ''] : ['', s]);
}
const labelHtml = (label) => { const [zh, en] = splitLabel(label); return zh && en ? `${esc(zh)} <span class="en">${esc(en)}</span>` : esc(zh || en); };

const el = {
  bg: $('#bg'), maya: $('#maya'), counter: $('#counter'),
  hud: $('#hud'), hudToggle: $('#hudToggle'), hudGoal: $('#hudGoal'), hudSummary: $('#hudSummary'),
  objTitle: $('#objTitle'), objList: $('#objList'), walletRow: $('#walletRow'), money: $('#money'),
  panelSec: $('#panelSec'), panelTitle: $('#panelTitle'), panelBody: $('#panelBody'), panelTotalRow: $('#panelTotalRow'), panelTotal: $('#panelTotal'),
  handoutBtn: $('#handoutBtn'), endBtn: $('#endBtn'),
  handout: $('#handout'), handoutTitle: $('#handoutTitle'), handoutBody: $('#handoutBody'), qmHandout: $('#qmHandout'),
  trace: $('#trace'), traceList: $('#traceList'), tokInfo: $('#tokInfo'),
  dialog: $('#dialog'), nameplate: $('#nameplate'), dlgText: $('#dlgText'), nextMark: $('#nextMark'),
  logBtn: $('#logBtn'), ttsBtn: $('#ttsBtn'), traceBtn: $('#traceBtn'),
  inputBar: $('#inputBar'), textIn: $('#textIn'), sendBtn: $('#sendBtn'), micBtn: $('#micBtn'), hint: $('#hint'),
  title: $('#title'), providerSel: $('#providerSel'), voiceSel: $('#voiceSel'), voicePreview: $('#voicePreview'), startBtn: $('#startBtn'), connStatus: $('#connStatus'),
  menu: $('#menu'), menuDay: $('#menuDay'), menuExam: $('#menuExam'), menuEvent: $('#menuEvent'), menuNews: $('#menuNews'), menuWeek: $('#menuWeek'), profileBox: $('#profileBox'), sceneCards: $('#sceneCards'), endDayBtn: $('#endDayBtn'), newGameBtn: $('#newGameBtn'),
  logOverlay: $('#logOverlay'), logList: $('#logList'),
  evaluating: $('#evaluating'), evalText: $('#evalText'), endingScreen: $('#endingScreen'), endingCard: $('#endingCard'), result: $('#result'), resultCard: $('#resultCard'),
  connBanner: $('#connBanner'), reconnectBtn: $('#reconnectBtn'), toasts: $('#toasts'),
};

const game = {
  ws: null,
  connected: false,
  providers: [],
  provider: store.get('mcm_provider'),
  started: false,     // left the title screen (menu has been requested at least once)
  scenes: [],         // from the last `menu`
  lastDay: null,
  sceneId: 'supermarket',
  scene: null,        // last `scene` message
  npcName: 'Maya',
  artScene: null,     // scene currently drawn
  artBoard: '',       // classroom whiteboard / party banner currently drawn (weekly)
  awaitingScene: false,
  inGame: false,
  waiting: false,     // waiting for the NPC's reply
  sceneOver: false,
  finished: false,
  ending: false,      // "end" sent
  resultShown: false,
  emotion: 'neutral',
  money: null,
  panelRows: new Set(),
  objTitle: '',
  handout: null,
  backlog: [],
  turn: 0,
  tokTurn: 0,
  tokTotal: 0,
  tts: false,
  ttsInfo: null,      // server-side neural TTS (Kokoro): { available, voices, default }
  voice: null,
  lineId: 0,
};

// ---------- art ----------
$('#titleLeaf').innerHTML = leafIcon(64);
$('#menuLeaf').innerHTML = leafIcon(52);
setScene('supermarket');

function setScene(id, board = null, variant = '') {
  const boardKey = (board ? board.slide : '') + '|' + (variant || '');   // 上課：每週的白板；派對：每週的布條；約會：每週的地點
  if (id === game.artScene && boardKey === game.artBoard) return;
  game.artScene = id;   // 立繪也用這個當場景 id，不能加別的東西
  game.artBoard = boardKey;
  el.bg.innerHTML = renderBackground(id, { board: board || undefined, variant: variant || undefined });
  el.counter.innerHTML = renderCounter(id, variant || undefined);
  el.maya.dataset.scene = id;
  game.emotion = null;
  game.groupEmo = {};
  game.groupSpeaking = null;
  setEmotion('neutral', false);
}

/** Group scenes (party, group work): each person keeps their own face; `name` = who is talking now. */
function setGroupEmotion(emotion, bounce, name) {
  const id = name ? name.toLowerCase() : null;
  if (id && GROUP_CAST[game.artScene].includes(id)) {
    // the others stop posing (thinking hand on chin) while someone else talks
    for (const p of Object.keys(game.groupEmo)) if (p !== id && game.groupEmo[p] === 'thinking') game.groupEmo[p] = 'neutral';
    game.groupEmo[id] = emotion;
    game.groupSpeaking = id;
  } else if (name === undefined) { // scene start / result screen: everyone together
    for (const p of GROUP_CAST[game.artScene]) game.groupEmo[p] = emotion;
    game.groupSpeaking = null;
  } else {
    return; // "thinking" while waiting: nobody has been picked yet, keep the faces
  }
  const key = JSON.stringify([game.groupEmo, game.groupSpeaking]);
  if (key === game.emotion && el.maya.firstChild) return;
  game.emotion = key;
  renderGroup(game.artScene, game.groupEmo, game.groupSpeaking, el.maya);
  if (bounce && id) {
    const svg = el.maya.querySelector('.group-svg.speaking');
    if (svg) svg.classList.add('bounce');
  }
}

function setEmotion(emotion, bounce = true, name) {
  if (GROUP_CAST[game.artScene]) return setGroupEmotion(emotion, bounce, name);
  const changed = emotion !== game.emotion || !el.maya.firstChild;
  game.emotion = emotion;
  if (!changed) return;
  renderNpc(game.artScene, emotion, el.maya);
  if (bounce) {
    el.maya.classList.remove('bounce');
    void el.maya.offsetWidth; // restart animation
    el.maya.classList.add('bounce');
  }
}
el.maya.addEventListener('animationend', (e) => { if (e.target === el.maya) el.maya.classList.remove('bounce'); });

// ---------- toasts ----------
function toast(msg, kind = '', ms = 3800) {
  const t = document.createElement('div');
  t.className = `toast ${kind}`;
  t.textContent = msg;
  el.toasts.appendChild(t);
  while (el.toasts.children.length > 4) el.toasts.firstChild.remove();
  setTimeout(() => { t.classList.add('out'); setTimeout(() => t.remove(), 420); }, ms);
}

// ---------- WebSocket ----------
function connect() {
  if (game.ws && (game.ws.readyState === WebSocket.OPEN || game.ws.readyState === WebSocket.CONNECTING)) return;
  const url = `${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws`;
  el.connStatus.textContent = '連線中… Connecting';
  let ws;
  try { ws = new WebSocket(url); } catch (e) { onClosed(); return; }
  game.ws = ws;
  ws.onopen = () => {
    game.connected = true;
    el.connBanner.hidden = true;
    el.connStatus.textContent = '已連線 Connected';
    updateMenuButtons();
  };
  ws.onmessage = (ev) => {
    let msg;
    try { msg = JSON.parse(ev.data); } catch { console.warn('bad message', ev.data); return; }
    try { handle(msg); } catch (e) { console.error(e); }
  };
  ws.onclose = () => { if (game.ws === ws) onClosed(); };
  ws.onerror = () => {};
}

function onClosed() {
  const wasConnected = game.connected;
  game.connected = false;
  game.ws = null;
  el.startBtn.disabled = true;
  el.connStatus.textContent = '無法連線伺服器 Cannot reach server';
  el.connBanner.hidden = false;
  if (wasConnected) toast('連線中斷 Connection lost', 'err');
  if (game.waiting) { game.waiting = false; hideThinking(); }
  updateInputState();
  updateMenuButtons();
}

function send(obj) {
  if (!game.ws || game.ws.readyState !== WebSocket.OPEN) {
    toast('尚未連線 Not connected', 'err');
    el.connBanner.hidden = false;
    return false;
  }
  game.ws.send(JSON.stringify(obj));
  return true;
}

el.reconnectBtn.addEventListener('click', () => { game.reconnecting = true; connect(); });

// ---------- message handling ----------
function isGroupScene() { return !!(game.scene && Array.isArray(game.scene.cast)); }

function handle(msg) {
  switch (msg.type) {
    case 'info': onInfo(msg); break;
    case 'menu': showMenu(msg); break;
    case 'scene': onScene(msg); break;
    case 'state': renderState(msg); break;
    case 'thinking':
      game.waiting = true; game.turnPending = true; updateInputState();
      enqueue({ kind: 'thinking' });
      break;
    case 'tool':
      traceAdd('tool', msg);
      break;
    case 'guardrail':
      traceAdd('guard', msg);
      break;
    case 'clerk': {
      // group scenes: during a turn more people may still answer; wait for 'usage' (end of the turn)
      if (!(isGroupScene() && game.turnPending)) { game.waiting = false; updateInputState(); }
      const name = msg.speaker || game.npcName;
      logAdd('npc', msg.line, name);
      game.lastNpcLine = msg.line || '';
      if (msg.id) game.lineId = msg.id;
      enqueue({ kind: 'line', speaker: 'npc', name, text: msg.line || '', emotion: msg.emotion || 'neutral', id: msg.id });
      break;
    }
    case 'voice':
      voicePlayer.add(msg);
      break;
    case 'usage':
      game.tokTurn = Number(msg.tokens) || 0;
      game.tokTotal = Number(msg.total) || game.tokTotal + game.tokTurn;
      if (msg.cost != null) game.cost = Number(msg.cost) || 0;
      if (msg.cache_hit != null) game.cacheHit = Number(msg.cache_hit) || 0;
      traceAdd('usage', msg);
      updateTok();
      if (game.turnPending) { game.turnPending = false; game.waiting = false; updateInputState(); }
      break;
    case 'error':
      toast(msg.message || 'Error', 'err', 5200);
      traceAdd('err', msg);
      game.turnPending = false;
      if (game.waiting) { game.waiting = false; hideThinking(true); }
      if (game.ending && !game.resultShown) { game.ending = false; el.evaluating.hidden = true; }
      if (game.awaitingScene) { game.awaitingScene = false; send({ type: 'menu' }); } // start was refused
      updateInputState();
      break;
    case 'scene_over':
      game.sceneOver = true; game.waiting = false; game.turnPending = false;
      logAdd('sys', (game.scene && game.scene.done_text)
        || (game.sceneId === 'supermarket' ? '結帳完成！Checkout complete.' : '目標完成！All done.'));
      updateInputState();
      break;
    case 'evaluating':
      game.waiting = false;
      el.evalText.innerHTML = msg.what === 'letter'
        ? '學期結束了…有人在寫信給你 <span class="en">Someone is writing you a letter</span>'
        : '評分中… <span class="en">Evaluating</span>';
      el.evaluating.hidden = false;
      closeHandout();
      updateInputState();
      break;
    case 'result':
      showResult(msg);
      break;
    default:
      console.debug('unknown message', msg);
  }
}

function onInfo(msg) {
  game.providers = Array.isArray(msg.providers) ? msg.providers : [];
  const sel = el.providerSel;
  const prev = game.provider || sel.value;
  sel.innerHTML = '';
  for (const p of game.providers) {
    const o = document.createElement('option');
    o.value = p.id;
    o.textContent = p.label + (p.available === false ? '（不可用 unavailable）' : '');
    o.disabled = p.available === false;
    sel.appendChild(o);
  }
  if (!game.providers.length) sel.innerHTML = '<option value="">(no providers)</option>';
  const want = game.providers.find((p) => p.id === prev && p.available !== false)
    || game.providers.find((p) => p.id === msg.default && p.available !== false)
    || game.providers.find((p) => p.available !== false);
  if (want) { sel.value = want.id; game.provider = want.id; }
  sel.disabled = !game.providers.length;
  el.startBtn.disabled = !want;
  el.connStatus.textContent = want ? '已連線 Connected — 準備好了嗎？' : '沒有可用的模型 No model available';
  onTtsInfo(msg.tts);
  game.stt = msg.stt || null;
  updateMicMode();

  // Reconnected after leaving the title: the server session is per-connection, so go back to campus.
  if (game.reconnecting && game.started) {
    toast('已重新連線，回到校園 Reconnected — back to campus');
    send({ type: 'menu' });
  }
  game.reconnecting = false;
}

el.providerSel.addEventListener('change', () => {
  game.provider = el.providerSel.value;
  store.set('mcm_provider', game.provider);
});

function onTtsInfo(info) {
  game.ttsInfo = info || null;
  const sel = el.voiceSel;
  sel.innerHTML = '';
  if (info && info.available) {
    for (const v of info.voices || []) {
      const o = document.createElement('option');
      o.value = v.id; o.textContent = v.label;
      sel.appendChild(o);
    }
    const saved = store.get('mcm_voice');
    sel.value = (info.voices || []).some((v) => v.id === saved) ? saved : info.default;
    game.voice = sel.value;
    sel.disabled = false;
    el.voicePreview.disabled = false;
  } else {
    sel.innerHTML = '<option value="">瀏覽器語音 Browser voice</option>';
    sel.disabled = true;
    el.voicePreview.disabled = true;
    game.voice = null;
  }
}
el.voiceSel.addEventListener('change', () => {
  game.voice = el.voiceSel.value;
  store.set('mcm_voice', game.voice);
  if (game.inGame) send({ type: 'voice', on: game.tts, voice: game.voice });
});
el.voicePreview.addEventListener('click', async () => {
  if (!voicePlayer.ensure()) return;
  const btn = el.voicePreview;
  btn.disabled = true; btn.textContent = '生成中…';
  try {
    const r = await fetch(`/tts/preview?voice=${encodeURIComponent(el.voiceSel.value)}`);
    const { urls } = await r.json();
    voicePlayer.reset(-1);
    urls.forEach((url, seq) => voicePlayer.add({ id: -1, seq, url }, true));
  } catch (e) { toast('試聽失敗 Preview failed'); }
  btn.disabled = false; btn.textContent = '▶ 試聽';
});

// ---------- campus menu ----------
const STAT_LABELS = { fluency: ['流暢度', 'Fluency'], politeness: ['禮貌', 'Politeness'], accuracy: ['正確性', 'Accuracy'] };

function hearts(n) {
  const v = Number(n) || 0;
  if (v < 0) return `<span class="hearts neg" title="${v}">💔 ${signed(v)}</span>`;
  const k = Math.min(5, v);
  return `<span class="hearts" title="${v}"><span class="on">${'♥'.repeat(k)}</span><span class="off">${'♥'.repeat(5 - k)}</span>${v > 5 ? ` <small>${v}</small>` : ''}</span>`;
}

function renderProfile(p) {
  const energy = Number(p.energy) || 0, maxE = Number(p.max_energy) || 100;
  const pct = Math.max(0, Math.min(100, (energy / maxE) * 100));
  const eng = p.english || {};
  const stats = Object.keys(STAT_LABELS).map((k) => {
    const v = Math.round(Number(eng[k]) || 0);
    return `<div class="stat ${v > 0 ? 'pos' : v < 0 ? 'neg' : ''}"><b>${signed(v)}</b><span>${STAT_LABELS[k][0]}<br><span class="en">${STAT_LABELS[k][1]}</span></span></div>`;
  }).join('');
  const rel = Object.entries(p.relationships || {});
  const relHtml = rel.length
    ? rel.map(([name, v]) => `<li><span>${esc(name)}</span>${hearts(v)}</li>`).join('')
    : '<li class="muted">—</li>';
  const report = p.report && typeof p.report === 'object' ? p.report : {};
  const grades = Object.entries(p.grades || {}).filter(([cls, arr]) => !report[cls] && (Array.isArray(arr) ? arr.length : arr != null));
  const reportHtml = Object.entries(report).map(([cls, r]) => {
    const part = (label, v) => `<span class="rc-part">${label} <b>${v == null ? '—' : `${Math.round(Number(v))}`}</b></span>`;
    const total = r.total != null ? `<span class="rc-total">${Math.round(Number(r.total))}<small>${esc(r.letter || '')}</small></span>` : '<span class="rc-total muted">—</span>';
    return `<li class="report-row"><span><b>${esc(cls)}</b><br>${part('上課', r.class)} ${part('期中', r.midterm)} ${part('期末', r.final)}</span>${total}</li>`;
  }).join('');
  const gradeHtml = reportHtml || grades.length
    ? reportHtml + grades.map(([cls, arr]) => {
      const list = (Array.isArray(arr) ? arr : [arr]).map(Number).filter((x) => !Number.isNaN(x));
      const latest = list[list.length - 1];
      const avg = list.reduce((a, b) => a + b, 0) / list.length;
      return `<li><span>${esc(cls)}</span><span><b>${Math.round(latest)}%</b> <small class="muted">avg ${Math.round(avg)}%</small></span></li>`;
    }).join('')
    : '<li class="muted">還沒有成績 <span class="en">No grades yet</span></li>';
  const vocab = Array.isArray(p.vocab) ? p.vocab.slice(-8) : [];
  const vocabHtml = vocab.length
    ? `<div class="chips">${vocab.map((w) => `<span class="chip">${esc(w)}</span>`).join('')}</div>`
    : '<p class="muted">還沒有新單字 <span class="en">No words yet</span></p>';
  el.profileBox.innerHTML = `
    <div class="pf-top">
      <div class="pf-money">💵 <b>${money(p.money)}</b>${p.bill ? `<small class="pf-bill ${p.bill.short ? 'short' : ''}" title="每週一早上扣生活費（餐費、手機）">🏠 ${p.bill.in_days === 1 ? '明天' : `${p.bill.in_days} 天後`}扣 ${money(p.bill.amount)}</small>` : ''}${p.loan ? `<small class="pf-bill" title="學生事務處的緊急借款，每週一早上還 $15">💳 還欠 ${money(p.loan.owed)}（每週一還 $15）</small>` : ''}</div>
      <div class="pf-energy" title="${energy}/${maxE}">
        <span>⚡ 體力 <span class="en">Energy</span></span>
        <div class="ebar ${pct < 25 ? 'low' : ''}"><i style="width:${pct}%"></i></div>
        <b>${energy}/${maxE}</b>
      </div>
    </div>
    <h3>🗣️ 英文能力 <span class="en">English</span></h3>
    <div class="stats">${stats}</div>
    <h3>💞 關係 <span class="en">Relationships</span></h3>
    <ul class="pf-list">${relHtml}</ul>
    <h3>🎓 成績 <span class="en">Grades</span></h3>
    <ul class="pf-list">${gradeHtml}</ul>
    <h3>📚 最近單字 <span class="en">Recent words</span></h3>
    ${vocabHtml}`;
}

function renderSceneCards(scenes) {
  // emergencies first (stable order otherwise)
  const sorted = [...scenes.filter((s) => s.emergency === true), ...scenes.filter((s) => s.emergency !== true)];
  el.sceneCards.innerHTML = sorted.map((s) => {
    const ok = s.available !== false;
    const urgent = s.emergency === true;
    return `<button class="scene-card${ok ? '' : ' locked'}${urgent ? ' urgent' : ''}" type="button" data-id="${esc(s.id)}" ${ok ? '' : 'disabled'}>
      <span class="sc-icon">${esc(s.icon || '📍')}</span>
      <span class="sc-main">
        ${urgent ? '<span class="sc-tag">🚨 突發事件 <span class="en">Emergency</span></span>' : ''}
        <b>${esc(s.title)}</b>
        <small>${esc(s.subtitle || '')}${s.npc ? ` · 👤 ${esc(s.npc)}` : ''}${s.days ? ` · 📅 ${esc(s.days)}` : ''}</small>
        ${!ok && s.reason ? `<em class="sc-reason">🔒 ${esc(s.reason)}</em>` : ''}
      </span>
      <span class="sc-side">${s.pay ? `<span class="sc-pay">💵 ${esc(s.pay)}</span>` : ''}<span class="sc-cost">⚡ ${esc(s.energy_cost ?? 0)}</span></span>
    </button>`;
  }).join('') || '<p class="muted">沒有可去的地方 Nowhere to go</p>';
}
el.sceneCards.addEventListener('click', (e) => {
  const card = e.target.closest('.scene-card');
  if (!card || card.disabled) return;
  startScene(card.dataset.id);
});

function showMenu(m) {
  game.started = true;
  game.inGame = false;
  game.resultShown = false;
  game.ending = false;
  game.waiting = false;
  game.awaitingScene = false;
  resetDialog();
  closeHandout();
  el.title.hidden = true;
  el.result.hidden = true;
  el.evaluating.hidden = true;
  el.menu.hidden = false;
  const p = m.profile || {};
  if (game.lastDay != null && p.day != null && p.day !== game.lastDay) toast(`🌅 新的一天 Week ${p.week ?? 1} · Day ${p.day}`);
  game.lastDay = p.day ?? null;
  game.scenes = Array.isArray(m.scenes) ? m.scenes : [];
  el.menuDay.textContent = p.date ? `${p.date} · Day ${p.day ?? 1}` : `Week ${p.week ?? 1} · Day ${p.day ?? 1}`;
  renderMenuExam(p.exam);
  renderMenuEvent(p.event);
  renderMenuNews(p.news);
  renderMenuWeek(p.timetable, p.days_left);
  renderProfile(p);
  renderSceneCards(game.scenes);
  updateMenuButtons();
  el.endDayBtn.hidden = !!p.ending;
  if (p.ending && game.endingSeen !== p.ending.day) showEnding(p);
  updateInputState();
}

/** Exam countdown ({course, label, in_days, taken, score}); hidden once taken. */
function renderMenuExam(ex) {
  if (!ex || typeof ex !== 'object' || ex.taken || ex.in_days < 0) { el.menuExam.hidden = true; el.menuExam.innerHTML = ''; return; }
  const today = Number(ex.in_days) === 0;
  el.menuExam.className = `menu-exam${today ? ' today' : ''}`;
  el.menuExam.innerHTML = today
    ? `📝 <b>今天是 ${esc(ex.course)} ${esc(ex.name || '考試')}！</b> <span class="en">${ex.kind === 'final' ? 'Final' : 'Midterm'} exam today</span> — 錯過就是 0 分`
    : `📝 ${esc(ex.course)} ${esc(ex.name || '考試')}：<b>${esc(ex.label)}</b>（還有 <b>${esc(ex.in_days)}</b> 天）<span class="en">${ex.kind === 'final' ? 'Final' : 'Midterm'} in ${esc(ex.in_days)} day${ex.in_days > 1 ? 's' : ''}</span>`;
  el.menuExam.hidden = false;
}

/** Urgent banner for today's emergency ({kind, icon, title, text}); null/absent hides it. */
function renderMenuEvent(ev) {
  if (!ev || typeof ev !== 'object' || !(ev.title || ev.text)) { el.menuEvent.hidden = true; el.menuEvent.innerHTML = ''; return; }
  // the matching emergency scene (if any) gets a shortcut button
  const target = game.scenes.find((s) => s.emergency === true && s.available !== false && (!ev.kind || s.id === ev.kind))
    || game.scenes.find((s) => s.emergency === true && s.available !== false);
  el.menuEvent.innerHTML = `
    <span class="me-icon" aria-hidden="true">${esc(ev.icon || '🚨')}</span>
    <div class="me-main">
      <b>${esc(ev.title || '')}</b>
      ${ev.text ? `<p>${esc(ev.text)}</p>` : ''}
    </div>
    ${target ? `<button class="btn me-go" type="button" data-id="${esc(target.id)}">前往 <span class="en">Go</span> ➤</button>` : ''}`;
  el.menuEvent.hidden = false;
}
el.menuEvent.addEventListener('click', (e) => {
  const b = e.target.closest('.me-go');
  if (b) startScene(b.dataset.id);
});

/** Overnight news (array of strings) — dismissible until the list changes. */
let newsDismissedKey = null;
function renderMenuNews(news) {
  const list = Array.isArray(news) ? news.filter((n) => n != null && String(n).trim()) : [];
  const key = JSON.stringify(list);
  if (!list.length || key === newsDismissedKey) { el.menuNews.hidden = true; el.menuNews.innerHTML = ''; return; }
  el.menuNews.innerHTML = `
    <div class="mn-head"><b>🗞️ 昨晚發生的事 <span class="en">Overnight news</span></b>
      <button class="mini mn-close" type="button" title="關閉 Dismiss" aria-label="Dismiss">✕</button></div>
    <ul>${list.map((n) => `<li>${esc(n)}</li>`).join('')}</ul>`;
  el.menuNews.hidden = false;
  el.menuNews.querySelector('.mn-close').addEventListener('click', () => {
    newsDismissedKey = key;
    el.menuNews.hidden = true;
  });
}

/** This week's timetable: [{day, label, today, past, scenes:[ids], exam, last, after}] + days left. */
function renderMenuWeek(week, left) {
  if (!Array.isArray(week) || !week.length) { el.menuWeek.hidden = true; el.menuWeek.innerHTML = ''; return; }
  const icon = (id) => (game.scenes.find((s) => s.id === id) || {}).icon || '';
  const names = { classroom: '上課', groupwork: '小組', cafe: '打工', party: '派對', date: '約會' };
  el.menuWeek.innerHTML = `<div class="mw-head"><b>📅 這週的課表 <span class="en">This week</span></b>
      <span class="mw-left">${left > 0 ? `學期還剩 <b>${esc(left)}</b> 天` : left === 0 ? '<b>今天是學期最後一天！</b>' : ''}</span></div>
    <ol class="mw-days">${week.map((d) => `<li class="${[d.today ? 'today' : '', d.past ? 'past' : '', d.after ? 'after' : ''].join(' ').trim()}">
      <span class="mw-wd">${esc(d.label)}</span>
      ${d.after ? '<span class="mw-ev">放假 🏖️</span>' : ''}
      ${d.exam ? `<span class="mw-ev exam">📝 ${esc(d.exam)}</span>` : ''}
      ${d.after ? '' : d.scenes.map((id) => `<span class="mw-sc" title="${esc(id)}">${icon(id)} ${esc(names[id] || id)}</span>`).join('')}
      ${d.last ? '<span class="mw-ev last">🎓 學期結束</span>' : ''}</li>`).join('')}</ol>`;
  el.menuWeek.hidden = false;
}

/** Semester ending ({icon, title, title_en, text, total, summary, dims:[{label,value,good,score,weight}], letter:{writer,text,by}}). */
function showEnding(p) {
  const e = p.ending;
  game.endingSeen = e.day;
  const letter = e.letter && e.letter.text
    ? `<div class="ending-letter"><h3>✉️ ${esc(e.letter.writer)} 寫給你的信 <span class="en">A letter from ${esc(e.letter.writer)}</span></h3>
        <p>${esc(e.letter.text)}</p></div>` : '';
  el.endingCard.innerHTML = `
    <div class="ending-icon">${esc(e.icon)}</div>
    <h2>${esc(e.title)}</h2>
    <p class="rsub">${esc(e.title_en)} · 交換學期結束 <span class="en">The semester is over</span></p>
    <p class="ending-text">${esc(e.text)}</p>
    ${e.total != null ? `<div class="ending-total"><b>${Number(e.total)}</b><small>/ 100</small><span>學期總分 <span class="en">Semester score</span></span></div>` : ''}
    <ul class="ending-dims">${(e.dims || []).map((d) => `<li class="${d.good ? 'good' : ''}"><span>${esc(d.label)}</span><b>${esc(d.value)}</b>${d.score != null ? `
      <i class="ending-bar" title="${Number(d.score)}% × 權重 ${Number(d.weight)}"><i style="width:${Math.max(0, Math.min(100, Number(d.score)))}%"></i></i>
      <small class="muted">${Number(d.score)}% · 權重 ${Number(d.weight)}</small>` : ''}</li>`).join('')}</ul>
    ${e.summary ? `<p class="ending-summary">${esc(e.summary)}</p>` : ''}
    ${letter}
    <div class="ending-actions">
      <button class="btn btn-ghost" type="button" data-act="look">看看這學期 <span class="en">Look back</span></button>
      <button class="btn" type="button" data-act="new">新的學期 <span class="en">New semester</span> 🌱</button>
    </div>`;
  el.endingScreen.hidden = false;
}
el.endingCard.addEventListener('click', (e) => {
  const b = e.target.closest('button[data-act]');
  if (!b) return;
  el.endingScreen.hidden = true;
  if (b.dataset.act === 'new' && send({ type: 'new_game' })) { game.lastDay = null; game.endingSeen = null; toast('🌱 新的學期開始 New semester'); }
});

let newGameTimer = 0;
function resetNewGameBtn() {
  clearTimeout(newGameTimer);
  el.newGameBtn.classList.remove('confirm');
  el.newGameBtn.innerHTML = '新遊戲 <span class="en">New game</span>';
}
el.newGameBtn.addEventListener('click', () => {
  if (!el.newGameBtn.classList.contains('confirm')) {
    el.newGameBtn.classList.add('confirm');
    el.newGameBtn.innerHTML = '確定重來？ <span class="en">Click again to reset</span>';
    clearTimeout(newGameTimer);
    newGameTimer = setTimeout(resetNewGameBtn, 3500);
    return;
  }
  resetNewGameBtn();
  if (send({ type: 'new_game' })) { game.lastDay = null; toast('🌱 新遊戲開始 New game started'); }
});
el.endDayBtn.addEventListener('click', () => { send({ type: 'end_day', provider: game.provider || el.providerSel.value }); });
function updateMenuButtons() {
  el.endDayBtn.disabled = !game.connected;
  el.newGameBtn.disabled = !game.connected;
}

// ---------- scene ----------
function endLabel() { return splitLabel((game.scene && game.scene.end_label) || '離開 End scene'); }
function endIcon() {
  const ic = game.scene && game.scene.end_icon;
  if (ic) return String(ic);
  return game.sceneId === 'classroom' ? '🔔' : '🚪';
}
/** Voice gender for the browser-speech fallback: `male` from the scene message, else the old guess. */
function npcIsMale() {
  const who = game.scene && Array.isArray(game.scene.cast) && game.scene.cast.find((c) => c.name === game.lineSpeaker);
  if (who) return !!who.male;
  const m = game.scene && game.scene.male;
  return typeof m === 'boolean' ? m : game.sceneId === 'classroom';
}

function onScene(msg) {
  game.awaitingScene = false;
  game.scene = msg;
  game.tokTurn = 0; game.tokTotal = 0; game.cost = null; game.cacheHit = 0;   // 用量每一場重新算
  updateTok();
  game.sceneId = msg.id || game.sceneId;
  game.npcName = msg.npc || game.npcName;
  if (msg.person) { setScenePerson(game.sceneId, msg.person); game.artScene = null; } // date: who comes depends on the save
  setScene(game.sceneId, msg.board || null, msg.banner || msg.spot || '');
  document.title = `Study Abroad: ${msg.title || ''}`;
  el.hudGoal.hidden = !msg.goal;
  el.hudGoal.textContent = msg.goal ? `🎯 ${msg.goal}` : '';
  if (msg.goal && el.hud.classList.contains('collapsed')) toast(`🎯 ${msg.goal}`, '', 3500); // HUD shows it otherwise
  if (!thinkingShown) setSpeaker('npc', game.npcName);
  else el.nameplate.textContent = game.npcName;
  resetEndBtn();
  updateInputState();
}

// ---------- HUD ----------
function renderState(s) {
  // objectives
  const obj = s.objectives || {};
  const items = Array.isArray(obj.items) ? obj.items : [];
  game.objTitle = obj.title || '';
  el.objTitle.innerHTML = labelHtml(obj.title || '目標 Goals');
  el.objList.innerHTML = items.map((it) => {
    const cls = [it.done ? 'done' : '', it.active && !it.done ? 'active' : ''].join(' ').trim();
    return `<li class="${cls}"><span class="cb">${it.done ? '✓' : ''}</span><span class="lbl">${esc(it.label)}</span>${it.note ? `<span class="note">${esc(it.note)}</span>` : ''}</li>`;
  }).join('') || '<li class="lbl">—</li>';
  const done = items.filter((i) => i.done).length;
  const [objZh, objEn] = splitLabel(obj.title || '');
  el.hudSummary.textContent = items.length ? `📋 ${objZh || objEn || ''} ${done}/${items.length}` : '';

  // wallet
  const hasWallet = typeof s.wallet === 'number';
  el.walletRow.hidden = !hasWallet;
  el.hud.classList.toggle('has-wallet', hasWallet);
  if (hasWallet) animateMoney(s.wallet);
  else game.money = null;

  // side panel (e.g. cart)
  const p = s.panel;
  el.panelSec.hidden = !p;
  if (p) {
    const rows = Array.isArray(p.rows) ? p.rows : [];
    el.panelTitle.innerHTML = labelHtml(p.title || '');
    el.panelBody.innerHTML = rows.length
      ? rows.map((r) => `<tr class="${game.panelRows.has(r.label) ? '' : 'new'}"><td class="n">${esc(r.label)}</td><td class="p">${esc(r.value ?? '')}</td></tr>`).join('')
      : `<tr><td class="empty" colspan="2">${esc(p.empty || '—')}</td></tr>`;
    game.panelRows = new Set(rows.map((r) => r.label));
    el.panelTotalRow.hidden = p.total == null;
    el.panelTotal.textContent = p.total ?? '';
  } else {
    game.panelRows = new Set();
  }

  // handout
  game.handout = s.handout || null;
  el.handoutBtn.hidden = !game.handout;
  el.qmHandout.hidden = !game.handout;
  if (game.handout) renderHandoutButtons();
  if (!game.handout) closeHandout();
  else if (!el.handout.hidden) renderHandout();

  game.finished = !!s.finished;
}

let moneyAnim = 0;
function animateMoney(to) {
  const from = game.money;
  game.money = to;
  cancelAnimationFrame(moneyAnim);
  if (from === null || Math.abs(from - to) < 0.005) { el.money.textContent = money(to); return; }
  el.money.classList.remove('up', 'down');
  void el.money.offsetWidth;
  el.money.classList.add(to < from ? 'down' : 'up');
  const t0 = performance.now(), dur = 900;
  const step = (now) => {
    const k = Math.min(1, (now - t0) / dur);
    const e = 1 - Math.pow(1 - k, 3);
    el.money.textContent = money(from + (to - from) * e);
    if (k < 1) moneyAnim = requestAnimationFrame(step);
    else setTimeout(() => el.money.classList.remove('up', 'down'), 600);
  };
  moneyAnim = requestAnimationFrame(step);
}

el.hudToggle.addEventListener('click', () => {
  const c = el.hud.classList.toggle('collapsed');
  el.hudToggle.setAttribute('aria-expanded', String(!c));
});
if (matchMedia('(max-aspect-ratio: 1/1)').matches) el.hud.classList.add('collapsed');

// ---------- handout ----------
const handoutIcon = () => String((game.handout && game.handout.icon) || '📄');
const handoutLabel = () => String((game.handout && game.handout.button) || '講義 Handout');
/** HUD + quick-menu buttons: `button` / `icon` from the handout, default 📄 講義 Handout. */
function renderHandoutButtons() {
  const icon = handoutIcon(), label = handoutLabel();
  const [zh, en] = splitLabel(label);
  el.handoutBtn.innerHTML = `${esc(icon)} ${labelHtml(label)}`;
  el.qmHandout.innerHTML = `${esc(icon)}<span class="qm-txt"> ${esc(zh || en)}</span>`;
  el.qmHandout.title = label;
  el.handout.setAttribute('aria-label', en || zh || 'Handout');
}
function renderHandout() {
  const h = game.handout || {};
  el.handoutTitle.textContent = `${handoutIcon()} ${h.title || handoutLabel()}`;
  const secs = Array.isArray(h.sections) ? h.sections : [];
  el.handoutBody.innerHTML = secs.map((sec) => `<section><h3>${esc(sec.heading)}</h3><p>${esc(sec.text)}</p></section>`).join('') || '<p class="muted">—</p>';
}
function openHandout() {
  if (!game.handout) return;
  renderHandout();
  el.handout.hidden = false;
  el.handoutBtn.setAttribute('aria-pressed', 'true');
  el.qmHandout.setAttribute('aria-pressed', 'true');
  // keep the conversation going: give the input focus back on desktop
  if (!el.textIn.disabled && matchMedia('(pointer: fine)').matches) el.textIn.focus();
}
function closeHandout() {
  el.handout.hidden = true;
  el.handoutBtn.setAttribute('aria-pressed', 'false');
  el.qmHandout.setAttribute('aria-pressed', 'false');
}
const toggleHandout = (e) => { e.stopPropagation(); if (el.handout.hidden) openHandout(); else closeHandout(); };
el.handoutBtn.addEventListener('click', toggleHandout);
el.qmHandout.addEventListener('click', toggleHandout);
$('#handoutClose').addEventListener('click', closeHandout);

// ---------- End button (two-step confirm) ----------
let endConfirmTimer = 0;
el.endBtn.addEventListener('click', () => {
  if (!game.inGame || game.ending) return;
  if (!game.sceneOver && !game.finished && !el.endBtn.classList.contains('confirm')) {
    el.endBtn.classList.add('confirm');
    el.endBtn.innerHTML = '確定結束？ <span class="en">Click again to leave</span>';
    clearTimeout(endConfirmTimer);
    endConfirmTimer = setTimeout(resetEndBtn, 3500);
    return;
  }
  resetEndBtn();
  if (send({ type: 'end' })) {
    game.ending = true;
    stopSpeech();
    updateInputState();
  }
});
function resetEndBtn() {
  clearTimeout(endConfirmTimer);
  el.endBtn.classList.remove('confirm');
  const [zh, en] = endLabel();
  el.endBtn.innerHTML = `${endIcon()} ${esc(zh)} ${en ? `<span class="en">${esc(en)}</span>` : ''}`;
}

// ---------- input ----------
function updateInputState() {
  const canTalk = game.inGame && game.connected && !game.sceneOver && !game.ending && !game.resultShown;
  const [endZh, endEn] = endLabel();
  const group = game.scene && Array.isArray(game.scene.cast);
  const npc = group ? '大家' : game.npcName;
  el.textIn.disabled = !canTalk;
  el.sendBtn.disabled = !canTalk || game.waiting;
  el.micBtn.disabled = !canTalk || game.waiting;
  el.endBtn.disabled = !game.inGame || game.ending || game.resultShown;
  el.hint.hidden = !(game.inGame && game.sceneOver && !game.ending && !game.resultShown);
  el.hint.innerHTML = `按「${esc(endZh || endEn)}」看結果 <span class="en">Press “${esc(endEn || endZh)}” to see your results</span>`;
  el.endBtn.classList.toggle('glow', game.sceneOver && !game.ending);
  el.textIn.placeholder = game.sceneOver ? `已完成 — 按「${endZh || endEn}」看結果`
    : (game.waiting ? (group ? '大家正在回應… They are replying' : `${npc} 正在回應… ${npc} is replying`)
      : `用英文跟${group ? '' : ' '}${npc}${group ? '' : ' '}說話… Say something in English`);
}

el.inputBar.addEventListener('submit', (e) => { e.preventDefault(); sendSay(); });

function sendSay() {
  const text = el.textIn.value.trim();
  if (!text || el.sendBtn.disabled) return;
  if (!send({ type: 'say', text })) return;
  el.textIn.value = '';
  game.waiting = true;
  game.turn += 1;
  traceAdd('turn', { text });
  logAdd('you', text);
  stopSpeech();
  if (typing) typing.skip();
  // flush pending NPC lines, the player has moved on
  for (const q of queue) if (q.kind === 'line' && q.speaker === 'npc') q.fast = true;
  if (advanceResolve) advanceResolve();
  enqueue({ kind: 'line', speaker: 'you', text });
  updateInputState();
}

// Focus the input when the player starts typing anywhere.
document.addEventListener('keydown', (e) => {
  const tag = (e.target && e.target.tagName) || '';
  const inField = tag === 'INPUT' || tag === 'SELECT' || tag === 'TEXTAREA';
  if (e.key === '`') { e.preventDefault(); toggleTrace(); return; }
  if (e.key === 'Escape') {
    if (!el.logOverlay.hidden) { el.logOverlay.hidden = true; return; }
    if (!el.handout.hidden) { closeHandout(); return; }
  }
  if (inField || tag === 'BUTTON') return;
  if (!game.inGame || !el.logOverlay.hidden || game.resultShown) return;
  if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); advance(); return; }
  if (e.key.length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey && !el.textIn.disabled) el.textIn.focus();
});

// ---------- speech recognition (hold to talk) ----------
// 本機 Whisper（server 有模型時）：MediaRecorder 錄音，放開後上傳 /stt。沒有模型才用瀏覽器的 Web Speech API。
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
const canRecord = !!(window.MediaRecorder && navigator.mediaDevices && navigator.mediaDevices.getUserMedia);
const useWhisper = () => !!(game.stt && game.stt.available && canRecord);
function updateMicMode() {
  el.micBtn.hidden = !(useWhisper() || SR);
  el.micBtn.title = useWhisper() ? `按住說話 Hold to talk（${game.stt.engine}，本機）` : '按住說話 Hold to talk';
}
updateMicMode();

let micActive = false, micReleased = false, micStop = null;

function micDone() {
  micActive = false; micStop = null;
  el.micBtn.classList.remove('rec');
}

// Whisper：錄音 → 上傳 → 文字放進輸入框 → 送出
async function startWhisper() {
  let stream;
  try {
    stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
  } catch (err) {
    micDone();
    toast('無法使用麥克風 Microphone blocked', 'err');
    return;
  }
  if (micReleased) { stream.getTracks().forEach((t) => t.stop()); micDone(); return; }  // 放開得太快
  const mime = ['audio/webm;codecs=opus', 'audio/ogg;codecs=opus', 'audio/webm'].find((m) => MediaRecorder.isTypeSupported(m)) || '';
  const rec = new MediaRecorder(stream, mime ? { mimeType: mime } : undefined);
  const chunks = [];
  const t0 = performance.now();
  rec.ondataavailable = (ev) => { if (ev.data.size) chunks.push(ev.data); };
  rec.onstop = async () => {
    stream.getTracks().forEach((t) => t.stop());
    micDone();
    if (performance.now() - t0 < 350 || !chunks.length) return;   // 只是點一下
    const blob = new Blob(chunks, { type: rec.mimeType || 'audio/webm' });
    el.micBtn.classList.add('busy');
    el.textIn.placeholder = '辨識中… Listening…';
    try {
      const prompt = encodeURIComponent((game.lastNpcLine || '').slice(-200));
      const res = await fetch(`/stt?prompt=${prompt}`, { method: 'POST', body: blob, headers: { 'Content-Type': blob.type } });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const out = await res.json();
      traceAdd('stt', { text: out.text, audio: `${out.seconds}s`, took: `${out.took}s` });
      if (out.text) {
        el.textIn.value = (el.textIn.value.trim() + ' ' + out.text).trim();
        sendSay();
      } else toast('沒聽到聲音，再說一次 Didn\'t catch that', 'err');
    } catch (err) {
      toast(`語音辨識失敗 Speech error: ${err.message}`, 'err');
    } finally {
      el.micBtn.classList.remove('busy');
      updateInputState();
    }
  };
  rec.start();
  el.micBtn.classList.add('rec');
  micStop = () => { if (rec.state !== 'inactive') rec.stop(); };
}

// 瀏覽器的 Web Speech API（Chrome / Edge，要連網）：邊說邊顯示
function startBrowserSR() {
  const rec = new SR();
  rec.lang = 'en-US';
  rec.interimResults = true;
  rec.continuous = true;
  rec.maxAlternatives = 1;
  let finalText = '';
  rec.onresult = (ev) => {
    let interim = '';
    for (let i = ev.resultIndex; i < ev.results.length; i++) {
      const r = ev.results[i];
      if (r.isFinal) finalText += r[0].transcript;
      else interim += r[0].transcript;
    }
    el.textIn.value = (finalText + interim).trim();
  };
  rec.onerror = (ev) => {
    if (ev.error === 'not-allowed' || ev.error === 'service-not-allowed') toast('無法使用麥克風 Microphone blocked', 'err');
    else if (ev.error !== 'no-speech' && ev.error !== 'aborted') toast(`語音辨識錯誤 Speech error: ${ev.error}`, 'err');
  };
  rec.onend = () => {
    micDone();
    if (micReleased && el.textIn.value.trim()) sendSay();
  };
  try { rec.start(); el.micBtn.classList.add('rec'); } catch (err) { micDone(); toast('語音辨識無法啟動 Speech unavailable', 'err'); return; }
  micStop = () => { try { rec.stop(); } catch {} };
}

const startRec = (e) => {
  e.preventDefault();
  if (el.micBtn.disabled || micActive || el.micBtn.classList.contains('busy')) return;
  try { el.micBtn.setPointerCapture(e.pointerId); } catch {}
  micActive = true; micReleased = false;
  stopSpeech();
  if (useWhisper()) startWhisper(); else if (SR) startBrowserSR(); else micDone();
};
const stopRec = () => {
  if (!micActive || micReleased) return;
  micReleased = true;
  if (micStop) micStop();
};
el.micBtn.addEventListener('pointerdown', startRec);
el.micBtn.addEventListener('pointerup', stopRec);
el.micBtn.addEventListener('pointercancel', stopRec);
el.micBtn.addEventListener('lostpointercapture', stopRec);
el.micBtn.addEventListener('contextmenu', (e) => e.preventDefault());

// ---------- TTS ----------
const synth = window.speechSynthesis;
const voices = { female: null, male: null };
function pickVoice() {
  if (!synth) return;
  const vs = synth.getVoices().filter((v) => /^en[-_]US/i.test(v.lang));
  const fem = /(female|samantha|zira|aria|jenny|ava|allison|susan|emma|michelle|google us english)/i;
  const mal = /(male|david|guy|mark|christopher|andrew|eric|roger|steffan|brian|davis|tony|alex)/i;
  voices.female = vs.find((v) => fem.test(v.name) && /natural|online|neural/i.test(v.name)) || vs.find((v) => fem.test(v.name)) || vs[0] || null;
  voices.male = vs.find((v) => mal.test(v.name) && !/female/i.test(v.name) && /natural|online|neural/i.test(v.name))
    || vs.find((v) => mal.test(v.name) && !/female/i.test(v.name)) || voices.female;
}
if (synth) { pickVoice(); synth.addEventListener?.('voiceschanged', pickVoice); }
game.tts = true; // 預設開啟；玩家關掉過就記住
if (store.get('mcm_tts') === '0') game.tts = false;
function renderTtsBtn() {
  el.ttsBtn.innerHTML = `${game.tts ? '🔊' : '🔇'}<span class="qm-txt"> VOICE</span>`;
  el.ttsBtn.setAttribute('aria-pressed', String(game.tts));
}
renderTtsBtn();
el.ttsBtn.addEventListener('click', (e) => {
  e.stopPropagation();
  game.tts = !game.tts;
  store.set('mcm_tts', game.tts ? '1' : '0');
  renderTtsBtn();
  if (game.tts) voicePlayer.ensure();
  else stopSpeech();
  send({ type: 'voice', on: game.tts, voice: game.voice });
});
// 有 server 的神經網路語音就用它；沒有才用瀏覽器內建語音
const serverVoice = () => game.tts && !!(game.ttsInfo && game.ttsInfo.available);
function speak(text) {
  if (!game.tts || serverVoice()) return;
  browserSpeak(text);
}
function browserSpeak(text) {
  if (!synth || !text) return;
  const male = npcIsMale();
  const u = new SpeechSynthesisUtterance(text);
  u.lang = 'en-US';
  const v = male ? voices.male : voices.female;
  if (v) u.voice = v;
  u.rate = male ? 0.96 : 1.0; u.pitch = male ? 0.9 : 1.1;
  synth.speak(u);
}
function stopSpeech() { try { synth && synth.cancel(); } catch {} voicePlayer.stop(); }

// ---------- neural voice player: 逐句排隊播放 + 用音量驅動嘴型 ----------
const voicePlayer = {
  ctx: null, analyser: null, nextAt: 0, sources: [], lineId: 0, expect: 0, pending: new Map(), raf: 0, lastFlip: 0,
  ensure() {
    const C = window.AudioContext || window.webkitAudioContext;
    if (!C) return null;
    if (!this.ctx) {
      this.ctx = new C();
      this.analyser = this.ctx.createAnalyser();
      this.analyser.fftSize = 1024;
      this.analyser.connect(this.ctx.destination);
    }
    if (this.ctx.state === 'suspended') this.ctx.resume();
    return this.ctx;
  },
  reset(id) {
    this.stopSources();
    this.lineId = id; this.expect = 0; this.pending.clear(); this.nextAt = 0;
  },
  async add(msg, force = false) {
    if ((!game.tts && !force) || !this.ensure()) return;
    if (msg.id !== this.lineId) {
      if (msg.id > 0 && msg.id < this.lineId) return; // 舊台詞的語音，玩家已經往下了
      this.reset(msg.id);
    }
    let item = { text: msg.text };
    if (msg.url) {
      try {
        const buf = await (await fetch(msg.url)).arrayBuffer();
        item = { audio: await this.ctx.decodeAudioData(buf) };
      } catch (e) { console.warn('voice fetch failed', e); }
    }
    if (msg.id !== this.lineId) return;
    this.pending.set(msg.seq, item);
    while (this.pending.has(this.expect)) {
      const it = this.pending.get(this.expect);
      this.pending.delete(this.expect++);
      if (it.audio) this.play(it.audio);
      else if (it.text) browserSpeak(it.text);
    }
  },
  play(buffer) {
    const src = this.ctx.createBufferSource();
    src.buffer = buffer;
    src.connect(this.analyser);
    const t = Math.max(this.ctx.currentTime + 0.03, this.nextAt);
    src.start(t);
    this.nextAt = t + buffer.duration;
    this.sources.push(src);
    src.onended = () => { this.sources = this.sources.filter((x) => x !== src); };
    this.lip();
  },
  lip() {
    if (this.raf) return;
    const data = new Float32Array(this.analyser.fftSize);
    const loop = (now) => {
      this.analyser.getFloatTimeDomainData(data);
      let sum = 0;
      for (let i = 0; i < data.length; i++) sum += data[i] * data[i];
      const rms = Math.sqrt(sum / data.length);
      const open = el.maya.classList.contains('talk');
      // 有聲音就張嘴；加一點遲滯和最短間隔，避免嘴巴抖動
      if (now - this.lastFlip > 70 && ((rms > 0.045 && !open) || (rms < 0.02 && open))) {
        el.maya.classList.toggle('talk');
        this.lastFlip = now;
      }
      if (this.sources.length || this.ctx.currentTime < this.nextAt) this.raf = requestAnimationFrame(loop);
      else { this.raf = 0; el.maya.classList.remove('talk'); }
    };
    this.raf = requestAnimationFrame(loop);
  },
  stopSources() {
    for (const s of this.sources) { try { s.stop(); } catch {} }
    this.sources = [];
    this.nextAt = 0;
  },
  stop() { this.stopSources(); this.pending.clear(); },
};

// ---------- dialogue: typewriter + queue ----------
const CPS = 30;
let typing = null;        // { skip }
let advanceResolve = null;
let mouthTimer = 0;
const queue = [];
let pumping = false;
let thinkingShown = false;

function setSpeaker(who, name) {
  const kind = who === 'you' ? 'you' : who === 'sys' ? 'sys' : 'maya';
  el.nameplate.className = `nameplate ${kind}`;
  el.nameplate.textContent = who === 'you' ? 'You' : who === 'sys' ? 'System' : (name || game.npcName);
  el.dlgText.className = `dlg-text ${kind === 'maya' ? '' : kind}`;
}

function startMouth() {
  stopMouth();
  mouthTimer = setInterval(() => el.maya.classList.toggle('talk'), 115);
}
function stopMouth() { clearInterval(mouthTimer); mouthTimer = 0; el.maya.classList.remove('talk'); }

function typeLine(who, text, cps = CPS, name) {
  return new Promise((resolve) => {
    setSpeaker(who, name);
    el.nextMark.hidden = true;
    el.dlgText.textContent = '';
    const chars = Array.from(text);
    let done = false, raf = 0;
    const t0 = performance.now();
    if (who === 'npc' && !serverVoice()) startMouth();
    const finish = () => {
      if (done) return;
      done = true;
      cancelAnimationFrame(raf);
      el.dlgText.textContent = text;
      el.dlgText.scrollTop = el.dlgText.scrollHeight;
      if (!serverVoice()) stopMouth();
      el.nextMark.hidden = false;
      typing = null;
      resolve();
    };
    const step = (now) => {
      const n = Math.floor(((now - t0) / 1000) * cps);
      if (n >= chars.length) return finish();
      el.dlgText.textContent = chars.slice(0, n).join('');
      el.dlgText.scrollTop = el.dlgText.scrollHeight;
      raf = requestAnimationFrame(step);
    };
    typing = { skip: finish };
    raf = requestAnimationFrame(step);
  });
}

function waitAdvance() {
  return new Promise((resolve) => { advanceResolve = () => { advanceResolve = null; resolve(); }; });
}

function advance() {
  if (typing) typing.skip();
  else if (advanceResolve) advanceResolve();
}
el.dialog.addEventListener('click', (e) => { if (!e.target.closest('.quick-menu')) advance(); });

function showThinking() {
  thinkingShown = true;
  setEmotion('thinking', true, null);
  setSpeaker('npc', game.npcName);
  el.nextMark.hidden = true;
  el.dlgText.innerHTML = '<span class="thinking-dots"><span>.</span><span>.</span><span>.</span></span>';
}
function hideThinking(withError = false) {
  // remove pending thinking items
  for (let i = queue.length - 1; i >= 0; i--) if (queue[i].kind === 'thinking') queue.splice(i, 1);
  if (!thinkingShown) return;
  thinkingShown = false;
  if (withError) {
    setEmotion('sorry');
    setSpeaker('sys');
    el.dlgText.textContent = '（出了點問題，請再說一次 Something went wrong — please try again.）';
    el.nextMark.hidden = true;
  }
}

function enqueue(item) { queue.push(item); pump(); }

async function pump() {
  if (pumping) return;
  pumping = true;
  try {
    while (queue.length) {
      const it = queue.shift();
      if (it.kind === 'thinking') {
        if (queue.some((q) => q.kind === 'line')) continue; // reply already here
        showThinking();
        continue;
      }
      thinkingShown = false;
      if (it.speaker === 'npc') {
        game.lineSpeaker = it.name;
        setEmotion(it.emotion, true, it.name);
        speak(it.text);
        await typeLine('npc', it.text, it.fast ? 400 : CPS, it.name);
        if (queue.some((q) => q.kind === 'line' && q.speaker === 'npc') && !it.fast) await waitAdvance();
      } else {
        await typeLine(it.speaker, it.text, 75);
        await sleep(650);
      }
    }
  } finally {
    pumping = false;
  }
}

function resetDialog() {
  queue.length = 0;
  if (typing) typing.skip();
  if (advanceResolve) advanceResolve();
  stopMouth();
  stopSpeech();
  thinkingShown = false;
  setSpeaker('npc', game.npcName);
  el.dlgText.textContent = '';
  el.nextMark.hidden = true;
}

// ---------- backlog ----------
function logAdd(who, text, name) {
  game.backlog.push({ who, text, name });
  if (!el.logOverlay.hidden) renderLog();
}
function renderLog() {
  el.logList.innerHTML = game.backlog.length
    ? game.backlog.map((b) => `<div class="log-item ${b.who}">${b.who === 'sys' ? esc(b.text) : `<b>${esc(b.who === 'you' ? 'You' : (b.name || game.npcName))}</b> ${esc(b.text)}`}</div>`).join('')
    : '<div class="log-empty">還沒有對話 No lines yet</div>';
  el.logList.scrollTop = el.logList.scrollHeight;
}
el.logBtn.addEventListener('click', (e) => { e.stopPropagation(); renderLog(); el.logOverlay.hidden = false; });
$('#logClose').addEventListener('click', () => { el.logOverlay.hidden = true; });
el.logOverlay.addEventListener('click', (e) => { if (e.target === el.logOverlay) el.logOverlay.hidden = true; });

// ---------- trace panel ----------
function toggleTrace(force) {
  el.trace.hidden = typeof force === 'boolean' ? !force : !el.trace.hidden;
  if (!el.trace.hidden) el.traceList.scrollTop = el.traceList.scrollHeight;
}
el.traceBtn.addEventListener('click', (e) => { e.stopPropagation(); toggleTrace(); });
$('#traceClose').addEventListener('click', () => toggleTrace(false));
$('#traceClear').addEventListener('click', () => { el.traceList.innerHTML = ''; });

function short(v, n = 80) {
  const s = typeof v === 'string' ? v : JSON.stringify(v);
  return s && s.length > n ? `${s.slice(0, n)}…` : (s ?? '');
}
function pretty(v) {
  if (typeof v === 'string') {
    try { return JSON.stringify(JSON.parse(v), null, 2); } catch { return v; }
  }
  return JSON.stringify(v, null, 2);
}
function traceAdd(kind, m) {
  const d = document.createElement('div');
  d.className = 'tr';
  if (kind === 'turn') {
    d.classList.add('tr-turn');
    d.textContent = `── Turn ${game.turn}: “${short(m.text, 60)}”`;
  } else if (kind === 'tool') {
    d.classList.add('tr-tool');
    d.innerHTML = `<details><summary>🔧 ${esc(m.name)}(${esc(short(m.args ?? {}, 70))})</summary><pre>args: ${esc(pretty(m.args ?? {}))}\n→ ${esc(pretty(m.result ?? ''))}</pre></details>`;
  } else if (kind === 'guard') {
    d.classList.add('tr-guard');
    d.textContent = `⚠ guardrail ${m.name}: ${m.detail ?? ''}`;
  } else if (kind === 'usage') {
    d.classList.add('tr-usage');
    d.textContent = `Σ tokens turn ${m.tokens} · total ${m.total}` + (m.cost != null
      ? ` · $${Number(m.cost).toFixed(4)} · cache ${Math.round((Number(m.cache_hit) || 0) * 100)}%` : '');
  } else if (kind === 'stt') {
    d.classList.add('tr-stt');
    d.textContent = `🎤 Whisper ${m.audio} → ${m.took}: “${short(m.text, 60)}”`;
  } else if (kind === 'err') {
    d.classList.add('tr-err');
    d.textContent = `✖ error: ${m.message ?? ''}`;
  } else if (kind === 'sys') {
    d.textContent = m.text;
  }
  const atBottom = el.traceList.scrollHeight - el.traceList.scrollTop - el.traceList.clientHeight < 30;
  el.traceList.appendChild(d);
  if (atBottom) el.traceList.scrollTop = el.traceList.scrollHeight;
}
function updateTok() {
  // 這一場的用量：token、估算花費（美元）、prompt cache 命中率（越高越快、越便宜）
  el.tokInfo.textContent = `tokens · turn ${game.tokTurn} · total ${game.tokTotal}`
    + (game.cost != null ? ` · $${game.cost.toFixed(4)} · cache ${Math.round((game.cacheHit || 0) * 100)}%` : '');
}

// ---------- start / title ----------
el.startBtn.addEventListener('click', () => {
  const id = el.providerSel.value;
  if (!id) return;
  game.provider = id;
  store.set('mcm_provider', id);
  if (game.tts) voicePlayer.ensure(); // 瀏覽器規定要在點擊時才能開始播放聲音
  send({ type: 'menu' });
});

function startScene(sceneId) {
  const provider = game.provider || el.providerSel.value;
  if (!provider) { toast('請先選擇模型 Choose a model first', 'err'); return; }
  if (game.tts) voicePlayer.ensure();
  if (!send({ type: 'start', scene: sceneId, provider, voice_on: game.tts, voice: game.voice })) return;
  const meta = game.scenes.find((s) => s.id === sceneId);
  game.sceneId = sceneId;
  game.scene = meta ? { id: sceneId, title: meta.title, npc: meta.npc, male: meta.male, end_icon: meta.end_icon } : { id: sceneId };
  game.npcName = (meta && meta.npc) || game.npcName;
  game.awaitingScene = true;
  game.inGame = true;
  game.waiting = true;
  game.sceneOver = false;
  game.finished = false;
  game.ending = false;
  game.resultShown = false;
  game.turn = 0;
  game.backlog = [];
  game.money = null;
  game.panelRows = new Set();
  game.handout = null;
  el.hudGoal.hidden = true;
  el.objList.innerHTML = '';
  el.walletRow.hidden = true;
  el.panelSec.hidden = true;
  el.handoutBtn.hidden = true;
  el.qmHandout.hidden = true;
  closeHandout();
  el.result.hidden = true;
  el.evaluating.hidden = true;
  el.title.hidden = true;
  el.menu.hidden = true;
  setScene(sceneId);
  resetEndBtn();
  resetDialog();
  const p = game.providers.find((x) => x.id === provider);
  traceAdd('sys', { text: `▶ start ${sceneId} · provider=${p ? p.label : provider}` });
  setEmotion('neutral', false);
  showThinking();
  updateInputState();
  setTimeout(() => { if (!el.textIn.disabled) el.textIn.focus(); }, 50);
}

// ---------- result ----------
function meter(label, v) {
  const val = Math.max(-2, Math.min(2, Math.round(Number(v) || 0)));
  let cells = '';
  for (let i = -2; i <= 2; i++) {
    let c = i === 0 ? 'mid' : '';
    if (val > 0 && i > 0 && i <= val) c = 'pos';
    if (val < 0 && i < 0 && i >= val) c = 'neg';
    if (val === 0 && i === 0) c = 'zero';
    cells += `<i class="${c}"></i>`;
  }
  return `<div class="meter"><span>${label}</span><div class="cells" aria-label="${val}">${cells}</div><span class="v">${val > 0 ? '+' : ''}${val}</span></div>`;
}

function deltaChips(d) {
  if (!d || typeof d !== 'object') return '';
  const chips = [];
  const chip = (text, kind, title = '') => chips.push(`<span class="dchip ${kind}"${title ? ` title="${esc(title)}"` : ''}>${esc(text)}</span>`);
  const m = Number(d.money) || 0;
  if (Math.abs(m) >= 0.005) chip(`💵 ${m < 0 ? '−' : '+'}$${Math.abs(m).toFixed(2)}`, m < 0 ? 'neg' : 'pos');
  const en = Number(d.energy) || 0;
  if (en) chip(`⚡ ${signed(en)}`, en < 0 ? 'neg' : 'pos');
  for (const [name, v] of Object.entries(d.relationships || {})) {
    const n = Number(v) || 0;
    if (n) chip(`${n > 0 ? '❤️' : '💔'} ${name} ${signed(n)}`, n < 0 ? 'neg' : 'pos');
  }
  for (const [cls, v] of Object.entries(d.grade || {})) {
    if (v != null) chip(`🎓 ${cls} ${Math.round(Number(v))}%`, 'info');
  }
  for (const [cls, v] of Object.entries(d.exam || {})) {
    if (v != null) chip(`📝 ${cls} 期中考 ${Math.round(Number(v))} 分`, 'info');
  }
  for (const [cls, v] of Object.entries(d.final || {})) {
    if (v != null) chip(`🎓 ${cls} 期末考 ${Math.round(Number(v))} 分`, 'info');
  }
  const tomorrow = Array.isArray(d.tomorrow) ? d.tomorrow : [];
  for (const t of tomorrow) {
    const note = t && typeof t === 'object' ? t.note : t;
    if (note) chip(`🌅 明天：${note}`, 'tomorrow');
  }
  const words = Array.isArray(d.vocab_new) ? d.vocab_new : [];
  if (words.length) chip(`📚 +${words.length} new word${words.length > 1 ? 's' : ''}`, 'info', words.join(', '));
  for (const [k, v] of Object.entries(d.english || {})) {
    const n = Number(v) || 0;
    if (n) chip(`🗣️ ${(STAT_LABELS[k] || [k, k])[1]} ${signed(n)}`, n < 0 ? 'neg' : 'pos');
  }
  return chips.length ? `<div class="delta"><h3>📈 檔案變化 <span class="en">Profile changes</span></h3><div class="delta-chips">${chips.join('')}</div></div>` : '';
}

function showResult(r) {
  game.resultShown = true;
  game.waiting = false;
  game.awaitingScene = false;
  el.evaluating.hidden = true;
  el.hint.hidden = true;
  closeHandout();
  resetDialog();
  updateInputState();

  const items = Array.isArray(r.items) ? r.items : [];
  const completed = r.completed ?? items.filter((i) => i.ok).length;
  const totalItems = r.total_items ?? items.length;
  const allDone = totalItems > 0 && completed >= totalItems;
  setEmotion(allDone ? 'happy' : 'sorry');
  if (r.scene) game.sceneId = r.scene;

  const itemsHtml = items.map((i) => `<li class="${i.ok ? '' : 'bad'}"><span>${i.ok ? '✅' : '❌'}</span><span class="lbl">${esc(i.label)}</span>${i.note ? `<span class="cnt">${esc(i.note)}</span>` : ''}</li>`).join('') || '<li>—</li>';
  const extras = Array.isArray(r.extra) && r.extra.length ? `<div>🧺 額外 <span class="en">Extras</span>：${r.extra.map(esc).join(', ')}</div>` : '';
  const left = r.money_left != null ? `<div>💵 剩餘金額 <span class="en">Money left</span>：${money(r.money_left)}</div>` : '';

  let scoreHtml;
  const s = r.score;
  if (s && typeof s === 'object') {
    const vocab = Array.isArray(s.vocab) && s.vocab.length ? `<div class="chips">${s.vocab.map((w) => `<span class="chip">${esc(w)}</span>`).join('')}</div>` : '<p class="en">—</p>';
    const tips = Array.isArray(s.tips) && s.tips.length ? `<ul class="tips">${s.tips.map((t) => `<li>${esc(t)}</li>`).join('')}</ul>` : '<p class="en">—</p>';
    scoreHtml = `
      <div class="rbox">
        <h3>🗣️ 英文表現 <span class="en">Your English</span></h3>
        ${meter('流暢度 <span class="en">Fluency</span>', s.fluency)}
        ${meter('禮貌 <span class="en">Politeness</span>', s.politeness)}
        ${meter('正確性 <span class="en">Accuracy</span>', s.accuracy)}
        <h3 style="margin-top:.7em">📚 新單字 <span class="en">New words</span></h3>
        ${vocab}
        <h3 style="margin-top:.7em">💡 小建議 <span class="en">Tips</span></h3>
        ${tips}
      </div>`;
  } else {
    scoreHtml = `<div class="rbox"><h3>🗣️ 英文表現 <span class="en">Your English</span></h3><p>評分暫時無法使用。<br><span class="en">The evaluator is unavailable this time.</span></p></div>`;
  }

  const replayable = r.replayable !== false;
  const notes = Array.isArray(r.notes) ? r.notes.filter((n) => n != null && String(n).trim()) : [];
  const notesHtml = notes.length
    ? `<div class="rnotes"><h3>📌 後續 <span class="en">What happens next</span></h3><ul>${notes.map((n) => `<li>${esc(n)}</li>`).join('')}</ul></div>`
    : '';
  const title = r.title || (game.scene && game.scene.title) || '';
  el.resultCard.innerHTML = `
    <h2>${allDone ? '🎉 任務完成！' : '🧾 結果'} <span class="en">${allDone ? 'Mission complete!' : 'Results'}</span></h2>
    <p class="rsub">${esc(title)} · ${esc(completed)}/${esc(totalItems)}</p>
    <div class="result-grid">
      <div class="rbox">
        <h3>📝 ${labelHtml(game.objTitle || '目標 Goals')}</h3>
        <div class="big-score">${esc(r.summary_line || `${completed} / ${totalItems}`)}</div>
        <ul class="ritems">${itemsHtml}</ul>
        ${extras || left ? `<div class="rmeta">${extras}${left}</div>` : ''}
      </div>
      ${scoreHtml}
    </div>
    ${s && s.summary ? `<p class="summary">${esc(s.summary)}</p>` : ''}
    ${notesHtml}
    ${deltaChips(r.profile_delta)}
    <div class="result-actions">
      <button id="campusBtn" class="btn" type="button">回到校園 <span class="en">Back to campus</span> 🏫</button>
      ${replayable ? '<button id="replayBtn" class="btn btn-ghost" type="button">再玩一次 <span class="en">Replay</span> ↻</button>' : ''}
    </div>`;
  el.result.hidden = false;
  $('#campusBtn').addEventListener('click', () => send({ type: 'menu' }));
  if (replayable) $('#replayBtn').addEventListener('click', () => startScene(game.sceneId));
  logAdd('sys', `結果 Result: ${r.summary_line || `${completed}/${totalItems}`}`);
}

// ---------- boot ----------
updateInputState();
updateMenuButtons();
connect();
