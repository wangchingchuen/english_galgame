// art.js — original inline-SVG art for "Study Abroad" (supermarket + classroom scenes).
// All layers share viewBox 0 0 1600 900 with `xMidYMid slice` so they stay aligned.

export const EMOTIONS = ['neutral', 'happy', 'thinking', 'sorry', 'confused', 'surprised'];

const VB = 'viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice" xmlns="http://www.w3.org/2000/svg"';

// ---------- helpers ----------
function rngFrom(seed) {
  // mulberry32
  let a = seed >>> 0;
  return () => {
    a |= 0; a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const f = (n) => Math.round(n * 10) / 10;
const pick = (rng, arr) => arr[Math.floor(rng() * arr.length)];
const between = (rng, a, b) => a + (b - a) * rng();

const LEAF = [
  [0, -1], [0.12, -0.62], [0.35, -0.72], [0.28, -0.3], [0.62, -0.42], [0.55, -0.25], [0.9, -0.22],
  [0.72, 0], [0.8, 0.12], [0.42, 0.22], [0.48, 0.4], [0.06, 0.3], [0.06, 0.72], [-0.06, 0.72],
  [-0.06, 0.3], [-0.48, 0.4], [-0.42, 0.22], [-0.8, 0.12], [-0.72, 0], [-0.9, -0.22], [-0.55, -0.25],
  [-0.62, -0.42], [-0.28, -0.3], [-0.35, -0.72], [-0.12, -0.62],
];
export function mapleLeaf(cx, cy, s, fill, extra = '') {
  const pts = LEAF.map(([x, y]) => `${f(cx + x * s)},${f(cy + y * s)}`).join(' ');
  return `<polygon points="${pts}" fill="${fill}" stroke-linejoin="round" ${extra}/>`;
}

/** Stand-alone maple leaf icon (for the title / UI). */
export function leafIcon(size = 48, fill = '#d4553a') {
  return `<svg width="${size}" height="${size}" viewBox="-1 -1.05 2 2" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">${mapleLeaf(0, 0, 0.95, fill)}</svg>`;
}

const PRODUCT_COLORS = ['#e4572e', '#f3a712', '#29335c', '#669bbc', '#a8c686', '#db5461', '#f6ae2d',
  '#86bbd8', '#9e6240', '#2f9c95', '#e07a5f', '#81b29a', '#f2cc8f', '#6d597a', '#ee964b', '#3d5a80'];

function product(type, px, by, pw, ph, color) {
  const top = by - ph;
  switch (type) {
    case 'bottle': {
      const bh = ph * 0.68;
      return `<g>
        <rect x="${f(px + pw * 0.3)}" y="${f(top + 4)}" width="${f(pw * 0.4)}" height="${f(ph * 0.36)}" rx="2" fill="${color}"/>
        <rect x="${f(px + pw * 0.26)}" y="${f(top)}" width="${f(pw * 0.48)}" height="7" rx="2" fill="#3b2a20" opacity=".8"/>
        <rect x="${f(px)}" y="${f(by - bh)}" width="${f(pw)}" height="${f(bh)}" rx="${f(pw * 0.3)}" fill="${color}"/>
        <rect x="${f(px)}" y="${f(by - bh * 0.7)}" width="${f(pw)}" height="${f(bh * 0.32)}" fill="#fffaf0" opacity=".75"/>
        <rect x="${f(px + pw * 0.16)}" y="${f(by - bh * 0.95)}" width="${f(pw * 0.13)}" height="${f(bh * 0.8)}" rx="2" fill="#fff" opacity=".35"/>
      </g>`;
    }
    case 'can':
      return `<g>
        <rect x="${f(px)}" y="${f(top)}" width="${f(pw)}" height="${f(ph)}" rx="3" fill="${color}"/>
        <rect x="${f(px)}" y="${f(top + ph * 0.3)}" width="${f(pw)}" height="${f(ph * 0.38)}" fill="#fffaf0" opacity=".7"/>
        <ellipse cx="${f(px + pw / 2)}" cy="${f(top + 2)}" rx="${f(pw / 2)}" ry="3" fill="#d9d2c8"/>
        <rect x="${f(px + pw * 0.72)}" y="${f(top)}" width="${f(pw * 0.28)}" height="${f(ph)}" rx="2" fill="#000" opacity=".12"/>
      </g>`;
    case 'jar':
      return `<g>
        <rect x="${f(px)}" y="${f(top + 7)}" width="${f(pw)}" height="${f(ph - 7)}" rx="6" fill="${color}"/>
        <rect x="${f(px + 2)}" y="${f(top)}" width="${f(pw - 4)}" height="9" rx="2" fill="#c9973f"/>
        <circle cx="${f(px + pw / 2)}" cy="${f(by - ph * 0.42)}" r="${f(Math.min(pw, ph) * 0.24)}" fill="#fffaf0" opacity=".8"/>
        <rect x="${f(px + pw * 0.14)}" y="${f(top + 12)}" width="${f(pw * 0.12)}" height="${f(ph * 0.6)}" rx="2" fill="#fff" opacity=".3"/>
      </g>`;
    default: // box
      return `<g>
        <rect x="${f(px)}" y="${f(top)}" width="${f(pw)}" height="${f(ph)}" rx="2" fill="${color}"/>
        <rect x="${f(px)}" y="${f(top)}" width="${f(pw)}" height="4" fill="#fff" opacity=".28"/>
        <rect x="${f(px + 3)}" y="${f(top + ph * 0.28)}" width="${f(pw - 6)}" height="${f(ph * 0.3)}" rx="2" fill="#fffaf0" opacity=".78"/>
        <circle cx="${f(px + pw / 2)}" cy="${f(top + ph * 0.43)}" r="${f(Math.min(pw, ph) * 0.1)}" fill="${color}"/>
        <rect x="${f(px + pw * 0.74)}" y="${f(top)}" width="${f(pw * 0.26)}" height="${f(ph)}" fill="#000" opacity=".13"/>
      </g>`;
  }
}

function shelfFrame(x, y, w, h, rows) {
  const rowH = (h - 20) / rows;
  let s = `<rect x="${x + 8}" y="${y + 10}" width="${w}" height="${h}" rx="8" fill="#5b3a26" opacity=".18" filter="url(#soft)"/>
    <rect x="${x}" y="${y}" width="${w}" height="${h}" rx="8" fill="url(#woodDark)"/>
    <rect x="${x + 10}" y="${y + 10}" width="${w - 20}" height="${h - 20}" rx="3" fill="url(#shelfBack)"/>`;
  const boards = [];
  for (let r = 0; r < rows; r++) {
    const by = y + 10 + (r + 1) * rowH - 8;
    boards.push(by);
  }
  return { s, boards, rowH };
}

function boardsSvg(x, w, boards, rng) {
  let s = '';
  for (const by of boards) {
    s += `<rect x="${x + 6}" y="${f(by)}" width="${w - 12}" height="12" rx="2" fill="url(#woodLight)"/>
      <rect x="${x + 6}" y="${f(by)}" width="${w - 12}" height="2" fill="#f3cfa4" opacity=".8"/>
      <rect x="${x + 6}" y="${f(by + 12)}" width="${w - 12}" height="5" fill="#3b2a20" opacity=".18"/>`;
    // price tags
    for (let tx = x + 22; tx < x + w - 40; tx += between(rng, 55, 95)) {
      s += `<rect x="${f(tx)}" y="${f(by + 2)}" width="20" height="9" rx="1.5" fill="#fffdf6"/>
        <rect x="${f(tx + 3)}" y="${f(by + 5)}" width="12" height="2.5" fill="#d4553a"/>`;
    }
  }
  return s;
}

function stockedShelf(x, y, w, h, rows, seed, types) {
  const rng = rngFrom(seed);
  const { s, boards, rowH } = shelfFrame(x, y, w, h, rows);
  let out = s;
  for (const by of boards) {
    let cx = x + 16;
    // each row has a "brand" rhythm: runs of same product
    while (cx < x + w - 30) {
      const type = pick(rng, types);
      const color = pick(rng, PRODUCT_COLORS);
      const pw = type === 'can' ? between(rng, 20, 26) : type === 'bottle' ? between(rng, 18, 26) : between(rng, 26, 44);
      const ph = Math.min(rowH - 20, (type === 'bottle' ? between(rng, 0.7, 0.9) : between(rng, 0.5, 0.8)) * (rowH - 14));
      const run = 1 + Math.floor(rng() * 3);
      for (let k = 0; k < run && cx + pw < x + w - 14; k++) {
        out += product(type, cx, by, pw, ph, color);
        cx += pw + 2;
      }
      cx += between(rng, 3, 9);
    }
  }
  return out + boardsSvg(x, w, boards, rng);
}

function fruitPile(x0, by, width, r, color, hi, rng, leaf) {
  let s = '';
  const n = Math.max(1, Math.floor(width / (r * 2)));
  for (let row = 0; row < 3; row++) {
    const count = n - row;
    if (count <= 0) break;
    const offset = x0 + r + row * r + (width - n * 2 * r) / 2;
    for (let i = 0; i < count; i++) {
      const cx = offset + i * 2 * r + between(rng, -1.5, 1.5);
      const cy = by - r - row * r * 1.55;
      s += `<circle cx="${f(cx)}" cy="${f(cy)}" r="${r}" fill="${color}"/>
        <circle cx="${f(cx - r * 0.35)}" cy="${f(cy - r * 0.38)}" r="${f(r * 0.28)}" fill="${hi}" opacity=".55"/>`;
      if (leaf) s += `<path d="M${f(cx)} ${f(cy - r)} q4 -7 9 -5" stroke="#4f7d32" stroke-width="2.5" fill="none" stroke-linecap="round"/>`;
    }
  }
  return s;
}

function scallions(x0, by, width, rng) {
  let s = '';
  for (let x = x0 + 6; x < x0 + width - 6; x += 9) {
    const h = between(rng, 48, 66);
    const lean = between(rng, -6, 6);
    s += `<path d="M${f(x)} ${by - 2} q${f(lean / 2)} ${-h * 0.5} ${f(lean)} ${f(-h)}" stroke="#5ea33b" stroke-width="5" fill="none" stroke-linecap="round"/>
      <path d="M${f(x)} ${by - 2} l0 -12" stroke="#f4f1e6" stroke-width="5.5" stroke-linecap="round"/>`;
  }
  s += `<rect x="${f(x0 + width / 2 - 16)}" y="${by - 20}" width="32" height="7" rx="3" fill="#d4553a"/>`;
  return s;
}

function lettuce(x0, by, width, rng) {
  let s = '';
  for (let x = x0 + 22; x < x0 + width - 16; x += 40) {
    s += `<circle cx="${f(x)}" cy="${by - 22}" r="21" fill="#7cb342"/>
      <circle cx="${f(x - 9)}" cy="${by - 28}" r="13" fill="#9ccc65"/>
      <circle cx="${f(x + 8)}" cy="${by - 18}" r="11" fill="#8bc34a"/>
      <path d="M${f(x - 12)} ${by - 22} q12 -10 24 0" stroke="#c5e1a5" stroke-width="2" fill="none"/>`;
  }
  return s;
}

function carrots(x0, by, width, rng) {
  let s = '';
  for (let x = x0 + 8; x < x0 + width - 12; x += 13) {
    const h = between(rng, 40, 52);
    s += `<path d="M${f(x)} ${by - 4} l6 ${-h} l6 ${h} z" fill="#f08a24" transform="rotate(${f(between(rng, -6, 6))} ${f(x + 6)} ${by})"/>
      <path d="M${f(x + 6)} ${f(by - h - 4)} l-5 -10 M${f(x + 6)} ${f(by - h - 4)} l5 -11" stroke="#5ea33b" stroke-width="3" stroke-linecap="round"/>`;
  }
  return s;
}

function crate(x, by, w, label) {
  return `<rect x="${x}" y="${by - 26}" width="${w}" height="26" rx="2" fill="#c48a55"/>
    <rect x="${x}" y="${by - 26}" width="${w}" height="4" fill="#e0ad79"/>
    <rect x="${x}" y="${by - 14}" width="${w}" height="3" fill="#9b6a3f"/>
    <rect x="${x + w / 2 - 22}" y="${by - 23}" width="44" height="16" rx="2" fill="#fffdf6"/>
    <text x="${x + w / 2}" y="${by - 11.5}" font-family="Nunito, sans-serif" font-size="11" font-weight="800" fill="#d4553a" text-anchor="middle">${label}</text>`;
}

function produceUnit(x, y, w, h) {
  const rng = rngFrom(11);
  const rows = 4;
  const { s, boards } = shelfFrame(x, y, w, h, rows);
  let out = s;
  const third = (w - 40) / 3;
  const rowsContent = [
    [['apple'], ['orange'], ['lemon']],
    [['scallion'], ['lettuce'], ['tomato']],
    [['carrot'], ['onion'], ['lime']],
    [['potato'], ['apple'], ['orange']],
  ];
  const prices = ['$0.99', '$1.29', '$2.49', '$1.79', '$0.89', '$3.19'];
  boards.forEach((by, ri) => {
    rowsContent[ri].forEach(([kind], ci) => {
      const x0 = x + 14 + ci * (third + 6);
      const top = by - 26;
      let inner = '';
      if (kind === 'apple') inner = fruitPile(x0, top, third, 11, '#d64545', '#ffb3a7', rng, true);
      else if (kind === 'orange') inner = fruitPile(x0, top, third, 11, '#f39c34', '#ffd59a', rng);
      else if (kind === 'lemon') inner = fruitPile(x0, top, third, 10, '#f4d35e', '#fff3b0', rng);
      else if (kind === 'lime') inner = fruitPile(x0, top, third, 9, '#7cb342', '#d4f0a0', rng);
      else if (kind === 'tomato') inner = fruitPile(x0, top, third, 11, '#e8483b', '#ffb3a7', rng, true);
      else if (kind === 'onion') inner = fruitPile(x0, top, third, 11, '#c9955c', '#f0d2aa', rng);
      else if (kind === 'potato') inner = fruitPile(x0, top, third, 12, '#b98b5e', '#e3c39d', rng);
      else if (kind === 'scallion') inner = scallions(x0, top, third, rng);
      else if (kind === 'lettuce') inner = lettuce(x0, top, third, rng);
      else if (kind === 'carrot') inner = carrots(x0, top, third, rng);
      out += inner + crate(x0, by, third, pick(rng, prices));
    });
  });
  return out + boardsSvg(x, w, boards, rng);
}

function carton(x, by, w, h, band) {
  return `<g>
    <path d="M${x} ${by} v${-h} l${w / 2} ${-w * 0.35} l${w / 2} ${w * 0.35} v${h} z" fill="#fbfbf7"/>
    <path d="M${x + w / 2} ${f(by - h - w * 0.35)} v${-5}" stroke="#e6e6de" stroke-width="4"/>
    <rect x="${x}" y="${f(by - h * 0.62)}" width="${w}" height="${f(h * 0.3)}" fill="${band}"/>
    <rect x="${x + w * 0.7}" y="${f(by - h)}" width="${f(w * 0.3)}" height="${h}" fill="#000" opacity=".08"/>
  </g>`;
}

function coolerUnit(x, y, w, h) {
  const rng = rngFrom(77);
  const rows = 4;
  const ix = x + 16, iy = y + 26, iw = w - 32, ih = h - 60;
  const rowH = ih / rows;
  let s = `<rect x="${x + 8}" y="${y + 12}" width="${w}" height="${h}" rx="12" fill="#1b2630" opacity=".22" filter="url(#soft)"/>
    <rect x="${x}" y="${y}" width="${w}" height="${h}" rx="12" fill="#3c4a57"/>
    <rect x="${x}" y="${y}" width="${w}" height="20" rx="10" fill="#4e5f6e"/>
    <rect x="${ix}" y="${iy}" width="${iw}" height="${ih}" rx="4" fill="url(#coolerIn)"/>
    <rect x="${ix}" y="${iy}" width="${iw}" height="14" fill="#ffffff" opacity=".7"/>`;
  for (let r = 0; r < rows; r++) {
    const by = iy + (r + 1) * rowH - 6;
    let cx = ix + 8;
    while (cx < ix + iw - 30) {
      const choice = rng();
      if (choice < 0.5) {
        const cw = between(rng, 24, 30);
        const band = pick(rng, ['#3d7cc9', '#d64545', '#4caf50', '#f3a712', '#7e57c2']);
        const n = 1 + Math.floor(rng() * 3);
        for (let k = 0; k < n && cx + cw < ix + iw - 6; k++) { s += carton(f(cx), f(by), f(cw), f(rowH * 0.52), band); cx += cw + 3; }
      } else if (choice < 0.8) {
        const col = pick(rng, ['#f8bbd0', '#fff59d', '#b3e5fc', '#c8e6c9']);
        for (let k = 0; k < 3 && cx + 18 < ix + iw - 6; k++) {
          s += `<path d="M${f(cx)} ${f(by - 26)} h18 l-3 26 h-12 z" fill="#fffdf8"/><rect x="${f(cx - 1)}" y="${f(by - 29)}" width="20" height="5" rx="2" fill="${col}"/>`;
          cx += 21;
        }
      } else {
        s += `<path d="M${f(cx)} ${f(by)} l44 0 l0 -20 z" fill="#f6c945"/><circle cx="${f(cx + 32)}" cy="${f(by - 6)}" r="3" fill="#e0a92a"/>`;
        cx += 48;
      }
      cx += between(rng, 2, 8);
    }
    s += `<rect x="${ix}" y="${f(by)}" width="${iw}" height="6" fill="#9fb3c2"/><rect x="${ix}" y="${f(by)}" width="${iw}" height="1.5" fill="#fff" opacity=".8"/>`;
  }
  // glass doors
  const doors = 3, dw = iw / doors;
  for (let d = 0; d < doors; d++) {
    const dx = ix + d * dw;
    s += `<rect x="${f(dx)}" y="${iy}" width="${f(dw)}" height="${ih}" fill="#dff3ff" opacity=".1"/>
      <polygon points="${f(dx + dw * 0.15)},${iy} ${f(dx + dw * 0.42)},${iy} ${f(dx + dw * 0.05)},${iy + ih} ${f(dx - dw * 0.0)},${iy + ih * 0.8}" fill="#fff" opacity=".16"/>
      <polygon points="${f(dx + dw * 0.55)},${iy} ${f(dx + dw * 0.63)},${iy} ${f(dx + dw * 0.3)},${iy + ih} ${f(dx + dw * 0.22)},${iy + ih}" fill="#fff" opacity=".1"/>
      <rect x="${f(dx + dw - 14)}" y="${iy + ih * 0.35}" width="6" height="${f(ih * 0.3)}" rx="3" fill="#c9d4dd"/>`;
    if (d > 0) s += `<rect x="${f(dx - 3)}" y="${iy}" width="6" height="${ih}" fill="#5c6b78"/>`;
  }
  s += `<rect x="${ix}" y="${iy}" width="${iw}" height="${ih}" rx="4" fill="none" stroke="#5c6b78" stroke-width="5"/>
    <rect x="${x + 10}" y="${y + h - 28}" width="${w - 20}" height="20" rx="3" fill="#2c3741"/>`;
  for (let gx = x + 20; gx < x + w - 20; gx += 10) s += `<rect x="${gx}" y="${y + h - 24}" width="4" height="12" rx="2" fill="#46545f"/>`;
  return s;
}

function aisleSign(cx, y, num, name) {
  const w = 200, h = 46;
  return `<g>
    <line x1="${cx - 70}" y1="0" x2="${cx - 70}" y2="${y}" stroke="#6b5444" stroke-width="2.5"/>
    <line x1="${cx + 70}" y1="0" x2="${cx + 70}" y2="${y}" stroke="#6b5444" stroke-width="2.5"/>
    <rect x="${cx - w / 2 + 3}" y="${y + 5}" width="${w}" height="${h}" rx="12" fill="#2c3a2c" opacity=".25"/>
    <rect x="${cx - w / 2}" y="${y}" width="${w}" height="${h}" rx="12" fill="url(#signGreen)" stroke="#2c5c39" stroke-width="3"/>
    <rect x="${cx - w / 2 + 6}" y="${y + 4}" width="${w - 12}" height="6" rx="3" fill="#fff" opacity=".18"/>
    <circle cx="${cx - w / 2 + 26}" cy="${y + h / 2}" r="16" fill="#fffaf0"/>
    <text x="${cx - w / 2 + 26}" y="${y + h / 2 + 7}" font-family="Nunito, sans-serif" font-size="21" font-weight="900" fill="#2c5c39" text-anchor="middle">${num}</text>
    <text x="${cx + 16}" y="${y + h / 2 + 8}" font-family="Nunito, sans-serif" font-size="22" font-weight="800" fill="#fffaf0" text-anchor="middle" letter-spacing="1">${name}</text>
  </g>`;
}

function pendantLamp(cx) {
  return `<g>
    <ellipse cx="${cx}" cy="150" rx="210" ry="130" fill="url(#lampGlow)"/>
    <line x1="${cx}" y1="0" x2="${cx}" y2="44" stroke="#4a3a30" stroke-width="3"/>
    <path d="M${cx - 34} 78 L${cx - 16} 44 L${cx + 16} 44 L${cx + 34} 78 Z" fill="#2f6b43"/>
    <path d="M${cx - 16} 44 L${cx + 16} 44 L${cx + 20} 52 L${cx - 20} 52 Z" fill="#245534"/>
    <ellipse cx="${cx}" cy="80" rx="18" ry="8" fill="#fff6d6"/>
    <ellipse cx="${cx}" cy="80" rx="36" ry="5" fill="#ffe7a8" opacity=".6"/>
  </g>`;
}

// ---------- background ----------
export function renderBackground(sceneId = 'supermarket', opts = {}) {
  if (sceneId === 'classroom') return classroomBackground(opts.board);
  if (sceneId === 'clinic') return clinicBackground();
  if (sceneId === 'police') return policeBackground();
  if (sceneId === 'cafe') return cafeBackground();
  if (sceneId === 'phone') return repairBackground();
  if (sceneId === 'loan') return officeBackground();
  if (sceneId === 'dorm') return dormBackground();
  if (sceneId === 'party') return partyBackground(opts.variant);
  if (sceneId === 'groupwork') return classroomBackground(opts.board);
  if (sceneId === 'date') return dateBackground(opts.variant);
  if (sceneId === 'midterm') return examRoomBackground('MIDTERM');
  if (sceneId === 'final') return examRoomBackground('FINAL');
  const rng = rngFrom(5);
  let bokeh = '';
  for (let i = 0; i < 18; i++) {
    bokeh += `<circle cx="${f(between(rng, 0, 1600))}" cy="${f(between(rng, 90, 520))}" r="${f(between(rng, 6, 22))}" fill="#fff6dc" opacity="${f(between(rng, 0.05, 0.16) * 100) / 100}"/>`;
  }
  // floor tiles in perspective
  let tiles = '';
  for (let i = -10; i <= 26; i++) {
    const xb = i * 100;
    tiles += `<line x1="${f(800 + (xb - 800) * 0.35)}" y1="640" x2="${xb}" y2="900" stroke="#a87e58" stroke-width="1.5" opacity=".35"/>`;
  }
  [668, 704, 752, 816].forEach((y) => { tiles += `<line x1="0" y1="${y}" x2="1600" y2="${y}" stroke="#a87e58" stroke-width="1.5" opacity=".35"/>`; });

  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs>
    <linearGradient id="wall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fbe8cf"/><stop offset="1" stop-color="#f0cfa9"/></linearGradient>
    <linearGradient id="ceil" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d9b48e"/><stop offset="1" stop-color="#ecd0ae"/></linearGradient>
    <linearGradient id="floor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d8b48a"/><stop offset="1" stop-color="#b48760"/></linearGradient>
    <linearGradient id="woodDark" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#7a4e32"/><stop offset=".5" stop-color="#8f5f3e"/><stop offset="1" stop-color="#6e452c"/></linearGradient>
    <linearGradient id="woodLight" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#c58b5c"/><stop offset="1" stop-color="#9b6640"/></linearGradient>
    <linearGradient id="shelfBack" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e2c8a6"/><stop offset="1" stop-color="#f3e2c9"/></linearGradient>
    <linearGradient id="coolerIn" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f1faff"/><stop offset="1" stop-color="#c4def0"/></linearGradient>
    <linearGradient id="signGreen" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4f9161"/><stop offset="1" stop-color="#376b45"/></linearGradient>
    <linearGradient id="banner" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9a6543"/><stop offset="1" stop-color="#744629"/></linearGradient>
    <radialGradient id="lampGlow"><stop offset="0" stop-color="#fff3c8" stop-opacity=".85"/><stop offset=".5" stop-color="#ffe7b0" stop-opacity=".25"/><stop offset="1" stop-color="#ffe7b0" stop-opacity="0"/></radialGradient>
    <radialGradient id="warmLight" cx=".45" cy=".25" r=".8"><stop offset="0" stop-color="#fff4d8" stop-opacity=".55"/><stop offset=".6" stop-color="#ffd9a0" stop-opacity=".08"/><stop offset="1" stop-color="#6b3b1f" stop-opacity=".22"/></radialGradient>
    <linearGradient id="beam" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff8e0" stop-opacity=".35"/><stop offset="1" stop-color="#fff8e0" stop-opacity="0"/></linearGradient>
    <filter id="soft" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="6"/></filter>
  </defs>
  <rect width="1600" height="900" fill="url(#wall)"/>
  <rect y="600" width="1600" height="40" fill="#e5c29b"/>
  <rect y="640" width="1600" height="260" fill="url(#floor)"/>
  ${tiles}
  <rect y="636" width="1600" height="8" fill="#8f5f3e"/>
  <rect width="1600" height="84" fill="url(#ceil)"/>
  <rect y="84" width="1600" height="6" fill="#c79f78"/>
  ${[800, 1240, 1480].map((x) => `<rect x="${x - 40}" y="22" width="80" height="12" rx="6" fill="#fffbe8" opacity=".9"/><rect x="${x - 60}" y="34" width="120" height="30" fill="url(#beam)"/>`).join('')}

  ${produceUnit(28, 214, 384, 420)}
  ${stockedShelf(430, 214, 384, 420, 4, 23, ['box', 'box', 'jar', 'bottle'])}
  ${stockedShelf(832, 214, 384, 420, 4, 42, ['box', 'bottle', 'bottle', 'can'])}
  ${coolerUnit(1236, 200, 340, 440)}

  ${pendantLamp(640)}${pendantLamp(1030)}${pendantLamp(1400)}

  ${aisleSign(220, 150, 1, 'Produce')}
  ${aisleSign(622, 150, 2, 'Pantry')}
  ${aisleSign(1024, 150, 4, 'Household')}
  ${aisleSign(1406, 140, 5, 'Dairy')}

  <g transform="translate(34 8) scale(.9)">${bannerInner()}</g>
  ${bokeh}
  <rect width="1600" height="900" fill="url(#warmLight)"/>
</svg>`;
}

// ---------- counter / foreground ----------
export function renderCounter(sceneId = 'supermarket', variant = undefined) {
  if (sceneId === 'classroom') return classroomLectern();
  if (sceneId === 'clinic') return clinicDesk();
  if (sceneId === 'police') return policeCounter();
  if (sceneId === 'cafe') return cafeCounter();
  if (sceneId === 'phone') return repairCounter();
  if (sceneId === 'loan') return officeDesk();
  if (sceneId === 'dorm') return dormCounter();
  if (sceneId === 'party') return partyCounter();
  if (sceneId === 'groupwork') return groupworkCounter();
  if (sceneId === 'date') return dateForeground(variant);
  if (sceneId === 'midterm' || sceneId === 'final') return examDesk();
  let seams = '';
  for (let x = 450; x < 1260; x += 110) seams += `<rect x="${x}" y="640" width="3" height="260" fill="#244c30" opacity=".5"/>`;
  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs>
    <linearGradient id="ctrTop" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e2b07e"/><stop offset="1" stop-color="#b9824f"/></linearGradient>
    <linearGradient id="ctrFront" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4a8a5a"/><stop offset="1" stop-color="#2c5c39"/></linearGradient>
    <linearGradient id="screenG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7ee0cf"/><stop offset="1" stop-color="#2fa597"/></linearGradient>
    <linearGradient id="basket" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e2574a"/><stop offset="1" stop-color="#b63a30"/></linearGradient>
    <filter id="ctrShadow" x="-10%" y="-30%" width="120%" height="160%"><feDropShadow dx="0" dy="-6" stdDeviation="10" flood-color="#3b2214" flood-opacity=".35"/></filter>
  </defs>
  <g filter="url(#ctrShadow)">
    <polygon points="380,604 1270,604 1306,640 344,640" fill="url(#ctrTop)"/>
    <rect x="344" y="640" width="962" height="260" fill="url(#ctrFront)"/>
  </g>
  <rect x="380" y="604" width="890" height="4" fill="#f4cfa0"/>
  <rect x="344" y="640" width="962" height="10" fill="#244c30" opacity=".6"/>
  ${seams}
  <circle cx="825" cy="770" r="56" fill="#fffaf0" opacity=".92"/>
  ${mapleLeaf(825, 768, 40, '#d4553a')}
  <!-- conveyor -->
  <polygon points="600,608 900,608 910,622 590,622" fill="#2f2a28"/>
  <!-- basket -->
  <g>
    <rect x="452" y="520" width="16" height="70" rx="6" fill="#e0b98a" transform="rotate(-18 460 560)"/>
    <ellipse cx="505" cy="548" rx="16" ry="15" fill="#d64545"/><circle cx="499" cy="542" r="4.5" fill="#ffb3a7" opacity=".7"/>
    <path d="M505 534 q4 -8 10 -6" stroke="#4f7d32" stroke-width="3" fill="none"/>
    <path d="M430 556 h140 l-12 52 h-116 z" fill="url(#basket)"/>
    <path d="M440 568 h120 M444 582 h112 M448 596 h104" stroke="#8f2a22" stroke-width="2.5" opacity=".55"/>
    <path d="M455 556 q45 -50 90 0" stroke="#8f2a22" stroke-width="6" fill="none" stroke-linecap="round"/>
  </g>
  <!-- card reader -->
  <g>
    <rect x="955" y="566" width="40" height="40" rx="6" fill="#3a3a3f"/>
    <rect x="961" y="572" width="28" height="12" rx="2" fill="url(#screenG)"/>
    <circle cx="968" cy="592" r="2.5" fill="#888"/><circle cx="975" cy="592" r="2.5" fill="#888"/><circle cx="982" cy="592" r="2.5" fill="#888"/>
  </g>
  <!-- register -->
  <g>
    <rect x="1040" y="560" width="170" height="46" rx="8" fill="#5a5f66"/>
    <rect x="1040" y="560" width="170" height="8" rx="4" fill="#767c84"/>
    <rect x="1118" y="510" width="12" height="52" fill="#4a4f56"/>
    <rect x="1062" y="452" width="124" height="66" rx="8" fill="#3a3e44"/>
    <rect x="1070" y="460" width="108" height="50" rx="4" fill="url(#screenG)"/>
    <text x="1124" y="484" font-family="Nunito, sans-serif" font-size="13" font-weight="900" fill="#0f3d38" text-anchor="middle">MAPLE</text>
    <text x="1124" y="502" font-family="Nunito, sans-serif" font-size="11" font-weight="800" fill="#0f3d38" text-anchor="middle">Thank you!</text>
    <rect x="1072" y="462" width="104" height="10" rx="3" fill="#fff" opacity=".18"/>
  </g>
</svg>`;
}

/** Store name banner hanging from the ceiling (part of background layer, separate for reuse). */
export function renderBanner() {
  return `<svg viewBox="0 0 520 90" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">${bannerInner()}</svg>`;
}
function bannerInner() {
  return `<defs><linearGradient id="bnr" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9a6543"/><stop offset="1" stop-color="#6f4327"/></linearGradient></defs>
    <rect x="6" y="10" width="508" height="74" rx="14" fill="#3b2214" opacity=".25"/>
    <rect x="0" y="4" width="508" height="74" rx="14" fill="url(#bnr)" stroke="#5a3520" stroke-width="3"/>
    <rect x="10" y="12" width="488" height="58" rx="9" fill="none" stroke="#e8b04b" stroke-width="2" stroke-dasharray="2 6" stroke-linecap="round"/>
    ${mapleLeaf(52, 42, 24, '#e8553a')}
    <text x="276" y="53" font-family="Nunito, sans-serif" font-size="34" font-weight="900" fill="#fff3dc" text-anchor="middle" letter-spacing="1">Maple Corner Market</text>`;
}

// ---------- Maya ----------
const SKIN = '#fde2cc', SKIN_SH = '#f2c4a6', HAIR = '#a8482a', HAIR_D = '#6e2c18', LINE = '#3a1d10';

function eyeOpen(cx, cy, opt = {}) {
  const { dx = 0, dy = 0, ry = 20, irisR = 1, lid = 0, id } = opt;
  const irx = 12 * irisR, iry = 16 * irisR;
  return `<g>
    <clipPath id="${id}"><ellipse cx="${cx}" cy="${cy}" rx="17" ry="${ry}"/></clipPath>
    <ellipse cx="${cx}" cy="${cy}" rx="17" ry="${ry}" fill="#fffdfb"/>
    <g clip-path="url(#${id})">
      <ellipse cx="${cx + dx}" cy="${cy + 3 + dy}" rx="${irx}" ry="${iry}" fill="url(#iris)"/>
      <ellipse cx="${cx + dx}" cy="${cy + 4 + dy}" rx="${f(5 * irisR)}" ry="${f(7 * irisR)}" fill="#2b1608"/>
      <circle cx="${cx + dx - 4}" cy="${cy - 5 + dy}" r="4.2" fill="#fff"/>
      <circle cx="${cx + dx + 5}" cy="${cy + 9 + dy}" r="2" fill="#fff" opacity=".9"/>
      <rect x="${cx - 18}" y="${cy - ry - 2}" width="36" height="${8 + lid}" fill="${SKIN}"/>
      <ellipse cx="${cx}" cy="${cy - ry + 2}" rx="17" ry="5" fill="#000" opacity=".08"/>
    </g>
    <path d="M${cx - 20} ${cy - ry + 9 + lid} Q${cx} ${cy - ry - 6 + lid} ${cx + 20} ${cy - ry + 8 + lid}" stroke="${LINE}" stroke-width="4.5" fill="none" stroke-linecap="round"/>
    <path d="M${cx + (cx < 0 ? -19 : 19)} ${cy - ry + 9 + lid} l${cx < 0 ? -6 : 6} -4" stroke="${LINE}" stroke-width="3" stroke-linecap="round"/>
    <path d="M${cx - 10} ${cy + ry - 1} Q${cx} ${cy + ry + 2} ${cx + 10} ${cy + ry - 1}" stroke="${LINE}" stroke-width="1.6" fill="none" opacity=".5"/>
  </g>`;
}

function eyeClosedHappy(cx, cy) {
  return `<path d="M${cx - 17} ${cy + 5} Q${cx} ${cy - 14} ${cx + 17} ${cy + 5}" stroke="${LINE}" stroke-width="4.8" fill="none" stroke-linecap="round"/>
    <path d="M${cx + (cx < 0 ? -16 : 16)} ${cy + 4} l${cx < 0 ? -5 : 5} -2" stroke="${LINE}" stroke-width="3" stroke-linecap="round"/>`;
}

function brow(d) { return `<path d="${d}" stroke="${HAIR_D}" stroke-width="4.5" fill="none" stroke-linecap="round"/>`; }

const MOUTH_FILL = '#a8413e';
const TONGUE = '#f08a8a';

function face(emotion) {
  const L = -34, R = 34, EY = 268;
  let eyes = '', brows = '', mClosed = '', mOpen = '', blush = 0.35, fx = '', blink = true;

  switch (emotion) {
    case 'happy':
      eyes = eyeClosedHappy(L, EY) + eyeClosedHappy(R, EY);
      blink = false;
      brows = brow(`M${L - 16} ${EY - 36} Q${L} ${EY - 44} ${L + 15} ${EY - 37}`) + brow(`M${R - 15} ${EY - 37} Q${R} ${EY - 44} ${R + 16} ${EY - 36}`);
      mClosed = `<path d="M-17 311 Q0 329 17 311" stroke="${MOUTH_FILL}" stroke-width="3.2" fill="none" stroke-linecap="round"/>`;
      mOpen = `<path d="M-17 310 Q0 338 17 310 Z" fill="${MOUTH_FILL}"/><ellipse cx="0" cy="326" rx="8" ry="4" fill="${TONGUE}"/><path d="M-14 311 h28" stroke="#fff" stroke-width="2.5" opacity=".9"/>`;
      blush = 0.6;
      fx = sparkle(-118, 175, 12) + sparkle(122, 205, 9) + sparkle(105, 150, 6);
      break;
    case 'thinking':
      eyes = eyeOpen(L, EY, { dx: 4, dy: -7, lid: 3, id: 'eyeL' }) + eyeOpen(R, EY, { dx: 4, dy: -7, lid: 3, id: 'eyeR' });
      brows = brow(`M${L - 16} ${EY - 33} Q${L} ${EY - 38} ${L + 15} ${EY - 33}`) + brow(`M${R - 15} ${EY - 40} Q${R} ${EY - 46} ${R + 16} ${EY - 40}`);
      mClosed = `<path d="M-8 321 Q2 317 11 320" stroke="${MOUTH_FILL}" stroke-width="3" fill="none" stroke-linecap="round"/>`;
      mOpen = `<ellipse cx="2" cy="320" rx="6" ry="5" fill="${MOUTH_FILL}"/>`;
      fx = `<g class="fx-dots"><circle cx="102" cy="196" r="6" fill="#fffaf0" stroke="#c9a37c" stroke-width="2"/><circle cx="122" cy="172" r="9" fill="#fffaf0" stroke="#c9a37c" stroke-width="2"/><circle cx="148" cy="142" r="13" fill="#fffaf0" stroke="#c9a37c" stroke-width="2"/></g>`;
      break;
    case 'sorry':
      eyes = eyeOpen(L, EY, { dy: 3, lid: 5, ry: 18, id: 'eyeL' }) + eyeOpen(R, EY, { dy: 3, lid: 5, ry: 18, id: 'eyeR' });
      brows = brow(`M${L - 16} ${EY - 28} Q${L} ${EY - 33} ${L + 15} ${EY - 42}`) + brow(`M${R - 15} ${EY - 42} Q${R} ${EY - 33} ${R + 16} ${EY - 28}`);
      mClosed = `<path d="M-12 321 Q-6 316 0 320 Q6 324 12 318" stroke="${MOUTH_FILL}" stroke-width="3" fill="none" stroke-linecap="round"/>`;
      mOpen = `<path d="M-11 317 Q0 313 11 317 Q8 329 0 329 Q-8 329 -11 317 Z" fill="${MOUTH_FILL}"/>`;
      blush = 0.3;
      fx = `<g class="fx-drip"><path d="M96 200 q-12 20 0 26 q12 -6 0 -26 z" fill="#9fd4f5" stroke="#5aa6d6" stroke-width="2"/><circle cx="93" cy="217" r="2.5" fill="#fff"/></g>`;
      break;
    case 'confused':
      eyes = eyeOpen(L, EY, { dx: -3, id: 'eyeL' }) + eyeOpen(R, EY, { dx: -3, ry: 18, lid: 3, id: 'eyeR' });
      brows = brow(`M${L - 16} ${EY - 42} Q${L} ${EY - 50} ${L + 15} ${EY - 42}`) + brow(`M${R - 15} ${EY - 31} Q${R} ${EY - 34} ${R + 16} ${EY - 36}`);
      mClosed = `<path d="M-10 322 Q0 315 10 321" stroke="${MOUTH_FILL}" stroke-width="3" fill="none" stroke-linecap="round"/>`;
      mOpen = `<ellipse cx="0" cy="321" rx="6" ry="6" fill="${MOUTH_FILL}"/>`;
      fx = `<g class="fx-float"><text x="112" y="176" font-family="Nunito, sans-serif" font-size="60" font-weight="900" fill="#e07a3c" stroke="#fffaf0" stroke-width="5" paint-order="stroke" transform="rotate(12 125 160)">?</text></g>`;
      break;
    case 'surprised':
      eyes = eyeOpen(L, EY, { ry: 22, irisR: 0.72, id: 'eyeL' }) + eyeOpen(R, EY, { ry: 22, irisR: 0.72, id: 'eyeR' });
      brows = brow(`M${L - 16} ${EY - 44} Q${L} ${EY - 54} ${L + 15} ${EY - 45}`) + brow(`M${R - 15} ${EY - 45} Q${R} ${EY - 54} ${R + 16} ${EY - 44}`);
      mClosed = `<ellipse cx="0" cy="322" rx="6" ry="7" fill="${MOUTH_FILL}"/>`;
      mOpen = `<ellipse cx="0" cy="323" rx="9" ry="12" fill="${MOUTH_FILL}"/><ellipse cx="0" cy="330" rx="5" ry="3" fill="${TONGUE}"/>`;
      fx = `<g class="fx-pop" stroke="#e07a3c" stroke-width="5" stroke-linecap="round"><path d="M100 170 l18 -16"/><path d="M112 196 l24 -4"/><path d="M90 150 l6 -22"/><path d="M-100 170 l-18 -16"/><path d="M-90 150 l-6 -22"/></g>`;
      break;
    default: // neutral
      eyes = eyeOpen(L, EY, { id: 'eyeL' }) + eyeOpen(R, EY, { id: 'eyeR' });
      brows = brow(`M${L - 16} ${EY - 34} Q${L} ${EY - 41} ${L + 15} ${EY - 35}`) + brow(`M${R - 15} ${EY - 35} Q${R} ${EY - 41} ${R + 16} ${EY - 34}`);
      mClosed = `<path d="M-10 316 Q0 323 10 316" stroke="${MOUTH_FILL}" stroke-width="3" fill="none" stroke-linecap="round"/>`;
      mOpen = `<path d="M-11 314 Q0 332 11 314 Q0 318 -11 314 Z" fill="${MOUTH_FILL}"/><ellipse cx="0" cy="324" rx="5" ry="2.5" fill="${TONGUE}"/>`;
  }

  const cheeks = `<ellipse cx="-52" cy="301" rx="14" ry="6.5" fill="#ff8a8a" opacity="${blush}"/>
    <ellipse cx="52" cy="301" rx="14" ry="6.5" fill="#ff8a8a" opacity="${blush}"/>
    ${emotion === 'happy' ? '<path d="M-60 300 l4 -5 M-52 301 l4 -5 M-44 302 l4 -5 M44 302 l4 -5 M52 301 l4 -5 M60 300 l4 -5" stroke="#e86a6a" stroke-width="1.6" stroke-linecap="round" opacity=".7"/>' : ''}`;

  const nose = `<path d="M2 296 q3 3 -1 5" stroke="${SKIN_SH}" stroke-width="2.4" fill="none" stroke-linecap="round"/>`;

  return {
    eyes: `<g class="maya-eyes${blink ? ' blink' : ''}">${eyes}</g>`,
    brows, cheeks, nose, fx,
    mouth: `<g class="m-closed">${mClosed}</g><g class="m-open">${mOpen}</g>`,
  };
}

function sparkle(x, y, s) {
  return `<path class="fx-twinkle" d="M${x} ${y - s} Q${x + s * 0.18} ${y - s * 0.18} ${x + s} ${y} Q${x + s * 0.18} ${y + s * 0.18} ${x} ${y + s} Q${x - s * 0.18} ${y + s * 0.18} ${x - s} ${y} Q${x - s * 0.18} ${y - s * 0.18} ${x} ${y - s} Z" fill="#ffd36b"/>`;
}

function thinkingArm() {
  // forearm rising in front of torso to the chin (viewer's left)
  return `<g class="arm-think">
    <path d="M-168 640 C-150 560 -110 470 -62 372 L-28 388 C-70 470 -100 560 -112 640 Z" fill="#fbf4ea" stroke="#d9cbb8" stroke-width="2"/>
    <path d="M-150 600 C-130 530 -100 470 -70 410" stroke="#e5d8c6" stroke-width="3" fill="none"/>
    <path d="M-64 360 C-70 340 -54 330 -36 336 C-20 340 -14 352 -18 366 C-22 380 -40 388 -54 384 C-64 380 -66 370 -64 360 Z" fill="${SKIN}" stroke="${SKIN_SH}" stroke-width="2"/>
    <path d="M-40 340 q10 -2 16 6 M-44 352 q12 -2 20 6" stroke="${SKIN_SH}" stroke-width="2" fill="none" stroke-linecap="round"/>
  </g>`;
}

/**
 * Render Maya's SVG for the given emotion. If `target` (or #maya) exists, it is updated in place.
 * Returns the SVG markup.
 */
export function renderMaya(emotion = 'neutral', target) {
  if (!EMOTIONS.includes(emotion)) emotion = 'neutral';
  const fc = face(emotion);
  const svg = `<svg ${VB} class="scene-svg maya-svg" data-emotion="${emotion}" aria-label="Maya (${emotion})" role="img">
  <defs>
    <linearGradient id="hairG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#c25a34"/><stop offset=".6" stop-color="${HAIR}"/><stop offset="1" stop-color="#7d321c"/></linearGradient>
    <linearGradient id="apronG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#53966a"/><stop offset="1" stop-color="#346644"/></linearGradient>
    <linearGradient id="shirtG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#efe5d6"/><stop offset=".3" stop-color="#fdf8f0"/><stop offset=".75" stop-color="#fbf4ea"/><stop offset="1" stop-color="#e8dccb"/></linearGradient>
    <linearGradient id="iris" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4a2a14"/><stop offset=".55" stop-color="#8a5228"/><stop offset="1" stop-color="#c98a46"/></linearGradient>
    <radialGradient id="faceG" cx=".5" cy=".42" r=".65"><stop offset="0" stop-color="#fff0e3"/><stop offset=".8" stop-color="${SKIN}"/><stop offset="1" stop-color="#f7cfb3"/></radialGradient>
    <filter id="mayaShadow" x="-20%" y="-10%" width="140%" height="130%"><feDropShadow dx="0" dy="10" stdDeviation="12" flood-color="#4a2a14" flood-opacity=".28"/></filter>
  </defs>
  <g transform="translate(770 0)">
   <g class="maya-breathe" filter="url(#mayaShadow)">
    <!-- back hair -->
    <path d="M-106 250 C-118 150 -60 112 0 112 C60 112 118 150 106 250 L112 350 C92 366 62 358 50 344 L-50 344 C-62 358 -92 366 -112 350 Z" fill="url(#hairG)"/>
    <!-- body -->
    <path d="M-24 318 L-24 388 Q0 400 24 388 L24 318 Z" fill="${SKIN_SH}"/>
    <path d="M-42 376 Q-112 384 -152 418 Q-178 444 -184 520 L-196 900 L196 900 L184 520 Q178 444 152 418 Q112 384 42 376 Q0 398 -42 376 Z" fill="url(#shirtG)" stroke="#d9cbb8" stroke-width="2"/>
    <path d="M-150 440 Q-176 540 -164 660 M150 440 Q176 540 164 660" stroke="#e0d2bf" stroke-width="3" fill="none"/>
    <!-- waist tie -->
    <rect x="-180" y="590" width="360" height="16" rx="4" fill="#2c5c39"/>
    <!-- apron straps -->
    <path d="M-72 442 L-38 384 L-24 389 L-58 446 Z M72 442 L38 384 L24 389 L58 446 Z" fill="#2f6340"/>
    <!-- collar -->
    <path d="M-42 376 L-6 420 L-30 434 L-58 388 Z M42 376 L6 420 L30 434 L58 388 Z" fill="#fffdf8" stroke="#d9cbb8" stroke-width="2" stroke-linejoin="round"/>
    <!-- apron bib -->
    <path d="M-72 440 L72 440 L82 520 Q96 560 124 600 L130 900 L-130 900 L-124 600 Q-96 560 -82 520 Z" fill="url(#apronG)"/>
    <path d="M-66 448 L66 448" stroke="#7fbf92" stroke-width="2" stroke-dasharray="5 5" opacity=".8"/>
    <rect x="-56" y="618" width="112" height="56" rx="8" fill="#2f6340" opacity=".55"/>
    <rect x="-52" y="622" width="104" height="48" rx="6" fill="none" stroke="#7fbf92" stroke-width="1.6" stroke-dasharray="4 4"/>
    <!-- name tag -->
    <g>
      <rect x="12" y="462" width="66" height="30" rx="6" fill="#fffaf0" stroke="#c9a66b" stroke-width="2"/>
      ${mapleLeaf(27, 477, 9, '#d4553a')}
      <text x="56" y="482" font-family="Nunito, sans-serif" font-size="13" font-weight="900" fill="#3b2a20" text-anchor="middle" letter-spacing=".5">MAYA</text>
    </g>
    <!-- head -->
    <g class="maya-head">
      <ellipse cx="-78" cy="268" rx="11" ry="17" fill="${SKIN_SH}"/>
      <ellipse cx="78" cy="268" rx="11" ry="17" fill="${SKIN_SH}"/>
      <path d="M-78 230 C-80 300 -40 346 0 352 C40 346 80 300 78 230 C78 172 40 150 0 150 C-40 150 -78 172 -78 230 Z" fill="url(#faceG)"/>
      <path d="M-70 232 C-40 238 40 238 70 232 L70 222 L-70 222 Z" fill="${SKIN_SH}" opacity=".35"/>
      ${fc.cheeks}
      ${fc.eyes}
      ${fc.brows}
      ${fc.nose}
      <g class="maya-mouth">${fc.mouth}</g>
      <!-- bangs -->
      <path d="M-90 252 C-98 160 -42 116 4 118 C62 118 100 160 92 258 C82 228 72 208 56 196 C52 216 42 224 28 228 C31 212 26 198 18 188 C4 210 -16 222 -42 230 C-32 216 -30 204 -32 194 C-52 210 -72 228 -90 252 Z" fill="url(#hairG)"/>
      <path d="M-90 240 C-98 292 -90 332 -70 356 C-80 322 -78 286 -72 252 Z M90 240 C98 292 90 332 70 356 C80 322 78 286 72 252 Z" fill="url(#hairG)"/>
      <path d="M-56 160 Q0 134 56 160" stroke="#e98a5c" stroke-width="7" fill="none" stroke-linecap="round" opacity=".55"/>
      <path d="M-40 150 Q-30 143 -18 140" stroke="#fff" stroke-width="4" fill="none" stroke-linecap="round" opacity=".35"/>
      <!-- hair clip -->
      ${mapleLeaf(66, 188, 13, '#f2b33d', 'stroke="#c9862a" stroke-width="1.5"')}
    </g>
    ${emotion === 'thinking' ? thinkingArm() : ''}
   </g>
   <g class="maya-fx">${fc.fx}</g>
  </g>
</svg>`;
  const el = target || (typeof document !== 'undefined' ? document.getElementById('maya') : null);
  if (el) el.innerHTML = svg;
  return svg;
}

/** Render the NPC for a scene (into `target`, default #maya). Returns the SVG markup. */
export function renderNpc(sceneId = 'supermarket', emotion = 'neutral', target) {
  if (sceneId === 'classroom') return renderProfessor(emotion, target);
  if (sceneId === 'clinic') return renderDoctor(emotion, target);
  if (sceneId === 'police') return renderOfficer(emotion, target);
  if (GROUP_CAST[sceneId]) return renderGroup(sceneId, {}, null, target);
  if (SCENE_PEOPLE[sceneId]) return renderPerson(SCENE_PEOPLE[sceneId], emotion, target, { call: sceneId === 'dorm' });
  if (sceneId === 'midterm' || sceneId === 'final') return renderNovak(emotion, target);
  return renderMaya(emotion, target);
}

// =====================================================================
// Classroom — ENV 101 lecture room
// =====================================================================
function warmLamp(cx, len = 46) {
  return `<g>
    <ellipse cx="${cx}" cy="${len + 90}" rx="200" ry="120" fill="url(#cLampGlow)"/>
    <line x1="${cx}" y1="0" x2="${cx}" y2="${len}" stroke="#4a3a30" stroke-width="3"/>
    <path d="M${cx - 36} ${len + 34} Q${cx} ${len - 8} ${cx + 36} ${len + 34} Z" fill="#c9862a"/>
    <path d="M${cx - 36} ${len + 34} Q${cx} ${len + 2} ${cx + 36} ${len + 34}" fill="none" stroke="#e8b04b" stroke-width="3" opacity=".7"/>
    <rect x="${cx - 6}" y="${len - 4}" width="12" height="10" rx="3" fill="#7a5530"/>
    <ellipse cx="${cx}" cy="${len + 35}" rx="17" ry="7" fill="#fff6d6"/>
    <ellipse cx="${cx}" cy="${len + 35}" rx="38" ry="5" fill="#ffe7a8" opacity=".6"/>
  </g>`;
}

function tree(cx, by, r, c1, c2) {
  return `<rect x="${f(cx - 5)}" y="${f(by - r * 1.1)}" width="10" height="${f(r * 1.1)}" fill="#7a5530"/>
    <circle cx="${f(cx)}" cy="${f(by - r * 1.5)}" r="${r}" fill="${c1}"/>
    <circle cx="${f(cx - r * 0.55)}" cy="${f(by - r * 1.2)}" r="${f(r * 0.7)}" fill="${c1}"/>
    <circle cx="${f(cx + r * 0.6)}" cy="${f(by - r * 1.25)}" r="${f(r * 0.68)}" fill="${c2}"/>
    <circle cx="${f(cx - r * 0.3)}" cy="${f(by - r * 1.8)}" r="${f(r * 0.35)}" fill="#fff" opacity=".18"/>`;
}

function thermo(cx, top, level, color, label, anchorLeft = false) {
  const h = 64, bulbY = top + h + 8;
  const fillTop = f(top + h * (1 - level));
  return `<g>
    <rect x="${cx - 7}" y="${top}" width="14" height="${h + 6}" rx="7" fill="#fff" stroke="#6d5545" stroke-width="2.5"/>
    <rect x="${cx - 3.5}" y="${fillTop}" width="7" height="${f(bulbY - fillTop)}" rx="3.5" fill="${color}"/>
    <circle cx="${cx}" cy="${bulbY}" r="12" fill="${color}" stroke="#6d5545" stroke-width="2.5"/>
    ${[0.25, 0.5, 0.75].map((k) => `<line x1="${cx + 7}" y1="${f(top + h * k)}" x2="${cx + 13}" y2="${f(top + h * k)}" stroke="#6d5545" stroke-width="2"/>`).join('')}
    <text x="${anchorLeft ? cx - 14 : cx + 18}" y="${top + 18}" font-family="Nunito, sans-serif" font-size="19" font-weight="900" fill="${color}" text-anchor="${anchorLeft ? 'end' : 'start'}" stroke="#fffdf8" stroke-width="4" paint-order="stroke">${label}</text>
  </g>`;
}

function slide(x, y, w, h, title = BOARD_WEEK1.slide, sub = BOARD_WEEK1.sub) {
  // projector screen with the lecture slide
  const gy = y + h - 34; // ground line of the diagram
  const mid = x + w * 0.5;
  let city = '';
  const bld = [[0, 34, 70, '#e07a5f'], [36, 30, 112, '#d4553a'], [68, 36, 88, '#ee964b'], [106, 28, 128, '#c9483a'], [136, 34, 76, '#f3a712']];
  for (const [dx, bw, bh, c] of bld) {
    const bx = x + 22 + dx;
    city += `<rect x="${bx}" y="${gy - bh}" width="${bw}" height="${bh}" fill="${c}"/>`;
    for (let wy = gy - bh + 10; wy < gy - 12; wy += 18) {
      for (let wx = bx + 6; wx < bx + bw - 8; wx += 12) city += `<rect x="${wx}" y="${wy}" width="6" height="9" fill="#fff3dc" opacity=".75"/>`;
    }
  }
  // heat waves over the city
  city += `<path d="M${x + 60} ${gy - 150} q8 -10 0 -20 q-8 -10 0 -20 M${x + 100} ${gy - 160} q8 -10 0 -20 q-8 -10 0 -20 M${x + 140} ${gy - 140} q8 -10 0 -20 q-8 -10 0 -20" stroke="#e07a3c" stroke-width="3" fill="none" stroke-linecap="round" opacity=".8"/>`;
  let country = '';
  [[mid + 34, 20, '#6fae6a', '#4f8f5f'], [mid + 76, 26, '#5ea36b', '#3f7d4f'], [mid + 124, 19, '#7fbf92', '#4f8f5f'], [mid + 164, 23, '#5ea36b', '#3f7d4f']]
    .forEach(([cx, r, c1, c2]) => { country += tree(cx, gy, r, c1, c2); });
  return `<g>
    <rect x="${x - 14}" y="${y - 18}" width="${w + 28}" height="18" rx="9" fill="#5a5f66"/>
    <rect x="${x - 14}" y="${y - 18}" width="${w + 28}" height="5" rx="3" fill="#7a8088"/>
    <rect x="${x + 6}" y="${y + 6}" width="${w}" height="${h}" fill="#3b2214" opacity=".18" filter="url(#cSoft)"/>
    <rect x="${x}" y="${y}" width="${w}" height="${h}" fill="#fffdf8" stroke="#d8cdbd" stroke-width="3"/>
    <rect x="${x}" y="${y}" width="${w}" height="46" fill="#2c5c39"/>
    ${mapleLeaf(x + 24, y + 23, 13, '#e8b04b')}
    <text x="${x + 44}" y="${y + 31}" font-family="Nunito, sans-serif" font-size="21" font-weight="900" fill="#fff8ee">${xmlEsc(title)}</text>
    <text x="${x + 18}" y="${y + 70}" font-family="Nunito, sans-serif" font-size="14" font-weight="800" fill="#6d5545">${xmlEsc(sub)}</text>
    <rect x="${x + 12}" y="${y + 82}" width="${w * 0.5 - 16}" height="${h - 92}" rx="10" fill="#fdebe2"/>
    <rect x="${mid + 4}" y="${y + 82}" width="${w * 0.5 - 16}" height="${h - 92}" rx="10" fill="#e6f3ea"/>
    ${city}
    ${country}
    <rect x="${x + 12}" y="${gy}" width="${w - 24}" height="5" fill="#9e6240"/>
    ${thermo(x + w * 0.5 - 22, y + 100, 0.88, '#d4553a', '33°C', true)}
    ${thermo(x + w - 36, y + 118, 0.4, '#3f9a5a', '28°C', true)}
    <text x="${x + 20}" y="${y + h - 12}" font-family="Nunito, sans-serif" font-size="14" font-weight="900" fill="#a83c26">CITY</text>
    <text x="${x + w - 20}" y="${y + h - 12}" font-family="Nunito, sans-serif" font-size="14" font-weight="900" fill="#2c5c39" text-anchor="end">COUNTRYSIDE</text>
  </g>`;
}

function whiteboard(x, y, w, h, board = BOARD_WEEK1) {
  const hand = 'font-family="Nunito, sans-serif" font-weight="800"';
  const sx = x + w - 110, sy = y + 66;
  return `<g>
    <rect x="${x + 6}" y="${y + 8}" width="${w}" height="${h}" rx="6" fill="#3b2214" opacity=".18" filter="url(#cSoft)"/>
    <rect x="${x}" y="${y}" width="${w}" height="${h}" rx="6" fill="#b9c2c9"/>
    <rect x="${x + 10}" y="${y + 10}" width="${w - 20}" height="${h - 20}" rx="3" fill="url(#cBoard)"/>
    <polygon points="${x + 40},${y + 10} ${x + 150},${y + 10} ${x + 60},${y + h - 10} ${x + 10},${y + h - 10} ${x + 10},${y + 120}" fill="#fff" opacity=".35"/>
    <text x="${x + 34}" y="${y + 62}" ${hand} font-size="30" fill="#2f6b9a">${xmlEsc(board.title[0])}</text>
    <text x="${x + 34}" y="${y + 98}" ${hand} font-size="30" fill="#2f6b9a">${xmlEsc(board.title[1])}</text>
    <path d="M${x + 34} ${y + 108} q90 8 170 -2" stroke="#d4553a" stroke-width="3.5" fill="none" stroke-linecap="round"/>
    ${board.lines.map((t, i) => `<text x="${x + 34}" y="${y + 150 + i * 34}" ${hand} font-size="21" fill="${i === 3 ? '#2c5c39' : '#3b2a20'}">${i === 3 ? '' : '• '}${xmlEsc(t)}</text>`).join('')}
    <circle cx="${sx}" cy="${sy}" r="22" fill="none" stroke="#e8a33a" stroke-width="4"/>
    ${[0, 45, 90, 135, 180, 225, 270, 315].map((a) => { const r = Math.PI * a / 180; return `<line x1="${f(sx + Math.cos(r) * 30)}" y1="${f(sy + Math.sin(r) * 30)}" x2="${f(sx + Math.cos(r) * 40)}" y2="${f(sy + Math.sin(r) * 40)}" stroke="#e8a33a" stroke-width="4" stroke-linecap="round"/>`; }).join('')}
    <path d="M${sx - 8} ${sy + 50} l-4 60 M${sx - 12} ${sy + 110} l-10 -14 M${sx - 12} ${sy + 110} l12 -12" stroke="#d4553a" stroke-width="4" fill="none" stroke-linecap="round"/>
    <rect x="${sx - 70}" y="${sy + 124}" width="120" height="50" fill="none" stroke="#3b2a20" stroke-width="3.5"/>
    <path d="M${sx - 70} ${sy + 124} l60 -30 l60 30" fill="none" stroke="#3b2a20" stroke-width="3.5" stroke-linejoin="round"/>
    <text x="${sx - 10}" y="${sy + 158}" ${hand} font-size="20" fill="#d4553a" text-anchor="middle">${xmlEsc(board.tag)}</text>
    <rect x="${x + 20}" y="${y + h - 4}" width="${w - 40}" height="14" rx="4" fill="#9aa3aa"/>
    <rect x="${x + 70}" y="${y + h - 10}" width="34" height="9" rx="3" fill="#2f6b9a"/>
    <rect x="${x + 112}" y="${y + h - 10}" width="34" height="9" rx="3" fill="#d4553a"/>
    <rect x="${x + w - 150}" y="${y + h - 14}" width="54" height="14" rx="3" fill="#3b2a20"/>
    <rect x="${x + w - 150}" y="${y + h - 14}" width="54" height="5" rx="2" fill="#e8b04b"/>
  </g>`;
}

function classroomWindow(x, y, w, h) {
  let trees = '';
  const by = y + h - 10;
  [[x + 40, 46, '#7fbf92', '#5ea36b'], [x + 120, 62, '#5ea36b', '#3f7d4f'], [x + 215, 52, '#8cc084', '#5ea36b'], [x + 300, 66, '#6fae6a', '#4f8f5f']]
    .forEach(([cx, r, a, b]) => { trees += tree(cx, by + 20, r, a, b); });
  return `<g>
    <clipPath id="cWinClip"><rect x="${x}" y="${y}" width="${w}" height="${h}"/></clipPath>
    <rect x="${x - 18}" y="${y - 18}" width="${w + 36}" height="${h + 36}" rx="8" fill="url(#cWood)"/>
    <g clip-path="url(#cWinClip)">
      <rect x="${x}" y="${y}" width="${w}" height="${h}" fill="url(#cSky)"/>
      <circle cx="${x + w - 70}" cy="${y + 70}" r="80" fill="#fffbe6" opacity=".55"/>
      <circle cx="${x + w - 70}" cy="${y + 70}" r="34" fill="#fff6cf"/>
      <ellipse cx="${x + 90}" cy="${y + 80}" rx="60" ry="16" fill="#fff" opacity=".85"/>
      <ellipse cx="${x + 130}" cy="${y + 68}" rx="40" ry="18" fill="#fff" opacity=".85"/>
      <rect x="${x + 150}" y="${y + h - 150}" width="90" height="150" fill="#d9b48e"/>
      <polygon points="${x + 140},${y + h - 150} ${x + 195},${y + h - 190} ${x + 250},${y + h - 150}" fill="#a83c26"/>
      ${[0, 1, 2].map((i) => `<rect x="${x + 162 + i * 26}" y="${y + h - 130}" width="14" height="20" fill="#fff8ee"/>`).join('')}
      ${trees}
      <rect x="${x}" y="${y + h - 24}" width="${w}" height="24" fill="#8cc084"/>
    </g>
    <rect x="${x + w / 2 - 6}" y="${y}" width="12" height="${h}" fill="url(#cWood)"/>
    <rect x="${x}" y="${y + h * 0.42 - 6}" width="${w}" height="12" fill="url(#cWood)"/>
    <rect x="${x - 30}" y="${y + h + 14}" width="${w + 60}" height="16" rx="4" fill="#c58b5c"/>
    <rect x="${x - 30}" y="${y + h + 14}" width="${w + 60}" height="4" rx="2" fill="#f3cfa4"/>
    <!-- plant on the sill -->
    <path d="M${x + w - 70} ${y + h + 14} l6 -34 h36 l6 34 z" fill="#d4553a"/>
    <path d="M${x + w - 46} ${y + h - 20} q-30 -30 -14 -60 M${x + w - 46} ${y + h - 20} q10 -40 34 -50 M${x + w - 46} ${y + h - 20} q-4 -30 2 -70" stroke="#3f7d4f" stroke-width="5" fill="none" stroke-linecap="round"/>
    <ellipse cx="${x + w - 62}" cy="${y + h - 82}" rx="10" ry="6" fill="#5ea36b" transform="rotate(-40 ${x + w - 62} ${y + h - 82})"/>
    <ellipse cx="${x + w - 16}" cy="${y + h - 70}" rx="11" ry="6" fill="#5ea36b" transform="rotate(20 ${x + w - 16} ${y + h - 70})"/>
    <!-- curtains -->
    <path d="M${x - 40} ${y - 28} h70 q-14 ${h * 0.5} 6 ${h + 50} h-76 z" fill="url(#cCurtain)"/>
    <path d="M${x + w + 40} ${y - 28} h-70 q14 ${h * 0.5} -6 ${h + 50} h76 z" fill="url(#cCurtain)"/>
    <path d="M${x - 22} ${y - 20} q-6 ${h * 0.5} 4 ${h + 40} M${x + w + 22} ${y - 20} q6 ${h * 0.5} -4 ${h + 40}" stroke="#a87a2a" stroke-width="2.5" fill="none" opacity=".5"/>
    <rect x="${x - 50}" y="${y - 34}" width="${w + 100}" height="10" rx="5" fill="#7a5530"/>
  </g>`;
}

function wallClock(cx, cy, r) {
  return `<g>
    <circle cx="${cx + 3}" cy="${cy + 5}" r="${r + 6}" fill="#3b2214" opacity=".2"/>
    <circle cx="${cx}" cy="${cy}" r="${r + 6}" fill="#8f5f3e"/>
    <circle cx="${cx}" cy="${cy}" r="${r}" fill="#fffaf0"/>
    ${Array.from({ length: 12 }, (_, i) => { const a = (Math.PI * 2 * i) / 12; const r2 = r - (i % 3 ? 7 : 10); return `<line x1="${f(cx + Math.sin(a) * (r - 3))}" y1="${f(cy - Math.cos(a) * (r - 3))}" x2="${f(cx + Math.sin(a) * r2)}" y2="${f(cy - Math.cos(a) * r2)}" stroke="#3b2a20" stroke-width="${i % 3 ? 1.6 : 3}" stroke-linecap="round"/>`; }).join('')}
    <line x1="${cx}" y1="${cy}" x2="${f(cx + r * 0.45)}" y2="${f(cy - r * 0.18)}" stroke="#3b2a20" stroke-width="3.5" stroke-linecap="round"/>
    <line x1="${cx}" y1="${cy}" x2="${f(cx - r * 0.1)}" y2="${f(cy - r * 0.72)}" stroke="#3b2a20" stroke-width="2.5" stroke-linecap="round"/>
    <circle cx="${cx}" cy="${cy}" r="3" fill="#d4553a"/>
  </g>`;
}

function bookshelf(x, y, w, h) {
  const rng = rngFrom(31);
  const rows = 2, rowH = (h - 20) / rows;
  let s = `<rect x="${x + 6}" y="${y + 8}" width="${w}" height="${h}" rx="6" fill="#3b2214" opacity=".18" filter="url(#cSoft)"/>
    <rect x="${x}" y="${y}" width="${w}" height="${h}" rx="6" fill="url(#cWoodDark)"/>
    <rect x="${x + 10}" y="${y + 10}" width="${w - 20}" height="${h - 20}" rx="3" fill="#5b3a26"/>`;
  const cols = ['#d4553a', '#3f7d4f', '#e8b04b', '#5aa6d6', '#9e6240', '#6d597a', '#f2cc8f', '#2c5c39', '#e07a5f'];
  for (let r = 0; r < rows; r++) {
    const by = y + 10 + (r + 1) * rowH - 6;
    let bx = x + 16;
    while (bx < x + w - 34) {
      const bw = between(rng, 11, 20), bh = between(rng, rowH * 0.55, rowH - 12);
      s += `<rect x="${f(bx)}" y="${f(by - bh)}" width="${f(bw)}" height="${f(bh)}" rx="2" fill="${pick(rng, cols)}"/>
        <rect x="${f(bx + 2)}" y="${f(by - bh + 8)}" width="${f(bw - 4)}" height="3" fill="#fff" opacity=".45"/>`;
      bx += bw + between(rng, 1, 3);
    }
    s += `<rect x="${x + 8}" y="${f(by)}" width="${w - 16}" height="9" fill="url(#cWoodLight)"/>`;
  }
  return s;
}

function chairBack(cx, by, w, color) {
  return `<g>
    <rect x="${f(cx - w / 2 + 4)}" y="${by - 66}" width="${w}" height="62" rx="14" fill="#3b2214" opacity=".18"/>
    <rect x="${f(cx - w / 2 + 10)}" y="${by - 16}" width="8" height="44" fill="#5b3a26"/>
    <rect x="${f(cx + w / 2 - 18)}" y="${by - 16}" width="8" height="44" fill="#5b3a26"/>
    <rect x="${f(cx - w / 2)}" y="${by - 70}" width="${w}" height="56" rx="14" fill="${color}"/>
    <rect x="${f(cx - w / 2 + 6)}" y="${by - 66}" width="${w - 12}" height="8" rx="4" fill="#fff" opacity=".22"/>
  </g>`;
}

function deskRow(x, w, top, depth, seats, colors, rng) {
  let s = `<polygon points="${x + 14},${top} ${x + w - 14},${top} ${x + w},${top + depth} ${x},${top + depth}" fill="url(#cDeskTop)"/>
    <rect x="${x}" y="${top + depth}" width="${w}" height="${f(depth * 1.3)}" fill="url(#cWoodDark)"/>
    <rect x="${x}" y="${top + depth}" width="${w}" height="3" fill="#f3cfa4" opacity=".7"/>`;
  for (let i = 0; i < seats; i++) {
    const cx = x + (w / seats) * (i + 0.5);
    if (rng() < 0.8) s += `<polygon points="${f(cx - 22)},${top + 4} ${f(cx + 16)},${top + 2} ${f(cx + 20)},${top + depth - 3} ${f(cx - 24)},${top + depth - 2}" fill="${pick(rng, ['#fffaf0', '#fff1d6', '#e7f3ea'])}"/>`;
    if (rng() < 0.6) s += `<line x1="${f(cx + 24)}" y1="${top + 6}" x2="${f(cx + 44)}" y2="${top + depth - 4}" stroke="#e8b04b" stroke-width="3.5" stroke-linecap="round"/>`;
  }
  for (let i = 0; i < seats; i++) {
    const cx = x + (w / seats) * (i + 0.5);
    s += chairBack(cx, top + depth + 44, f(Math.min(104, w / seats - 26)), colors[i % colors.length]);
  }
  return s;
}

// 白板和投影片的內容：每週的單元（server 在 scene 訊息的 board 送來；沒有就是第 1 週）
const BOARD_WEEK1 = { title: ['Urban Heat', 'Island (UHI)'], lines: ['city > countryside', 'asphalt ↑ heat', 'trees ↓ heat', '→ green roofs!'],
  tag: '+3°C', slide: 'ENV 101 · Urban Heat Islands', sub: 'Why are cities warmer than the countryside?' };
const xmlEsc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

function classroomBackground(board = BOARD_WEEK1) {
  const rng = rngFrom(8);
  let planks = '';
  for (let y = 650; y < 900; y += 34) planks += `<line x1="0" y1="${y}" x2="1600" y2="${y}" stroke="#8f5f3e" stroke-width="1.5" opacity=".35"/>`;
  for (let i = -10; i <= 26; i++) {
    const xb = i * 120;
    planks += `<line x1="${f(800 + (xb - 800) * 0.4)}" y1="620" x2="${xb}" y2="900" stroke="#8f5f3e" stroke-width="1.2" opacity=".18"/>`;
  }
  let dust = '';
  for (let i = 0; i < 16; i++) {
    dust += `<circle cx="${f(between(rng, 900, 1500))}" cy="${f(between(rng, 160, 520))}" r="${f(between(rng, 2, 5))}" fill="#fff6dc" opacity="${f(between(rng, 0.2, 0.5) * 100) / 100}"/>`;
  }
  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs>
    <linearGradient id="cWall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fbe9d2"/><stop offset="1" stop-color="#f1d4b0"/></linearGradient>
    <linearGradient id="cCeil" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#cfa37a"/><stop offset="1" stop-color="#e6c49e"/></linearGradient>
    <linearGradient id="cFloor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#c99566"/><stop offset="1" stop-color="#a87447"/></linearGradient>
    <linearGradient id="cWains" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#b98455"/><stop offset="1" stop-color="#9b6a40"/></linearGradient>
    <linearGradient id="cWood" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#9b6a40"/><stop offset=".5" stop-color="#b37d4e"/><stop offset="1" stop-color="#8f5f3e"/></linearGradient>
    <linearGradient id="cWoodDark" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#7a4e32"/><stop offset=".5" stop-color="#8f5f3e"/><stop offset="1" stop-color="#6e452c"/></linearGradient>
    <linearGradient id="cWoodLight" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#c58b5c"/><stop offset="1" stop-color="#9b6640"/></linearGradient>
    <linearGradient id="cDeskTop" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e2b07e"/><stop offset="1" stop-color="#c48a55"/></linearGradient>
    <linearGradient id="cSky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#a9d8ee"/><stop offset=".7" stop-color="#dff1ec"/><stop offset="1" stop-color="#f4f2dc"/></linearGradient>
    <linearGradient id="cBoard" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#eef1f2"/></linearGradient>
    <linearGradient id="cCurtain" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#e8b04b"/><stop offset=".5" stop-color="#f2c56a"/><stop offset="1" stop-color="#d89b38"/></linearGradient>
    <linearGradient id="cBeam2" x1="1" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff8e0" stop-opacity=".5"/><stop offset="1" stop-color="#fff8e0" stop-opacity="0"/></linearGradient>
    <radialGradient id="cLampGlow"><stop offset="0" stop-color="#fff3c8" stop-opacity=".8"/><stop offset=".5" stop-color="#ffe7b0" stop-opacity=".22"/><stop offset="1" stop-color="#ffe7b0" stop-opacity="0"/></radialGradient>
    <radialGradient id="cWarm" cx=".45" cy=".3" r=".8"><stop offset="0" stop-color="#fff4d8" stop-opacity=".45"/><stop offset=".6" stop-color="#ffd9a0" stop-opacity=".06"/><stop offset="1" stop-color="#6b3b1f" stop-opacity=".22"/></radialGradient>
    <filter id="cSoft" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="6"/></filter>
  </defs>
  <rect width="1600" height="900" fill="url(#cWall)"/>
  <rect y="470" width="1600" height="150" fill="url(#cWains)"/>
  ${Array.from({ length: 14 }, (_, i) => `<rect x="${i * 120 + 14}" y="488" width="92" height="112" rx="4" fill="none" stroke="#7a5530" stroke-width="2" opacity=".45"/>`).join('')}
  <rect y="466" width="1600" height="10" fill="#7a5530"/>
  <rect y="620" width="1600" height="280" fill="url(#cFloor)"/>
  ${planks}
  <rect y="614" width="1600" height="10" fill="#6e452c"/>
  <rect width="1600" height="56" fill="url(#cCeil)"/>
  <rect y="56" width="1600" height="6" fill="#b98a5e"/>
  ${[200, 600, 1000, 1400].map((x) => `<rect x="${x - 12}" y="0" width="24" height="60" fill="#a87447"/>`).join('')}

  ${slide(60, 116, 400, 296, board.slide, board.sub)}
  ${bookshelf(50, 446, 400, 150)}
  ${whiteboard(500, 120, 600, 320, board)}
  ${wallClock(1052, 88, 22)}
  ${classroomWindow(1210, 140, 300, 270)}
  <polygon points="1210,140 1510,140 1300,620 780,620" fill="url(#cBeam2)" opacity=".5"/>

  ${warmLamp(260, 22)}${warmLamp(1360, 40)}

  ${deskRow(20, 500, 548, 22, 3, ['#3f7d4f', '#d4553a', '#e8b04b'], rng)}
  ${deskRow(1040, 540, 548, 22, 3, ['#e8b04b', '#3f7d4f', '#d4553a'], rng)}
  ${deskRow(-60, 600, 650, 30, 3, ['#d4553a', '#e8b04b', '#3f7d4f'], rng)}
  ${deskRow(1000, 660, 650, 30, 3, ['#3f7d4f', '#d4553a', '#e8b04b'], rng)}
  ${dust}
  <rect width="1600" height="900" fill="url(#cWarm)"/>
</svg>`;
}

function classroomLectern() {
  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs>
    <linearGradient id="lecTop" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e2b07e"/><stop offset="1" stop-color="#b9824f"/></linearGradient>
    <linearGradient id="lecFront" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#8a5a38"/><stop offset=".45" stop-color="#a8714a"/><stop offset="1" stop-color="#7a4e32"/></linearGradient>
    <linearGradient id="lapLid" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#c3c8cd"/><stop offset="1" stop-color="#9aa1a8"/></linearGradient>
    <linearGradient id="mugG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#2c5c39"/><stop offset=".4" stop-color="#4a8a5a"/><stop offset="1" stop-color="#2c5c39"/></linearGradient>
    <filter id="lecShadow" x="-10%" y="-30%" width="120%" height="160%"><feDropShadow dx="0" dy="-6" stdDeviation="10" flood-color="#3b2214" flood-opacity=".35"/></filter>
  </defs>
  <g filter="url(#lecShadow)">
    <polygon points="590,548 950,548 976,578 564,578" fill="url(#lecTop)"/>
    <polygon points="574,578 966,578 940,900 600,900" fill="url(#lecFront)"/>
  </g>
  <rect x="590" y="548" width="360" height="4" fill="#f4cfa0"/>
  <rect x="564" y="578" width="412" height="12" fill="#5b3a26" opacity=".55"/>
  <rect x="612" y="612" width="316" height="260" rx="10" fill="none" stroke="#6e452c" stroke-width="4" opacity=".6"/>
  <rect x="624" y="624" width="292" height="236" rx="6" fill="none" stroke="#c58b5c" stroke-width="2" opacity=".55"/>
  <circle cx="770" cy="720" r="58" fill="#fffaf0" opacity=".92"/>
  <circle cx="770" cy="720" r="50" fill="none" stroke="#2c5c39" stroke-width="4"/>
  ${mapleLeaf(770, 716, 34, '#d4553a')}
  <!-- microphone -->
  <path d="M912 552 q4 -40 -30 -70" stroke="#3a3a3f" stroke-width="5" fill="none" stroke-linecap="round"/>
  <rect x="866" y="470" width="22" height="16" rx="7" fill="#2a2a2e" transform="rotate(-40 877 478)"/>
  <ellipse cx="912" cy="552" rx="16" ry="5" fill="#2a2a2e"/>
  <!-- papers -->
  <polygon points="736,550 800,546 806,556 730,560" fill="#fffdf6"/>
  <polygon points="740,546 802,542 806,550 736,554" fill="#f3ead9"/>
  <!-- laptop (lid back faces us) -->
  <g>
    <polygon points="600,552 724,552 734,562 592,562" fill="#8e959c"/>
    <rect x="606" y="472" width="114" height="82" rx="8" fill="url(#lapLid)"/>
    <rect x="610" y="476" width="106" height="6" rx="3" fill="#fff" opacity=".35"/>
    <circle cx="663" cy="512" r="15" fill="#fffaf0" opacity=".9"/>
    ${mapleLeaf(663, 511, 10, '#d4553a')}
    <rect x="690" y="532" width="20" height="12" rx="3" fill="#e8b04b" transform="rotate(-10 700 538)"/>
  </g>
  <!-- coffee mug -->
  <g>
    <path d="M820 500 q-8 -14 2 -26 q8 -12 0 -24" stroke="#fff" stroke-width="3.5" fill="none" stroke-linecap="round" opacity=".55" class="fx-float"/>
    <path d="M836 502 q-8 -14 2 -26" stroke="#fff" stroke-width="3" fill="none" stroke-linecap="round" opacity=".4" class="fx-float"/>
    <path d="M846 520 h8 q14 0 14 14 q0 14 -14 14 h-6" stroke="#2c5c39" stroke-width="6" fill="none"/>
    <rect x="808" y="508" width="42" height="46" rx="6" fill="url(#mugG)"/>
    <ellipse cx="829" cy="509" rx="21" ry="5" fill="#5a3520"/>
    <text x="829" y="537" font-family="Nunito, sans-serif" font-size="11" font-weight="900" fill="#fff8ee" text-anchor="middle">ENV</text>
  </g>
</svg>`;
}

// =====================================================================
// Professor Grant
// =====================================================================
const P_SKIN = '#f6d6ba', P_SKIN_SH = '#e3b392', P_HAIR_D = '#5f5955', P_BROW = '#6f6863', P_LINE = '#3a2416';
const P_GLASS = '#6b4528';

function pEyeOpen(cx, cy, opt = {}) {
  const { dx = 0, dy = 0, ry = 14, irisR = 1, lid = 0, id } = opt;
  const irx = 9.5 * irisR, iry = 11 * irisR;
  return `<g>
    <clipPath id="${id}"><ellipse cx="${cx}" cy="${cy}" rx="14" ry="${ry}"/></clipPath>
    <ellipse cx="${cx}" cy="${cy}" rx="14" ry="${ry}" fill="#fffdfb"/>
    <g clip-path="url(#${id})">
      <ellipse cx="${cx + dx}" cy="${cy + 2 + dy}" rx="${f(irx)}" ry="${f(iry)}" fill="url(#pIris)"/>
      <ellipse cx="${cx + dx}" cy="${cy + 3 + dy}" rx="${f(4 * irisR)}" ry="${f(5 * irisR)}" fill="#24140a"/>
      <circle cx="${cx + dx - 3}" cy="${cy - 3 + dy}" r="3.2" fill="#fff"/>
      <circle cx="${cx + dx + 4}" cy="${cy + 6 + dy}" r="1.5" fill="#fff" opacity=".9"/>
      <rect x="${cx - 15}" y="${cy - ry - 2}" width="30" height="${7 + lid}" fill="${P_SKIN}"/>
    </g>
    <path d="M${cx - 16} ${cy - ry + 7 + lid} Q${cx} ${cy - ry - 4 + lid} ${cx + 16} ${cy - ry + 6 + lid}" stroke="${P_LINE}" stroke-width="3.8" fill="none" stroke-linecap="round"/>
    <path d="M${cx - 9} ${cy + ry} Q${cx} ${cy + ry + 2} ${cx + 9} ${cy + ry}" stroke="${P_LINE}" stroke-width="1.5" fill="none" opacity=".45"/>
  </g>`;
}

function pEyeHappy(cx, cy) {
  return `<path d="M${cx - 14} ${cy + 4} Q${cx} ${cy - 11} ${cx + 14} ${cy + 4}" stroke="${P_LINE}" stroke-width="4.2" fill="none" stroke-linecap="round"/>`;
}

function pBrow(d) { return `<path d="${d}" stroke="${P_BROW}" stroke-width="7" fill="none" stroke-linecap="round"/>`; }

function crowsFeet(EY) {
  return `<path d="M-64 ${EY - 2} l-7 -3 M-64 ${EY + 4} l-7 2 M64 ${EY - 2} l7 -3 M64 ${EY + 4} l7 2" stroke="${P_SKIN_SH}" stroke-width="2" stroke-linecap="round"/>`;
}

function profFace(emotion) {
  const L = -36, R = 36, EY = 258;
  let eyes = '', brows = '', mClosed = '', mOpen = '', blush = 0.18, fx = '', blink = true;
  const eo = (o) => pEyeOpen(L, EY, { ...o, id: 'pEyeL' }) + pEyeOpen(R, EY, { ...o, id: 'pEyeR' });
  switch (emotion) {
    case 'happy':
      eyes = pEyeHappy(L, EY) + pEyeHappy(R, EY); blink = false;
      brows = pBrow(`M${L - 18} ${EY - 32} Q${L} ${EY - 41} ${L + 16} ${EY - 34}`) + pBrow(`M${R - 16} ${EY - 34} Q${R} ${EY - 41} ${R + 18} ${EY - 32}`);
      mClosed = `<path d="M-17 330 Q0 346 17 330" stroke="#8e3a33" stroke-width="3.4" fill="none" stroke-linecap="round"/>`;
      mOpen = `<path d="M-17 329 Q0 352 17 329 Z" fill="#8e3a33"/><path d="M-14 330 h28" stroke="#fff" stroke-width="3" opacity=".9"/><ellipse cx="0" cy="343" rx="7" ry="3" fill="#e57f7f"/>`;
      blush = 0.4;
      fx = sparkle(-124, 170, 12) + sparkle(128, 198, 9) + sparkle(112, 148, 6);
      break;
    case 'thinking':
      eyes = eo({ dx: 3, dy: -5, lid: 3 });
      brows = pBrow(`M${L - 18} ${EY - 27} Q${L} ${EY - 31} ${L + 16} ${EY - 27}`) + pBrow(`M${R - 16} ${EY - 36} Q${R} ${EY - 44} ${R + 18} ${EY - 37}`);
      mClosed = `<path d="M-9 337 Q2 334 11 336" stroke="#8e3a33" stroke-width="3" fill="none" stroke-linecap="round"/>`;
      mOpen = `<ellipse cx="2" cy="337" rx="6" ry="5" fill="#8e3a33"/>`;
      fx = `<g class="fx-dots"><circle cx="106" cy="196" r="6" fill="#fffaf0" stroke="#c9a37c" stroke-width="2"/><circle cx="126" cy="172" r="9" fill="#fffaf0" stroke="#c9a37c" stroke-width="2"/><circle cx="152" cy="142" r="13" fill="#fffaf0" stroke="#c9a37c" stroke-width="2"/></g>`;
      break;
    case 'sorry':
      eyes = eo({ dy: 2, lid: 4, ry: 13 });
      brows = pBrow(`M${L - 18} ${EY - 23} Q${L} ${EY - 28} ${L + 14} ${EY - 38}`) + pBrow(`M${R - 14} ${EY - 38} Q${R} ${EY - 28} ${R + 18} ${EY - 23}`);
      mClosed = `<path d="M-12 337 Q-6 332 0 336 Q6 340 12 334" stroke="#8e3a33" stroke-width="3" fill="none" stroke-linecap="round"/>`;
      mOpen = `<path d="M-11 333 Q0 329 11 333 Q8 345 0 345 Q-8 345 -11 333 Z" fill="#8e3a33"/>`;
      fx = `<g class="fx-drip"><path d="M100 196 q-12 20 0 26 q12 -6 0 -26 z" fill="#9fd4f5" stroke="#5aa6d6" stroke-width="2"/><circle cx="97" cy="213" r="2.5" fill="#fff"/></g>`;
      break;
    case 'confused':
      eyes = pEyeOpen(L, EY, { dx: -3, id: 'pEyeL' }) + pEyeOpen(R, EY, { dx: -3, ry: 12, lid: 3, id: 'pEyeR' });
      brows = pBrow(`M${L - 18} ${EY - 38} Q${L} ${EY - 47} ${L + 16} ${EY - 39}`) + pBrow(`M${R - 16} ${EY - 27} Q${R} ${EY - 30} ${R + 18} ${EY - 33}`);
      mClosed = `<path d="M-11 338 Q0 331 11 337" stroke="#8e3a33" stroke-width="3" fill="none" stroke-linecap="round"/>`;
      mOpen = `<ellipse cx="0" cy="337" rx="6" ry="6" fill="#8e3a33"/>`;
      fx = `<g class="fx-float"><text x="116" y="176" font-family="Nunito, sans-serif" font-size="60" font-weight="900" fill="#e07a3c" stroke="#fffaf0" stroke-width="5" paint-order="stroke" transform="rotate(12 129 160)">?</text></g>`;
      break;
    case 'surprised':
      eyes = eo({ ry: 17, irisR: 0.7 });
      brows = pBrow(`M${L - 18} ${EY - 41} Q${L} ${EY - 51} ${L + 16} ${EY - 42}`) + pBrow(`M${R - 16} ${EY - 42} Q${R} ${EY - 51} ${R + 18} ${EY - 41}`);
      mClosed = `<ellipse cx="0" cy="338" rx="6" ry="7" fill="#8e3a33"/>`;
      mOpen = `<ellipse cx="0" cy="339" rx="9" ry="12" fill="#8e3a33"/><ellipse cx="0" cy="346" rx="5" ry="3" fill="#e57f7f"/>`;
      fx = `<g class="fx-pop" stroke="#e07a3c" stroke-width="5" stroke-linecap="round"><path d="M104 170 l18 -16"/><path d="M116 196 l24 -4"/><path d="M94 150 l6 -22"/><path d="M-104 170 l-18 -16"/><path d="M-94 150 l-6 -22"/></g>`;
      break;
    default: // neutral — calm, kind smile
      eyes = eo({});
      brows = pBrow(`M${L - 18} ${EY - 29} Q${L} ${EY - 36} ${L + 16} ${EY - 31}`) + pBrow(`M${R - 16} ${EY - 31} Q${R} ${EY - 36} ${R + 18} ${EY - 29}`);
      mClosed = `<path d="M-12 333 Q0 341 12 333" stroke="#8e3a33" stroke-width="3" fill="none" stroke-linecap="round"/>`;
      mOpen = `<path d="M-12 331 Q0 349 12 331 Q0 335 -12 331 Z" fill="#8e3a33"/><ellipse cx="0" cy="341" rx="5" ry="2.5" fill="#e57f7f"/>`;
  }
  const cheeks = `<ellipse cx="-54" cy="292" rx="13" ry="6" fill="#ff8a8a" opacity="${blush}"/><ellipse cx="54" cy="292" rx="13" ry="6" fill="#ff8a8a" opacity="${blush}"/>`;
  return {
    eyes: `<g class="maya-eyes${blink ? ' blink' : ''}">${eyes}</g>`,
    brows, cheeks, fx, crow: emotion === 'surprised' ? '' : crowsFeet(EY),
    mouth: `<g class="m-closed">${mClosed}</g><g class="m-open">${mOpen}</g>`,
  };
}

function profGlasses(lift = 0) {
  const y = 260 - lift;
  return `<g class="prof-glasses">
    <circle cx="-36" cy="${y}" r="26" fill="#eaf6ff" fill-opacity=".12" stroke="${P_GLASS}" stroke-width="4.5"/>
    <circle cx="36" cy="${y}" r="26" fill="#eaf6ff" fill-opacity=".12" stroke="${P_GLASS}" stroke-width="4.5"/>
    <path d="M-10 ${y - 3} Q0 ${y - 10} 10 ${y - 3}" stroke="${P_GLASS}" stroke-width="4" fill="none" stroke-linecap="round"/>
    <path d="M-62 ${y - 4} L-80 ${y - 8} M62 ${y - 4} L80 ${y - 8}" stroke="${P_GLASS}" stroke-width="4" stroke-linecap="round"/>
    <path d="M-50 ${y - 14} q6 -6 14 -6 M22 ${y - 14} q6 -6 14 -6" stroke="#fff" stroke-width="3.5" fill="none" stroke-linecap="round" opacity=".75"/>
  </g>`;
}

function profThinkingArm() {
  // forearm in a brown cardigan sleeve rising to the chin, light-blue cuff
  return `<g class="arm-think">
    <path d="M-180 640 C-162 560 -120 478 -68 388 L-28 404 C-72 486 -100 566 -112 640 Z" fill="url(#sleeveG)" stroke="#5a3a22" stroke-width="3" stroke-linejoin="round"/>
    <path d="M-150 610 C-132 540 -104 482 -72 428" stroke="#c08a5c" stroke-width="4" fill="none" stroke-linecap="round" opacity=".7"/>
    <path d="M-120 520 q14 8 28 4 M-104 480 q14 8 26 4" stroke="#5a3a22" stroke-width="2" fill="none" opacity=".5"/>
    <path d="M-70 384 L-26 402 L-32 418 L-76 400 Z" fill="#cfe3f3" stroke="#9fbdd6" stroke-width="2"/>
    <path d="M-66 376 C-72 356 -56 346 -38 352 C-22 356 -16 368 -20 382 C-24 396 -42 404 -56 400 C-66 396 -68 386 -66 376 Z" fill="${P_SKIN}" stroke="${P_SKIN_SH}" stroke-width="2"/>
    <path d="M-42 356 q10 -2 16 6 M-46 368 q12 -2 20 6" stroke="${P_SKIN_SH}" stroke-width="2" fill="none" stroke-linecap="round"/>
  </g>`;
}

/** Professor Grant — same placement & scale as Maya (translate 770, head ~y120–380). */
export function renderProfessor(emotion = 'neutral', target) {
  if (!EMOTIONS.includes(emotion)) emotion = 'neutral';
  const fc = profFace(emotion);
  const svg = `<svg ${VB} class="scene-svg maya-svg prof-svg" data-emotion="${emotion}" aria-label="Professor Grant (${emotion})" role="img">
  <defs>
    <linearGradient id="pHairG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#b3ada7"/><stop offset=".6" stop-color="#8d8781"/><stop offset="1" stop-color="#6c6661"/></linearGradient>
    <linearGradient id="pBeardG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8d8781"/><stop offset="1" stop-color="#a7a19b"/></linearGradient>
    <linearGradient id="cardiG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#8a5a38"/><stop offset=".3" stop-color="#a8714a"/><stop offset=".75" stop-color="#a06a44"/><stop offset="1" stop-color="#7f5232"/></linearGradient>
    <linearGradient id="sleeveG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#7a4e30"/><stop offset=".6" stop-color="#9a6642"/><stop offset="1" stop-color="#b57d52"/></linearGradient>
    <linearGradient id="shirtB" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#dcebf7"/><stop offset="1" stop-color="#b9d4ea"/></linearGradient>
    <linearGradient id="pIris" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3e2614"/><stop offset=".55" stop-color="#7a5a2c"/><stop offset="1" stop-color="#a88a4a"/></linearGradient>
    <radialGradient id="pFaceG" cx=".5" cy=".42" r=".65"><stop offset="0" stop-color="#fde6d0"/><stop offset=".8" stop-color="${P_SKIN}"/><stop offset="1" stop-color="#ebc4a2"/></radialGradient>
    <filter id="profShadow" x="-20%" y="-10%" width="140%" height="130%"><feDropShadow dx="0" dy="10" stdDeviation="12" flood-color="#4a2a14" flood-opacity=".28"/></filter>
  </defs>
  <g transform="translate(770 0)">
   <g class="maya-breathe" filter="url(#profShadow)">
    <!-- neck -->
    <path d="M-27 330 L-27 398 Q0 410 27 398 L27 330 Z" fill="${P_SKIN_SH}"/>
    <!-- cardigan body -->
    <path d="M-46 380 Q-122 386 -166 420 Q-194 446 -200 524 L-210 900 L210 900 L200 524 Q194 446 166 420 Q122 386 46 380 Q0 402 -46 380 Z" fill="url(#cardiG)" stroke="#6e4a2e" stroke-width="2"/>
    <path d="M-162 440 Q-188 540 -178 660 M162 440 Q188 540 178 660" stroke="#7f5636" stroke-width="3" fill="none"/>
    <path d="M-150 470 q20 6 40 0 M-150 500 q20 6 40 0" stroke="#8f6140" stroke-width="2" fill="none" opacity=".6"/>
    <!-- shirt in the V -->
    <path d="M-46 380 Q0 402 46 380 L54 394 L0 560 L-54 394 Z" fill="url(#shirtB)"/>
    <!-- tie -->
    <path d="M-12 410 L12 410 L9 432 L-9 432 Z" fill="#244c30"/>
    <path d="M-9 432 L9 432 L18 528 L0 556 L-18 528 Z" fill="#2c5c39"/>
    <path d="M-6 452 L8 444 M-10 482 L12 470 M-13 512 L15 498" stroke="#4f8f5f" stroke-width="3" opacity=".8"/>
    <!-- collar -->
    <path d="M-44 380 L-6 412 L-24 434 L-58 394 Z M44 380 L6 412 L24 434 L58 394 Z" fill="#eef6fd" stroke="#9fbdd6" stroke-width="2" stroke-linejoin="round"/>
    <!-- cardigan V band -->
    <path d="M-56 392 L0 566 L56 392" stroke="#b98455" stroke-width="12" fill="none" stroke-linejoin="round"/>
    <path d="M-56 392 L0 566 L56 392" stroke="#7f5636" stroke-width="1.5" fill="none" stroke-dasharray="3 4"/>
    <!-- chest pocket with a pen -->
    <rect x="80" y="456" width="10" height="34" rx="3" fill="#2f6b9a"/>
    <rect x="82" y="454" width="6" height="6" rx="2" fill="#d6dde3"/>
    <path d="M68 470 h56 v36 q0 6 -6 6 h-44 q-6 0 -6 -6 z" fill="#9a6643" stroke="#7f5636" stroke-width="2"/>
    <path d="M68 476 h56" stroke="#b98455" stroke-width="3"/>
    <!-- head -->
    <g class="maya-head">
      <ellipse cx="-80" cy="262" rx="12" ry="18" fill="${P_SKIN_SH}"/>
      <ellipse cx="80" cy="262" rx="12" ry="18" fill="${P_SKIN_SH}"/>
      <path d="M-80 228 C-82 304 -46 352 0 360 C46 352 82 304 80 228 C80 170 44 142 0 142 C-44 142 -80 170 -80 228 Z" fill="url(#pFaceG)"/>
      ${fc.cheeks}
      ${fc.crow}
      ${fc.eyes}
      ${fc.brows}
      <path d="M3 276 q7 16 -5 20" stroke="${P_SKIN_SH}" stroke-width="2.8" fill="none" stroke-linecap="round"/>
      <!-- beard -->
      <path d="M-78 262 C-80 324 -44 374 0 380 C44 374 80 324 78 262 L70 268 C68 300 52 322 30 328 C18 320 -18 320 -30 328 C-52 322 -68 300 -70 268 Z" fill="url(#pBeardG)"/>
      <path d="M-58 318 l4 6 M-40 340 l3 6 M-20 352 l2 6 M20 352 l-2 6 M40 340 l-3 6 M58 318 l-4 6 M0 360 v6" stroke="#d8d3cc" stroke-width="2" stroke-linecap="round" opacity=".7"/>
      <path d="M-50 330 l3 5 M-30 348 l2 5 M30 348 l-2 5 M50 330 l-3 5" stroke="${P_HAIR_D}" stroke-width="2" stroke-linecap="round" opacity=".5"/>
      <path d="M-30 322 C-20 310 -6 312 0 316 C6 312 20 310 30 322 C18 326 8 322 0 324 C-8 322 -18 326 -30 322 Z" fill="#76706a"/>
      <g class="maya-mouth">${fc.mouth}</g>
      <!-- hair: short, side part, salt-and-pepper -->
      <path d="M-86 240 C-96 166 -50 120 4 120 C60 120 98 168 86 242 C82 220 76 204 66 194 C40 204 -4 200 -30 184 C-52 198 -70 214 -86 240 Z" fill="url(#pHairG)"/>
      <path d="M-86 234 L-82 290 L-72 282 L-72 236 Z M86 234 L82 290 L72 282 L72 236 Z" fill="#8d8781"/>
      <path d="M-30 184 C-20 160 0 140 30 132" stroke="${P_HAIR_D}" stroke-width="3" fill="none" stroke-linecap="round" opacity=".55"/>
      <path d="M-58 168 Q-30 140 6 136 M14 150 Q46 150 70 178 M-70 200 Q-60 176 -40 162" stroke="#e4e0da" stroke-width="4" fill="none" stroke-linecap="round" opacity=".6"/>
      <path d="M-48 186 Q-34 166 -14 156 M40 168 Q56 176 66 190" stroke="${P_HAIR_D}" stroke-width="3" fill="none" stroke-linecap="round" opacity=".45"/>
      ${profGlasses(emotion === 'surprised' ? 3 : 0)}
    </g>
    ${emotion === 'thinking' ? profThinkingArm() : ''}
   </g>
   <g class="maya-fx">${fc.fx}</g>
  </g>
</svg>`;
  const el = target || (typeof document !== 'undefined' ? document.getElementById('maya') : null);
  if (el) el.innerHTML = svg;
  return svg;
}

// =====================================================================
// Clinic — campus health clinic exam room
// =====================================================================
function flatLight(cx, y = 8, w = 150) {
  return `<g>
    <ellipse cx="${cx}" cy="${y + 90}" rx="230" ry="120" fill="url(#klGlow)"/>
    <rect x="${cx - w / 2}" y="${y}" width="${w}" height="22" rx="6" fill="#e9e2cf"/>
    <rect x="${cx - w / 2 + 8}" y="${y + 12}" width="${w - 16}" height="12" rx="4" fill="#fffbe8"/>
  </g>`;
}

function clinicWindow(x, y, w, h) {
  let trees = '';
  const by = y + h - 10;
  [[x + 50, 50, '#8cc084', '#5ea36b'], [x + 150, 66, '#6fae6a', '#4f8f5f'], [x + 250, 54, '#7fbf92', '#5ea36b']]
    .forEach(([cx, r, a, b]) => { trees += tree(cx, by + 24, r, a, b); });
  const blindH = 74;
  let slats = '';
  for (let yy = y + 10; yy < y + blindH; yy += 12) slats += `<rect x="${x}" y="${yy}" width="${w}" height="2" fill="#7fbfa6" opacity=".55"/>`;
  return `<g>
    <clipPath id="klWinClip"><rect x="${x}" y="${y}" width="${w}" height="${h}"/></clipPath>
    <rect x="${x - 16}" y="${y - 16}" width="${w + 32}" height="${h + 32}" rx="8" fill="#f8f5ec" stroke="#d8d0bd" stroke-width="3"/>
    <g clip-path="url(#klWinClip)">
      <rect x="${x}" y="${y}" width="${w}" height="${h}" fill="url(#klSky)"/>
      <circle cx="${x + w - 60}" cy="${y + 110}" r="80" fill="#fffbe6" opacity=".55"/>
      <circle cx="${x + w - 60}" cy="${y + 110}" r="30" fill="#fff6cf"/>
      <ellipse cx="${x + 80}" cy="${y + 120}" rx="56" ry="15" fill="#fff" opacity=".85"/>
      <ellipse cx="${x + 116}" cy="${y + 108}" rx="36" ry="16" fill="#fff" opacity=".85"/>
      <rect x="${x + 170}" y="${y + h - 120}" width="110" height="120" fill="#e9d2b0"/>
      <rect x="${x + 170}" y="${y + h - 128}" width="110" height="12" fill="#c9a37c"/>
      ${[0, 1, 2].map((i) => `<rect x="${x + 182 + i * 34}" y="${y + h - 104}" width="18" height="22" fill="#fff8ee"/>`).join('')}
      ${trees}
      <rect x="${x}" y="${y + h - 22}" width="${w}" height="22" fill="#9ccc8a"/>
      <!-- roller blind, half down -->
      <rect x="${x}" y="${y}" width="${w}" height="${blindH}" fill="#cfeadd"/>
      ${slats}
      <rect x="${x}" y="${y + blindH - 8}" width="${w}" height="10" rx="3" fill="#8cc5ad"/>
    </g>
    <line x1="${x + w / 2}" y1="${y + blindH}" x2="${x + w / 2}" y2="${y + blindH + 40}" stroke="#8cc5ad" stroke-width="2"/>
    <circle cx="${x + w / 2}" cy="${y + blindH + 44}" r="5" fill="#8cc5ad"/>
    <rect x="${x + w / 2 - 5}" y="${y}" width="10" height="${h}" fill="#f8f5ec"/>
    <rect x="${x - 30}" y="${y + h + 12}" width="${w + 60}" height="16" rx="4" fill="#f8f5ec" stroke="#d8d0bd" stroke-width="2"/>
    <!-- succulent on the sill -->
    <path d="M${x + 30} ${y + h + 12} l5 -26 h34 l5 26 z" fill="#e07a5f"/>
    <rect x="${x + 33}" y="${y + h - 16}" width="38" height="6" rx="2" fill="#c9644b"/>
    ${[[-14, -10, -30], [0, -16, 0], [14, -10, 30], [-8, -4, -60], [8, -4, 60]].map(([dx, dy, a]) => `<ellipse cx="${x + 52 + dx}" cy="${y + h - 26 + dy}" rx="7" ry="15" fill="#6fae6a" stroke="#4f8f5f" stroke-width="1.5" transform="rotate(${a} ${x + 52 + dx} ${y + h - 26 + dy})"/>`).join('')}
  </g>`;
}

function examBed(x, by) {
  // x = left edge, by = floor line
  const top = by - 118;
  return `<g>
    <ellipse cx="${x + 200}" cy="${by + 4}" rx="210" ry="12" fill="#3b2214" opacity=".14"/>
    <!-- legs & base cabinet -->
    <rect x="${x + 30}" y="${top + 34}" width="340" height="${by - top - 40}" rx="8" fill="#f6f3ea" stroke="#d8d0bd" stroke-width="2.5"/>
    <rect x="${x + 44}" y="${top + 48}" width="150" height="30" rx="5" fill="none" stroke="#d8d0bd" stroke-width="2"/>
    <rect x="${x + 206}" y="${top + 48}" width="150" height="30" rx="5" fill="none" stroke="#d8d0bd" stroke-width="2"/>
    <rect x="${x + 104}" y="${top + 60}" width="30" height="6" rx="3" fill="#b9c2c9"/>
    <rect x="${x + 266}" y="${top + 60}" width="30" height="6" rx="3" fill="#b9c2c9"/>
    <rect x="${x + 30}" y="${by - 14}" width="340" height="10" rx="4" fill="#c9c2b0"/>
    <!-- cushion -->
    <rect x="${x}" y="${top}" width="400" height="38" rx="12" fill="url(#klCushion)"/>
    <rect x="${x + 6}" y="${top + 3}" width="388" height="6" rx="3" fill="#fff" opacity=".22"/>
    <!-- pillow -->
    <rect x="${x + 14}" y="${top - 20}" width="84" height="30" rx="14" fill="#fffdf8" stroke="#dcd6c6" stroke-width="2"/>
    <!-- paper sheet over the cushion -->
    <path d="M${x + 60} ${top - 2} h330 v14 h-330 z" fill="#fffdf6" opacity=".92"/>
    <path d="M${x + 390} ${top - 2} v40 q-4 8 -12 6" stroke="#ece6d6" stroke-width="2" fill="none"/>
    <rect x="${x + 390}" y="${top - 2}" width="6" height="44" fill="#fffdf6" opacity=".9"/>
    <!-- paper roll holder at the head end -->
    <rect x="${x - 14}" y="${top - 6}" width="8" height="46" rx="3" fill="#b9c2c9"/>
    <circle cx="${x - 2}" cy="${top + 2}" r="16" fill="#fffdf6" stroke="#dcd6c6" stroke-width="2"/>
    <circle cx="${x - 2}" cy="${top + 2}" r="6" fill="#d8d0bd"/>
    <!-- step stool -->
    <g>
      <rect x="${x + 186}" y="${by - 52}" width="96" height="48" rx="5" fill="#f6f3ea" stroke="#d8d0bd" stroke-width="2.5"/>
      <rect x="${x + 182}" y="${by - 58}" width="104" height="12" rx="4" fill="#5fb3a0"/>
      <rect x="${x + 182}" y="${by - 30}" width="104" height="10" rx="4" fill="#5fb3a0"/>
    </g>
  </g>`;
}

function eyeChart(x, y) {
  const rows = [['E', 48], ['F P', 34], ['T O Z', 26], ['L P E D', 20], ['P E C F D', 15], ['E D F C Z P', 12], ['F E L O P Z D', 10]];
  let t = '', yy = y + 64;
  rows.forEach(([s, size], i) => {
    t += `<text x="${x + 55}" y="${yy}" font-family="Nunito, sans-serif" font-size="${size}" font-weight="900" fill="#2e3a3a" text-anchor="middle" letter-spacing="${f(size * 0.12)}">${s}</text>`;
    if (i === 4) t += `<line x1="${x + 12}" y1="${yy + 6}" x2="${x + 98}" y2="${yy + 6}" stroke="#d4553a" stroke-width="2"/>`;
    yy += size + 12;
  });
  return `<g>
    <rect x="${x + 5}" y="${y + 8}" width="110" height="250" rx="6" fill="#3b2214" opacity=".14" filter="url(#klSoft)"/>
    <rect x="${x}" y="${y}" width="110" height="250" rx="6" fill="#fffdf8" stroke="#d8d0bd" stroke-width="3"/>
    <rect x="${x}" y="${y}" width="110" height="14" rx="5" fill="#5fb3a0"/>
    ${t}
    <circle cx="${x + 55}" cy="${y - 6}" r="5" fill="#b9c2c9"/>
  </g>`;
}

function handPoster(x, y, w, h) {
  const cw = (w - 30) / 2, ch = (h - 74) / 2;
  const cell = (i, inner, cap) => {
    const cx = x + 10 + (i % 2) * (cw + 10), cy = y + 52 + Math.floor(i / 2) * (ch + 8);
    return `<rect x="${cx}" y="${cy}" width="${cw}" height="${ch}" rx="10" fill="#eef7f2"/>
      <g transform="translate(${f(cx + cw / 2)} ${f(cy + ch / 2 - 8)})">${inner}</g>
      <text x="${f(cx + cw / 2)}" y="${f(cy + ch - 8)}" font-family="Nunito, sans-serif" font-size="12" font-weight="900" fill="#2c6b58" text-anchor="middle">${cap}</text>`;
  };
  const hand = (dx, rot) => `<g transform="translate(${dx} 0) rotate(${rot})"><rect x="-11" y="-18" width="22" height="34" rx="11" fill="#f2c4a6" stroke="#d89f7e" stroke-width="2"/><rect x="-16" y="-10" width="9" height="20" rx="4.5" fill="#f2c4a6" stroke="#d89f7e" stroke-width="2"/></g>`;
  const bubbles = '<circle cx="-18" cy="-20" r="6" fill="#fff" stroke="#7fbfe0" stroke-width="2"/><circle cx="16" cy="-24" r="4.5" fill="#fff" stroke="#7fbfe0" stroke-width="2"/><circle cx="22" cy="-8" r="3.5" fill="#fff" stroke="#7fbfe0" stroke-width="2"/>';
  return `<g>
    <rect x="${x + 6}" y="${y + 8}" width="${w}" height="${h}" rx="8" fill="#3b2214" opacity=".14" filter="url(#klSoft)"/>
    <rect x="${x}" y="${y}" width="${w}" height="${h}" rx="8" fill="#fffdf8" stroke="#d8d0bd" stroke-width="3"/>
    <rect x="${x}" y="${y}" width="${w}" height="42" rx="7" fill="#3f9a82"/>
    <text x="${x + w / 2}" y="${y + 28}" font-family="Nunito, sans-serif" font-size="16" font-weight="900" fill="#fffdf6" text-anchor="middle" letter-spacing=".5">WASH YOUR HANDS</text>
    ${cell(0, `<path d="M-20 -22 h22 q10 0 10 10 v6" stroke="#9aa3aa" stroke-width="7" fill="none" stroke-linecap="round"/><path d="M12 6 q-4 8 0 10 q4 -2 0 -10 z M4 16 q-4 8 0 10 q4 -2 0 -10 z" fill="#5aa6d6"/>`, '1 · WET')}
    ${cell(1, `<rect x="-12" y="-10" width="24" height="30" rx="6" fill="#f4a6c0"/><rect x="-4" y="-22" width="8" height="12" fill="#9aa3aa"/><rect x="-4" y="-24" width="16" height="5" rx="2" fill="#9aa3aa"/>${bubbles}`, '2 · SOAP')}
    ${cell(2, `${hand(-8, -14)}${hand(8, 14)}${bubbles}`, '3 · SCRUB')}
    ${cell(3, `<circle cx="0" cy="-2" r="18" fill="#fff" stroke="#3f9a82" stroke-width="4"/><path d="M0 -2 v-11 M0 -2 l8 5" stroke="#3f9a82" stroke-width="3.5" stroke-linecap="round"/><path d="M-26 14 q4 -8 0 -12 M26 14 q-4 -8 0 -12" stroke="#5aa6d6" stroke-width="3" fill="none" stroke-linecap="round"/>`, '4 · RINSE')}
  </g>`;
}

function sinkUnit(x, by, w) {
  const top = by - 150;
  return `<g>
    <rect x="${x + 6}" y="${top + 8}" width="${w}" height="${by - top - 8}" rx="6" fill="#3b2214" opacity=".12" filter="url(#klSoft)"/>
    <!-- paper towel dispenser -->
    <rect x="${x + w - 64}" y="${top - 96}" width="56" height="60" rx="8" fill="#f8f5ec" stroke="#d8d0bd" stroke-width="2.5"/>
    <rect x="${x + w - 56}" y="${top - 40}" width="40" height="14" fill="#fffdf6" stroke="#e6dfcf" stroke-width="1.5"/>
    <rect x="${x + w - 52}" y="${top - 86}" width="32" height="8" rx="3" fill="#cfeadd"/>
    <!-- faucet -->
    <path d="M${x + 70} ${top + 6} v-40 q0 -16 18 -16 q18 0 18 16 v8" stroke="#b9c2c9" stroke-width="8" fill="none" stroke-linecap="round"/>
    <rect x="${x + 60}" y="${top}" width="22" height="10" rx="3" fill="#9aa3aa"/>
    <rect x="${x + 84}" y="${top - 26}" width="16" height="6" rx="3" fill="#9aa3aa"/>
    <!-- soap pump -->
    <rect x="${x + 128}" y="${top - 34}" width="22" height="36" rx="6" fill="#f4a6c0"/>
    <rect x="${x + 135}" y="${top - 44}" width="8" height="12" fill="#9aa3aa"/><rect x="${x + 135}" y="${top - 46}" width="18" height="5" rx="2" fill="#9aa3aa"/>
    <rect x="${x + 130}" y="${top - 22}" width="18" height="10" rx="2" fill="#fffdf6" opacity=".8"/>
    <!-- counter & basin -->
    <rect x="${x - 6}" y="${top}" width="${w + 12}" height="16" rx="4" fill="#ece6d6" stroke="#d8d0bd" stroke-width="2"/>
    <ellipse cx="${x + 90}" cy="${top + 6}" rx="52" ry="6" fill="#c9d1d6"/>
    <!-- cabinet -->
    <rect x="${x}" y="${top + 16}" width="${w}" height="${by - top - 22}" fill="#f6f3ea" stroke="#d8d0bd" stroke-width="2.5"/>
    <rect x="${x + 10}" y="${top + 28}" width="${w / 2 - 15}" height="${by - top - 48}" rx="5" fill="none" stroke="#d8d0bd" stroke-width="2"/>
    <rect x="${x + w / 2 + 5}" y="${top + 28}" width="${w / 2 - 15}" height="${by - top - 48}" rx="5" fill="none" stroke="#d8d0bd" stroke-width="2"/>
    <rect x="${x + w / 2 - 16}" y="${top + 50}" width="6" height="30" rx="3" fill="#b9c2c9"/>
    <rect x="${x + w / 2 + 10}" y="${top + 50}" width="6" height="30" rx="3" fill="#b9c2c9"/>
    <rect x="${x}" y="${by - 10}" width="${w}" height="8" fill="#c9c2b0"/>
  </g>`;
}

function medBox(px, by, pw, ph, band) {
  return `<g>
    <rect x="${f(px)}" y="${f(by - ph)}" width="${f(pw)}" height="${f(ph)}" rx="2" fill="#fffdf8"/>
    <rect x="${f(px)}" y="${f(by - ph * 0.62)}" width="${f(pw)}" height="${f(ph * 0.22)}" fill="${band}"/>
    <path d="M${f(px + pw / 2 - 3)} ${f(by - ph * 0.86)} h6 M${f(px + pw / 2)} ${f(by - ph * 0.86 - 3)} v6" stroke="${band}" stroke-width="2.4" stroke-linecap="round"/>
    <rect x="${f(px + pw * 0.74)}" y="${f(by - ph)}" width="${f(pw * 0.26)}" height="${f(ph)}" fill="#000" opacity=".08"/>
  </g>`;
}
function pillBottle(px, by, pw, ph, cap) {
  return `<g>
    <rect x="${f(px)}" y="${f(by - ph + 6)}" width="${f(pw)}" height="${f(ph - 6)}" rx="4" fill="#d08a3c" opacity=".92"/>
    <rect x="${f(px - 1)}" y="${f(by - ph)}" width="${f(pw + 2)}" height="8" rx="2" fill="${cap}"/>
    <rect x="${f(px + 2)}" y="${f(by - ph * 0.62)}" width="${f(pw - 4)}" height="${f(ph * 0.3)}" fill="#fffdf6"/>
    <rect x="${f(px + 3)}" y="${f(by - ph + 10)}" width="3" height="${f(ph * 0.6)}" rx="1.5" fill="#fff" opacity=".35"/>
  </g>`;
}

function medCabinet(x, y, w, h) {
  const rng = rngFrom(91);
  const rows = 3, ih = h - 30, rowH = ih / rows;
  let s = `<rect x="${x + 8}" y="${y + 10}" width="${w}" height="${h}" rx="8" fill="#3b2214" opacity=".14" filter="url(#klSoft)"/>
    <rect x="${x}" y="${y}" width="${w}" height="${h}" rx="8" fill="#f8f5ec" stroke="#d8d0bd" stroke-width="3"/>
    <rect x="${x + 12}" y="${y + 14}" width="${w - 24}" height="${ih}" rx="3" fill="#e4f1ea"/>`;
  const bands = ['#3f9a82', '#d4553a', '#5aa6d6', '#e8b04b', '#9b7fc0', '#e07a5f'];
  for (let r = 0; r < rows; r++) {
    const by = y + 14 + (r + 1) * rowH - 6;
    let cx = x + 20;
    while (cx < x + w - 40) {
      if (rng() < 0.6) {
        const pw = between(rng, 26, 40), ph = between(rng, rowH * 0.45, rowH * 0.72);
        const band = pick(rng, bands);
        const n = 1 + Math.floor(rng() * 2);
        for (let k = 0; k < n && cx + pw < x + w - 18; k++) { s += medBox(cx, by, pw, ph, band); cx += pw + 2; }
      } else {
        const pw = between(rng, 16, 20), ph = between(rng, rowH * 0.42, rowH * 0.6);
        const cap = pick(rng, ['#fffdf8', '#3f9a82', '#d4553a']);
        for (let k = 0; k < 2 && cx + pw < x + w - 18; k++) { s += pillBottle(cx, by, pw, ph, cap); cx += pw + 4; }
      }
      cx += between(rng, 4, 10);
    }
    s += `<rect x="${x + 12}" y="${f(by)}" width="${w - 24}" height="6" fill="#cfe0d8"/><rect x="${x + 12}" y="${f(by)}" width="${w - 24}" height="1.5" fill="#fff" opacity=".9"/>`;
  }
  // glass doors
  const dw = (w - 24) / 2;
  for (let d = 0; d < 2; d++) {
    const dx = x + 12 + d * dw;
    s += `<polygon points="${f(dx + dw * 0.16)},${y + 14} ${f(dx + dw * 0.42)},${y + 14} ${f(dx + dw * 0.06)},${y + 14 + ih} ${f(dx)},${f(y + 14 + ih * 0.8)}" fill="#fff" opacity=".22"/>
      <rect x="${f(dx + (d ? 10 : dw - 16))}" y="${f(y + 14 + ih * 0.4)}" width="6" height="${f(ih * 0.2)}" rx="3" fill="#b9c2c9"/>`;
  }
  s += `<rect x="${x + 12}" y="${y + 14}" width="${w - 24}" height="${ih}" rx="3" fill="none" stroke="#d8d0bd" stroke-width="4"/>
    <rect x="${f(x + w / 2 - 2)}" y="${y + 14}" width="4" height="${ih}" fill="#d8d0bd"/>
    <!-- first-aid emblem -->
    <circle cx="${x + w / 2}" cy="${y - 4}" r="20" fill="#3f9a82" stroke="#f8f5ec" stroke-width="4"/>
    <path d="M${x + w / 2 - 4} ${y - 15} h8 v7 h7 v8 h-7 v7 h-8 v-7 h-7 v-8 h7 z" fill="#fffdf6"/>`;
  return s;
}

function baseCabinet(x, by, w) {
  const top = by - 170;
  return `<g>
    <rect x="${x + 6}" y="${top + 8}" width="${w}" height="${by - top - 8}" rx="6" fill="#3b2214" opacity=".12" filter="url(#klSoft)"/>
    <!-- cotton jar, tongue depressors, sanitizer -->
    <rect x="${x + 24}" y="${top - 44}" width="44" height="44" rx="8" fill="#e8f4f8" opacity=".85" stroke="#b9cfd8" stroke-width="2"/>
    <rect x="${x + 22}" y="${top - 50}" width="48" height="9" rx="3" fill="#b9c2c9"/>
    ${[[34, -26], [48, -20], [58, -30], [40, -12], [56, -12]].map(([dx, dy]) => `<circle cx="${x + dx}" cy="${top + dy}" r="8" fill="#fff"/>`).join('')}
    <rect x="${x + 90}" y="${top - 40}" width="30" height="40" rx="5" fill="#e8f4f8" opacity=".85" stroke="#b9cfd8" stroke-width="2"/>
    ${[96, 102, 108, 114].map((dx, i) => `<rect x="${x + dx}" y="${top - 60 + i * 3}" width="5" height="40" rx="2.5" fill="#e9cf9e" transform="rotate(${i * 4 - 6} ${x + dx} ${top})"/>`).join('')}
    <rect x="${x + 144}" y="${top - 40}" width="26" height="40" rx="6" fill="#7fc4ad"/>
    <rect x="${x + 151}" y="${top - 50}" width="12" height="11" fill="#9aa3aa"/><rect x="${x + 151}" y="${top - 52}" width="22" height="5" rx="2" fill="#9aa3aa"/>
    <rect x="${x + 147}" y="${top - 28}" width="20" height="12" rx="2" fill="#fffdf6" opacity=".85"/>
    <!-- counter -->
    <rect x="${x - 6}" y="${top}" width="${w + 12}" height="16" rx="4" fill="#ece6d6" stroke="#d8d0bd" stroke-width="2"/>
    <rect x="${x}" y="${top + 16}" width="${w}" height="${by - top - 22}" fill="#f6f3ea" stroke="#d8d0bd" stroke-width="2.5"/>
    ${[0, 1, 2].map((i) => `<rect x="${x + 10}" y="${top + 26 + i * 44}" width="${w - 20}" height="36" rx="5" fill="none" stroke="#d8d0bd" stroke-width="2"/><rect x="${x + w / 2 - 20}" y="${top + 40 + i * 44}" width="40" height="7" rx="3.5" fill="#b9c2c9"/>`).join('')}
    <rect x="${x}" y="${by - 10}" width="${w}" height="8" fill="#c9c2b0"/>
  </g>`;
}

function floorPlant(cx, by, s = 1) {
  const leaves = [[-40, -150, -38], [36, -170, 30], [-10, -200, -6], [52, -120, 52], [-58, -108, -60], [18, -228, 14], [-30, -186, -24]];
  return `<g>
    <ellipse cx="${cx}" cy="${by + 2}" rx="${46 * s}" ry="8" fill="#3b2214" opacity=".16"/>
    ${leaves.map(([dx, dy, a]) => `<path d="M${cx} ${by - 60} Q${f(cx + dx * 0.4 * s)} ${f(by + dy * 0.5 * s)} ${f(cx + dx * s)} ${f(by + dy * s)}" stroke="#4f8f5f" stroke-width="4" fill="none"/>
      <ellipse cx="${f(cx + dx * s)}" cy="${f(by + dy * s)}" rx="${f(14 * s)}" ry="${f(30 * s)}" fill="${a % 3 ? '#5ea36b' : '#6fae6a'}" stroke="#3f7d4f" stroke-width="2" transform="rotate(${a} ${f(cx + dx * s)} ${f(by + dy * s)})"/>
      <path d="M${f(cx + dx * s)} ${f(by + dy * s - 22 * s)} L${f(cx + dx * s)} ${f(by + dy * s + 22 * s)}" stroke="#8cc084" stroke-width="2" transform="rotate(${a} ${f(cx + dx * s)} ${f(by + dy * s)})"/>`).join('')}
    <path d="M${f(cx - 34 * s)} ${by - 64} h${f(68 * s)} l-8 64 h${f(-68 * s + 16)} z" fill="#e8b04b"/>
    <rect x="${f(cx - 38 * s)}" y="${by - 70}" width="${f(76 * s)}" height="12" rx="4" fill="#c9862a"/>
  </g>`;
}

function clinicBackground() {
  const rng = rngFrom(19);
  let floor = '';
  for (let y = 650; y < 900; y += 40) floor += `<line x1="0" y1="${y}" x2="1600" y2="${y}" stroke="#a88a64" stroke-width="1.5" opacity=".28"/>`;
  for (let i = -10; i <= 26; i++) {
    const xb = i * 110;
    floor += `<line x1="${f(800 + (xb - 800) * 0.38)}" y1="620" x2="${xb}" y2="900" stroke="#a88a64" stroke-width="1.3" opacity=".22"/>`;
  }
  let motes = '';
  for (let i = 0; i < 14; i++) {
    motes += `<circle cx="${f(between(rng, 80, 700))}" cy="${f(between(rng, 140, 560))}" r="${f(between(rng, 2, 5))}" fill="#fff6dc" opacity="${f(between(rng, 0.2, 0.5) * 100) / 100}"/>`;
  }
  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs>
    <linearGradient id="klWall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f8f2e3"/><stop offset="1" stop-color="#eee5cf"/></linearGradient>
    <linearGradient id="klWains" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#bfe0cc"/><stop offset="1" stop-color="#a6d1b9"/></linearGradient>
    <linearGradient id="klFloor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#dcc6a2"/><stop offset="1" stop-color="#c0a07a"/></linearGradient>
    <linearGradient id="klCeil" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#dccfb4"/><stop offset="1" stop-color="#ece2cb"/></linearGradient>
    <linearGradient id="klSky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#a9d8ee"/><stop offset=".7" stop-color="#dff1ec"/><stop offset="1" stop-color="#f4f2dc"/></linearGradient>
    <linearGradient id="klCushion" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5fb3a0"/><stop offset="1" stop-color="#3f8f7c"/></linearGradient>
    <linearGradient id="klBeam" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff8e0" stop-opacity=".55"/><stop offset="1" stop-color="#fff8e0" stop-opacity="0"/></linearGradient>
    <radialGradient id="klGlow"><stop offset="0" stop-color="#fff6d8" stop-opacity=".75"/><stop offset=".5" stop-color="#fff0c8" stop-opacity=".2"/><stop offset="1" stop-color="#fff0c8" stop-opacity="0"/></radialGradient>
    <radialGradient id="klWarm" cx=".45" cy=".3" r=".8"><stop offset="0" stop-color="#fff4d8" stop-opacity=".4"/><stop offset=".6" stop-color="#ffd9a0" stop-opacity=".06"/><stop offset="1" stop-color="#5a3b1f" stop-opacity=".2"/></radialGradient>
    <filter id="klSoft" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="6"/></filter>
  </defs>
  <rect width="1600" height="900" fill="url(#klWall)"/>
  ${Array.from({ length: 40 }, (_, i) => `<rect x="${i * 40 + 18}" y="60" width="4" height="410" fill="#e6dcc4" opacity=".5"/>`).join('')}
  <rect y="470" width="1600" height="150" fill="url(#klWains)"/>
  ${Array.from({ length: 14 }, (_, i) => `<rect x="${i * 120 + 14}" y="488" width="92" height="112" rx="4" fill="none" stroke="#7fb59c" stroke-width="2" opacity=".55"/>`).join('')}
  <rect y="464" width="1600" height="10" fill="#f8f5ec"/>
  <rect y="472" width="1600" height="3" fill="#8cc5ad"/>
  <rect y="620" width="1600" height="280" fill="url(#klFloor)"/>
  ${floor}
  <rect y="612" width="1600" height="12" fill="#8cc5ad"/>
  <rect width="1600" height="56" fill="url(#klCeil)"/>
  <rect y="56" width="1600" height="6" fill="#cdbf9f"/>

  ${clinicWindow(70, 130, 300, 250)}
  <polygon points="70,130 370,130 760,620 250,620" fill="url(#klBeam)" opacity=".45"/>
  ${examBed(52, 640)}
  ${eyeChart(470, 140)}
  ${handPoster(990, 120, 210, 270)}
  ${sinkUnit(990, 640, 200)}
  ${floorPlant(1226, 640, 0.9)}
  ${medCabinet(1262, 104, 300, 300)}
  ${baseCabinet(1270, 640, 290)}

  ${flatLight(420, 0)}${flatLight(1180, 0)}
  ${motes}
  <rect width="1600" height="900" fill="url(#klWarm)"/>
</svg>`;
}

function clinicDesk() {
  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs>
    <linearGradient id="kdTop" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f0dcc0"/><stop offset="1" stop-color="#d3b48c"/></linearGradient>
    <linearGradient id="kdFront" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fbf8f0"/><stop offset="1" stop-color="#e6ded0"/></linearGradient>
    <linearGradient id="kdMint" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6fbfab"/><stop offset="1" stop-color="#3f8f7c"/></linearGradient>
    <linearGradient id="kdTissue" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#cfeadd"/><stop offset="1" stop-color="#a6d1b9"/></linearGradient>
    <filter id="kdShadow" x="-10%" y="-30%" width="120%" height="160%"><feDropShadow dx="0" dy="-6" stdDeviation="10" flood-color="#2e3a30" flood-opacity=".3"/></filter>
  </defs>
  <g filter="url(#kdShadow)">
    <polygon points="380,604 1270,604 1306,640 344,640" fill="url(#kdTop)"/>
    <rect x="344" y="640" width="962" height="260" fill="url(#kdFront)"/>
  </g>
  <rect x="380" y="604" width="890" height="4" fill="#fbecd6"/>
  <rect x="344" y="640" width="962" height="10" fill="#c9bfa8" opacity=".7"/>
  <rect x="344" y="700" width="962" height="34" fill="url(#kdMint)"/>
  <rect x="344" y="700" width="962" height="4" fill="#fff" opacity=".35"/>
  ${[450, 560, 1090, 1200].map((x) => `<rect x="${x}" y="760" width="3" height="140" fill="#d8d0bd" opacity=".7"/>`).join('')}
  <!-- emblem: heart with a cross -->
  <circle cx="825" cy="790" r="58" fill="#fffdf8" stroke="#5fb3a0" stroke-width="5"/>
  <path d="M825 826 C790 802 772 784 772 764 C772 748 786 738 799 738 C810 738 819 745 825 754 C831 745 840 738 851 738 C864 738 878 748 878 764 C878 784 860 802 825 826 Z" fill="#e07a5f"/>
  <path d="M819 760 h12 v10 h10 v12 h-10 v10 h-12 v-10 h-10 v-12 h10 z" fill="#fffdf6"/>
  <!-- clipboard with a form -->
  <g transform="rotate(-8 500 560)">
    <rect x="452" y="512" width="96" height="100" rx="8" fill="#b98455"/>
    <rect x="460" y="524" width="80" height="82" rx="2" fill="#fffdf6"/>
    <rect x="482" y="504" width="36" height="16" rx="4" fill="#9aa3aa"/>
    <rect x="490" y="500" width="20" height="8" rx="3" fill="#7d868d"/>
    <text x="500" y="542" font-family="Nunito, sans-serif" font-size="10" font-weight="900" fill="#3f8f7c" text-anchor="middle">PATIENT FORM</text>
    ${[554, 566, 578, 590].map((y, i) => `<rect x="468" y="${y}" width="8" height="8" rx="1.5" fill="none" stroke="#9aa3aa" stroke-width="1.5"/><rect x="480" y="${y + 3}" width="${48 - i * 6}" height="3" rx="1.5" fill="#d6dde3"/>`).join('')}
    <path d="M469 556 l3 3 l5 -6" stroke="#3f9a5a" stroke-width="2" fill="none" stroke-linecap="round"/>
  </g>
  <!-- stethoscope coiled on the desk -->
  <g>
    <path d="M600 604 C590 580 640 572 668 586 C690 598 668 612 640 606 C618 600 628 588 650 590" stroke="#33454f" stroke-width="6" fill="none" stroke-linecap="round"/>
    <path d="M668 586 C690 576 712 578 720 590" stroke="#33454f" stroke-width="6" fill="none" stroke-linecap="round"/>
    <circle cx="726" cy="596" r="13" fill="#c9d1d6" stroke="#7d8a92" stroke-width="3"/>
    <circle cx="726" cy="596" r="7" fill="#e7ecef"/>
    <path d="M600 604 q-14 -6 -10 -22 M600 604 q-2 -16 12 -24" stroke="#aeb8bf" stroke-width="3.5" fill="none" stroke-linecap="round"/>
    <circle cx="590" cy="581" r="4" fill="#2a2a2e"/><circle cx="612" cy="580" r="4" fill="#2a2a2e"/>
  </g>
  <!-- lollipop jar -->
  <g>
    <path d="M988 560 l-2 -40 M1000 560 l4 -44 M1012 560 l10 -38" stroke="#fffdf6" stroke-width="3"/>
    <circle cx="986" cy="518" r="10" fill="#e07a5f"/><circle cx="1004" cy="512" r="10" fill="#f2c56a"/><circle cx="1022" cy="520" r="10" fill="#7fc4ad"/>
    <path d="M980 514 a6 6 0 0 1 8 6 M998 508 a6 6 0 0 1 8 6 M1016 516 a6 6 0 0 1 8 6" stroke="#fff" stroke-width="2" fill="none" opacity=".7"/>
    <rect x="976" y="546" width="54" height="60" rx="10" fill="#e8f4f8" opacity=".75" stroke="#b9cfd8" stroke-width="2"/>
    <rect x="974" y="540" width="58" height="10" rx="4" fill="#3f9a82"/>
    <rect x="982" y="556" width="6" height="40" rx="3" fill="#fff" opacity=".5"/>
  </g>
  <!-- tissue box -->
  <g>
    <path d="M1112 556 q12 -30 26 -18 q8 6 18 -8 q4 20 -10 30 z" fill="#fffdf8" stroke="#e6dfcf" stroke-width="2"/>
    <rect x="1070" y="556" width="130" height="50" rx="6" fill="url(#kdTissue)"/>
    <rect x="1070" y="556" width="130" height="8" rx="4" fill="#fff" opacity=".35"/>
    <ellipse cx="1135" cy="560" rx="30" ry="5" fill="#3f8f7c" opacity=".55"/>
    ${[1088, 1118, 1148, 1178].map((x, i) => `<circle cx="${x}" cy="${584 + (i % 2) * 6}" r="5" fill="#fffdf6" opacity=".8"/>`).join('')}
  </g>
</svg>`;
}

// =====================================================================
// Police — Campus Safety Office front desk
// =====================================================================
function blindsWindow(x, y, w, h) {
  let slats = '';
  for (let yy = y + 6; yy < y + h - 4; yy += 16) {
    slats += `<rect x="${x}" y="${yy}" width="${w}" height="10" rx="2" fill="#f6ecd9"/>
      <rect x="${x}" y="${yy + 8}" width="${w}" height="2" fill="#cdb896" opacity=".8"/>`;
  }
  return `<g>
    <clipPath id="poWinClip"><rect x="${x}" y="${y}" width="${w}" height="${h}"/></clipPath>
    <rect x="${x - 16}" y="${y - 16}" width="${w + 32}" height="${h + 32}" rx="8" fill="url(#poWood)"/>
    <g clip-path="url(#poWinClip)">
      <rect x="${x}" y="${y}" width="${w}" height="${h}" fill="url(#poSky)"/>
      <circle cx="${x + 70}" cy="${y + 60}" r="70" fill="#fffbe6" opacity=".6"/>
      ${tree(x + 210, y + h + 20, 60, '#7fbf92', '#5ea36b')}
      ${slats}
    </g>
    ${[0.3, 0.7].map((k) => `<line x1="${x + w * k}" y1="${y}" x2="${x + w * k}" y2="${y + h}" stroke="#cdb896" stroke-width="2"/>`).join('')}
    <rect x="${x - 6}" y="${y - 6}" width="${w + 12}" height="16" rx="3" fill="#e9dcc2"/>
    <path d="M${x + w - 20} ${y + 6} v${h * 0.62}" stroke="#cdb896" stroke-width="2"/>
    <rect x="${x + w - 24}" y="${y + h * 0.62 + 6}" width="8" height="18" rx="4" fill="#cdb896"/>
    <rect x="${x - 26}" y="${y + h + 12}" width="${w + 52}" height="14" rx="4" fill="#c58b5c"/>
    <rect x="${x - 26}" y="${y + h + 12}" width="${w + 52}" height="4" rx="2" fill="#f3cfa4"/>
  </g>`;
}

function waitingBench(x, by, w) {
  const seat = by - 80;
  return `<g>
    <ellipse cx="${x + w / 2}" cy="${by + 2}" rx="${w / 2 + 10}" ry="10" fill="#3b2214" opacity=".15"/>
    <!-- backrest -->
    <rect x="${x + 10}" y="${seat - 86}" width="${w - 20}" height="60" rx="14" fill="url(#poCushion)"/>
    <rect x="${x + 18}" y="${seat - 80}" width="${w - 36}" height="7" rx="3.5" fill="#fff" opacity=".18"/>
    ${[1, 2].map((k) => `<line x1="${x + (w * k) / 3}" y1="${seat - 82}" x2="${x + (w * k) / 3}" y2="${seat - 30}" stroke="#22324f" stroke-width="3" opacity=".6"/>`).join('')}
    <!-- legs -->
    ${[x + 24, x + w - 36].map((lx) => `<rect x="${lx}" y="${seat + 10}" width="12" height="${by - seat - 10}" rx="3" fill="#6d7684"/>`).join('')}
    <rect x="${x + 24}" y="${by - 30}" width="${w - 48}" height="7" rx="3" fill="#6d7684"/>
    <!-- seat -->
    <rect x="${x}" y="${seat - 20}" width="${w}" height="32" rx="12" fill="url(#poCushion)"/>
    <rect x="${x + 6}" y="${seat - 16}" width="${w - 12}" height="6" rx="3" fill="#fff" opacity=".2"/>
    ${[1, 2].map((k) => `<line x1="${x + (w * k) / 3}" y1="${seat - 18}" x2="${x + (w * k) / 3}" y2="${seat + 10}" stroke="#22324f" stroke-width="3" opacity=".6"/>`).join('')}
    <!-- a forgotten umbrella & a backpack -->
    <g transform="translate(${x + w - 66} ${seat - 20}) rotate(14)">
      <path d="M0 0 V-128 q0 -14 -12 -14 q-11 0 -11 11" stroke="#5a3520" stroke-width="6" fill="none" stroke-linecap="round"/>
      <path d="M0 -6 C-15 -40 -13 -82 -5 -104 L5 -104 C13 -82 15 -40 0 -6 Z" fill="#d4553a"/>
      <path d="M0 -10 C-6 -40 -6 -80 -2 -102 M0 -10 C5 -40 8 -76 4 -102" stroke="#a83c26" stroke-width="2" fill="none"/>
      <rect x="-9" y="-70" width="18" height="7" rx="3" fill="#a83c26"/>
      <path d="M0 -4 V4" stroke="#9aa3aa" stroke-width="4" stroke-linecap="round"/>
    </g>
    <g>
      <path d="M${x + 60} ${seat - 24} v-52 q0 -26 34 -26 q34 0 34 26 v52 z" fill="#3f9a82"/>
      <path d="M${x + 76} ${seat - 102} q18 -22 36 0" stroke="#2c6b58" stroke-width="6" fill="none"/>
      <rect x="${x + 70}" y="${seat - 64}" width="48" height="34" rx="8" fill="#368b74" stroke="#2c6b58" stroke-width="2"/>
      <rect x="${x + 86}" y="${seat - 60}" width="16" height="5" rx="2" fill="#e8b04b"/>
    </g>
  </g>`;
}

function campusMap(x, y, w, h) {
  return `<g>
    <rect x="${x + 6}" y="${y + 8}" width="${w}" height="${h}" rx="6" fill="#3b2214" opacity=".16" filter="url(#poSoft)"/>
    <rect x="${x}" y="${y}" width="${w}" height="${h}" rx="6" fill="#8f5f3e"/>
    <rect x="${x + 8}" y="${y + 8}" width="${w - 16}" height="${h - 16}" rx="3" fill="#f6efdc"/>
    <rect x="${x + 8}" y="${y + 8}" width="${w - 16}" height="26" fill="#34497a"/>
    <text x="${x + w / 2}" y="${y + 26}" font-family="Nunito, sans-serif" font-size="13" font-weight="900" fill="#fff3dc" text-anchor="middle" letter-spacing="1">CAMPUS MAP</text>
    <ellipse cx="${x + 54}" cy="${y + 80}" rx="30" ry="20" fill="#a9d8ee"/>
    <rect x="${x + 90}" y="${y + 50}" width="44" height="50" rx="6" fill="#bfe0a8"/>
    <path d="M${x + 8} ${y + 116} H${x + w - 8} M${x + 74} ${y + 34} V${y + h - 8}" stroke="#fffdf6" stroke-width="8"/>
    <rect x="${x + 22}" y="${y + 128}" width="38" height="30" rx="3" fill="#e9b58a"/>
    <rect x="${x + 92}" y="${y + 128}" width="46" height="22" rx="3" fill="#d9c3a0"/>
    <rect x="${x + 92}" y="${y + 154}" width="30" height="20" rx="3" fill="#e9b58a"/>
    <path d="M${x + 112} ${y + 136} c-10 0 -12 -14 0 -20 c12 6 10 20 0 20 z" fill="#d4553a"/>
    <circle cx="${x + 112}" cy="${y + 124}" r="3.5" fill="#fff"/>
  </g>`;
}

function paper(x, y, w, h, rot, fill, pin) {
  return `<g transform="rotate(${rot} ${x + w / 2} ${y + h / 2})">
    <rect x="${x + 3}" y="${y + 5}" width="${w}" height="${h}" fill="#3b2214" opacity=".18"/>
    <rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill}"/>
    ${pin ? `<circle cx="${x + w / 2}" cy="${y + 10}" r="6" fill="${pin}"/><circle cx="${x + w / 2 - 2}" cy="${y + 8}" r="2" fill="#fff" opacity=".7"/>` : ''}
  </g>`;
}

function bulletinBoard(x, y, w, h) {
  const t = (tx, ty, s, size, c, anchor = 'middle', extra = '') => `<text x="${tx}" y="${ty}" font-family="Nunito, sans-serif" font-size="${size}" font-weight="900" fill="${c}" text-anchor="${anchor}" ${extra}>${s}</text>`;
  const lines = (lx, ly, n, lw, gap = 11) => Array.from({ length: n }, (_, i) => `<rect x="${lx}" y="${ly + i * gap}" width="${lw - (i % 3) * 10}" height="3" rx="1.5" fill="#c9bfae"/>`).join('');
  // LOST & FOUND
  const lf = { x: x + 22, y: y + 22, w: 140, h: 146 };
  const lostFound = `<g transform="rotate(-3 ${lf.x + 70} ${lf.y + 73})">
    <rect x="${lf.x + 3}" y="${lf.y + 5}" width="${lf.w}" height="${lf.h}" fill="#3b2214" opacity=".18"/>
    <rect x="${lf.x}" y="${lf.y}" width="${lf.w}" height="${lf.h}" fill="#fff3c8"/>
    <rect x="${lf.x}" y="${lf.y}" width="${lf.w}" height="30" fill="#e8b04b"/>
    ${t(lf.x + 70, lf.y + 21, 'LOST &amp; FOUND', 15, '#3b2a20')}
    <!-- key -->
    <circle cx="${lf.x + 30}" cy="${lf.y + 56}" r="10" fill="none" stroke="#c9862a" stroke-width="4"/>
    <path d="M${lf.x + 40} ${lf.y + 56} h26 m-8 0 v8 m-8 -8 v6" stroke="#c9862a" stroke-width="4" fill="none" stroke-linecap="round"/>
    <!-- wallet -->
    <rect x="${lf.x + 80}" y="${lf.y + 44}" width="44" height="28" rx="5" fill="#9e6240"/>
    <rect x="${lf.x + 104}" y="${lf.y + 52}" width="22" height="12" rx="4" fill="#7a4e32"/>
    <circle cx="${lf.x + 112}" cy="${lf.y + 58}" r="2.5" fill="#e8b04b"/>
    <!-- phone -->
    <rect x="${lf.x + 22}" y="${lf.y + 82}" width="22" height="38" rx="5" fill="#34497a"/>
    <rect x="${lf.x + 25}" y="${lf.y + 87}" width="16" height="26" rx="2" fill="#a9d8ee"/>
    <!-- umbrella -->
    <path d="M${lf.x + 64} ${lf.y + 104} q22 -30 44 0 z" fill="#d4553a"/>
    <path d="M${lf.x + 86} ${lf.y + 104} v18 q0 6 -6 6" stroke="#3b2a20" stroke-width="3" fill="none" stroke-linecap="round"/>
    ${t(lf.x + 70, lf.y + 140, 'ASK AT THE DESK', 9, '#7a5214')}
    <circle cx="${lf.x + 70}" cy="${lf.y + 8}" r="6" fill="#d4553a"/><circle cx="${lf.x + 68}" cy="${lf.y + 6}" r="2" fill="#fff" opacity=".7"/>
  </g>`;
  // REPORT FORM
  const rf = { x: x + 178, y: y + 18, w: 128, h: 170 };
  let form = '';
  ['NAME', 'DATE', 'ITEM', 'PLACE'].forEach((lbl, i) => {
    const ly = rf.y + 52 + i * 22;
    form += t(rf.x + 12, ly, lbl, 9, '#6d5545', 'start') + `<rect x="${rf.x + 52}" y="${ly + 1}" width="${rf.w - 64}" height="2" fill="#c9bfae"/>`;
  });
  [0, 1].forEach((i) => {
    const ly = rf.y + 142 + i * 14;
    form += `<rect x="${rf.x + 12}" y="${ly - 8}" width="9" height="9" rx="1.5" fill="none" stroke="#6d7684" stroke-width="1.5"/><rect x="${rf.x + 26}" y="${ly - 5}" width="${60 - i * 14}" height="3" rx="1.5" fill="#c9bfae"/>`;
  });
  const reportForm = `<g transform="rotate(2 ${rf.x + 64} ${rf.y + 85})">
    <rect x="${rf.x + 3}" y="${rf.y + 5}" width="${rf.w}" height="${rf.h}" fill="#3b2214" opacity=".18"/>
    <rect x="${rf.x}" y="${rf.y}" width="${rf.w}" height="${rf.h}" fill="#fffdf6"/>
    <rect x="${rf.x}" y="${rf.y}" width="${rf.w}" height="28" fill="#34497a"/>
    ${t(rf.x + 64, rf.y + 19, 'REPORT FORM', 14, '#fff3dc')}
    ${form}
    <circle cx="${rf.x + 64}" cy="${rf.y + 8}" r="6" fill="#5aa6d6"/><circle cx="${rf.x + 62}" cy="${rf.y + 6}" r="2" fill="#fff" opacity=".7"/>
  </g>`;
  // SAFETY TIPS + LOST CAT + sticky notes
  const tips = `<g transform="rotate(2 ${x + 90} ${y + 230})">
    <rect x="${x + 30}" y="${y + 186}" width="122" height="96" fill="#3b2214" opacity=".18"/>
    <rect x="${x + 27}" y="${y + 181}" width="122" height="96" fill="#e7f3ea"/>
    ${t(x + 88, y + 202, 'SAFETY TIPS', 13, '#2c5c39')}
    ${[0, 1, 2, 3].map((i) => `<circle cx="${x + 40}" cy="${y + 218 + i * 14}" r="3" fill="#3f9a5a"/>`).join('')}
    ${lines(x + 48, y + 216, 4, 88, 14)}
    <circle cx="${x + 88}" cy="${y + 188}" r="6" fill="#3f9a5a"/><circle cx="${x + 86}" cy="${y + 186}" r="2" fill="#fff" opacity=".7"/>
  </g>`;
  const cat = `<g transform="rotate(-4 ${x + 230} ${y + 240})">
    <rect x="${x + 172}" y="${y + 204}" width="104" height="80" fill="#3b2214" opacity=".18"/>
    <rect x="${x + 169}" y="${y + 199}" width="104" height="80" fill="#fffdf6"/>
    ${t(x + 221, y + 216, 'LOST CAT', 12, '#a83c26')}
    <ellipse cx="${x + 221}" cy="${y + 252}" rx="22" ry="18" fill="#f2a65a"/>
    <path d="M${x + 203} ${y + 242} l4 -16 l10 10 z M${x + 239} ${y + 242} l-4 -16 l-10 10 z" fill="#f2a65a"/>
    <circle cx="${x + 213}" cy="${y + 250}" r="2.5" fill="#3b2a20"/><circle cx="${x + 229}" cy="${y + 250}" r="2.5" fill="#3b2a20"/>
    <path d="M${x + 217} ${y + 258} q4 4 8 0" stroke="#3b2a20" stroke-width="2" fill="none" stroke-linecap="round"/>
    <circle cx="${x + 221}" cy="${y + 205}" r="6" fill="#e8b04b"/>
  </g>`;
  return `<g>
    <rect x="${x + 6}" y="${y + 8}" width="${w}" height="${h}" rx="8" fill="#3b2214" opacity=".18" filter="url(#poSoft)"/>
    <rect x="${x}" y="${y}" width="${w}" height="${h}" rx="8" fill="url(#poWood)"/>
    <rect x="${x + 12}" y="${y + 12}" width="${w - 24}" height="${h - 24}" rx="3" fill="url(#poCork)"/>
    ${Array.from({ length: 40 }, (_, i) => `<circle cx="${x + 20 + ((i * 53) % (w - 40))}" cy="${y + 20 + ((i * 37) % (h - 40))}" r="1.6" fill="#a8763e" opacity=".5"/>`).join('')}
    ${lostFound}
    ${reportForm}
    ${tips}
    ${cat}
    ${paper(x + w - 46, y + h - 70, 34, 34, 8, '#f8c8d8')}
    ${paper(x + 154, y + h - 46, 30, 26, -6, '#bfe0f0')}
  </g>`;
}

function filingCabinet(x, by, w, h, drawers) {
  const top = by - h, dh = (h - 16) / drawers;
  let s = `<rect x="${x + 6}" y="${top + 8}" width="${w}" height="${h}" rx="6" fill="#3b2214" opacity=".16" filter="url(#poSoft)"/>
    <rect x="${x}" y="${top}" width="${w}" height="${h}" rx="6" fill="url(#poMetal)"/>
    <rect x="${x}" y="${top}" width="${w}" height="6" rx="3" fill="#fff" opacity=".3"/>`;
  for (let i = 0; i < drawers; i++) {
    const dy = top + 8 + i * dh;
    s += `<rect x="${x + 8}" y="${f(dy)}" width="${w - 16}" height="${f(dh - 8)}" rx="4" fill="#d6cdb8" stroke="#a89d86" stroke-width="2"/>
      <rect x="${x + w / 2 - 18}" y="${f(dy + 12)}" width="36" height="16" rx="2" fill="#fffdf6" stroke="#a89d86" stroke-width="1.5"/>
      <rect x="${x + w / 2 - 12}" y="${f(dy + 18)}" width="24" height="3" rx="1.5" fill="#c9bfae"/>
      <rect x="${x + w / 2 - 22}" y="${f(dy + 36)}" width="44" height="9" rx="4.5" fill="#8a8070"/>`;
  }
  return s;
}

function policeBackground() {
  const rng = rngFrom(27);
  let floor = '';
  for (let y = 660; y < 900; y += 52) floor += `<line x1="0" y1="${y}" x2="1600" y2="${y}" stroke="#8f6a48" stroke-width="1.5" opacity=".3"/>`;
  for (let i = -10; i <= 26; i++) {
    const xb = i * 130;
    floor += `<line x1="${f(800 + (xb - 800) * 0.36)}" y1="620" x2="${xb}" y2="900" stroke="#8f6a48" stroke-width="1.5" opacity=".28"/>`;
  }
  // light through the blinds
  let stripes = '';
  for (let i = 0; i < 7; i++) {
    const y0 = 650 + i * 30;
    stripes += `<polygon points="${330 + i * 6},${y0} ${560 + i * 14},${y0} ${600 + i * 14},${y0 + 14} ${360 + i * 6},${y0 + 14}" fill="#fff4d0" opacity=".16"/>`;
  }
  let dust = '';
  for (let i = 0; i < 12; i++) {
    dust += `<circle cx="${f(between(rng, 100, 700))}" cy="${f(between(rng, 150, 560))}" r="${f(between(rng, 2, 4.5))}" fill="#fff6dc" opacity="${f(between(rng, 0.2, 0.45) * 100) / 100}"/>`;
  }
  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs>
    <linearGradient id="poWall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f6e6cb"/><stop offset="1" stop-color="#ebd5b2"/></linearGradient>
    <linearGradient id="poWains" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3e5480"/><stop offset="1" stop-color="#2e4266"/></linearGradient>
    <linearGradient id="poFloor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d4b48a"/><stop offset="1" stop-color="#b38a60"/></linearGradient>
    <linearGradient id="poCeil" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#cfa77e"/><stop offset="1" stop-color="#e6c8a2"/></linearGradient>
    <linearGradient id="poWood" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#9b6a40"/><stop offset=".5" stop-color="#b37d4e"/><stop offset="1" stop-color="#8f5f3e"/></linearGradient>
    <linearGradient id="poCork" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d8aa70"/><stop offset="1" stop-color="#c4945a"/></linearGradient>
    <linearGradient id="poSky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#a9d8ee"/><stop offset=".7" stop-color="#dff1ec"/><stop offset="1" stop-color="#f4f2dc"/></linearGradient>
    <linearGradient id="poCushion" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3e5480"/><stop offset="1" stop-color="#2a3c60"/></linearGradient>
    <linearGradient id="poMetal" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#c4baa4"/><stop offset=".5" stop-color="#ddd3be"/><stop offset="1" stop-color="#b8ae98"/></linearGradient>
    <linearGradient id="poSign" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3e5480"/><stop offset="1" stop-color="#26385a"/></linearGradient>
    <linearGradient id="poBeam" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff8e0" stop-opacity=".5"/><stop offset="1" stop-color="#fff8e0" stop-opacity="0"/></linearGradient>
    <radialGradient id="poGlow"><stop offset="0" stop-color="#fff3c8" stop-opacity=".8"/><stop offset=".5" stop-color="#ffe7b0" stop-opacity=".22"/><stop offset="1" stop-color="#ffe7b0" stop-opacity="0"/></radialGradient>
    <radialGradient id="poWarm" cx=".45" cy=".3" r=".8"><stop offset="0" stop-color="#fff4d8" stop-opacity=".42"/><stop offset=".6" stop-color="#ffd9a0" stop-opacity=".06"/><stop offset="1" stop-color="#3b2a40" stop-opacity=".24"/></radialGradient>
    <filter id="poSoft" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="6"/></filter>
  </defs>
  <rect width="1600" height="900" fill="url(#poWall)"/>
  <rect y="476" width="1600" height="144" fill="url(#poWains)"/>
  ${Array.from({ length: 14 }, (_, i) => `<rect x="${i * 120 + 14}" y="492" width="92" height="110" rx="4" fill="none" stroke="#5a70a0" stroke-width="2" opacity=".55"/>`).join('')}
  <rect y="468" width="1600" height="12" fill="url(#poWood)"/>
  <rect y="620" width="1600" height="280" fill="url(#poFloor)"/>
  ${floor}
  ${stripes}
  <rect y="612" width="1600" height="12" fill="#26385a"/>
  <rect width="1600" height="30" fill="url(#poCeil)"/>
  <rect y="30" width="1600" height="5" fill="#b98a5e"/>

  ${blindsWindow(60, 130, 290, 260)}
  <polygon points="60,130 350,130 700,620 200,620" fill="url(#poBeam)" opacity=".35"/>
  ${waitingBench(40, 640, 380)}
  ${wallClock(492, 120, 30)}
  ${campusMap(418, 190, 150, 200)}
  ${bulletinBoard(978, 112, 330, 320)}
  ${filingCabinet(1338, 640, 110, 280, 3)}
  ${filingCabinet(1456, 640, 110, 280, 3)}
  <!-- on top of the cabinets: folders, mug, plant -->
  <g>
    ${['#d4553a', '#e8b04b', '#3f9a82', '#5aa6d6'].map((c, i) => `<rect x="${1352 + i * 4}" y="${352 - i * 9}" width="78" height="9" rx="2" fill="${c}"/>`).join('')}
    <path d="M1478 318 q-6 -12 2 -22 q6 -10 0 -20" stroke="#fff" stroke-width="3" fill="none" stroke-linecap="round" opacity=".6" class="fx-float"/>
    <path d="M1490 318 q-6 -12 2 -22" stroke="#fff" stroke-width="2.5" fill="none" stroke-linecap="round" opacity=".45" class="fx-float"/>
    <path d="M1500 330 h6 q12 0 12 11 q0 11 -12 11 h-4" stroke="#34497a" stroke-width="5" fill="none"/>
    <rect x="1466" y="320" width="38" height="40" rx="6" fill="#34497a"/>
    <ellipse cx="1485" cy="321" rx="19" ry="4.5" fill="#5a3520"/>
    <rect x="1472" y="330" width="26" height="4" rx="2" fill="#e8b04b"/>
    <path d="M1530 360 l4 -30 h26 l4 30 z" fill="#e07a5f"/>
    <path d="M1547 330 q-18 -26 -6 -50 M1547 330 q6 -30 24 -38 M1547 330 q-2 -26 2 -56" stroke="#3f7d4f" stroke-width="4" fill="none" stroke-linecap="round"/>
    <ellipse cx="1536" cy="286" rx="9" ry="5" fill="#5ea36b" transform="rotate(-40 1536 286)"/>
    <ellipse cx="1570" cy="294" rx="9" ry="5" fill="#5ea36b" transform="rotate(20 1570 294)"/>
  </g>
  <!-- office sign -->
  <g>
    <line x1="620" y1="0" x2="620" y2="44" stroke="#6b5444" stroke-width="2.5"/>
    <line x1="980" y1="0" x2="980" y2="44" stroke="#6b5444" stroke-width="2.5"/>
    <rect x="556" y="48" width="500" height="56" rx="12" fill="#1e2a40" opacity=".25"/>
    <rect x="550" y="42" width="500" height="56" rx="12" fill="url(#poSign)" stroke="#1c2942" stroke-width="3"/>
    <rect x="560" y="50" width="480" height="40" rx="8" fill="none" stroke="#e8b04b" stroke-width="2" stroke-dasharray="2 6" stroke-linecap="round"/>
    ${starBadge(584, 70, 15)}${starBadge(1016, 70, 15)}
    <text x="800" y="80" font-family="Nunito, sans-serif" font-size="23" font-weight="900" fill="#fff3dc" text-anchor="middle" letter-spacing="1.5">CAMPUS SAFETY OFFICE</text>
  </g>
  <ellipse cx="300" cy="80" rx="200" ry="110" fill="url(#poGlow)"/>
  <ellipse cx="1300" cy="80" rx="200" ry="110" fill="url(#poGlow)"/>
  ${[300, 1300].map((x) => `<rect x="${x - 70}" y="30" width="140" height="12" rx="5" fill="#fffbe8" opacity=".95"/>`).join('')}
  ${dust}
  <rect width="1600" height="900" fill="url(#poWarm)"/>
</svg>`;
}

function policeCounter() {
  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs>
    <linearGradient id="pcTop" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e2b07e"/><stop offset="1" stop-color="#b9824f"/></linearGradient>
    <linearGradient id="pcFront" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3e5480"/><stop offset="1" stop-color="#26385a"/></linearGradient>
    <linearGradient id="pcCup" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#9e6240"/><stop offset=".45" stop-color="#c48a55"/><stop offset="1" stop-color="#8f5f3e"/></linearGradient>
    <linearGradient id="pcBell" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#c9962a"/><stop offset=".35" stop-color="#f6d27f"/><stop offset="1" stop-color="#b07a1e"/></linearGradient>
    <filter id="pcShadow" x="-10%" y="-30%" width="120%" height="160%"><feDropShadow dx="0" dy="-6" stdDeviation="10" flood-color="#1e2a40" flood-opacity=".35"/></filter>
  </defs>
  <g filter="url(#pcShadow)">
    <polygon points="380,604 1270,604 1306,640 344,640" fill="url(#pcTop)"/>
    <rect x="344" y="640" width="962" height="260" fill="url(#pcFront)"/>
  </g>
  <rect x="380" y="604" width="890" height="4" fill="#f4cfa0"/>
  <rect x="344" y="640" width="962" height="10" fill="#1c2942" opacity=".6"/>
  ${[440, 560, 680, 970, 1090, 1210].map((x) => `<rect x="${x}" y="664" width="90" height="212" rx="6" fill="none" stroke="#5a70a0" stroke-width="2.5" opacity=".6"/>`).join('')}
  <circle cx="825" cy="770" r="60" fill="#fffaf0" opacity=".94"/>
  <circle cx="825" cy="770" r="51" fill="none" stroke="#34497a" stroke-width="4"/>
  ${starBadge(825, 772, 36)}
  <!-- report form on a clipboard -->
  <g transform="rotate(-7 506 560)">
    <rect x="454" y="508" width="104" height="104" rx="8" fill="#b98455"/>
    <rect x="462" y="520" width="88" height="86" rx="2" fill="#fffdf6"/>
    <rect x="488" y="500" width="36" height="16" rx="4" fill="#9aa3aa"/>
    <rect x="496" y="496" width="20" height="8" rx="3" fill="#7d868d"/>
    <rect x="462" y="520" width="88" height="16" fill="#34497a"/>
    <text x="506" y="532" font-family="Nunito, sans-serif" font-size="10" font-weight="900" fill="#fff3dc" text-anchor="middle" letter-spacing=".5">REPORT FORM</text>
    ${[548, 562, 576, 590].map((y, i) => `<rect x="470" y="${y}" width="22" height="3" rx="1.5" fill="#9aa3aa"/><rect x="496" y="${y + 1}" width="${46 - i * 4}" height="2" fill="#c9bfae"/>`).join('')}
  </g>
  <!-- pen on a chain -->
  <path d="M572 600 q20 10 40 2" stroke="#9aa3aa" stroke-width="2" fill="none" stroke-dasharray="3 2"/>
  <rect x="604" y="592" width="54" height="7" rx="3" fill="#34497a" transform="rotate(-6 630 596)"/>
  <!-- pen cup -->
  <g>
    <rect x="1000" y="520" width="6" height="46" rx="3" fill="#d4553a" transform="rotate(-12 1003 566)"/>
    <rect x="1012" y="512" width="6" height="52" rx="3" fill="#34497a"/>
    <rect x="1024" y="522" width="6" height="44" rx="3" fill="#e8b04b" transform="rotate(10 1027 566)"/>
    <rect x="1030" y="528" width="8" height="40" rx="2" fill="#3f9a82" transform="rotate(18 1034 568)"/>
    <rect x="994" y="552" width="48" height="54" rx="6" fill="url(#pcCup)"/>
    <rect x="994" y="552" width="48" height="7" rx="3" fill="#e2b07e"/>
  </g>
  <!-- service bell -->
  <g>
    <rect x="1094" y="594" width="92" height="12" rx="4" fill="#5a3520"/>
    <rect x="1098" y="590" width="84" height="8" rx="3" fill="#7a4e32"/>
    <path d="M1104 590 Q1104 542 1140 542 Q1176 542 1176 590 Z" fill="url(#pcBell)"/>
    <path d="M1116 576 q2 -22 22 -26" stroke="#fff6d6" stroke-width="4" fill="none" stroke-linecap="round" opacity=".7"/>
    <rect x="1136" y="530" width="8" height="14" rx="2" fill="#b07a1e"/>
    <ellipse cx="1140" cy="529" rx="12" ry="5" fill="#e8b04b"/>
  </g>
  <!-- small sign -->
  <g>
    <polygon points="1206,604 1214,560 1268,560 1276,604" fill="#fffaf0" stroke="#c9b48e" stroke-width="2"/>
    <text x="1241" y="580" font-family="Nunito, sans-serif" font-size="9.5" font-weight="900" fill="#34497a" text-anchor="middle">PLEASE</text>
    <text x="1241" y="594" font-family="Nunito, sans-serif" font-size="9.5" font-weight="900" fill="#34497a" text-anchor="middle">RING</text>
  </g>
</svg>`;
}

// =====================================================================
// Shared helpers for the newer NPCs (Dr. Patel, Officer Reyes)
// Same rig as Maya / Professor Grant: translate(770 0), head ~y120–380,
// .maya-eyes (blink), .maya-mouth > .m-closed / .m-open (lip-sync), .maya-fx.
// =====================================================================
function gEye(cx, cy, P, o = {}) {
  const { dx = 0, dy = 0, ry = P.eyeRy, irisR = 1, lid = 0, id } = o;
  const rx = P.eyeRx;
  const irx = f(rx * 0.7 * irisR), iry = f(ry * 0.8 * irisR);
  const outer = cx < 0 ? -1 : 1;
  return `<g>
    <clipPath id="${id}"><ellipse cx="${cx}" cy="${cy}" rx="${rx}" ry="${ry}"/></clipPath>
    <ellipse cx="${cx}" cy="${cy}" rx="${rx}" ry="${ry}" fill="#fffdfb"/>
    <g clip-path="url(#${id})">
      <ellipse cx="${cx + dx}" cy="${f(cy + ry * 0.14 + dy)}" rx="${irx}" ry="${iry}" fill="url(#${P.k}Iris)"/>
      <ellipse cx="${cx + dx}" cy="${f(cy + ry * 0.2 + dy)}" rx="${f(rx * 0.29 * irisR)}" ry="${f(ry * 0.36 * irisR)}" fill="#1e0f07"/>
      <circle cx="${f(cx + dx - rx * 0.22)}" cy="${f(cy - ry * 0.24 + dy)}" r="${f(rx * 0.24)}" fill="#fff"/>
      <circle cx="${f(cx + dx + rx * 0.28)}" cy="${f(cy + ry * 0.44 + dy)}" r="${f(rx * 0.11)}" fill="#fff" opacity=".9"/>
      <rect x="${cx - rx - 1}" y="${cy - ry - 2}" width="${rx * 2 + 2}" height="${7 + lid}" fill="${P.skin}"/>
      <ellipse cx="${cx}" cy="${cy - ry + 2}" rx="${rx}" ry="5" fill="#000" opacity=".08"/>
    </g>
    <path d="M${cx - rx - 3} ${cy - ry + 8 + lid} Q${cx} ${cy - ry - 5 + lid} ${cx + rx + 3} ${cy - ry + 7 + lid}" stroke="${P.line}" stroke-width="${P.lidW}" fill="none" stroke-linecap="round"/>
    ${P.lash ? `<path d="M${cx + outer * (rx + 2)} ${cy - ry + 8 + lid} l${outer * 6} -4" stroke="${P.line}" stroke-width="3" stroke-linecap="round"/>` : ''}
    <path d="M${f(cx - rx * 0.6)} ${cy + ry - 1} Q${cx} ${cy + ry + 2} ${f(cx + rx * 0.6)} ${cy + ry - 1}" stroke="${P.line}" stroke-width="1.6" fill="none" opacity=".45"/>
  </g>`;
}

function gEyeHappy(cx, cy, P) {
  const rx = P.eyeRx, outer = cx < 0 ? -1 : 1;
  return `<path d="M${cx - rx} ${cy + 5} Q${cx} ${cy - 13} ${cx + rx} ${cy + 5}" stroke="${P.line}" stroke-width="${P.lidW + 0.4}" fill="none" stroke-linecap="round"/>
    ${P.lash ? `<path d="M${cx + outer * (rx - 1)} ${cy + 4} l${outer * 5} -2" stroke="${P.line}" stroke-width="3" stroke-linecap="round"/>` : ''}`;
}

/** Emotion faces for the generic rig. Mouth shapes use Maya's coordinates, shifted to P.mouthY. */
function gFace(emotion, P) {
  const { L, R, EY } = P;
  const eye = (cx, o) => gEye(cx, EY, P, { ...o, id: `${P.k}Eye${cx < 0 ? 'L' : 'R'}-${emotion}` });
  const eo = (o = {}, o2) => eye(L, o) + eye(R, o2 || o);
  const brow = (d) => `<path d="${d}" stroke="${P.brow}" stroke-width="${P.browW}" fill="none" stroke-linecap="round"/>`;
  const bw = P.browHalf || 16;
  const M = P.mouth, T = P.tongue;
  let eyes = '', brows = '', mClosed = '', mOpen = '', blush = P.blush, fx = '', blink = true;
  switch (emotion) {
    case 'happy':
      eyes = gEyeHappy(L, EY, P) + gEyeHappy(R, EY, P); blink = false;
      brows = brow(`M${L - bw} ${EY - 36} Q${L} ${EY - 44} ${L + bw - 1} ${EY - 37}`) + brow(`M${R - bw + 1} ${EY - 37} Q${R} ${EY - 44} ${R + bw} ${EY - 36}`);
      mClosed = `<path d="M-17 311 Q0 329 17 311" stroke="${M}" stroke-width="3.2" fill="none" stroke-linecap="round"/>`;
      mOpen = `<path d="M-17 310 Q0 338 17 310 Z" fill="${M}"/><ellipse cx="0" cy="326" rx="8" ry="4" fill="${T}"/><path d="M-14 311 h28" stroke="#fff" stroke-width="2.5" opacity=".9"/>`;
      blush = P.blush + 0.22;
      fx = sparkle(-120, 172, 12) + sparkle(124, 202, 9) + sparkle(108, 148, 6);
      break;
    case 'thinking':
      eyes = eo({ dx: 4, dy: -6, lid: 3 });
      brows = brow(`M${L - bw} ${EY - 31} Q${L} ${EY - 36} ${L + bw - 1} ${EY - 31}`) + brow(`M${R - bw + 1} ${EY - 39} Q${R} ${EY - 46} ${R + bw} ${EY - 39}`);
      mClosed = `<path d="M-8 321 Q2 317 11 320" stroke="${M}" stroke-width="3" fill="none" stroke-linecap="round"/>`;
      mOpen = `<ellipse cx="2" cy="320" rx="6" ry="5" fill="${M}"/>`;
      fx = `<g class="fx-dots"><circle cx="104" cy="196" r="6" fill="#fffaf0" stroke="#c9a37c" stroke-width="2"/><circle cx="124" cy="172" r="9" fill="#fffaf0" stroke="#c9a37c" stroke-width="2"/><circle cx="150" cy="142" r="13" fill="#fffaf0" stroke="#c9a37c" stroke-width="2"/></g>`;
      break;
    case 'sorry':
      eyes = eo({ dy: 3, lid: 5, ry: P.eyeRy - 2 });
      brows = brow(`M${L - bw} ${EY - 27} Q${L} ${EY - 32} ${L + bw - 1} ${EY - 41}`) + brow(`M${R - bw + 1} ${EY - 41} Q${R} ${EY - 32} ${R + bw} ${EY - 27}`);
      mClosed = `<path d="M-12 321 Q-6 316 0 320 Q6 324 12 318" stroke="${M}" stroke-width="3" fill="none" stroke-linecap="round"/>`;
      mOpen = `<path d="M-11 317 Q0 313 11 317 Q8 329 0 329 Q-8 329 -11 317 Z" fill="${M}"/>`;
      fx = `<g class="fx-drip"><path d="M98 200 q-12 20 0 26 q12 -6 0 -26 z" fill="#9fd4f5" stroke="#5aa6d6" stroke-width="2"/><circle cx="95" cy="217" r="2.5" fill="#fff"/></g>`;
      break;
    case 'confused':
      eyes = eo({ dx: -3 }, { dx: -3, ry: P.eyeRy - 2, lid: 3 });
      brows = brow(`M${L - bw} ${EY - 41} Q${L} ${EY - 49} ${L + bw - 1} ${EY - 41}`) + brow(`M${R - bw + 1} ${EY - 30} Q${R} ${EY - 33} ${R + bw} ${EY - 35}`);
      mClosed = `<path d="M-10 322 Q0 315 10 321" stroke="${M}" stroke-width="3" fill="none" stroke-linecap="round"/>`;
      mOpen = `<ellipse cx="0" cy="321" rx="6" ry="6" fill="${M}"/>`;
      fx = `<g class="fx-float"><text x="114" y="176" font-family="Nunito, sans-serif" font-size="60" font-weight="900" fill="#e07a3c" stroke="#fffaf0" stroke-width="5" paint-order="stroke" transform="rotate(12 127 160)">?</text></g>`;
      break;
    case 'surprised':
      eyes = eo({ ry: P.eyeRy + 3, irisR: 0.72 });
      brows = brow(`M${L - bw} ${EY - 44} Q${L} ${EY - 54} ${L + bw - 1} ${EY - 45}`) + brow(`M${R - bw + 1} ${EY - 45} Q${R} ${EY - 54} ${R + bw} ${EY - 44}`);
      mClosed = `<ellipse cx="0" cy="322" rx="6" ry="7" fill="${M}"/>`;
      mOpen = `<ellipse cx="0" cy="323" rx="9" ry="12" fill="${M}"/><ellipse cx="0" cy="330" rx="5" ry="3" fill="${T}"/>`;
      fx = `<g class="fx-pop" stroke="#e07a3c" stroke-width="5" stroke-linecap="round"><path d="M102 170 l18 -16"/><path d="M114 196 l24 -4"/><path d="M92 150 l6 -22"/><path d="M-102 170 l-18 -16"/><path d="M-92 150 l-6 -22"/></g>`;
      break;
    default:
      eyes = eo({});
      brows = brow(`M${L - bw} ${EY - 33} Q${L} ${EY - 40} ${L + bw - 1} ${EY - 34}`) + brow(`M${R - bw + 1} ${EY - 34} Q${R} ${EY - 40} ${R + bw} ${EY - 33}`);
      mClosed = `<path d="M-11 316 Q0 324 11 316" stroke="${M}" stroke-width="3" fill="none" stroke-linecap="round"/>`;
      mOpen = `<path d="M-11 314 Q0 332 11 314 Q0 318 -11 314 Z" fill="${M}"/><ellipse cx="0" cy="324" rx="5" ry="2.5" fill="${T}"/>`;
  }
  const cy = P.cheekY, cx = P.cheekX;
  const cheeks = `<ellipse cx="${-cx}" cy="${cy}" rx="14" ry="6.5" fill="${P.blushColor}" opacity="${f(blush)}"/>
    <ellipse cx="${cx}" cy="${cy}" rx="14" ry="6.5" fill="${P.blushColor}" opacity="${f(blush)}"/>
    ${emotion === 'happy' ? `<path d="M${-cx - 8} ${cy - 1} l4 -5 M${-cx} ${cy} l4 -5 M${-cx + 8} ${cy + 1} l4 -5 M${cx - 8} ${cy + 1} l4 -5 M${cx} ${cy} l4 -5 M${cx + 8} ${cy - 1} l4 -5" stroke="${P.blushLine}" stroke-width="1.6" stroke-linecap="round" opacity=".6"/>` : ''}`;
  const dy = P.mouthY - 316;
  return {
    eyes: `<g class="maya-eyes${blink ? ' blink' : ''}">${eyes}</g>`,
    brows, cheeks, fx,
    mouth: `<g transform="translate(0 ${dy})"><g class="m-closed">${mClosed}</g><g class="m-open">${mOpen}</g></g>`,
  };
}

/** Forearm rising to the chin (thinking pose), parametrised sleeve / cuff / skin. */
function gThinkingArm(o) {
  return `<g class="arm-think">
    <path d="M-176 640 C-158 560 -116 476 -66 386 L-28 402 C-72 484 -100 564 -112 640 Z" fill="${o.sleeve}" stroke="${o.stroke}" stroke-width="2.5" stroke-linejoin="round"/>
    <path d="M-150 606 C-130 536 -102 480 -72 424" stroke="${o.crease}" stroke-width="3.5" fill="none" stroke-linecap="round" opacity=".75"/>
    <path d="M-70 382 L-26 400 L-32 416 L-76 398 Z" fill="${o.cuff}" stroke="${o.cuffStroke}" stroke-width="2"/>
    <path d="M-66 372 C-72 352 -56 342 -38 348 C-22 352 -16 364 -20 378 C-24 392 -42 400 -56 396 C-66 392 -68 382 -66 372 Z" fill="${o.skin}" stroke="${o.skinSh}" stroke-width="2"/>
    <path d="M-42 352 q10 -2 16 6 M-46 364 q12 -2 20 6" stroke="${o.skinSh}" stroke-width="2" fill="none" stroke-linecap="round"/>
  </g>`;
}

function mountNpc(svg, target) {
  const el = target || (typeof document !== 'undefined' ? document.getElementById('maya') : null);
  if (el) el.innerHTML = svg;
  return svg;
}

// =====================================================================
// Dr. Priya Patel — campus health clinic
// =====================================================================
const D_SKIN = '#d9a07a', D_SKIN_SH = '#bd8160', D_LINE = '#2e170c';
const DR = {
  k: 'dr', L: -34, R: 34, EY: 266, eyeRx: 16, eyeRy: 18, lidW: 4.6, lash: true,
  skin: D_SKIN, line: D_LINE, brow: '#24150e', browW: 4.8, browHalf: 16,
  mouth: '#9a3b38', tongue: '#e8857f', mouthY: 318, cheekX: 52, cheekY: 302,
  blush: 0.32, blushColor: '#e8705e', blushLine: '#c85a4a',
};

export function renderDoctor(emotion = 'neutral', target) {
  if (!EMOTIONS.includes(emotion)) emotion = 'neutral';
  const fc = gFace(emotion, DR);
  const svg = `<svg ${VB} class="scene-svg maya-svg doc-svg" data-emotion="${emotion}" aria-label="Dr. Patel (${emotion})" role="img">
  <defs>
    <linearGradient id="drHairG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4a2e22"/><stop offset=".55" stop-color="#2c1a12"/><stop offset="1" stop-color="#1a0f0a"/></linearGradient>
    <linearGradient id="drCoatG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#e3e9ea"/><stop offset=".3" stop-color="#fdfefd"/><stop offset=".75" stop-color="#f7faf9"/><stop offset="1" stop-color="#dbe3e4"/></linearGradient>
    <linearGradient id="drTealG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#36a59b"/><stop offset="1" stop-color="#22786f"/></linearGradient>
    <linearGradient id="drSleeveG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#dfe6e7"/><stop offset=".6" stop-color="#fbfdfc"/><stop offset="1" stop-color="#ffffff"/></linearGradient>
    <linearGradient id="drIris" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2a160c"/><stop offset=".55" stop-color="#5e3719"/><stop offset="1" stop-color="#93622f"/></linearGradient>
    <radialGradient id="drFaceG" cx=".5" cy=".42" r=".65"><stop offset="0" stop-color="#e9b892"/><stop offset=".8" stop-color="${D_SKIN}"/><stop offset="1" stop-color="#c98d69"/></radialGradient>
    <filter id="drShadow" x="-20%" y="-10%" width="140%" height="130%"><feDropShadow dx="0" dy="10" stdDeviation="12" flood-color="#2e4a40" flood-opacity=".26"/></filter>
  </defs>
  <g transform="translate(770 0)">
   <g class="maya-breathe" filter="url(#drShadow)">
    <!-- back hair, pulled back -->
    <path d="M-94 252 C-106 150 -52 108 0 108 C52 108 106 150 94 252 C92 282 86 300 78 312 L-78 312 C-86 300 -92 282 -94 252 Z" fill="url(#drHairG)"/>
    <!-- low bun peeking at the nape -->
    <g>
      <ellipse cx="96" cy="300" rx="31" ry="29" fill="url(#drHairG)"/>
      <path d="M76 284 q20 -16 42 -2 M72 302 q26 -14 52 2 M78 320 q18 -8 38 0" stroke="#5e3e30" stroke-width="2.5" fill="none" stroke-linecap="round" opacity=".75"/>
      <path d="M100 276 q10 2 14 10" stroke="#8a6050" stroke-width="4" fill="none" stroke-linecap="round" opacity=".5"/>
      <path d="M73 286 q-5 12 -1 24" stroke="#2f9c95" stroke-width="8" fill="none" stroke-linecap="round"/>
    </g>
    <!-- neck & body -->
    <path d="M-24 318 L-24 402 Q0 426 24 402 L24 318 Z" fill="${D_SKIN_SH}"/>
    <path d="M-42 376 Q-112 384 -152 418 Q-178 444 -184 520 L-196 900 L196 900 L184 520 Q178 444 152 418 Q112 384 42 376 Q0 398 -42 376 Z" fill="url(#drCoatG)" stroke="#c9d3d5" stroke-width="2"/>
    <path d="M-150 440 Q-176 540 -164 660 M150 440 Q176 540 164 660" stroke="#d3dcde" stroke-width="3" fill="none"/>
    <!-- teal top in the opening -->
    <path d="M-46 380 Q-22 386 -16 394 Q0 418 16 394 Q22 386 46 380 L72 402 L22 900 L-22 900 L-72 402 Z" fill="url(#drTealG)"/>
    <path d="M-16 394 Q0 418 16 394" stroke="#1d675f" stroke-width="3" fill="none" stroke-linecap="round"/>
    <!-- coat lapels -->
    <path d="M-44 378 L-18 640 L-20 900 L-58 900 L-58 640 L-90 474 L-72 462 L-92 444 L-82 398 Z" fill="#fbfdfc" stroke="#c9d3d5" stroke-width="2" stroke-linejoin="round"/>
    <path d="M44 378 L18 640 L20 900 L58 900 L58 640 L90 474 L72 462 L92 444 L82 398 Z" fill="#f4f8f8" stroke="#c9d3d5" stroke-width="2" stroke-linejoin="round"/>
    <!-- breast pocket with pens (viewer's left) -->
    <path d="M-150 520 h62 v52 q0 6 -6 6 h-50 q-6 0 -6 -6 z" fill="#f4f8f8" stroke="#c9d3d5" stroke-width="2"/>
    <rect x="-140" y="500" width="8" height="30" rx="3" fill="#d4553a"/>
    <rect x="-126" y="496" width="8" height="34" rx="3" fill="#2f6b9a"/>
    <rect x="-125" y="494" width="6" height="6" rx="2" fill="#d6dde3"/>
    <path d="M-150 528 h62" stroke="#dbe3e4" stroke-width="3"/>
    <!-- stethoscope around the neck -->
    <path d="M-30 386 C-58 394 -70 432 -64 480 C-60 516 -52 540 -50 556" stroke="#33454f" stroke-width="7" fill="none" stroke-linecap="round"/>
    <path d="M30 386 C58 394 70 424 66 462" stroke="#33454f" stroke-width="7" fill="none" stroke-linecap="round"/>
    <path d="M-34 390 C-58 398 -68 432 -64 476" stroke="#6e8794" stroke-width="2" fill="none" stroke-linecap="round" opacity=".7"/>
    <path d="M66 462 C60 474 48 470 46 448 M66 462 C74 478 90 470 92 448" stroke="#aeb8bf" stroke-width="4" fill="none" stroke-linecap="round"/>
    <circle cx="46" cy="446" r="5" fill="#2a2a2e"/><circle cx="92" cy="446" r="5" fill="#2a2a2e"/>
    <circle cx="66" cy="462" r="5" fill="#8e9aa2"/>
    <circle cx="-50" cy="570" r="17" fill="#c9d1d6" stroke="#7d8a92" stroke-width="3"/>
    <circle cx="-50" cy="570" r="10" fill="#e7ecef"/><circle cx="-54" cy="565" r="3.5" fill="#fff"/>
    <!-- ID badge on the coat -->
    <g>
      <rect x="104" y="484" width="16" height="10" rx="3" fill="#aeb8bf"/>
      <path d="M112 490 v12" stroke="#7d8a92" stroke-width="3"/>
      <rect x="86" y="500" width="54" height="70" rx="6" fill="#fffdf8" stroke="#9fb3b5" stroke-width="2"/>
      <path d="M86 512 v-6 q0 -6 6 -6 h42 q6 0 6 6 v6 z" fill="#2f9c95"/>
      <path d="M110 503 h6 v3 h3 v4 h-3 v3 h-6 v-3 h-3 v-4 h3 z" fill="#fff"/>
      <rect x="93" y="518" width="20" height="24" rx="3" fill="#cfe7e2"/>
      <circle cx="103" cy="527" r="5" fill="#2c1a12"/><path d="M95 542 q8 -12 16 0 z" fill="#2f9c95"/>
      <rect x="117" y="521" width="17" height="4" rx="2" fill="#9fb3b5"/>
      <rect x="117" y="530" width="13" height="4" rx="2" fill="#c9d3d5"/>
      <text x="113" y="561" font-family="Nunito, sans-serif" font-size="9.5" font-weight="900" fill="#2e4a40" text-anchor="middle">DR. PATEL</text>
    </g>
    <!-- head -->
    <g class="maya-head">
      <ellipse cx="-78" cy="270" rx="11" ry="17" fill="${D_SKIN_SH}"/>
      <ellipse cx="78" cy="270" rx="11" ry="17" fill="${D_SKIN_SH}"/>
      <circle cx="-79" cy="288" r="4" fill="#e8b04b" stroke="#b07a1e" stroke-width="1.5"/>
      <circle cx="79" cy="288" r="4" fill="#e8b04b" stroke="#b07a1e" stroke-width="1.5"/>
      <path d="M-78 230 C-80 300 -40 346 0 352 C40 346 80 300 78 230 C78 172 40 150 0 150 C-40 150 -78 172 -78 230 Z" fill="url(#drFaceG)"/>
      ${fc.cheeks}
      ${fc.eyes}
      ${fc.brows}
      <path d="M2 296 q4 4 -1 7" stroke="${D_SKIN_SH}" stroke-width="2.6" fill="none" stroke-linecap="round"/>
      <g class="maya-mouth">${fc.mouth}</g>
      <!-- hair: centre part, swept back into the bun -->
      <path d="M-90 262 C-102 160 -46 114 2 114 C60 114 104 160 90 262 C86 236 80 214 64 198 C46 180 22 168 4 164 C-16 170 -42 182 -60 200 C-74 216 -84 238 -90 262 Z" fill="url(#drHairG)"/>
      <path d="M2 118 C0 134 2 150 4 164" stroke="#5a3a2c" stroke-width="2.5" fill="none" stroke-linecap="round" opacity=".8"/>
      <path d="M-8 168 C-36 168 -64 186 -80 222 M14 168 C42 172 68 190 82 224 M-20 140 C-50 146 -74 172 -84 206 M24 140 C54 148 78 172 86 208" stroke="#4e3226" stroke-width="2.5" fill="none" stroke-linecap="round" opacity=".7"/>
      <path d="M-56 152 Q-20 128 20 130" stroke="#7a5446" stroke-width="7" fill="none" stroke-linecap="round" opacity=".45"/>
      <path d="M-40 144 Q-30 138 -18 136" stroke="#fff" stroke-width="4" fill="none" stroke-linecap="round" opacity=".25"/>
      <!-- a loose strand -->
      <path d="M-62 200 C-74 226 -70 252 -78 272" stroke="#2c1a12" stroke-width="5" fill="none" stroke-linecap="round"/>
    </g>
    ${emotion === 'thinking' ? gThinkingArm({ sleeve: 'url(#drSleeveG)', stroke: '#c9d3d5', crease: '#dbe3e4', cuff: '#36a59b', cuffStroke: '#22786f', skin: D_SKIN, skinSh: D_SKIN_SH }) : ''}
   </g>
   <g class="maya-fx">${fc.fx}</g>
  </g>
</svg>`;
  return mountNpc(svg, target);
}

// =====================================================================
// Officer Sam Reyes — campus safety office
// =====================================================================
const O_SKIN = '#e4ac82', O_SKIN_SH = '#c78c62', O_LINE = '#2e1a0e';
const OF = {
  k: 'of', L: -35, R: 35, EY: 258, eyeRx: 14, eyeRy: 15, lidW: 4.2, lash: false,
  skin: O_SKIN, line: O_LINE, brow: '#24170f', browW: 8, browHalf: 18,
  mouth: '#8e3a33', tongue: '#e57f7f', mouthY: 330, cheekX: 54, cheekY: 294,
  blush: 0.16, blushColor: '#ff8a7a', blushLine: '#d8705e',
};

/** Generic five-point star badge (no text, no real insignia). */
function starBadge(cx, cy, r) {
  const star = (k) => {
    const pts = [];
    for (let i = 0; i < 10; i++) {
      const a = -Math.PI / 2 + (Math.PI * i) / 5;
      const rr = (i % 2 ? r * 0.5 : r) * k;
      pts.push(`${f(cx + Math.cos(a) * rr)},${f(cy + Math.sin(a) * rr)}`);
    }
    return pts.join(' ');
  };
  let tips = '';
  for (let i = 0; i < 5; i++) {
    const a = -Math.PI / 2 + (Math.PI * 2 * i) / 5;
    tips += `<circle cx="${f(cx + Math.cos(a) * r)}" cy="${f(cy + Math.sin(a) * r)}" r="${f(r * 0.13)}" fill="#f2c56a" stroke="#a8761c" stroke-width="1.5"/>`;
  }
  return `<g>
    <polygon points="${star(1)}" fill="#e8b04b" stroke="#a8761c" stroke-width="2.5" stroke-linejoin="round"/>
    <polygon points="${star(0.7)}" fill="#f6d27f" stroke="#c9962a" stroke-width="1.5" stroke-linejoin="round"/>
    ${tips}
    <circle cx="${cx}" cy="${cy}" r="${f(r * 0.24)}" fill="#e8b04b" stroke="#a8761c" stroke-width="1.5"/>
  </g>`;
}

export function renderOfficer(emotion = 'neutral', target) {
  if (!EMOTIONS.includes(emotion)) emotion = 'neutral';
  const fc = gFace(emotion, OF);
  const svg = `<svg ${VB} class="scene-svg maya-svg officer-svg" data-emotion="${emotion}" aria-label="Officer Reyes (${emotion})" role="img">
  <defs>
    <linearGradient id="ofHairG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3e2a1e"/><stop offset=".6" stop-color="#261810"/><stop offset="1" stop-color="#1a100a"/></linearGradient>
    <linearGradient id="ofShirtG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#26385a"/><stop offset=".3" stop-color="#34497a"/><stop offset=".75" stop-color="#304572"/><stop offset="1" stop-color="#223252"/></linearGradient>
    <linearGradient id="ofSleeveG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#22324f"/><stop offset=".6" stop-color="#31467a"/><stop offset="1" stop-color="#3c5488"/></linearGradient>
    <linearGradient id="ofIris" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2e1a0e"/><stop offset=".55" stop-color="#6a4426"/><stop offset="1" stop-color="#9a6a3a"/></linearGradient>
    <radialGradient id="ofFaceG" cx=".5" cy=".42" r=".65"><stop offset="0" stop-color="#f0bf98"/><stop offset=".8" stop-color="${O_SKIN}"/><stop offset="1" stop-color="#d49b72"/></radialGradient>
    <filter id="ofShadow" x="-20%" y="-10%" width="140%" height="130%"><feDropShadow dx="0" dy="10" stdDeviation="12" flood-color="#1e2a40" flood-opacity=".3"/></filter>
  </defs>
  <g transform="translate(770 0)">
   <g class="maya-breathe" filter="url(#ofShadow)">
    <!-- neck -->
    <path d="M-28 326 L-28 398 Q0 410 28 398 L28 326 Z" fill="${O_SKIN_SH}"/>
    <!-- uniform shirt -->
    <path d="M-46 380 Q-124 386 -170 418 Q-198 446 -204 524 L-214 900 L214 900 L204 524 Q198 446 170 418 Q124 386 46 380 Q0 402 -46 380 Z" fill="url(#ofShirtG)" stroke="#1c2942" stroke-width="2"/>
    <path d="M-166 440 Q-192 540 -182 660 M166 440 Q192 540 182 660" stroke="#1f2d48" stroke-width="3" fill="none"/>
    <!-- undershirt in the open collar -->
    <path d="M-42 382 Q0 404 42 382 L30 422 L0 448 L-30 422 Z" fill="#1b2335"/>
    <!-- placket & buttons -->
    <path d="M0 446 L0 900" stroke="#1f2d48" stroke-width="3"/>
    <path d="M7 446 L7 900" stroke="#3d5688" stroke-width="2" opacity=".6"/>
    ${[486, 552, 618].map((y) => `<circle cx="4" cy="${y}" r="5" fill="#c9d1e0" stroke="#1c2942" stroke-width="1.5"/>`).join('')}
    <!-- collar -->
    <path d="M-46 378 L-4 420 L-30 452 L-70 398 Z" fill="#3a5080" stroke="#1c2942" stroke-width="2" stroke-linejoin="round"/>
    <path d="M46 378 L4 420 L30 452 L70 398 Z" fill="#354a78" stroke="#1c2942" stroke-width="2" stroke-linejoin="round"/>
    <!-- epaulettes -->
    <path d="M-64 386 L-162 414 L-168 432 L-68 406 Z" fill="#2a3c60" stroke="#1c2942" stroke-width="2" stroke-linejoin="round"/>
    <path d="M64 386 L162 414 L168 432 L68 406 Z" fill="#2a3c60" stroke="#1c2942" stroke-width="2" stroke-linejoin="round"/>
    <circle cx="-76" cy="398" r="4.5" fill="#e8b04b"/><circle cx="76" cy="398" r="4.5" fill="#e8b04b"/>
    <!-- chest pockets -->
    <path d="M-150 476 h80 v74 q0 8 -8 8 h-64 q-8 0 -8 -8 z" fill="#304572" stroke="#1c2942" stroke-width="2"/>
    <path d="M150 476 h-80 v74 q0 8 8 8 h64 q8 0 8 -8 z" fill="#2e436f" stroke="#1c2942" stroke-width="2"/>
    <!-- notepad & pen in the left pocket -->
    <g transform="rotate(-6 -115 466)">
      <rect x="-142" y="446" width="54" height="40" rx="3" fill="#fffaf0" stroke="#c9b48e" stroke-width="2"/>
      <path d="M-138 462 h44 M-138 470 h36" stroke="#c9b48e" stroke-width="1.5"/>
      ${[-134, -124, -114, -104, -94].map((x) => `<circle cx="${x}" cy="450" r="2.6" fill="none" stroke="#6d7684" stroke-width="1.8"/>`).join('')}
    </g>
    <rect x="-82" y="440" width="7" height="44" rx="3" fill="#d4553a"/>
    <rect x="-81" y="437" width="5" height="6" rx="2" fill="#d6dde3"/>
    <path d="M-152 474 h84 l-4 22 q-38 8 -76 0 z" fill="#34497a" stroke="#1c2942" stroke-width="2" stroke-linejoin="round"/>
    <circle cx="-110" cy="490" r="3.5" fill="#c9d1e0"/>
    <path d="M152 474 h-84 l4 22 q38 8 76 0 z" fill="#32477a" stroke="#1c2942" stroke-width="2" stroke-linejoin="round"/>
    <circle cx="110" cy="490" r="3.5" fill="#c9d1e0"/>
    <!-- name plate & badge -->
    <rect x="-140" y="572" width="60" height="16" rx="3" fill="#e8b04b" stroke="#a8761c" stroke-width="1.5"/>
    <text x="-110" y="584.5" font-family="Nunito, sans-serif" font-size="11" font-weight="900" fill="#1c2942" text-anchor="middle" letter-spacing=".8">REYES</text>
    ${starBadge(110, 444, 26)}
    <!-- shoulder radio -->
    <g>
      <path d="M-128 452 C-150 470 -126 482 -148 500 C-170 518 -144 528 -164 548" stroke="#1a1a1e" stroke-width="4" fill="none" stroke-linecap="round"/>
      <rect x="-150" y="404" width="34" height="50" rx="8" fill="#2a2a2e" stroke="#111" stroke-width="2"/>
      <rect x="-145" y="398" width="8" height="10" rx="2" fill="#2a2a2e"/>
      <path d="M-144 418 h22 M-144 425 h22 M-144 432 h22" stroke="#55565c" stroke-width="2.5" stroke-linecap="round"/>
      <rect x="-142" y="440" width="18" height="7" rx="2" fill="#d4553a"/>
      <circle cx="-122" cy="410" r="2.5" fill="#7fe07a"/>
    </g>
    <!-- head -->
    <g class="maya-head">
      <ellipse cx="-80" cy="262" rx="12" ry="18" fill="${O_SKIN_SH}"/>
      <ellipse cx="80" cy="262" rx="12" ry="18" fill="${O_SKIN_SH}"/>
      <path d="M-80 226 C-82 292 -60 336 -24 356 Q0 364 24 356 C60 336 82 292 80 226 C80 168 44 140 0 140 C-44 140 -80 168 -80 226 Z" fill="url(#ofFaceG)"/>
      <!-- light stubble shadow -->
      <path d="M-76 268 C-74 314 -52 344 -24 354 Q0 362 24 354 C52 344 74 314 76 268 C70 300 54 316 32 320 Q0 312 -32 320 C-54 316 -70 300 -76 268 Z" fill="#6b4a3a" opacity=".08"/>
      ${fc.cheeks}
      ${fc.eyes}
      ${fc.brows}
      <path d="M2 280 q7 14 -4 18" stroke="${O_SKIN_SH}" stroke-width="2.8" fill="none" stroke-linecap="round"/>
      <g class="maya-mouth">${fc.mouth}</g>
      <!-- hair: short, swept up at the front -->
      <path d="M-86 244 C-96 164 -50 114 6 116 C62 116 98 164 86 246 C82 226 78 210 70 198 C54 196 34 186 20 170 C8 182 -22 192 -56 196 C-70 208 -80 224 -86 244 Z" fill="url(#ofHairG)"/>
      <path d="M-86 232 L-82 270 L-74 262 L-74 230 Z M86 232 L82 270 L74 262 L74 230 Z" fill="#2c1d14"/>
      <path d="M20 170 C30 152 46 142 64 146 M-56 196 C-36 176 -10 160 14 152 M-30 138 C-10 128 20 124 44 130" stroke="#5a3e2e" stroke-width="3" fill="none" stroke-linecap="round" opacity=".75"/>
      <path d="M-50 150 Q-20 128 18 126" stroke="#7a5a48" stroke-width="7" fill="none" stroke-linecap="round" opacity=".45"/>
    </g>
    ${emotion === 'thinking' ? gThinkingArm({ sleeve: 'url(#ofSleeveG)', stroke: '#1c2942', crease: '#4a6296', cuff: '#2a3c60', cuffStroke: '#1c2942', skin: O_SKIN, skinSh: O_SKIN_SH }) : ''}
   </g>
   <g class="maya-fx">${fc.fx}</g>
  </g>
</svg>`;
  return mountNpc(svg, target);
}

// =====================================================================
// Midterm speaking exam — Professor Elena Novak's exam room
// =====================================================================
function quietSign(x, y) {
  return `<g>
    <circle cx="${x + 125}" cy="${y - 14}" r="5" fill="#8a7a6a"/>
    <path d="M${x + 30} ${y} L${x + 125} ${y - 14} L${x + 220} ${y}" stroke="#8a7a6a" stroke-width="2" fill="none"/>
    <rect x="${x}" y="${y}" width="250" height="92" rx="10" fill="#7a2e3a" stroke="#5a1f2a" stroke-width="3"/>
    <rect x="${x + 8}" y="${y + 8}" width="234" height="76" rx="6" fill="none" stroke="#f3d9a4" stroke-width="2" opacity=".7"/>
    <text x="${x + 125}" y="${y + 40}" font-family="Nunito, sans-serif" font-size="22" font-weight="900" fill="#fff3dc" text-anchor="middle" letter-spacing="2">QUIET PLEASE</text>
    <text x="${x + 125}" y="${y + 68}" font-family="Nunito, sans-serif" font-size="15" font-weight="800" fill="#f3d9a4" text-anchor="middle" letter-spacing="1.5">EXAM IN PROGRESS</text>
  </g>`;
}

function examBoard(x, y, w, h, title = 'MIDTERM') {
  const parts = title === 'FINAL'
    ? ['Part 1 · This semester', 'Part 2 · Explain the topic', 'Part 3 · Compare two ideas', 'Part 4 · Follow-up']
    : ['Part 1 · Introduce yourself', 'Part 2 · Course content', 'Part 3 · Your opinion', 'Part 4 · Follow-up'];
  return `<g>
    <rect x="${x - 10}" y="${y - 10}" width="${w + 20}" height="${h + 20}" rx="8" fill="#b9a789"/>
    <rect x="${x}" y="${y}" width="${w}" height="${h}" rx="4" fill="#fbfaf5"/>
    <text x="${x + 24}" y="${y + 44}" font-family="Nunito, sans-serif" font-size="26" font-weight="900" fill="#2f4b6e">ENV 101 · ${title}</text>
    <text x="${x + 24}" y="${y + 76}" font-family="Nunito, sans-serif" font-size="18" font-weight="800" fill="#7a2e3a">Speaking exam</text>
    ${parts.map((t, i) => `<circle cx="${x + 32}" cy="${y + 108 + i * 34}" r="5" fill="#2f4b6e"/><text x="${x + 46}" y="${y + 114 + i * 34}" font-family="Nunito, sans-serif" font-size="17" font-weight="700" fill="#4a5a6a">${t}</text>`).join('')}
    <rect x="${x + 20}" y="${y + h + 4}" width="${w - 40}" height="10" rx="4" fill="#a8977a"/>
    <rect x="${x + w - 110}" y="${y + h - 4}" width="40" height="8" rx="3" fill="#2f6b9a"/>
    <rect x="${x + w - 60}" y="${y + h - 4}" width="30" height="8" rx="3" fill="#d4553a"/>
  </g>`;
}

function examRoomBackground(title = 'MIDTERM') {
  let floor = '';
  for (let i = 0; i < 22; i++) floor += `<rect x="${i * 76}" y="622" width="74" height="278" fill="${i % 2 ? '#b98a5e' : '#c4966a'}" opacity=".55"/>`;
  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs>
    <linearGradient id="xrWall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ece3f0"/><stop offset="1" stop-color="#ddd2e2"/></linearGradient>
    <linearGradient id="xrWains" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8a6a52"/><stop offset="1" stop-color="#6e5240"/></linearGradient>
    <linearGradient id="xrFloor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d0a47a"/><stop offset="1" stop-color="#a77d56"/></linearGradient>
    <radialGradient id="xrWarm" cx=".5" cy=".3" r=".85"><stop offset="0" stop-color="#fff4dc" stop-opacity=".35"/><stop offset=".6" stop-color="#ffd9a0" stop-opacity=".05"/><stop offset="1" stop-color="#3a2a3f" stop-opacity=".22"/></radialGradient>
  </defs>
  <rect width="1600" height="900" fill="url(#xrWall)"/>
  ${Array.from({ length: 20 }, (_, i) => `<rect x="${i * 80 + 38}" y="0" width="3" height="470" fill="#d6c9dc" opacity=".6"/>`).join('')}
  <rect y="470" width="1600" height="150" fill="url(#xrWains)"/>
  ${Array.from({ length: 12 }, (_, i) => `<rect x="${i * 136 + 16}" y="490" width="110" height="110" rx="4" fill="none" stroke="#a88a70" stroke-width="2" opacity=".5"/>`).join('')}
  <rect y="462" width="1600" height="10" fill="#a88a70"/>
  <rect y="620" width="1600" height="280" fill="url(#xrFloor)"/>
  ${floor}
  <rect y="612" width="1600" height="10" fill="#5a4232"/>
  ${classroomWindow(60, 110, 300, 280)}
  ${examBoard(430, 110, 380, 280, title)}
  ${quietSign(930, 110)}
  ${wallClock(1055, 318, 62)}
  ${bookshelf(1250, 120, 300, 480)}
  ${floorPlant(1190, 640, 1)}
  <rect width="1600" height="900" fill="url(#xrWarm)"/>
</svg>`;
}

function examDesk() {
  const papers = [0, 1, 2, 3].map((i) => `<rect x="${470 + i * 2}" y="${590 - i * 6}" width="150" height="12" rx="2" fill="${i % 2 ? '#f4efe4' : '#fffdf6'}" stroke="#d6cbb4" stroke-width="1.5" transform="rotate(${i % 2 ? 1.5 : -1} 545 ${596 - i * 6})"/>`).join('');
  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs>
    <linearGradient id="xdTop" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9a6a46"/><stop offset="1" stop-color="#7a5034"/></linearGradient>
    <linearGradient id="xdFront" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7d5236"/><stop offset="1" stop-color="#5c3a26"/></linearGradient>
    <linearGradient id="xdSand" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f2d08a"/><stop offset="1" stop-color="#d9a957"/></linearGradient>
    <filter id="xdShadow" x="-10%" y="-30%" width="120%" height="160%"><feDropShadow dx="0" dy="-6" stdDeviation="10" flood-color="#2e1f18" flood-opacity=".35"/></filter>
  </defs>
  <g filter="url(#xdShadow)">
    <polygon points="370,604 1280,604 1316,640 334,640" fill="url(#xdTop)"/>
    <rect x="334" y="640" width="982" height="260" fill="url(#xdFront)"/>
  </g>
  <rect x="370" y="604" width="910" height="4" fill="#b88a62"/>
  <rect x="334" y="640" width="982" height="8" fill="#4a2e1e" opacity=".6"/>
  ${[440, 640, 1010, 1210].map((x) => `<rect x="${x}" y="690" width="3" height="210" fill="#4a2e1e" opacity=".45"/>`).join('')}
  <rect x="700" y="700" width="250" height="120" rx="8" fill="none" stroke="#a87a54" stroke-width="3" opacity=".6"/>
  <g>
    <polygon points="740,604 910,604 900,566 750,566" fill="#3a2a22"/>
    <rect x="752" y="570" width="146" height="30" rx="3" fill="#e8c77a"/>
    <text x="825" y="591" font-family="Nunito, sans-serif" font-size="15" font-weight="900" fill="#3a2a22" text-anchor="middle" letter-spacing="1.2">PROF. NOVAK</text>
  </g>
  <g>
    ${papers}
    <rect x="474" y="560" width="146" height="12" rx="2" fill="#fffdf6" stroke="#d6cbb4" stroke-width="1.5"/>
    <text x="547" y="570" font-family="Nunito, sans-serif" font-size="8.5" font-weight="900" fill="#7a2e3a" text-anchor="middle">SCORE SHEET</text>
    <rect x="608" y="546" width="8" height="54" rx="3" fill="#2f6b9a" transform="rotate(28 612 573)"/>
  </g>
  <g>
    <rect x="1000" y="514" width="70" height="10" rx="3" fill="#6e4a30"/>
    <rect x="1000" y="594" width="70" height="10" rx="3" fill="#6e4a30"/>
    <rect x="1006" y="524" width="6" height="70" fill="#8a6040"/><rect x="1058" y="524" width="6" height="70" fill="#8a6040"/>
    <path d="M1016 524 h38 q0 24 -17 35 q17 11 17 35 h-38 q0 -24 17 -35 q-17 -11 -17 -35 z" fill="#e8f4f8" opacity=".75" stroke="#b9cfd8" stroke-width="2"/>
    <path d="M1024 532 h22 q-2 14 -11 20 q-9 -6 -11 -20 z" fill="url(#xdSand)"/>
    <path d="M1035 559 v26" stroke="#d9a957" stroke-width="2"/>
    <path d="M1020 594 q15 -16 30 0 z" fill="url(#xdSand)"/>
  </g>
  <g>
    <path d="M1130 548 h40 l-5 56 h-30 z" fill="#e8f4f8" opacity=".7" stroke="#b9cfd8" stroke-width="2"/>
    <path d="M1133 566 h34 l-3.5 36 h-27 z" fill="#a9d8ee" opacity=".55"/>
    <path d="M1138 554 v44" stroke="#fff" stroke-width="3" opacity=".6"/>
  </g>
</svg>`;
}

const N_SKIN = '#f1cdb0', N_SKIN_SH = '#d9ab8a', N_LINE = '#3a2418';
const NV = {
  k: 'nv', L: -34, R: 34, EY: 262, eyeRx: 15, eyeRy: 16, lidW: 4.4, lash: true,
  skin: N_SKIN, line: N_LINE, brow: '#8a8480', browW: 5, browHalf: 16,
  mouth: '#a2464a', tongue: '#e8857f', mouthY: 318, cheekX: 52, cheekY: 300,
  blush: 0.22, blushColor: '#e8806e', blushLine: '#c8685a',
};

function novakGlasses() {
  const lens = (cx) => `<rect x="${cx - 25}" y="240" width="50" height="40" rx="14" fill="#ffffff" fill-opacity=".1" stroke="#7a2e3a" stroke-width="4"/>
    <path d="M${cx - 16} 248 l10 -4" stroke="#fff" stroke-width="3" stroke-linecap="round" opacity=".6"/>`;
  return `<g>${lens(-34)}${lens(34)}
    <path d="M-9 256 Q0 250 9 256" stroke="#7a2e3a" stroke-width="4" fill="none"/>
    <path d="M-59 254 L-78 250 M59 254 L78 250" stroke="#7a2e3a" stroke-width="4" stroke-linecap="round"/>
  </g>`;
}

export function renderNovak(emotion = 'neutral', target) {
  if (!EMOTIONS.includes(emotion)) emotion = 'neutral';
  const fc = gFace(emotion, NV);
  const buttons = [680, 760].map((y) => `<circle cx="-36" cy="${y}" r="6" fill="#c9a24a" stroke="#8a6a24" stroke-width="1.5"/>`).join('');
  const arm = emotion === 'thinking' ? gThinkingArm({ sleeve: 'url(#nvSleeveG)', stroke: '#45161f', crease: '#9a4a5e', cuff: '#fbf3e6', cuffStroke: '#d8c7ab', skin: N_SKIN, skinSh: N_SKIN_SH }) : '';
  const svg = `<svg ${VB} class="scene-svg maya-svg novak-svg" data-emotion="${emotion}" aria-label="Professor Novak (${emotion})" role="img">
  <defs>
    <linearGradient id="nvHairG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e4e1de"/><stop offset=".55" stop-color="#c3bfbb"/><stop offset="1" stop-color="#9e9995"/></linearGradient>
    <linearGradient id="nvJacketG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#5e2230"/><stop offset=".3" stop-color="#7d2f40"/><stop offset=".75" stop-color="#76293a"/><stop offset="1" stop-color="#561d2a"/></linearGradient>
    <linearGradient id="nvSleeveG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#561d2a"/><stop offset=".6" stop-color="#7a2e3e"/><stop offset="1" stop-color="#86384a"/></linearGradient>
    <linearGradient id="nvIris" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#22343e"/><stop offset=".55" stop-color="#3f6272"/><stop offset="1" stop-color="#6a90a0"/></linearGradient>
    <radialGradient id="nvFaceG" cx=".5" cy=".42" r=".65"><stop offset="0" stop-color="#fadcc4"/><stop offset=".8" stop-color="${N_SKIN}"/><stop offset="1" stop-color="#ddb090"/></radialGradient>
    <filter id="nvShadow" x="-20%" y="-10%" width="140%" height="130%"><feDropShadow dx="0" dy="10" stdDeviation="12" flood-color="#3a2a3f" flood-opacity=".28"/></filter>
  </defs>
  <g transform="translate(770 0)">
   <g class="maya-breathe" filter="url(#nvShadow)">
    <path d="M-100 250 C-110 150 -52 104 0 104 C52 104 110 150 100 250 C100 290 104 320 96 344 L-96 344 C-104 320 -100 290 -100 250 Z" fill="url(#nvHairG)"/>
    <path d="M-24 318 L-24 400 Q0 420 24 400 L24 318 Z" fill="${N_SKIN_SH}"/>
    <path d="M-42 378 Q-116 386 -158 418 Q-184 446 -190 522 L-200 900 L200 900 L190 522 Q184 446 158 418 Q116 386 42 378 Q0 400 -42 378 Z" fill="url(#nvJacketG)" stroke="#45161f" stroke-width="2"/>
    <path d="M-154 440 Q-180 540 -170 660 M154 440 Q180 540 170 660" stroke="#4a1822" stroke-width="3" fill="none"/>
    <path d="M-46 380 Q0 404 46 380 L54 404 L18 900 L-18 900 L-54 404 Z" fill="#fbf3e6"/>
    <path d="M-28 388 Q0 446 28 388" stroke="#c9a24a" stroke-width="2" fill="none"/>
    <circle cx="0" cy="444" r="7" fill="#6fa8b8" stroke="#c9a24a" stroke-width="2.5"/>
    <path d="M-46 380 Q-24 410 -4 416 L-26 440 Z M46 380 Q24 410 4 416 L26 440 Z" fill="#f2e6d2" stroke="#d8c7ab" stroke-width="2" stroke-linejoin="round"/>
    <path d="M-44 378 L-16 640 L-18 900 L-60 900 L-60 640 L-94 470 L-74 458 L-94 440 L-82 396 Z" fill="#83324a" stroke="#45161f" stroke-width="2" stroke-linejoin="round"/>
    <path d="M44 378 L16 640 L18 900 L60 900 L60 640 L94 470 L74 458 L94 440 L82 396 Z" fill="#7a2c42" stroke="#45161f" stroke-width="2" stroke-linejoin="round"/>
    ${buttons}
    <path d="M-150 520 h62" stroke="#45161f" stroke-width="3"/>
    <path d="M-142 520 l8 -16 l8 12 l8 -14 l8 18 z" fill="#f3d9a4"/>
    <rect x="102" y="496" width="7" height="40" rx="3" fill="#2f4b6e"/>
    <rect x="103" y="493" width="5" height="6" rx="2" fill="#c9a24a"/>
    <g class="maya-head">
      <ellipse cx="-78" cy="268" rx="11" ry="17" fill="${N_SKIN_SH}"/>
      <ellipse cx="78" cy="268" rx="11" ry="17" fill="${N_SKIN_SH}"/>
      <circle cx="-79" cy="290" r="5" fill="#f3eee6" stroke="#c9b9a0" stroke-width="1.5"/>
      <circle cx="79" cy="290" r="5" fill="#f3eee6" stroke="#c9b9a0" stroke-width="1.5"/>
      <path d="M-78 230 C-80 300 -40 346 0 352 C40 346 80 300 78 230 C78 172 40 150 0 150 C-40 150 -78 172 -78 230 Z" fill="url(#nvFaceG)"/>
      ${fc.cheeks}
      ${fc.eyes}
      ${fc.brows}
      <path d="M2 292 q4 4 -1 7" stroke="${N_SKIN_SH}" stroke-width="2.6" fill="none" stroke-linecap="round"/>
      <g class="maya-mouth">${fc.mouth}</g>
      ${novakGlasses()}
      <path d="M-96 300 C-110 170 -54 112 -2 112 C60 112 112 170 96 300 C92 268 88 236 76 212 C60 186 40 172 22 166 C0 184 -36 200 -66 206 C-80 226 -90 262 -96 300 Z" fill="url(#nvHairG)"/>
      <path d="M22 166 C14 146 20 126 30 116" stroke="#8e8984" stroke-width="2.5" fill="none" stroke-linecap="round"/>
      <path d="M-66 206 C-40 186 -10 172 18 168 M-84 250 C-80 220 -64 196 -40 182 M78 230 C74 204 62 186 44 174" stroke="#a6a19c" stroke-width="2.5" fill="none" stroke-linecap="round" opacity=".8"/>
      <path d="M-60 150 Q-24 126 22 128" stroke="#fff" stroke-width="7" fill="none" stroke-linecap="round" opacity=".45"/>
      <path d="M-96 300 q-2 18 8 26 M96 300 q2 18 -8 26" stroke="#9e9995" stroke-width="6" fill="none" stroke-linecap="round"/>
    </g>
    ${arm}
   </g>
   <g class="maya-fx">${fc.fx}</g>
  </g>
</svg>`;
  return mountNpc(svg, target);
}

// =====================================================================
// Generic people (café customer, repair tech, maintenance, classmates)
// Same rig as the other NPCs; hair / outfit / accessories are parameters.
// =====================================================================
const PEOPLE = {
  jordan: { name: 'Jordan', skin: '#c68a62', skinSh: '#a86f4a', faceHi: '#d9a07a', iris: ['#2a160c', '#5e3719', '#8a5a2a'],
    hair: { style: 'curly', c: ['#3a261a', '#24160e', '#140c08'] }, brow: '#22140c', lash: false,
    top: { style: 'hoodie', c1: '#4f8a6e', c2: '#3d6e57', line: '#2c5040' }, acc: ['headphones'] },
  alex: { name: 'Alex', skin: '#f0c8a8', skinSh: '#d6a684', faceHi: '#f8dcc4', iris: ['#1c2a3a', '#3a5a7a', '#6a8aaa'],
    hair: { style: 'short', c: ['#c98a3a', '#a86a24', '#7a4a14'] }, brow: '#8a5a20', lash: false,
    top: { style: 'polo', c1: '#2f6b9a', c2: '#245478', line: '#1a3e5a' }, acc: ['glasses'], badge: 'FIXIT' },
  morgan: { name: 'Morgan', skin: '#8a5a3c', skinSh: '#6e4630', faceHi: '#a06c4a', iris: ['#1a0e08', '#3e2414', '#6a4024'],
    hair: { style: 'bun', c: ['#2a1a12', '#1a100a', '#0e0806'] }, brow: '#140c08', lash: true,
    top: { style: 'overall', c1: '#e8e2d4', c2: '#3f6a8a', line: '#2c4a62' }, acc: ['cap'], badge: 'MAINT.' },
  harper: { name: 'Ms. Harper', skin: '#e8b896', skinSh: '#cc9876', faceHi: '#f4d0b4', iris: ['#1a2a1a', '#3e5a3a', '#6a8a5a'],
    hair: { style: 'bun', c: ['#b8aea4', '#968a7e', '#6e645a'] }, brow: '#7a6e62', lash: true,
    top: { style: 'cardigan', c1: '#3f8a8a', c2: '#f3efe6', line: '#2c6464' }, acc: ['glasses', 'earrings'] },
  sofia: { name: 'Sofia', skin: '#f1cbaa', skinSh: '#d8a986', faceHi: '#f9dcc2', iris: ['#2a1a0c', '#6a4a1c', '#9a7a3a'],
    hair: { style: 'long', c: ['#6a3a1e', '#4a2612', '#2e160a'] }, brow: '#3a2010', lash: true,
    top: { style: 'cardigan', c1: '#e8b84a', c2: '#fbf3e6', line: '#b88a24' }, acc: ['earrings'] },
  kofi: { name: 'Kofi', skin: '#7a4a2e', skinSh: '#5e3822', faceHi: '#8e5a3a', iris: ['#140a06', '#3a2014', '#5e3a22'],
    hair: { style: 'buzz', c: ['#1e140e', '#140c08', '#0a0604'] }, brow: '#0e0806', lash: false,
    top: { style: 'tee', c1: '#d9643a', c2: '#b84e2a', line: '#8a3a1e' }, acc: [] },
  hana: { name: 'Hana', skin: '#f6d9c0', skinSh: '#e0b899', faceHi: '#fde8d6', iris: ['#1a1410', '#3e3026', '#6a5444'],
    hair: { style: 'bob', c: ['#2a2420', '#1a1614', '#0e0c0a'] }, brow: '#1a1410', lash: true,
    top: { style: 'tee', c1: '#7a8ad0', c2: '#5e6eb4', line: '#465494' }, acc: ['glasses'] },
};

function personBack(h) {
  const id = `url(#${h.gid})`;
  switch (h.style) {
    case 'long': return `<path d="M-104 250 C-114 150 -54 104 0 104 C54 104 114 150 104 250 C108 330 120 420 112 480 L-112 480 C-120 420 -108 330 -104 250 Z" fill="${id}"/>`;
    case 'bob': return `<path d="M-100 250 C-110 150 -52 104 0 104 C52 104 110 150 100 250 C100 290 104 320 96 344 L-96 344 C-104 320 -100 290 -100 250 Z" fill="${id}"/>`;
    case 'curly': {
      let c = '';
      for (let i = 0; i < 11; i++) {
        const a = Math.PI * (1.05 + i * 0.09);
        c += `<circle cx="${f(Math.cos(a) * 96)}" cy="${f(236 + Math.sin(a) * 118)}" r="34" fill="${id}"/>`;
      }
      return c + `<ellipse cx="0" cy="210" rx="98" ry="104" fill="${id}"/>`;
    }
    case 'bun': return `<path d="M-94 252 C-106 150 -52 108 0 108 C52 108 106 150 94 252 C92 282 86 300 78 312 L-78 312 C-86 300 -92 282 -94 252 Z" fill="${id}"/>`;
    default: return '';
  }
}

function personFront(h) {
  const id = `url(#${h.gid})`;
  const shine = `<path d="M-56 150 Q-22 128 20 128" stroke="#fff" stroke-width="7" fill="none" stroke-linecap="round" opacity=".22"/>`;
  switch (h.style) {
    case 'short':
      return `<path d="M-86 244 C-96 164 -50 114 6 116 C62 116 98 164 86 246 C82 226 78 210 70 198 C54 196 34 186 20 170 C8 182 -22 192 -56 196 C-70 208 -80 224 -86 244 Z" fill="${id}"/>
        <path d="M20 170 C30 152 46 142 64 146 M-56 196 C-36 176 -10 160 14 152" stroke="${h.c[0]}" stroke-width="3" fill="none" stroke-linecap="round" opacity=".7"/>${shine}`;
    case 'buzz':
      return `<path d="M-82 226 C-88 166 -46 126 0 126 C46 126 88 166 82 226 C76 198 60 172 36 162 C10 154 -16 154 -40 162 C-62 172 -76 196 -82 226 Z" fill="${id}" opacity=".95"/>`;
    case 'curly': {
      let c = '';
      for (let i = 0; i < 9; i++) c += `<circle cx="${-72 + i * 18}" cy="${f(170 - Math.sin((i / 8) * Math.PI) * 30)}" r="20" fill="${id}"/>`;
      return c + `<path d="M-86 240 C-92 200 -84 176 -70 168 M86 240 C92 200 84 176 70 168" stroke="${h.c[1]}" stroke-width="22" fill="none" stroke-linecap="round"/>`;
    }
    case 'bun':
      return `<path d="M-90 262 C-102 160 -46 114 2 114 C60 114 104 160 90 262 C86 236 80 214 64 198 C46 180 22 168 4 164 C-16 170 -42 182 -60 200 C-74 216 -84 238 -90 262 Z" fill="${id}"/>
        <ellipse cx="0" cy="98" rx="38" ry="30" fill="${id}"/><path d="M-26 92 q26 -16 52 0" stroke="${h.c[0]}" stroke-width="3" fill="none" opacity=".7"/>${shine}`;
    case 'long':
      return `<path d="M-100 330 C-112 180 -56 112 -2 112 C60 112 112 180 100 330 C94 280 88 238 74 212 C58 186 38 172 22 166 C0 184 -36 200 -66 206 C-82 236 -94 284 -100 330 Z" fill="${id}"/>${shine}`;
    default: // bob
      return `<path d="M-96 300 C-110 170 -54 112 -2 112 C60 112 112 170 96 300 C92 268 88 236 76 212 C60 186 40 172 22 166 C0 184 -36 200 -66 206 C-80 226 -90 262 -96 300 Z" fill="${id}"/>${shine}`;
  }
}

function personTop(t, P) {
  const body = (fill) => `<path d="M-44 378 Q-120 386 -164 418 Q-190 446 -196 524 L-206 900 L206 900 L196 524 Q190 446 164 418 Q120 386 44 378 Q0 402 -44 378 Z" fill="${fill}" stroke="${t.line}" stroke-width="2"/>
    <path d="M-160 440 Q-186 540 -176 660 M160 440 Q186 540 176 660" stroke="${t.line}" stroke-width="3" fill="none" opacity=".6"/>`;
  switch (t.style) {
    case 'hoodie':
      return `<path d="M-96 392 Q-60 352 0 352 Q60 352 96 392 Q60 420 0 424 Q-60 420 -96 392 Z" fill="${t.c2}" stroke="${t.line}" stroke-width="2"/>
        ${body(t.c1)}
        <path d="M-50 384 Q0 420 50 384" stroke="${t.line}" stroke-width="3" fill="none"/>
        <path d="M-22 408 v70 M22 408 v70" stroke="#f3efe6" stroke-width="5" stroke-linecap="round"/>
        <path d="M-110 650 h220 l-20 120 h-180 z" fill="${t.c2}" stroke="${t.line}" stroke-width="2"/>`;
    case 'apron':
      return `${body(t.c1)}<path d="M-70 470 h140 v430 h-140 z" fill="${t.c2}" stroke="${t.line}" stroke-width="2"/>
        <path d="M-70 470 L-44 384 M70 470 L44 384" stroke="${t.c2}" stroke-width="10"/>`;
    case 'polo':
      return `${body(t.c1)}<path d="M-44 378 L-6 418 L-34 446 L-66 396 Z M44 378 L6 418 L34 446 L66 396 Z" fill="${t.c2}" stroke="${t.line}" stroke-width="2" stroke-linejoin="round"/>
        <path d="M0 418 v90" stroke="${t.line}" stroke-width="3"/>${[446, 476].map((y) => `<circle cx="6" cy="${y}" r="4.5" fill="#f3efe6"/>`).join('')}`;
    case 'cardigan':
      return `${body(t.c1)}<path d="M-40 384 Q0 410 40 384 L24 900 L-24 900 Z" fill="${t.c2}"/>
        <path d="M-40 384 L-24 900 M40 384 L24 900" stroke="${t.line}" stroke-width="3"/>
        ${[520, 600, 680].map((y) => `<circle cx="-32" cy="${y}" r="6" fill="#fffaf0" stroke="${t.line}" stroke-width="1.5"/>`).join('')}`;
    case 'overall':
      return `${body(t.c1)}<path d="M-82 520 h164 v380 h-164 z" fill="${t.c2}" stroke="${t.line}" stroke-width="2"/>
        <path d="M-70 520 L-56 390 M70 520 L56 390" stroke="${t.c2}" stroke-width="16" stroke-linecap="round"/>
        <circle cx="-70" cy="530" r="7" fill="#e8c77a"/><circle cx="70" cy="530" r="7" fill="#e8c77a"/>
        <path d="M-40 384 Q0 410 40 384" stroke="#c9c0ae" stroke-width="4" fill="none"/>`;
    default: // tee
      return `${body(t.c1)}<path d="M-44 380 Q0 412 44 380" stroke="${t.c2}" stroke-width="9" fill="none" stroke-linecap="round"/>`;
  }
}

function personAcc(acc, P, front) {
  let s = '';
  if (front && acc.includes('glasses')) {
    const lens = (cx) => `<circle cx="${cx}" cy="${P.EY}" r="24" fill="#fff" fill-opacity=".08" stroke="#2e2a28" stroke-width="4"/>`;
    s += `<g>${lens(P.L)}${lens(P.R)}<path d="M-10 ${P.EY - 4} Q0 ${P.EY - 10} 10 ${P.EY - 4}" stroke="#2e2a28" stroke-width="4" fill="none"/>
      <path d="M-58 ${P.EY - 6} L-80 ${P.EY - 10} M58 ${P.EY - 6} L80 ${P.EY - 10}" stroke="#2e2a28" stroke-width="4" stroke-linecap="round"/></g>`;
  }
  if (front && acc.includes('cap')) {
    s += `<path d="M-92 196 C-92 120 -40 96 0 96 C40 96 92 120 92 196 Z" fill="#3f6a8a" stroke="#2c4a62" stroke-width="2"/>
      <path d="M-96 196 Q0 176 136 204 Q120 222 0 212 Q-60 214 -96 210 Z" fill="#2c4a62"/>
      <circle cx="0" cy="100" r="7" fill="#2c4a62"/>`;
  }
  if (front && acc.includes('earrings')) {
    s += `<circle cx="-79" cy="292" r="5" fill="#e8b04b" stroke="#b07a1e" stroke-width="1.5"/><circle cx="79" cy="292" r="5" fill="#e8b04b" stroke="#b07a1e" stroke-width="1.5"/>`;
  }
  if (!front && acc.includes('headphones')) {
    s += `<path d="M-70 400 Q0 446 70 400" stroke="#2a2a2e" stroke-width="10" fill="none" stroke-linecap="round"/>
      <rect x="-96" y="378" width="34" height="44" rx="14" fill="#2a2a2e"/><rect x="62" y="378" width="34" height="44" rx="14" fill="#2a2a2e"/>
      <rect x="-90" y="386" width="22" height="28" rx="9" fill="#e07a5f"/><rect x="68" y="386" width="22" height="28" rx="9" fill="#e07a5f"/>`;
  }
  return s;
}

/** Render a generic person by id (see PEOPLE). Returns the SVG markup (and mounts it into target). */
export function renderPerson(id, emotion = 'neutral', target, opts = {}) {
  const C = PEOPLE[id] || PEOPLE.jordan;
  if (!EMOTIONS.includes(emotion)) emotion = 'neutral';
  const k = `pp${id}`;
  const P = { k, L: -34, R: 34, EY: 262, eyeRx: 15, eyeRy: 16, lidW: 4.4, lash: C.lash, skin: C.skin, line: '#2e1a0e',
    brow: C.brow, browW: C.lash ? 5 : 7, browHalf: 16, mouth: '#9a3b38', tongue: '#e8857f', mouthY: 318,
    cheekX: 52, cheekY: 300, blush: C.lash ? 0.3 : 0.16, blushColor: '#e8705e', blushLine: '#c85a4a' };
  const fc = gFace(emotion, P);
  const h = { ...C.hair, gid: `${k}Hair` };
  const badge = C.badge ? `<rect x="88" y="470" width="66" height="22" rx="4" fill="#fffaf0" stroke="${C.top.line}" stroke-width="2"/>
    <text x="121" y="486" font-family="Nunito, sans-serif" font-size="11" font-weight="900" fill="${C.top.line}" text-anchor="middle">${C.badge}</text>` : '';
  const arm = emotion === 'thinking' ? gThinkingArm({ sleeve: C.top.c1, stroke: C.top.line, crease: C.top.c2, cuff: C.top.c2, cuffStroke: C.top.line, skin: C.skin, skinSh: C.skinSh }) : '';
  const svg = `<svg ${VB} class="scene-svg maya-svg person-svg ${opts.cls || ''}" data-emotion="${emotion}" aria-label="${C.name} (${emotion})" role="img">
  <defs>
    <linearGradient id="${k}Hair" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${C.hair.c[0]}"/><stop offset=".55" stop-color="${C.hair.c[1]}"/><stop offset="1" stop-color="${C.hair.c[2]}"/></linearGradient>
    <linearGradient id="${k}Iris" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="${C.iris[0]}"/><stop offset=".55" stop-color="${C.iris[1]}"/><stop offset="1" stop-color="${C.iris[2]}"/></linearGradient>
    <radialGradient id="${k}Face" cx=".5" cy=".42" r=".65"><stop offset="0" stop-color="${C.faceHi}"/><stop offset=".8" stop-color="${C.skin}"/><stop offset="1" stop-color="${C.skinSh}"/></radialGradient>
    <filter id="${k}Shadow" x="-20%" y="-10%" width="140%" height="130%"><feDropShadow dx="0" dy="10" stdDeviation="12" flood-color="#2e2a3a" flood-opacity=".26"/></filter>
  </defs>
  ${opts.call ? `<clipPath id="${k}Call"><rect x="560" y="60" width="480" height="440" rx="28"/></clipPath>
  <rect x="548" y="48" width="504" height="490" rx="34" fill="#2e2f36" opacity=".92"/>
  <rect x="560" y="60" width="480" height="440" rx="28" fill="#cfe3ea"/>
  <text x="800" y="526" font-family="Nunito, sans-serif" font-size="20" font-weight="900" fill="#fff" text-anchor="middle">📞 ${C.name} · Maintenance</text>
  <g clip-path="url(#${k}Call)">` : ''}
  <g transform="${opts.call ? 'translate(800 30) scale(.62)' : opts.at ? `translate(${opts.at[0]} ${opts.at[1]}) scale(${opts.at[2]})` : 'translate(770 0)'}">
   <g class="maya-breathe" filter="url(#${k}Shadow)">
    ${personBack(h)}
    <path d="M-24 318 L-24 400 Q0 420 24 400 L24 318 Z" fill="${C.skinSh}"/>
    ${personTop(C.top, P)}
    ${badge}
    ${personAcc(C.acc, P, false)}
    <g class="maya-head">
      <ellipse cx="-78" cy="268" rx="11" ry="17" fill="${C.skinSh}"/>
      <ellipse cx="78" cy="268" rx="11" ry="17" fill="${C.skinSh}"/>
      <path d="M-78 230 C-80 300 -40 346 0 352 C40 346 80 300 78 230 C78 172 40 150 0 150 C-40 150 -78 172 -78 230 Z" fill="url(#${k}Face)"/>
      ${fc.cheeks}
      ${fc.eyes}
      ${fc.brows}
      <path d="M2 292 q4 4 -1 7" stroke="${C.skinSh}" stroke-width="2.6" fill="none" stroke-linecap="round"/>
      <g class="maya-mouth">${fc.mouth}</g>
      ${personFront(h)}
      ${personAcc(C.acc, P, true)}
    </g>
    ${arm}
   </g>
   <g class="maya-fx">${fc.fx}</g>
  </g>
  ${opts.call ? '</g>' : ''}
</svg>`;
  return opts.markup ? svg : mountNpc(svg, target);
}

export const PEOPLE_IDS = Object.keys(PEOPLE);

// =====================================================================
// Bean & Leaf Café — part-time job (player is the cashier, Jordan orders)
// =====================================================================
function cafeMenuBoard(x, y) {
  const rows = [['Latte', '4.00'], ['Cappuccino', '4.00'], ['Americano', '3.00'], ['Mocha', '4.50'], ['Matcha latte', '4.50'], ['Hot chocolate', '3.50']];
  const extras = [['Medium', '+0.50'], ['Large', '+1.00'], ['Oat / soy milk', '+0.50'], ['Extra shot', '+0.75'], ['Vanilla', '+0.50']];
  const line = (r, i, x0, w) => `<text x="${x0}" y="${y + 92 + i * 34}" font-family="Nunito, sans-serif" font-size="21" font-weight="800" fill="#f4efe2">${r[0]}</text>
    <text x="${x0 + w}" y="${y + 92 + i * 34}" font-family="Nunito, sans-serif" font-size="21" font-weight="800" fill="#f2c46b" text-anchor="end">${r[1]}</text>`;
  return `<g>
    <rect x="${x - 10}" y="${y - 10}" width="660" height="330" rx="14" fill="#6e452c"/>
    <rect x="${x}" y="${y}" width="640" height="310" rx="8" fill="#2f3a34"/>
    <rect x="${x}" y="${y}" width="640" height="310" rx="8" fill="url(#cfChalk)" opacity=".5"/>
    <text x="${x + 320}" y="${y + 50}" font-family="Nunito, sans-serif" font-size="30" font-weight="900" fill="#f4efe2" text-anchor="middle">MENU · small size price</text>
    <path d="M${x + 120} ${y + 62} h400" stroke="#f2c46b" stroke-width="2.5" stroke-dasharray="6 8"/>
    ${rows.map((r, i) => line(r, i, x + 40, 260)).join('')}
    <path d="M${x + 330} ${y + 80} v200" stroke="#f4efe2" stroke-width="2" opacity=".35"/>
    ${extras.map((r, i) => line(r, i, x + 360, 240)).join('')}
  </g>`;
}

function cafeShelf(x, y) {
  let s = `<rect x="${x}" y="${y}" width="300" height="14" rx="3" fill="#8f5f3e"/><rect x="${x}" y="${y + 14}" width="300" height="5" fill="#6e452c"/>`;
  const cups = ['#e07a5f', '#f2cc8f', '#81b29a', '#3d405b', '#f4f1de', '#e07a5f'];
  cups.forEach((c, i) => {
    const cx = x + 26 + i * 48;
    s += `<path d="M${cx - 16} ${y - 34} h32 l-4 34 h-24 z" fill="${c}" stroke="#5a3a26" stroke-width="2"/><path d="M${cx + 16} ${y - 26} q12 2 8 14 q-3 6 -10 6" stroke="#5a3a26" stroke-width="3" fill="none"/>`;
  });
  return s;
}

function cafeBackground() {
  let bricks = '';
  for (let r = 0; r < 9; r++) {
    for (let c = -1; c < 11; c++) {
      const bx = 960 + c * 70 + (r % 2 ? 35 : 0);
      if (bx > 1600 || bx < 940) continue;
      bricks += `<rect x="${bx}" y="${110 + r * 54}" width="64" height="48" rx="4" fill="#c27a56" opacity="${0.55 + ((r * 7 + c * 3) % 5) * 0.08}"/>`;
    }
  }
  let planks = '';
  for (let x = 0; x < 1600; x += 120) planks += `<line x1="${x}" y1="640" x2="${f(800 + (x - 800) * 1.6)}" y2="900" stroke="#7a4e32" stroke-width="2" opacity=".35"/>`;
  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs>
    <linearGradient id="cfWall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f6e3c6"/><stop offset="1" stop-color="#ecd0a8"/></linearGradient>
    <linearGradient id="cfFloor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#b98455"/><stop offset="1" stop-color="#8f5f3e"/></linearGradient>
    <linearGradient id="cfWin" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#bfe3f0"/><stop offset="1" stop-color="#f6e7c8"/></linearGradient>
    <radialGradient id="cfChalk" cx=".5" cy=".4" r=".7"><stop offset="0" stop-color="#5a6a60"/><stop offset="1" stop-color="#2f3a34"/></radialGradient>
    <radialGradient id="cfLampGlow"><stop offset="0" stop-color="#fff3c8" stop-opacity=".8"/><stop offset=".5" stop-color="#ffe7b0" stop-opacity=".22"/><stop offset="1" stop-color="#ffe7b0" stop-opacity="0"/></radialGradient>
    <radialGradient id="cfWarm" cx=".5" cy=".25" r=".85"><stop offset="0" stop-color="#fff4d8" stop-opacity=".5"/><stop offset=".6" stop-color="#ffd9a0" stop-opacity=".06"/><stop offset="1" stop-color="#5b2f16" stop-opacity=".24"/></radialGradient>
  </defs>
  <rect width="1600" height="900" fill="url(#cfWall)"/>
  <rect x="940" y="100" width="660" height="500" fill="#e8b98e"/>
  ${bricks}
  <rect y="600" width="1600" height="40" fill="#d7ab7c"/>
  <rect y="640" width="1600" height="260" fill="url(#cfFloor)"/>
  ${planks}
  <rect y="636" width="1600" height="8" fill="#6e452c"/>
  <rect width="1600" height="70" fill="#d9b48e"/><rect y="70" width="1600" height="6" fill="#b98a62"/>
  <g transform="translate(40 150) scale(.8)">${cafeMenuBoard(0, 0)}</g>
  <g transform="translate(160 470)"><rect x="0" y="0" width="200" height="18" rx="4" fill="#6e452c"/><path d="M30 0 q-6 -40 12 -60 q12 30 -4 60 M100 0 q0 -50 0 -70 q14 34 0 70 M170 0 q8 -40 -8 -58 q-12 28 2 58" fill="#4f8a6e"/></g>
  ${cafeShelf(1100, 300)}${cafeShelf(1100, 450)}
  <g transform="translate(1200 180)">
    <ellipse cx="0" cy="0" rx="120" ry="46" fill="#4f8a6e"/>
    <text x="0" y="-4" font-family="Georgia, serif" font-size="28" font-weight="700" fill="#fdf6e8" text-anchor="middle">Bean &amp; Leaf</text>
    <text x="0" y="24" font-family="Nunito, sans-serif" font-size="15" font-weight="800" fill="#f2cc8f" text-anchor="middle">CAFÉ · since 1998</text>
  </g>
  ${[300, 760, 1300].map((cx) => `<ellipse cx="${cx}" cy="190" rx="190" ry="110" fill="url(#cfLampGlow)"/><line x1="${cx}" y1="0" x2="${cx}" y2="96" stroke="#4a3a30" stroke-width="3"/>
    <path d="M${cx - 28} 130 Q${cx} 80 ${cx + 28} 130 Z" fill="#3d405b"/><ellipse cx="${cx}" cy="131" rx="14" ry="6" fill="#fff6d6"/>`).join('')}
  <rect width="1600" height="900" fill="url(#cfWarm)"/>
</svg>`;
}

function cafeCounter() {
  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs>
    <linearGradient id="cfTop" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e9d8bf"/><stop offset="1" stop-color="#cdb594"/></linearGradient>
    <linearGradient id="cfFront" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8f5f3e"/><stop offset="1" stop-color="#5e3a24"/></linearGradient>
    <linearGradient id="cfSteel" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#a9b0b6"/><stop offset=".5" stop-color="#e3e7ea"/><stop offset="1" stop-color="#8e959b"/></linearGradient>
    <linearGradient id="cfScreen" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7ee0cf"/><stop offset="1" stop-color="#2fa597"/></linearGradient>
    <filter id="cfShadow" x="-10%" y="-30%" width="120%" height="160%"><feDropShadow dx="0" dy="-6" stdDeviation="10" flood-color="#3b2214" flood-opacity=".35"/></filter>
  </defs>
  <g filter="url(#cfShadow)">
    <polygon points="300,604 1300,604 1340,640 260,640" fill="url(#cfTop)"/>
    <rect x="260" y="640" width="1080" height="260" fill="url(#cfFront)"/>
  </g>
  ${Array.from({ length: 10 }, (_, i) => `<rect x="${290 + i * 106}" y="660" width="90" height="240" rx="4" fill="#6e452c" opacity=".45"/>`).join('')}
  <circle cx="800" cy="770" r="54" fill="#fdf6e8" opacity=".92"/>
  <path d="M800 742 c-26 10 -30 44 0 58 c30 -14 26 -48 0 -58 z" fill="#4f8a6e"/><path d="M800 746 v52" stroke="#fdf6e8" stroke-width="3"/>
  <!-- espresso machine -->
  <g>
    <rect x="330" y="470" width="220" height="136" rx="12" fill="url(#cfSteel)" stroke="#6e757b" stroke-width="2"/>
    <rect x="346" y="486" width="188" height="36" rx="6" fill="#3d405b"/>
    <circle cx="380" cy="504" r="9" fill="#f2cc8f"/><circle cx="410" cy="504" r="9" fill="#e07a5f"/>
    <rect x="380" y="530" width="30" height="20" rx="4" fill="#3a3a3f"/><rect x="460" y="530" width="30" height="20" rx="4" fill="#3a3a3f"/>
    <path d="M395 550 v14 M475 550 v14" stroke="#3a3a3f" stroke-width="6"/>
    <path d="M380 580 h30 l-3 24 h-24 z M460 580 h30 l-3 24 h-24 z" fill="#fdf6e8" stroke="#8f5f3e" stroke-width="2"/>
  </g>
  <!-- cups -->
  <g>
    ${[620, 670, 720].map((x, i) => `<path d="M${x - 18 + i * 2} ${560 - i * 8} h${36 - i * 4} l-5 ${44 + i * 8} h-${26 - i * 4} z" fill="#fdf6e8" stroke="#8f5f3e" stroke-width="2"/><rect x="${x - 16 + i * 2}" y="${576 - i * 4}" width="${32 - i * 4}" height="10" fill="#4f8a6e"/>`).join('')}
  </g>
  <!-- tip jar -->
  <g>
    <path d="M900 540 h60 v62 q0 8 -8 8 h-44 q-8 0 -8 -8 z" fill="#dff1f5" fill-opacity=".55" stroke="#8fb8c4" stroke-width="3"/>
    <rect x="910" y="574" width="40" height="22" fill="#81b29a" transform="rotate(-8 930 585)"/><circle cx="925" cy="596" r="7" fill="#e8c77a"/>
    <rect x="904" y="552" width="52" height="16" rx="3" fill="#fdf6e8"/><text x="930" y="565" font-family="Nunito, sans-serif" font-size="11" font-weight="900" fill="#6e452c" text-anchor="middle">TIPS</text>
  </g>
  <!-- register -->
  <g>
    <rect x="1040" y="560" width="190" height="46" rx="8" fill="#5a5f66"/>
    <rect x="1128" y="510" width="12" height="52" fill="#4a4f56"/>
    <rect x="1072" y="446" width="128" height="70" rx="8" fill="#3a3e44"/>
    <rect x="1080" y="454" width="112" height="54" rx="4" fill="url(#cfScreen)"/>
    <text x="1136" y="478" font-family="Nunito, sans-serif" font-size="13" font-weight="900" fill="#0f3d38" text-anchor="middle">ORDER #42</text>
    <text x="1136" y="498" font-family="Nunito, sans-serif" font-size="12" font-weight="800" fill="#0f3d38" text-anchor="middle">Total: $ ?</text>
  </g>
</svg>`;
}

// =====================================================================
// FixIt Phone Repair — phone emergency (Alex)
// =====================================================================
function phoneOnWall(x, y, c, r = 0) {
  return `<g transform="translate(${x} ${y}) rotate(${r})"><rect x="-16" y="-30" width="32" height="60" rx="6" fill="#2e2f36"/>
    <rect x="-13" y="-25" width="26" height="48" rx="3" fill="${c}"/><circle cx="0" cy="26" r="2" fill="#666"/></g>`;
}

function repairBackground() {
  let pegs = '';
  for (let y = 150; y < 560; y += 34) for (let x = 990; x < 1580; x += 34) pegs += `<circle cx="${x}" cy="${y}" r="3" fill="#c9b79a"/>`;
  const screens = ['#7ec8e3', '#b8e0d2', '#f6c28b', '#d6a2e8', '#9ad0f5', '#f7d794'];
  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs>
    <linearGradient id="rpWall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#eef3f1"/><stop offset="1" stop-color="#dbe6e2"/></linearGradient>
    <linearGradient id="rpFloor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#c8ced3"/><stop offset="1" stop-color="#9aa3ab"/></linearGradient>
    <radialGradient id="rpWarm" cx=".5" cy=".3" r=".85"><stop offset="0" stop-color="#ffffff" stop-opacity=".35"/><stop offset="1" stop-color="#2a3a44" stop-opacity=".22"/></radialGradient>
  </defs>
  <rect width="1600" height="900" fill="url(#rpWall)"/>
  <rect y="640" width="1600" height="260" fill="url(#rpFloor)"/>
  ${Array.from({ length: 17 }, (_, i) => `<line x1="${i * 100}" y1="640" x2="${f(800 + (i * 100 - 800) * 1.7)}" y2="900" stroke="#8a939b" stroke-width="2" opacity=".35"/>`).join('')}
  <rect y="600" width="1600" height="40" fill="#b9c4c9"/><rect y="636" width="1600" height="6" fill="#7d8a91"/>
  <rect width="1600" height="70" fill="#cfd9d6"/><rect y="70" width="1600" height="6" fill="#a9b7b3"/>
  <!-- logo -->
  <g transform="translate(250 190)">
    <rect x="-190" y="-70" width="380" height="140" rx="18" fill="#2f6b9a"/>
    <path d="M-140 -26 l24 -24 l14 14 l-24 24 z M-116 -2 l40 40" stroke="#f6c28b" stroke-width="10" stroke-linecap="round" fill="none"/>
    <text x="30" y="0" font-family="Nunito, sans-serif" font-size="56" font-weight="900" fill="#fff" text-anchor="middle">FixIt</text>
    <text x="30" y="40" font-family="Nunito, sans-serif" font-size="20" font-weight="800" fill="#bfe0f5" text-anchor="middle">PHONE REPAIR</text>
  </g>
  <!-- price board -->
  <g transform="translate(70 320)">
    <rect width="380" height="230" rx="12" fill="#fff" stroke="#9fb3bf" stroke-width="3"/>
    <text x="190" y="44" font-family="Nunito, sans-serif" font-size="26" font-weight="900" fill="#2f6b9a" text-anchor="middle">Repairs from</text>
    ${[['Screen', '$89'], ['Battery', '$49'], ['Water damage', '$99'], ['Express (today)', '+ $30~50']].map((r, i) => `
      <text x="30" y="${90 + i * 38}" font-family="Nunito, sans-serif" font-size="22" font-weight="800" fill="#33434c">${r[0]}</text>
      <text x="350" y="${90 + i * 38}" font-family="Nunito, sans-serif" font-size="22" font-weight="900" fill="#d9643a" text-anchor="end">${r[1]}</text>`).join('')}
  </g>
  <!-- pegboard with phones and cables -->
  <rect x="970" y="130" width="620" height="440" rx="10" fill="#e8dcc6"/>${pegs}
  ${screens.map((c, i) => phoneOnWall(1040 + (i % 3) * 90, 220 + Math.floor(i / 3) * 110, c, (i % 2 ? 4 : -4))).join('')}
  <path d="M1330 180 q40 80 0 150 q-40 70 10 140" stroke="#2e2f36" stroke-width="5" fill="none"/>
  <path d="M1400 180 q-30 90 20 160 q40 60 0 130" stroke="#e07a5f" stroke-width="5" fill="none"/>
  <g transform="translate(1500 300)"><rect x="-40" y="-60" width="80" height="120" rx="10" fill="#fff" stroke="#9fb3bf" stroke-width="3"/>
    <text x="0" y="-18" font-family="Nunito, sans-serif" font-size="16" font-weight="900" fill="#2f6b9a" text-anchor="middle">CASES</text>
    <rect x="-24" y="0" width="20" height="40" rx="4" fill="#81b29a"/><rect x="4" y="0" width="20" height="40" rx="4" fill="#f2cc8f"/></g>
  ${[400, 800, 1250].map((cx) => `<rect x="${cx - 90}" y="22" width="180" height="12" rx="6" fill="#fff"/>`).join('')}
  <rect width="1600" height="900" fill="url(#rpWarm)"/>
</svg>`;
}

function repairCounter() {
  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs>
    <linearGradient id="rpTop" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f4f6f7"/><stop offset="1" stop-color="#cfd6da"/></linearGradient>
    <linearGradient id="rpFront" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2f6b9a"/><stop offset="1" stop-color="#1f4a6b"/></linearGradient>
    <filter id="rpShadow" x="-10%" y="-30%" width="120%" height="160%"><feDropShadow dx="0" dy="-6" stdDeviation="10" flood-color="#1a2a33" flood-opacity=".3"/></filter>
  </defs>
  <g filter="url(#rpShadow)">
    <polygon points="300,604 1300,604 1340,640 260,640" fill="url(#rpTop)"/>
    <rect x="260" y="640" width="1080" height="260" fill="url(#rpFront)"/>
  </g>
  <text x="800" y="790" font-family="Nunito, sans-serif" font-size="44" font-weight="900" fill="#fff" opacity=".9" text-anchor="middle">FixIt</text>
  <!-- repair mat with the broken phone -->
  <rect x="560" y="572" width="300" height="36" rx="6" fill="#3a8a6e"/>
  <g transform="translate(700 588) rotate(-80)"><rect x="-14" y="-40" width="28" height="80" rx="6" fill="#2e2f36"/>
    <rect x="-11" y="-35" width="22" height="66" rx="3" fill="#1c2530"/>
    <path d="M-8 -20 l10 12 l-4 10 l12 14 M2 -8 l9 -6" stroke="#cfe6f5" stroke-width="1.5" fill="none"/></g>
  <path d="M760 600 l40 -14 M770 606 l36 -4" stroke="#9aa3ab" stroke-width="5" stroke-linecap="round"/>
  <!-- laptop -->
  <g><path d="M1000 606 h220 l-14 -10 h-192 z" fill="#9aa3ab"/>
    <rect x="1024" y="470" width="172" height="126" rx="8" fill="#3a3e44"/><rect x="1032" y="478" width="156" height="108" rx="4" fill="#bfe0f5"/>
    <text x="1110" y="522" font-family="Nunito, sans-serif" font-size="14" font-weight="900" fill="#1f4a6b" text-anchor="middle">TICKET</text>
    <rect x="1050" y="534" width="120" height="8" rx="3" fill="#7ec8e3"/><rect x="1050" y="550" width="90" height="8" rx="3" fill="#7ec8e3"/></g>
  <!-- parts tray -->
  <g><rect x="360" y="570" width="150" height="38" rx="6" fill="#e8dcc6" stroke="#b59f7c" stroke-width="2"/>
    ${[380, 410, 440, 470].map((x, i) => `<circle cx="${x + 8}" cy="589" r="${5 + (i % 2) * 2}" fill="${['#9aa3ab', '#f2cc8f', '#2e2f36', '#e07a5f'][i]}"/>`).join('')}</g>
</svg>`;
}

// =====================================================================
// Student Services — emergency loan (Ms. Harper)
// =====================================================================
function officeBackground() {
  const notes = [['#f2cc8f', -4], ['#a8c6e8', 3], ['#f4a6b8', -2], ['#b8e0d2', 5], ['#fffaf0', -3], ['#f2cc8f', 2]];
  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs>
    <linearGradient id="ofWall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e6eef0"/><stop offset="1" stop-color="#d2dfe0"/></linearGradient>
    <linearGradient id="ofFloor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9a8a78"/><stop offset="1" stop-color="#6e604e"/></linearGradient>
    <linearGradient id="ofWin" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#a8d0ea"/><stop offset="1" stop-color="#dcefd8"/></linearGradient>
    <radialGradient id="ofWarm" cx=".5" cy=".3" r=".9"><stop offset="0" stop-color="#fff8e0" stop-opacity=".35"/><stop offset="1" stop-color="#2a3a44" stop-opacity=".2"/></radialGradient>
  </defs>
  <rect width="1600" height="900" fill="url(#ofWall)"/>
  <rect y="640" width="1600" height="260" fill="url(#ofFloor)"/>
  ${Array.from({ length: 9 }, (_, i) => `<line x1="0" y1="${660 + i * 28}" x2="1600" y2="${660 + i * 28}" stroke="#4e4232" stroke-width="2" opacity=".25"/>`).join('')}
  <rect y="628" width="1600" height="12" fill="#b9c4c4"/>
  <!-- sign -->
  <g transform="translate(800 92)"><rect x="-260" y="-44" width="520" height="88" rx="14" fill="#3f6a8a"/>
    <text y="-4" font-family="Nunito, sans-serif" font-size="36" font-weight="900" fill="#fffaf0" text-anchor="middle">STUDENT SERVICES</text>
    <text y="28" font-family="Nunito, sans-serif" font-size="18" font-weight="800" fill="#bfe0f5" text-anchor="middle">Here to help · Room 104</text></g>
  <!-- window with trees -->
  <g><rect x="90" y="170" width="340" height="300" rx="10" fill="#7a6a58"/><rect x="104" y="184" width="312" height="272" rx="4" fill="url(#ofWin)"/>
    <circle cx="190" cy="380" r="70" fill="#81b29a"/><circle cx="330" cy="400" r="60" fill="#6e9a7e"/>
    <path d="M260 184 v272 M104 320 h312" stroke="#7a6a58" stroke-width="10"/></g>
  <!-- bulletin board -->
  <g><rect x="1110" y="180" width="400" height="280" rx="10" fill="#c99a68" stroke="#8f6544" stroke-width="8"/>
    ${notes.map(([c, r], i) => `<g transform="translate(${1170 + (i % 3) * 125} ${240 + Math.floor(i / 3) * 120}) rotate(${r})"><rect x="-48" y="-40" width="96" height="84" fill="${c}"/>
      <circle cy="-34" r="6" fill="#e07a5f"/><rect x="-34" y="-14" width="68" height="6" fill="#33434c" opacity=".3"/><rect x="-34" y="2" width="50" height="6" fill="#33434c" opacity=".3"/></g>`).join('')}
    <text x="1310" y="208" font-family="Nunito, sans-serif" font-size="18" font-weight="900" fill="#5a3a28" text-anchor="middle">JOBS · HOUSING · HELP</text></g>
  <!-- bookshelf and plant -->
  <g><rect x="500" y="300" width="160" height="330" fill="#8f6544"/>
    ${[340, 430, 520].map((y) => `<rect x="508" y="${y}" width="144" height="8" fill="#6a4a32"/>`).join('')}
    ${[0, 1, 2].map((r) => [0, 1, 2, 3, 4].map((k) => `<rect x="${516 + k * 26}" y="${282 + r * 90 + 10}" width="20" height="${48 + (k % 2) * 8}" fill="${['#e07a5f', '#3f6a8a', '#f2cc8f', '#81b29a', '#7a8ad0'][(k + r) % 5]}" transform="translate(0 ${-(k % 2) * 8})"/>`).join('')).join('')}</g>
  <g transform="translate(980 630)"><path d="M-36 0 l8 -60 h56 l8 60 z" fill="#d9643a"/>
    <path d="M0 -60 q-50 -60 -30 -130 M0 -60 q10 -80 50 -120 M0 -60 q40 -40 70 -60 M0 -60 q-60 -10 -80 -40" stroke="#5e7f48" stroke-width="10" fill="none" stroke-linecap="round"/></g>
  <!-- clock -->
  <g transform="translate(800 230)"><circle r="44" fill="#fffaf0" stroke="#3f6a8a" stroke-width="6"/><path d="M0 0 v-28 M0 0 l20 10" stroke="#33434c" stroke-width="5" stroke-linecap="round"/></g>
  <rect width="1600" height="900" fill="url(#ofWarm)"/>
</svg>`;
}

function officeDesk() {
  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs>
    <linearGradient id="ofTop" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#c99a68"/><stop offset="1" stop-color="#a87a4c"/></linearGradient>
    <linearGradient id="ofFront" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8f6544"/><stop offset="1" stop-color="#6a4a32"/></linearGradient>
    <filter id="ofShadow" x="-10%" y="-30%" width="120%" height="160%"><feDropShadow dx="0" dy="-6" stdDeviation="10" flood-color="#2a1a10" flood-opacity=".3"/></filter>
  </defs>
  <g filter="url(#ofShadow)">
    <polygon points="300,604 1300,604 1340,640 260,640" fill="url(#ofTop)"/>
    <rect x="260" y="640" width="1080" height="260" fill="url(#ofFront)"/>
  </g>
  <!-- loan form and pen -->
  <g transform="translate(640 590) rotate(-4)"><rect x="-80" y="-28" width="160" height="56" rx="4" fill="#fffaf0" stroke="#b9ab92" stroke-width="2"/>
    <text y="-6" font-family="Nunito, sans-serif" font-size="14" font-weight="900" fill="#3f6a8a" text-anchor="middle">LOAN FORM</text>
    <rect x="-60" y="4" width="120" height="5" fill="#b9c4c9"/><rect x="-60" y="14" width="80" height="5" fill="#b9c4c9"/></g>
  <path d="M740 600 l60 -18" stroke="#33434c" stroke-width="6" stroke-linecap="round"/>
  <!-- mug and name plate -->
  <g transform="translate(470 590)"><rect x="-22" y="-34" width="44" height="40" rx="8" fill="#81b29a"/><path d="M22 -24 q18 4 0 20" stroke="#81b29a" stroke-width="6" fill="none"/></g>
  <g transform="translate(1080 592)"><path d="M-90 10 l10 -34 h160 l10 34 z" fill="#3f6a8a"/>
    <text y="0" font-family="Nunito, sans-serif" font-size="18" font-weight="900" fill="#fffaf0" text-anchor="middle">MS. HARPER</text></g>
  <text x="800" y="790" font-family="Nunito, sans-serif" font-size="40" font-weight="900" fill="#fffaf0" opacity=".85" text-anchor="middle">STUDENT SERVICES</text>
</svg>`;
}

// =====================================================================
// Dorm room — leak emergency (Morgan on the phone)
// =====================================================================
function dormBackground() {
  let drops = '';
  for (let i = 0; i < 5; i++) drops += `<path d="M${1440 + i * 3} ${250 + i * 70} q-7 12 0 18 q7 -6 0 -18 z" fill="#7ec8e3" opacity=".9"/>`;
  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs>
    <linearGradient id="dmWall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f3e6d6"/><stop offset="1" stop-color="#e5d0b8"/></linearGradient>
    <linearGradient id="dmFloor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#b98a62"/><stop offset="1" stop-color="#8f6544"/></linearGradient>
    <linearGradient id="dmWin" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9fb6c8"/><stop offset="1" stop-color="#c9d6de"/></linearGradient>
    <radialGradient id="dmWarm" cx=".5" cy=".3" r=".9"><stop offset="0" stop-color="#fff4d8" stop-opacity=".35"/><stop offset="1" stop-color="#3a2a20" stop-opacity=".25"/></radialGradient>
  </defs>
  <rect width="1600" height="900" fill="url(#dmWall)"/>
  <rect y="640" width="1600" height="260" fill="url(#dmFloor)"/>
  ${Array.from({ length: 9 }, (_, i) => `<line x1="0" y1="${660 + i * 28}" x2="1600" y2="${660 + i * 28}" stroke="#7a5236" stroke-width="2" opacity=".3"/>`).join('')}
  <rect y="630" width="1600" height="12" fill="#c9a27e"/>
  <!-- ceiling stain + drips -->
  <ellipse cx="1450" cy="30" rx="150" ry="40" fill="#b99e7e" opacity=".55"/><ellipse cx="1444" cy="26" rx="90" ry="24" fill="#a58866" opacity=".5"/>
  ${drops}
  <!-- bucket and puddle -->
  <ellipse cx="1460" cy="790" rx="150" ry="26" fill="#7ec8e3" opacity=".45"/>
  <path d="M1410 680 h100 l-10 100 h-80 z" fill="#e07a5f" stroke="#a84e36" stroke-width="3"/><ellipse cx="1460" cy="680" rx="50" ry="10" fill="#7ec8e3"/>
  <!-- rainy window -->
  <g><rect x="80" y="140" width="360" height="330" rx="10" fill="#8f6544"/>
    <rect x="96" y="156" width="328" height="298" rx="4" fill="url(#dmWin)"/>
    ${Array.from({ length: 14 }, (_, i) => `<line x1="${110 + i * 22}" y1="${170 + (i % 4) * 60}" x2="${100 + i * 22}" y2="${200 + (i % 4) * 60}" stroke="#fff" stroke-width="2" opacity=".6"/>`).join('')}
    <path d="M260 156 v298 M96 300 h328" stroke="#8f6544" stroke-width="10"/></g>
  <!-- bed -->
  <g><rect x="40" y="520" width="520" height="120" rx="14" fill="#7a8ad0"/><rect x="40" y="500" width="520" height="40" rx="14" fill="#fdf6e8"/>
    <rect x="60" y="470" width="150" height="50" rx="20" fill="#fffaf0" stroke="#d8c8b0" stroke-width="2"/></g>
  <!-- poster + shelf -->
  <rect x="560" y="150" width="170" height="220" rx="6" fill="#81b29a"/><circle cx="645" cy="240" r="50" fill="#f2cc8f"/>
  <text x="645" y="340" font-family="Nunito, sans-serif" font-size="22" font-weight="900" fill="#fff" text-anchor="middle">HELLO!</text>
  <rect x="1110" y="250" width="200" height="12" rx="3" fill="#8f6544"/>
  ${['#e07a5f', '#3d405b', '#f2cc8f', '#81b29a'].map((c, i) => `<rect x="${1122 + i * 26}" y="${190 + (i % 2) * 8}" width="22" height="${60 - (i % 2) * 8}" fill="${c}"/>`).join('')}
  <rect width="1600" height="900" fill="url(#dmWarm)"/>
</svg>`;
}

function dormCounter() {
  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs><linearGradient id="dmDesk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d8b48a"/><stop offset="1" stop-color="#a87e58"/></linearGradient>
    <filter id="dmShadow" x="-10%" y="-30%" width="120%" height="160%"><feDropShadow dx="0" dy="-6" stdDeviation="10" flood-color="#3b2214" flood-opacity=".3"/></filter></defs>
  <g filter="url(#dmShadow)"><rect x="300" y="610" width="1000" height="40" rx="6" fill="url(#dmDesk)"/>
    <rect x="320" y="650" width="960" height="250" fill="#8f6544"/></g>
  <!-- phone on speaker -->
  <g transform="translate(560 600)"><rect x="-40" y="-14" width="80" height="20" rx="6" fill="#2e2f36"/>
    <path d="M50 -20 q10 10 0 20 M62 -28 q18 18 0 36" stroke="#4f8a6e" stroke-width="4" fill="none" stroke-linecap="round"/>
    <text x="0" y="-26" font-family="Nunito, sans-serif" font-size="14" font-weight="900" fill="#4f8a6e" text-anchor="middle">📞 On call</text></g>
  <!-- power strip near puddle -->
  <g transform="translate(1060 598)"><rect x="-70" y="-10" width="140" height="22" rx="6" fill="#f4f6f7" stroke="#9aa3ab" stroke-width="2"/>
    ${[-44, -14, 16, 46].map((x) => `<rect x="${x - 6}" y="-4" width="12" height="10" rx="2" fill="#3a3e44"/>`).join('')}
    <path d="M70 0 q40 10 60 40" stroke="#f4f6f7" stroke-width="6" fill="none"/>
    <ellipse cx="30" cy="16" rx="60" ry="7" fill="#7ec8e3" opacity=".6"/></g>
  <!-- wet textbooks -->
  <g transform="translate(780 590)"><rect x="-60" y="-8" width="120" height="22" rx="3" fill="#3d405b"/><rect x="-54" y="-26" width="110" height="20" rx="3" fill="#e07a5f"/>
    <path d="M-50 -14 q20 6 40 0" stroke="#7ec8e3" stroke-width="3" fill="none"/></g>
</svg>`;
}


// =====================================================================
// Group scenes (party, group work): several PEOPLE on stage at once
// =====================================================================
function stringLights(y0, sag, n, seed) {
  const rng = rngFrom(seed);
  const cols = ['#f2cc8f', '#e07a5f', '#81b29a', '#f6ae2d', '#a8c6e8'];
  let s = `<path d="M-20 ${y0} Q400 ${y0 + sag} 800 ${y0} Q1200 ${y0 + sag} 1620 ${y0}" stroke="#4a3a30" stroke-width="3" fill="none"/>`;
  for (let i = 0; i < n; i++) {
    const t = (i + 0.5) / n, half = t < 0.5 ? t * 2 : (t - 0.5) * 2;
    const x = -20 + t * 1640, y = y0 + sag * 2 * half * (1 - half) * 2 * 0.5 + 6;
    const c = pick(rng, cols);
    s += `<circle cx="${f(x)}" cy="${f(y + 10)}" r="18" fill="${c}" opacity=".22"/><ellipse cx="${f(x)}" cy="${f(y + 10)}" rx="7" ry="10" fill="${c}"/>`;
  }
  return s;
}

function partyBackground(banner = 'INTERNATIONAL MIXER') {
  const fs = banner.length > 20 ? 32 : 38;
  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs>
    <linearGradient id="ptWall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5b4a6e"/><stop offset="1" stop-color="#7a5f78"/></linearGradient>
    <linearGradient id="ptFloor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9a6c4c"/><stop offset="1" stop-color="#6e4a32"/></linearGradient>
    <linearGradient id="ptSky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1e2a4a"/><stop offset="1" stop-color="#3e4a74"/></linearGradient>
    <radialGradient id="ptGlow" cx=".5" cy=".35" r=".8"><stop offset="0" stop-color="#ffe2b0" stop-opacity=".32"/><stop offset="1" stop-color="#2a1a2a" stop-opacity=".3"/></radialGradient>
  </defs>
  <rect width="1600" height="900" fill="url(#ptWall)"/>
  <rect y="640" width="1600" height="260" fill="url(#ptFloor)"/>
  ${Array.from({ length: 9 }, (_, i) => `<line x1="0" y1="${660 + i * 28}" x2="1600" y2="${660 + i * 28}" stroke="#4e3222" stroke-width="2" opacity=".3"/>`).join('')}
  <rect y="630" width="1600" height="12" fill="#8a6a5a"/>
  <!-- night window with moon -->
  <g><rect x="70" y="150" width="330" height="320" rx="10" fill="#4a3a30"/>
    <rect x="86" y="166" width="298" height="288" rx="4" fill="url(#ptSky)"/>
    <circle cx="300" cy="230" r="34" fill="#fdf3d0"/><circle cx="314" cy="222" r="30" fill="#2a3658"/>
    ${[[130, 210], [190, 300], [250, 380], [340, 330], [150, 410]].map(([x, y]) => `<circle cx="${x}" cy="${y}" r="3" fill="#fff" opacity=".8"/>`).join('')}
    <path d="M235 166 v288 M86 310 h298" stroke="#4a3a30" stroke-width="10"/></g>
  <!-- banner -->
  <g><path d="M520 70 h560 l-20 40 l20 40 h-560 l20 -40 z" fill="#e07a5f"/>
    <text x="800" y="122" font-family="Nunito, sans-serif" font-size="${fs}" font-weight="900" fill="#fffaf0" text-anchor="middle" letter-spacing="2">${xmlEsc(banner)}</text></g>
  <!-- flags garland -->
  ${Array.from({ length: 12 }, (_, i) => `<path d="M${470 + i * 56} 176 l26 0 l-13 30 z" fill="${['#f2cc8f', '#81b29a', '#e07a5f', '#a8c6e8'][i % 4]}"/>`).join('')}
  <path d="M460 176 Q800 196 1140 176" stroke="#f3e6d6" stroke-width="2" fill="none"/>
  <!-- couch on the right -->
  <g><rect x="1220" y="470" width="360" height="90" rx="24" fill="#3f6a8a"/><rect x="1200" y="530" width="400" height="110" rx="22" fill="#4f7ea0"/>
    <rect x="1250" y="500" width="90" height="60" rx="14" fill="#f2cc8f"/><rect x="1450" y="500" width="90" height="60" rx="14" fill="#e07a5f"/></g>
  <!-- floor lamp -->
  <g><path d="M1150 640 v-330" stroke="#3a2a20" stroke-width="6"/><path d="M1110 310 h80 l-16 -60 h-48 z" fill="#f6dfa8"/>
    <ellipse cx="1150" cy="330" rx="120" ry="60" fill="#ffe8b0" opacity=".18"/><ellipse cx="1150" cy="642" rx="40" ry="8" fill="#3a2a20"/></g>
  <!-- speaker with music notes -->
  <g><rect x="440" y="470" width="80" height="170" rx="10" fill="#2e2f36"/><circle cx="480" cy="520" r="18" fill="#4a4b54"/><circle cx="480" cy="590" r="28" fill="#4a4b54"/>
    <text x="540" y="450" font-size="34" fill="#f2cc8f" opacity=".8">♪</text><text x="500" y="410" font-size="26" fill="#a8c6e8" opacity=".7">♫</text></g>
  ${stringLights(40, 50, 22, 31)}
  <rect width="1600" height="900" fill="url(#ptGlow)"/>
</svg>`;
}

function partyCounter() {
  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs><filter id="ptShadow" x="-10%" y="-30%" width="120%" height="160%"><feDropShadow dx="0" dy="-6" stdDeviation="10" flood-color="#2a1420" flood-opacity=".3"/></filter></defs>
  <g filter="url(#ptShadow)"><rect x="180" y="740" width="1240" height="34" rx="8" fill="#fdf6e8"/>
    <path d="M190 774 h1220 l-10 126 h-1200 z" fill="#e07a5f"/>
    ${Array.from({ length: 12 }, (_, i) => `<path d="M${200 + i * 102} 774 q51 40 102 0" fill="#c8634a" opacity=".5"/>`).join('')}</g>
  <!-- rice pot -->
  <g transform="translate(420 740)"><path d="M-80 -6 h160 l-12 -70 h-136 z" fill="#3d405b"/><ellipse cx="0" cy="-76" rx="70" ry="14" fill="#e8743b"/>
    ${[-40, -15, 12, 38].map((x) => `<circle cx="${x}" cy="-80" r="6" fill="#f6ae2d"/>`).join('')}
    <path d="M-20 -100 q6 -16 0 -30 M14 -100 q6 -16 0 -30" stroke="#fff" stroke-width="3" fill="none" opacity=".5"/></g>
  <!-- chips bowl -->
  <g transform="translate(700 740)"><path d="M-70 -40 q70 60 140 0 z" fill="#81b29a"/>${[-40, -12, 18, 44].map((x) => `<path d="M${x} -40 l14 -18 l10 20 z" fill="#f2cc8f"/>`).join('')}</g>
  <!-- cups -->
  ${[920, 990, 1060].map((x, i) => `<g transform="translate(${x} 740)"><path d="M-20 0 l-6 -62 h52 l-6 62 z" fill="${['#e07a5f', '#a8c6e8', '#f2cc8f'][i]}"/><rect x="-26" y="-66" width="52" height="8" rx="3" fill="#fffaf0"/></g>`).join('')}
  <!-- pizza box -->
  <g transform="translate(1250 740)"><rect x="-110" y="-24" width="220" height="24" rx="4" fill="#d8b48a"/><path d="M-100 -24 l100 -40 l100 40 z" fill="#f2cc8f"/>
    ${[[-30, -36], [20, -40], [50, -30]].map(([x, y]) => `<circle cx="${x}" cy="${y}" r="7" fill="#c8634a"/>`).join('')}</g>
</svg>`;
}

function groupworkCounter() {
  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs><linearGradient id="gwTable" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d8b48a"/><stop offset="1" stop-color="#a87e58"/></linearGradient>
    <filter id="gwShadow" x="-10%" y="-30%" width="120%" height="160%"><feDropShadow dx="0" dy="-6" stdDeviation="10" flood-color="#3b2214" flood-opacity=".3"/></filter></defs>
  <g filter="url(#gwShadow)"><ellipse cx="800" cy="800" rx="720" ry="80" fill="url(#gwTable)"/><rect x="80" y="800" width="1440" height="100" fill="#8f6544"/></g>
  <!-- task card -->
  <g transform="translate(800 778) rotate(-3)"><rect x="-120" y="-34" width="240" height="64" rx="6" fill="#fffaf0" stroke="#d8c8b0" stroke-width="2"/>
    <text x="0" y="-8" font-family="Nunito, sans-serif" font-size="17" font-weight="900" fill="#3d405b" text-anchor="middle">TASK CARD</text>
    <text x="0" y="16" font-family="Nunito, sans-serif" font-size="13" font-weight="700" fill="#6b6f80" text-anchor="middle">small budget · by next summer</text></g>
  <!-- laptop, notebooks, pens -->
  <g transform="translate(440 790)"><path d="M-90 0 h180 l14 18 h-208 z" fill="#9aa3ab"/><rect x="-80" y="-90" width="160" height="90" rx="6" fill="#3a3e44"/><rect x="-70" y="-80" width="140" height="70" fill="#81b29a"/></g>
  <g transform="translate(1150 786) rotate(6)"><rect x="-70" y="-18" width="140" height="36" rx="4" fill="#e07a5f"/><rect x="-62" y="-26" width="130" height="30" rx="4" fill="#f2cc8f"/></g>
  <path d="M960 790 l70 -14" stroke="#3d405b" stroke-width="6" stroke-linecap="round"/>
</svg>`;
}

/** Who stands where in a group scene (art ids, left to right). */
export const GROUP_CAST = { party: ['sofia', 'kofi', 'hana'], groupwork: ['kofi', 'sofia', 'hana'] };
const GROUP_AT = [[330, 180, 0.76], [680, 160, 0.76], [1030, 180, 0.76]];  // shifted left: the HUD sits on the right

/** Render a whole group: emotions = { id: emotion }, speaking = art id of the current speaker (or null). */
export function renderGroup(sceneId, emotions = {}, speaking = null, target) {
  const ids = GROUP_CAST[sceneId] || [];
  const svg = ids.map((id, i) => renderPerson(id, emotions[id] || 'neutral', null, {
    at: GROUP_AT[i], markup: true,
    cls: `group-svg ${!speaking ? '' : id === speaking ? 'speaking' : 'listening'}`,
  })).join('');
  return mountNpc(svg, target);
}

/** Scenes whose NPC is a generic person from PEOPLE. */
const SCENE_PEOPLE = { cafe: 'jordan', phone: 'alex', dorm: 'morgan', date: 'sofia', loan: 'harper' };

/** The date partner comes from the save file: the server sends `person` with the scene. */
export function setScenePerson(sceneId, id) {
  if (PEOPLE[id]) SCENE_PEOPLE[sceneId] = id;
}

function lakeBackground() {
  const rng = rngFrom(41);
  let sparkles = '';
  for (let i = 0; i < 26; i++) {
    const x = between(rng, 560, 1040), y = between(rng, 520, 640), w = between(rng, 14, 46);
    sparkles += `<rect x="${f(x)}" y="${f(y)}" width="${f(w)}" height="3" rx="1.5" fill="#ffe2a8" opacity="${f(between(rng, 0.35, 0.8) * 100) / 100}"/>`;
  }
  const tree = (x, y, s, c) => `<g transform="translate(${x} ${y}) scale(${s})"><rect x="-10" y="0" width="20" height="120" fill="#5a3a28"/>
    <circle cx="0" cy="-30" r="80" fill="${c[0]}"/><circle cx="-50" cy="10" r="60" fill="${c[1]}"/><circle cx="50" cy="8" r="62" fill="${c[1]}"/><circle cx="10" cy="-70" r="50" fill="${c[2]}"/></g>`;
  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs>
    <linearGradient id="lkSky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6d5a8e"/><stop offset=".45" stop-color="#e98f7a"/><stop offset=".8" stop-color="#f7c98b"/></linearGradient>
    <linearGradient id="lkWater" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e7a48a"/><stop offset=".4" stop-color="#8f7fa6"/><stop offset="1" stop-color="#4e5f8a"/></linearGradient>
    <linearGradient id="lkGrass" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8fae6a"/><stop offset="1" stop-color="#5e7f48"/></linearGradient>
    <radialGradient id="lkSun" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#fff3c4"/><stop offset=".5" stop-color="#ffd98a" stop-opacity=".7"/><stop offset="1" stop-color="#ffb070" stop-opacity="0"/></radialGradient>
    <radialGradient id="lkGlow" cx=".5" cy=".55" r=".8"><stop offset="0" stop-color="#ffd9a0" stop-opacity=".22"/><stop offset="1" stop-color="#3a2440" stop-opacity=".28"/></radialGradient>
  </defs>
  <rect width="1600" height="900" fill="url(#lkSky)"/>
  <circle cx="800" cy="470" r="190" fill="url(#lkSun)"/><circle cx="800" cy="480" r="62" fill="#fff0c0"/>
  <!-- clouds -->
  <g fill="#ffe6d0" opacity=".55"><ellipse cx="300" cy="170" rx="120" ry="22"/><ellipse cx="380" cy="150" rx="80" ry="20"/>
    <ellipse cx="1250" cy="210" rx="140" ry="24"/><ellipse cx="1330" cy="190" rx="70" ry="18"/></g>
  <!-- birds -->
  ${[[560, 230], [600, 250], [1050, 180]].map(([x, y]) => `<path d="M${x} ${y} q10 -10 20 0 q10 -10 20 0" stroke="#5a4060" stroke-width="3" fill="none"/>`).join('')}
  <!-- far hills -->
  <path d="M0 500 Q200 400 420 470 T860 450 T1260 440 T1600 470 V520 H0 Z" fill="#9a7aa0" opacity=".75"/>
  <path d="M0 520 Q300 460 600 500 T1200 490 T1600 505 V540 H0 Z" fill="#7d6a92"/>
  <!-- lake -->
  <rect y="520" width="1600" height="170" fill="url(#lkWater)"/>
  <rect x="740" y="520" width="120" height="150" fill="#ffe2a8" opacity=".18"/>
  ${sparkles}
  <!-- far shore trees -->
  ${tree(120, 430, 0.9, ['#4f6e4a', '#5f8256', '#6f945f'])}${tree(1480, 420, 1, ['#4f6e4a', '#5f8256', '#6f945f'])}${tree(1330, 470, 0.6, ['#5f7a52', '#6e8a5e', '#7e9a68'])}
  <!-- grass bank and path -->
  <path d="M0 680 Q400 650 800 668 T1600 672 V900 H0 Z" fill="url(#lkGrass)"/>
  <path d="M-20 900 Q500 760 820 720 T1620 700 V760 Q1100 770 860 800 T200 900 Z" fill="#e8d2a8" opacity=".9"/>
  ${[[200, 700], [1380, 710], [1100, 690], [420, 690]].map(([x, y]) => `<g transform="translate(${x} ${y})">${[0, 1, 2].map((i) => `<circle cx="${i * 14 - 14}" cy="${-(i % 2) * 6}" r="6" fill="${['#f2cc8f', '#e07a5f', '#fffaf0'][i]}"/>`).join('')}</g>`).join('')}
  <!-- lamp post -->
  <g><rect x="1196" y="420" width="10" height="270" fill="#3a3040"/><rect x="1180" y="398" width="42" height="30" rx="6" fill="#3a3040"/>
    <rect x="1186" y="404" width="30" height="18" rx="3" fill="#ffe2a0"/><circle cx="1201" cy="413" r="50" fill="#ffe2a0" opacity=".18"/></g>
  <rect width="1600" height="900" fill="url(#lkGlow)"/>
</svg>`;
}

function lakeRailing() {
  const posts = Array.from({ length: 9 }, (_, i) => 140 + i * 165);
  const cone = (x, c) => `<g transform="translate(${x} 772)"><path d="M-16 -6 L0 44 L16 -6 Z" fill="#d9a35a" stroke="#a87632" stroke-width="2"/>
    <path d="M-10 4 l20 12 M-12 -2 l24 14 M10 4 l-20 12" stroke="#a87632" stroke-width="1.5" opacity=".7"/>
    <circle cx="0" cy="-16" r="19" fill="${c}"/><circle cx="-8" cy="-22" r="5" fill="#fffaf0" opacity=".5"/></g>`;
  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs><linearGradient id="lkWood" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#b98a5c"/><stop offset="1" stop-color="#7e5636"/></linearGradient>
    <filter id="lkShadow" x="-10%" y="-30%" width="120%" height="160%"><feDropShadow dx="0" dy="-6" stdDeviation="10" flood-color="#2a1420" flood-opacity=".3"/></filter></defs>
  <g filter="url(#lkShadow)">
    ${posts.map((x) => `<rect x="${x - 14}" y="760" width="28" height="140" rx="4" fill="url(#lkWood)"/>`).join('')}
    <rect x="60" y="770" width="1480" height="26" rx="10" fill="url(#lkWood)"/>
    <rect x="60" y="836" width="1480" height="18" rx="8" fill="#8f6544"/>
  </g>
  ${cone(560, '#f4a6b8')}${cone(620, '#8a5a3c')}
  <!-- little paper bag and phone on the rail -->
  <g transform="translate(1040 770)"><path d="M-40 0 l6 -56 h68 l6 56 z" fill="#e8d2a8" stroke="#b89868" stroke-width="2"/><path d="M-20 -56 q20 -20 40 0" stroke="#b89868" stroke-width="4" fill="none"/>
    <text x="0" y="-20" font-family="Nunito, sans-serif" font-size="14" font-weight="900" fill="#b85a4a" text-anchor="middle">GELATO</text></g>
</svg>`;
}

// =====================================================================
// Date spots (weekly): lake, farmers' market, art museum, aquarium
// =====================================================================
function dateBackground(spot = 'lake') {
  if (spot === 'market') return marketBackground();
  if (spot === 'museum') return museumBackground();
  if (spot === 'aquarium') return aquariumBackground();
  return lakeBackground();
}

function dateForeground(spot = 'lake') {
  if (spot === 'market') return marketCrates();
  if (spot === 'museum') return museumBench();
  if (spot === 'aquarium') return aquariumRail();
  return lakeRailing();
}

function stall(x, w, stripe, roof, goods) {
  const stripes = Array.from({ length: Math.ceil(w / 40) }, (_, i) =>
    `<rect x="${x + i * 40}" y="300" width="20" height="70" fill="${stripe}"/>`).join('');
  return `<g><rect x="${x + 10}" y="370" width="8" height="250" fill="#6a4a32"/><rect x="${x + w - 18}" y="370" width="8" height="250" fill="#6a4a32"/>
    <rect x="${x}" y="300" width="${w}" height="70" fill="${roof}"/>${stripes}
    <path d="M${x} 370 ${Array.from({ length: Math.ceil(w / 40) }, (_, i) => `q10 18 20 0 q10 18 20 0`).join(' ')}" fill="${roof}"/>
    <rect x="${x}" y="520" width="${w}" height="20" rx="4" fill="#b98a5c"/><rect x="${x + 6}" y="540" width="${w - 12}" height="90" fill="#8f6544"/>
    ${goods}</g>`;
}

function marketFruit(x, y, colors, n = 9) {
  return Array.from({ length: n }, (_, i) => {
    const row = i < 5 ? 0 : i < 8 ? 1 : 2, k = row === 0 ? i : row === 1 ? i - 5 : 0;
    return `<circle cx="${x + k * 22 + row * 11}" cy="${y - row * 18}" r="12" fill="${colors[i % colors.length]}"/>`;
  }).join('');
}

function marketBackground() {
  const rng = rngFrom(77);
  let bunting = '';
  for (let i = 0; i < 24; i++) bunting += `<path d="M${i * 68} 96 l30 0 l-15 32 z" fill="${['#f2cc8f', '#81b29a', '#e07a5f', '#a8c6e8'][i % 4]}"/>`;
  let leaves = '';
  for (let i = 0; i < 18; i++) leaves += `<ellipse cx="${f(between(rng, 0, 1600))}" cy="${f(between(rng, 640, 880))}" rx="9" ry="5" fill="${['#e07a5f', '#f2cc8f', '#d9643a'][i % 3]}" opacity=".7" transform="rotate(${f(between(rng, 0, 180))} 0 0)"/>`;
  const jars = Array.from({ length: 5 }, (_, i) => `<g transform="translate(${1105 + i * 44} 508)"><rect x="-14" y="-34" width="28" height="34" rx="6" fill="#f0b24a"/><rect x="-15" y="-40" width="30" height="8" rx="3" fill="#8a5a3c"/></g>`).join('');
  const flowers = Array.from({ length: 7 }, (_, i) => `<g transform="translate(${470 + i * 34} 500)"><path d="M0 0 v-30" stroke="#5e7f48" stroke-width="3"/><circle cy="-34" r="11" fill="${['#f4a6b8', '#fffaf0', '#e07a5f', '#f2cc8f'][i % 4]}"/><circle cy="-34" r="4" fill="#f2cc8f"/></g>`).join('');
  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs>
    <linearGradient id="mkSky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#9fc4e0"/><stop offset="1" stop-color="#f3e2c4"/></linearGradient>
    <linearGradient id="mkGround" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#c9b294"/><stop offset="1" stop-color="#a48a6c"/></linearGradient>
    <radialGradient id="mkGlow" cx=".5" cy=".4" r=".85"><stop offset="0" stop-color="#fff4d8" stop-opacity=".25"/><stop offset="1" stop-color="#3a2a20" stop-opacity=".22"/></radialGradient>
  </defs>
  <rect width="1600" height="900" fill="url(#mkSky)"/>
  <!-- brick buildings behind -->
  <rect x="0" y="140" width="520" height="500" fill="#b9705a"/><rect x="520" y="200" width="560" height="440" fill="#d49a72"/><rect x="1080" y="120" width="520" height="520" fill="#a8604c"/>
  ${[[60, 190], [200, 190], [340, 190], [600, 250], [760, 250], [920, 250], [1140, 170], [1290, 170], [1440, 170]].map(([x, y]) => `<rect x="${x}" y="${y}" width="90" height="70" rx="6" fill="#f6e6c8" stroke="#7a4434" stroke-width="5"/>`).join('')}
  <path d="M0 96 Q800 140 1600 96" stroke="#f3e6d6" stroke-width="2" fill="none"/>${bunting}
  <rect y="620" width="1600" height="280" fill="url(#mkGround)"/>
  ${Array.from({ length: 14 }, (_, i) => `<line x1="${i * 120}" y1="620" x2="${f(800 + (i * 120 - 800) * 1.6)}" y2="900" stroke="#8a7258" stroke-width="2" opacity=".3"/>`).join('')}
  ${stall(60, 320, '#fffaf0', '#81b29a', marketFruit(110, 508, ['#d9643a', '#e8b84a', '#c0392b']) + marketFruit(230, 508, ['#8fae6a', '#a8c85a']))}
  ${stall(440, 280, '#fffaf0', '#e07a5f', flowers)}
  ${stall(1080, 260, '#fffaf0', '#e8b84a', jars + `<text x="1210" y="350" font-family="Nunito, sans-serif" font-size="26" font-weight="900" fill="#6a4a32" text-anchor="middle">HONEY</text>`)}
  ${stall(1380, 240, '#fffaf0', '#7a8ad0', `<text x="1500" y="350" font-family="Nunito, sans-serif" font-size="24" font-weight="900" fill="#fffaf0" text-anchor="middle">CIDER</text><g transform="translate(1500 500)"><rect x="-34" y="-50" width="68" height="60" rx="10" fill="#b98a5c"/><rect x="-6" y="0" width="12" height="16" fill="#6a4a32"/></g>`)}
  <!-- chalk sign -->
  <g transform="translate(800 250)"><rect x="-150" y="-50" width="300" height="100" rx="10" fill="#3a3e3a" stroke="#b98a5c" stroke-width="8"/>
    <text y="-6" font-family="Nunito, sans-serif" font-size="30" font-weight="900" fill="#fffaf0" text-anchor="middle">FARMERS'</text>
    <text y="32" font-family="Nunito, sans-serif" font-size="30" font-weight="900" fill="#f2cc8f" text-anchor="middle">MARKET</text></g>
  ${leaves}
  <rect width="1600" height="900" fill="url(#mkGlow)"/>
</svg>`;
}

function marketCrates() {
  const crate = (x, colors) => `<g transform="translate(${x} 760)"><rect x="-90" y="0" width="180" height="90" rx="6" fill="#c99a68" stroke="#8f6544" stroke-width="4"/>
    <path d="M-90 30 h180 M-90 60 h180" stroke="#8f6544" stroke-width="3"/>${marketFruit(-62, 0, colors, 7)}</g>`;
  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs><filter id="mkShadow" x="-10%" y="-30%" width="120%" height="160%"><feDropShadow dx="0" dy="-6" stdDeviation="10" flood-color="#2a1420" flood-opacity=".3"/></filter></defs>
  <g filter="url(#mkShadow)">${crate(180, ['#d9643a', '#c0392b'])}${crate(1420, ['#e8b84a', '#f2cc8f'])}</g>
  <!-- two cups of cider -->
  <g transform="translate(1180 800)"><path d="M-20 -50 h40 l-5 50 h-30 z" fill="#fffaf0" stroke="#b89868" stroke-width="2"/><rect x="-21" y="-36" width="42" height="12" fill="#e07a5f"/>
    <path d="M-6 -60 q6 -10 0 -18 M6 -58 q6 -10 0 -18" stroke="#fff" stroke-width="3" fill="none" opacity=".7"/></g>
  <g transform="translate(1240 806)"><path d="M-20 -50 h40 l-5 50 h-30 z" fill="#fffaf0" stroke="#b89868" stroke-width="2"/><rect x="-21" y="-36" width="42" height="12" fill="#e07a5f"/></g>
</svg>`;
}

function painting(x, y, w, h, inner) {
  return `<g><rect x="${x - 14}" y="${y - 14}" width="${w + 28}" height="${h + 28}" fill="#c9a24a" stroke="#8a6a24" stroke-width="4"/>
    <rect x="${x}" y="${y}" width="${w}" height="${h}" fill="#f6efe0"/>${inner}</g>`;
}

function museumBackground() {
  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs>
    <linearGradient id="msWall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e9e2d6"/><stop offset="1" stop-color="#d8cdbb"/></linearGradient>
    <linearGradient id="msFloor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#a87e58"/><stop offset="1" stop-color="#7a5638"/></linearGradient>
    <radialGradient id="msSpot" cx=".5" cy="0" r="1"><stop offset="0" stop-color="#fff6dc" stop-opacity=".55"/><stop offset="1" stop-color="#fff6dc" stop-opacity="0"/></radialGradient>
    <radialGradient id="msGlow" cx=".5" cy=".35" r=".9"><stop offset="0" stop-color="#fff4d8" stop-opacity=".2"/><stop offset="1" stop-color="#3a2a20" stop-opacity=".25"/></radialGradient>
  </defs>
  <rect width="1600" height="900" fill="url(#msWall)"/>
  <rect y="0" width="1600" height="60" fill="#cfc4b0"/><rect y="60" width="1600" height="8" fill="#b9ab92"/>
  <rect y="640" width="1600" height="260" fill="url(#msFloor)"/>
  ${Array.from({ length: 9 }, (_, i) => `<line x1="0" y1="${660 + i * 28}" x2="1600" y2="${660 + i * 28}" stroke="#5e4028" stroke-width="2" opacity=".3"/>`).join('')}
  <rect y="626" width="1600" height="14" fill="#b9ab92"/>
  ${[260, 800, 1340].map((x) => `<path d="M${x - 40} 70 L${x - 220} 640 H${x + 220} L${x + 40} 70 Z" fill="url(#msSpot)"/>`).join('')}
  <!-- left: landscape painting -->
  ${painting(110, 220, 300, 210, `<rect x="110" y="220" width="300" height="120" fill="#a8c6e8"/><circle cx="350" cy="260" r="24" fill="#f2cc8f"/>
    <path d="M110 340 Q190 270 260 330 T410 320 V430 H110 Z" fill="#81b29a"/><path d="M110 380 Q250 350 410 390 V430 H110 Z" fill="#5e7f48"/>`)}
  <!-- center: big abstract painting -->
  ${painting(620, 160, 360, 260, `<circle cx="720" cy="270" r="70" fill="#e07a5f" opacity=".85"/><rect x="780" y="210" width="150" height="150" fill="#3f6a8a" opacity=".8"/>
    <path d="M640 400 Q780 300 960 390" stroke="#e8b84a" stroke-width="14" fill="none"/>`)}
  <!-- right: portrait -->
  ${painting(1220, 210, 240, 300, `<rect x="1220" y="210" width="240" height="300" fill="#5b4a6e"/><circle cx="1340" cy="320" r="52" fill="#f1cbaa"/>
    <path d="M1288 300 q52 -70 104 0 v-20 q-52 -60 -104 0 z" fill="#3a261a"/><path d="M1270 510 q70 -110 140 0 z" fill="#81b29a"/>`)}
  <!-- labels -->
  ${[[260, 470], [800, 462], [1340, 548]].map(([x, y]) => `<rect x="${x - 40}" y="${y}" width="80" height="26" rx="3" fill="#fffaf0" stroke="#b9ab92" stroke-width="2"/>`).join('')}
  <!-- statue on a plinth -->
  <g transform="translate(560 640)"><rect x="-50" y="-140" width="100" height="140" fill="#f6efe0" stroke="#cfc4b0" stroke-width="4"/>
    <ellipse cx="0" cy="-170" rx="26" ry="30" fill="#e6e0d4"/><path d="M-30 -140 q30 -40 60 0" fill="#e6e0d4"/></g>
  <rect width="1600" height="900" fill="url(#msGlow)"/>
</svg>`;
}

function museumBench() {
  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs><filter id="msShadow" x="-10%" y="-30%" width="120%" height="160%"><feDropShadow dx="0" dy="-6" stdDeviation="10" flood-color="#2a1420" flood-opacity=".3"/></filter></defs>
  <g filter="url(#msShadow)"><rect x="380" y="780" width="840" height="40" rx="12" fill="#5a3a28"/>
    <rect x="420" y="820" width="30" height="80" fill="#3a261a"/><rect x="1150" y="820" width="30" height="80" fill="#3a261a"/></g>
  <!-- two tickets and a museum map on the bench -->
  <g transform="translate(1000 772) rotate(-6)"><rect x="-50" y="-22" width="100" height="44" rx="6" fill="#f2cc8f" stroke="#b88a24" stroke-width="2"/>
    <text y="6" font-family="Nunito, sans-serif" font-size="14" font-weight="900" fill="#8a5a1c" text-anchor="middle">STUDENT</text></g>
  <g transform="translate(1080 776) rotate(8)"><rect x="-50" y="-22" width="100" height="44" rx="6" fill="#f2cc8f" stroke="#b88a24" stroke-width="2"/></g>
</svg>`;
}

function aquariumBackground() {
  const rng = rngFrom(93);
  let bubbles = '';
  for (let i = 0; i < 30; i++) bubbles += `<circle cx="${f(between(rng, 120, 1480))}" cy="${f(between(rng, 120, 560))}" r="${f(between(rng, 3, 9))}" fill="none" stroke="#e8f6ff" stroke-width="2" opacity=".6"/>`;
  const fish = (x, y, s, c, flip = 1) => `<g transform="translate(${x} ${y}) scale(${s * flip} ${s})"><ellipse rx="34" ry="16" fill="${c}"/><path d="M30 0 l24 -16 v32 z" fill="${c}"/><circle cx="-18" cy="-4" r="4" fill="#1a2a3a"/></g>`;
  const jelly = (x, y) => `<g transform="translate(${x} ${y})" opacity=".8"><path d="M-26 0 q26 -50 52 0 z" fill="#f4a6b8"/>
    ${[-18, -6, 6, 18].map((dx) => `<path d="M${dx} 0 q6 20 0 40 q-6 20 0 34" stroke="#f4a6b8" stroke-width="3" fill="none"/>`).join('')}</g>`;
  const turtle = `<g transform="translate(1120 300) rotate(-8)"><ellipse rx="70" ry="44" fill="#6e8a4e"/><ellipse rx="54" ry="32" fill="#8fae6a"/>
    <path d="M-30 -20 l20 20 l-20 20 M10 -28 v56 M40 -20 l-14 20 l14 20" stroke="#5e7f48" stroke-width="4" fill="none"/>
    <ellipse cx="86" cy="-6" rx="24" ry="16" fill="#a8c085"/><circle cx="96" cy="-10" r="4" fill="#1a2a3a"/>
    <ellipse cx="-30" cy="-50" rx="34" ry="12" fill="#a8c085" transform="rotate(-30 -30 -50)"/><ellipse cx="40" cy="50" rx="30" ry="11" fill="#a8c085" transform="rotate(30 40 50)"/></g>`;
  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs>
    <linearGradient id="aqWater" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5ab4d6"/><stop offset=".6" stop-color="#2e7aa8"/><stop offset="1" stop-color="#1e4f78"/></linearGradient>
    <linearGradient id="aqFloor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2a3a52"/><stop offset="1" stop-color="#1a2436"/></linearGradient>
    <radialGradient id="aqGlow" cx=".5" cy=".3" r=".9"><stop offset="0" stop-color="#bfeaff" stop-opacity=".25"/><stop offset="1" stop-color="#0e1a2a" stop-opacity=".35"/></radialGradient>
  </defs>
  <rect width="1600" height="900" fill="#1e2a3e"/>
  <!-- the big tank -->
  <rect x="60" y="80" width="1480" height="560" rx="30" fill="url(#aqWater)" stroke="#3a4a62" stroke-width="16"/>
  ${[300, 700, 1100].map((x) => `<path d="M${x} 90 l-120 540 h80 l120 -540 z" fill="#e8f6ff" opacity=".07"/>`).join('')}
  <!-- sand, rocks, seaweed -->
  <path d="M68 560 Q400 520 800 548 T1532 540 V632 H68 Z" fill="#e8d2a8"/>
  <ellipse cx="300" cy="580" rx="90" ry="46" fill="#7a8a9a"/><ellipse cx="1350" cy="586" rx="110" ry="50" fill="#6a7a8a"/>
  ${[180, 230, 1250, 1460, 760].map((x, i) => `<path d="M${x} 600 q-20 -60 0 -120 q20 -60 0 -120" stroke="${i % 2 ? '#5e9a5a' : '#4f8a4a'}" stroke-width="10" fill="none" stroke-linecap="round"/>`).join('')}
  ${fish(420, 260, 1, '#f2cc8f')}${fish(500, 300, 0.7, '#e07a5f')}${fish(880, 420, 0.9, '#f2cc8f', -1)}${fish(1380, 200, 0.8, '#fffaf0', -1)}${fish(640, 470, 0.6, '#e07a5f', -1)}
  ${jelly(240, 200)}${jelly(1440, 380)}
  ${turtle}
  ${bubbles}
  <rect y="640" width="1600" height="260" fill="url(#aqFloor)"/>
  <rect y="636" width="1600" height="10" fill="#3a4a62"/>
  <rect width="1600" height="900" fill="url(#aqGlow)"/>
</svg>`;
}

function aquariumRail() {
  return `<svg ${VB} class="scene-svg" aria-hidden="true">
  <defs><filter id="aqShadow" x="-10%" y="-30%" width="120%" height="160%"><feDropShadow dx="0" dy="-6" stdDeviation="10" flood-color="#0e1a2a" flood-opacity=".4"/></filter></defs>
  <g filter="url(#aqShadow)"><rect x="40" y="790" width="1520" height="22" rx="10" fill="#9aa3ab"/>
    ${Array.from({ length: 8 }, (_, i) => `<rect x="${120 + i * 195}" y="800" width="14" height="100" fill="#7d8a91"/>`).join('')}</g>
  <!-- info sign about sea turtles -->
  <g transform="translate(1320 740)"><rect x="-110" y="-44" width="220" height="88" rx="10" fill="#fffaf0" stroke="#3f6a8a" stroke-width="4"/>
    <text y="-8" font-family="Nunito, sans-serif" font-size="20" font-weight="900" fill="#3f6a8a" text-anchor="middle">GREEN SEA TURTLE</text>
    <text y="22" font-family="Nunito, sans-serif" font-size="15" font-weight="800" fill="#5e7f48" text-anchor="middle">can live 80 years!</text></g>
</svg>`;
}
