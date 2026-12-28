'use strict';

// 图形仅展示数据里的边。推论、证据等级及反例均来自原始记录。
const $ = selector => document.querySelector(selector);
const $$ = selector => Array.from(document.querySelectorAll(selector));
const paths = {
  graph: 'M4 13V7h6v6zm10-4V3h6v6zm0 12v-6h6v6zM10 9l4-3m-4 6 4 5',
  layers: 'm12 3 10 5-10 5L2 8Zm-10 9 10 5 10-5M2 16l10 5 10-5',
  archive: 'M3 4h18v5H3zm2 5v11h14V9m-9 4h4',
  search: 'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0Zm-2 5 6 6',
  help: 'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0Zm-13-3a3 3 0 1 1 4 2.8q-1 .3-1 1.5V14m0 3v.1',
  focus: 'M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5m12-3a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z',
  upstream: 'M19 12h-8Q7 12 7 8V4m0 11v5m4-8q-4 0-4 4M4 7l3-3 3 3M4 17l3 3 3-3',
  downstream: 'M4 12h5c5 0 3-7 8-7h3m-11 7c5 0 3 7 8 7h3M17 2l3 3-3 3m0 8 3 3-3 3',
  globe: 'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0ZM2 12h20M12 2q-9 10 0 20 9-10 0-20Z',
  reset: 'M3 11a9 9 0 1 1 2 7M3 5v6h6',
  back: 'M4 12h16M4 12l7-7M4 12l7 7',
  panel: 'M3 4h18v16H3Zm11 0v16',
  minus: 'M5 12h14', plus: 'M5 12h14M12 5v14',
  fit: 'M8 4H4v4m12-4h4v4m0 8v4h-4m-8 0H4v-4m5-7h6v6H9Z',
  time: 'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0ZM12 6v6l4 2',
  chevron: 'm6 9 6 6 6-6', next: 'm9 6 6 6-6 6', close: 'M6 6l12 12M6 18 18 6',
  raw: 'm8 7-5 5 5 5m8-10 5 5-5 5M14 4l-4 16',
  external: 'M14 4h6v6m0-6L9 15M10 5H4v15h15v-6',
  report: 'M5 3h10l4 4v14H5Zm9 0v5h5M9 12h6m-6 4h6',
  bank: 'm2 8 10-5 10 5ZM5 11v6m5-6v6m4-6v6m5-6v6M3 20h18',
  stats: 'M4 4v16h17M8 16v-5m5 5V5m5 11V9',
  building: 'M2 21h20M4 21V4h10v17m0-12h6v12M8 8h2m-2 4h2m-2 4h2',
  factory: 'M3 20V5h4l1 7 6-4v4l7-4v12Zm4-4h1m4 0h1m4 0h1',
  signal: 'M2 12h5l3-8 4 16 3-8h5',
  bulb: 'M9 17v-1a7 7 0 1 1 6 0v1Zm1 4h4',
  target: 'M21 11a9 9 0 1 1-8-8m4 9a5 5 0 1 1-5-5m0 5 8-8m-3 3V3m0 4h4',
  check: 'M4 12l5 5L20 6', pin: 'M20 10q0 4-8 12-8-8-8-12a8 8 0 1 1 16 0Zm-5 0a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z',
};
const icon = name => `<svg class="icon" width="18" height="18" viewBox="0 0 24 24" stroke="currentColor" stroke-width="1.8" fill="none" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[name] || paths.report}"/></svg>`;
$$('[data-icon]').forEach(el => el.insertAdjacentHTML('afterbegin', icon(el.dataset.icon)));
const esc = value => String(value ?? '').replace(/[&<>"']/g, key => ({
  '&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'
})[key]);
const list = value => value == null || value === '' ? [] : Array.isArray(value) ? value : [value];
const str = value => list(value).map(x => typeof x === 'object' ? JSON.stringify(x) : String(x)).join('、');
const displayDate = date => esc(date || '日期未知');
const external = (url, title) => /^https?:\/\/[^\s]+$/i.test(url || '')
  ? `<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${esc(title)}${icon('external')}</a>` : esc(title);
const types = {
  政策: ['bank','blue'], 事件: ['report','blue'], 信号: ['signal','gold'], 财政数据: ['stats','teal'],
  宏观数据: ['stats','teal'], 产业: ['factory','violet'], 企业: ['building','violet'], 地区: ['pin','blue'],
  假设: ['bulb','gold'], 结论: ['layers','teal'], 预测: ['target','gold'], 验证: ['check','teal'], 证据: ['report','slate']
};
const symbol = n => {
  const [name, color] = types[n.type] || ['report','slate'];
  return `<span class="symbol ${color}">${icon(name)}</span>`;
};
const grade = n => n.grade ? `<span class="grade">${esc(n.grade)} 级</span>` : '';
const evidence = e => ['支持','已验证'].includes(e.relation) ? 'yes' : ['反驳','已证伪'].includes(e.relation) ? 'no' : 'other';
const labelOf = e => e.qualifier || e.relation;
const direction = e => [e.from, e.to];

if (!window.GRAPH?.nodes?.length) {
  $('#scene').textContent = '未读到图谱数据，请在项目根目录构建 data.js 后刷新。';
  throw new Error('图谱数据为空');
}
const graph = window.GRAPH;
const byId = new Map(graph.nodes.map(n => [n.id, n]));
const edges = graph.edges.filter(e => byId.has(e.from) && byId.has(e.to));
const edgeId = new Map(edges.map(e => [e.id, e]));
const incident = new Map(graph.nodes.map(n => [n.id, []]));
for (const edge of edges) {
  incident.get(edge.from).push(edge);
  incident.get(edge.to).push(edge);
}
const other = (e, id) => byId.get(e.from === id ? e.to : e.from);
const dates = [...new Set(graph.nodes.map(n => n.date).filter(Boolean))].sort();
const end = Math.max(0, dates.length - 1);
const defaultId = byId.has(graph.focus) ? graph.focus : graph.nodes[0].id;
function hashId() {
  try { return decodeURIComponent(location.hash.slice(1)); } catch { return ''; }
}
const initial = () => ({
  anchor: defaultId, selected: defaultId, edge: '', mode: 'local', detail: 'info',
  start: 0, end, filters: {type:[], grade:[], strength:[]}, highlight: '', expanded: [], allSources: false
});
let state = initial();
const visits = [];
let view, layout, zoom = 1, x = 0, y = 0;
const mobile = () => matchMedia('(max-width: 780px)').matches;
const vp = $('#viewport');
const scene = $('#scene');
const detail = $('#detail');
const dialog = $('#dialog');
const filters = {
  type: ['节点类型', Object.keys(types)],
  grade: ['影响等级', ['S','A','B','C']],
  strength: ['证据强度', ['官方原文','公开统计','企业财报','可靠媒体','间接证据','未经核实']]
};
function allowed(n) {
  const time = (!state.start && state.end === end) ||
    (n.date && n.date >= dates[state.start] && n.date <= dates[state.end]);
  return time && Object.keys(filters).every(key => {
    const values = state.filters[key];
    return !values.length || values.includes(n[key] || '未分级');
  });
}
function portion() {
  const {mode, anchor, expanded} = state;
  const levels = new Map([[anchor, 0]]);
  const subset = new Set();
  if (mode === 'all') {
    for (const n of graph.nodes) {
      if (n.type !== '证据' || state.allSources || state.filters.type.includes('证据')) levels.set(n.id, 0);
    }
    edges.forEach(e => subset.add(e));
  } else if (mode === 'local') {
    const center = byId.get(anchor);
    const links = incident.get(anchor);
    const topics = links.filter(e => other(e, anchor).type !== '证据');
    for (const e of (topics.length && center.type !== '证据' && !state.filters.type.includes('证据') ? topics : links)) {
      levels.set(other(e, anchor).id, direction(e)[0] === anchor ? 1 : -1);
      subset.add(e);
    }
  } else {
    const queue = [anchor];
    for (const id of queue) {
      for (const e of incident.get(id)) {
        const [from, to] = direction(e);
        if (mode === 'up' ? to !== id : from !== id) continue;
        const next = mode === 'up' ? from : to;
        subset.add(e);
        if (levels.has(next)) continue;
        levels.set(next, levels.get(id) + (mode === 'up' ? -1 : 1));
        queue.push(next);
      }
    }
  }
  for (const id of expanded) {
    for (const e of incident.get(id)) {
      const n = other(e, id);
      if (!levels.has(n.id)) levels.set(n.id, (levels.get(id) || 0) + (direction(e)[0] === id ? 1 : -1));
      subset.add(e);
    }
  }
  const nodes = [...levels.keys()].map(id => byId.get(id)).filter(allowed);
  const ids = new Set(nodes.map(n => n.id));
  const visible = [...subset].filter(e => ids.has(e.from) && ids.has(e.to));
  return { nodes, edges: visible, levels, total: levels.size };
}
function updateToolbar() {
  $$('[data-mode]').forEach(b => b.setAttribute('aria-pressed', b.dataset.mode === state.mode));
  $('#count').innerHTML = `<b>${view.nodes.length}</b> 节点 <span>·</span> <b>${view.edges.length}</b> 关联`;
  const removed = view.total - view.nodes.length;
  const sourceButton = $('#source-toggle');
  sourceButton.hidden = state.mode !== 'all' || state.filters.type.includes('证据');
  sourceButton.textContent = state.allSources ? '收起来源' : '显示全部来源';
  const topic = state.anchor === defaultId && graph.caseTitle ? `<strong>${esc(graph.caseTitle)}</strong>` : '';
  $('#caption').innerHTML = state.mode === 'all' ? '全局网络 · 按类型分列' :
    `${topic}<b>${esc(byId.get(state.anchor).title)}</b>${state.expanded.length ? ' · 已展开' : ''}`;
  if (removed) $('#caption').insertAdjacentHTML('beforeend', `<em>筛去 ${removed} 项</em>`);
  $('[data-act="back"]').disabled = !visits.length;
  for (const key of Object.keys(filters)) {
    const button = $('#filters [data-key="'+key+'"]');
    const values = state.filters[key];
    button.innerHTML = esc(values.length === 1 ? values[0] : filters[key][0]) +
      (values.length > 1 ? `<sup>${values.length}</sup>` : '') + icon('chevron');
    button.classList.toggle('active', !!values.length);
  }
}
function setupFilters() {
  $('#filters').innerHTML = Object.entries(filters).map(([key, [name, values]]) => {
    const options = [...new Set(values.concat(graph.nodes.map(n => n[key] || '未分级')))];
    return `<div class="filter"><button data-key="${key}" aria-label="筛选${name}" aria-expanded="false"></button>
      <div class="menu" hidden>${options.map(v => `<label><input type="checkbox" data-filter="${key}" value="${esc(v)}">${esc(v)}</label>`).join('')}
      <button data-clear="${key}">清除此项</button></div></div>`;
  }).join('');
  $('#filters').onchange = event => {
    const key = event.target.dataset.filter;
    state.filters[key] = $$('.menu input:checked').filter(el => el.dataset.filter === key).map(el => el.value);
    render();
  };
}
function closeFilters() {
  $$('.menu').forEach(el => el.hidden = true);
  $$('[data-key]').forEach(el => el.setAttribute('aria-expanded', false));
}
function setupTime() {
  const counts = new Map(dates.map(day => [day, 0]));
  graph.nodes.forEach(n => { if (n.date) counts.set(n.date, counts.get(n.date)+1); });
  const maximum = Math.max(...counts.values(), 1);
  const pos = i => i / (end || 1) * 100;
  $('#bars').innerHTML = [...counts].map(([date, count], i) =>
    `<button data-day="${i}" style="left:${pos(i)}%;height:${Math.round(25 + 75 * count/maximum)}%;width:min(20px, ${65/(end || 1)}%)"
      title="${esc(date)} · ${count} 个节点" aria-label="仅查看 ${esc(date)}"></button>`).join('');
  $('#ticks').innerHTML = [...new Set([0,Math.round(end/4),Math.round(end/2),Math.round(3*end/4),end])].map(i =>
    `<span style="left:${pos(i)}%">${displayDate(dates[i])}</span>`).join('');
  for (const key of ['start','end']) {
    const input = $('#'+key);
    input.max = end;
    input.disabled = !end;
    input.oninput = () => {
      state[key] = key === 'start' ? Math.min(+input.value, state.end) : Math.max(+input.value, state.start);
      render();
    };
  }
}
function updateTime() {
  $('#period').textContent = !dates.length ? '日期未知' : state.start === state.end ?
    dates[state.start] : dates[state.start] + '  —  ' + dates[state.end];
  $('#track').style.setProperty('--start', state.start/(end || 1)*100+'%');
  $('#track').style.setProperty('--end', state.end/(end || 1)*100+'%');
  $('#start').style.zIndex = state.start === end ? '2' : '1';
  for (const key of ['start','end']) {
    const input = $('#'+key);
    input.value = state[key];
    input.setAttribute('aria-valuetext', dates[state[key]] || '日期未知');
  }
  $$('#bars button').forEach((b,i) => b.classList.toggle('out', i < state.start || i > state.end));
}

// 局部按方向分列，再把过长侧的反例移到对面。箭头保留原方向。
// 全局按实体类型分层，其余按有向遍历距离分层，循环关系只访问一次。
function sizeClass() {
  if (vp.clientWidth < 545) return vp.clientHeight < 440 ? 'short' : 'stacked';
  return vp.clientWidth < 740 ? 'tablet' : 'wide';
}
function arrange() {
  const local = state.mode === 'local' && !state.expanded.length;
  const size = sizeClass();
  const compact = size !== 'wide' || !local;
  const dense = (!local && view.nodes.length > 7) || (local && size==='short' && view.nodes.length > 5);
  const tight = local && view.nodes.length > 6;
  const width = dense && !local ? 186 : compact ? 172 : 210;
  const height = dense ? 52 : compact ? (tight ? 70 : 86) : (tight ? 96 : 108);
  const gap = dense && !local ? 56 : compact ? 74 : 104;
  const row = dense ? (local ? 7 : 12) : local ? (compact ? (tight ? 8 : 13) : (tight ? 24 : 37)) : 22;
  const ranks = {证据:0, 地区:1, 财政数据:1, 宏观数据:1, 政策:2, 事件:2, 信号:2, 假设:3, 产业:3, 企业:4, 结论:4, 预测:4, 验证:4};
  const columns = new Map();
  for (const n of view.nodes) {
    let level = state.mode === 'all' ? (ranks[n.type] ?? 1) : view.levels.get(n.id);
    if (dense && state.mode === 'up' && n.type === '证据' && n.id !== state.anchor) level = -100;
    if (local && vp.clientWidth < 545 && n.id !== state.anchor) level = 1;
    if (!columns.has(level)) columns.set(level, []);
    columns.get(level).push(n);
  }
  if (local && vp.clientWidth >= 545 && columns.has(0)) {
    let left = columns.get(-1) || [];
    let right = columns.get(1) || [];
    const counters = new Set(view.edges.filter(e => evidence(e)==='no').map(e => other(e, state.anchor).id));
    left.sort((a,b) => Number(counters.has(a.id))-Number(counters.has(b.id)));
    while (left.length > right.length + 1 || (left.length > right.length && counters.has(left.at(-1)?.id))) right.unshift(left.pop());
    while (right.length > left.length + 1) left.push(right.pop());
    if (left.length) columns.set(-1, left);
    if (right.length) columns.set(1, right);
  }
  const ordered = [...columns.keys()].sort((a,b) => a-b).flatMap(level => {
    const column = columns.get(level);
    if (!dense || local) return [column];
    const limit = Math.max(7, Math.ceil(Math.sqrt(view.nodes.length*2.3)));
    const step = Math.ceil(column.length/Math.ceil(column.length/limit));
    return Array.from({length:Math.ceil(column.length/step)}, (_,j) => column.slice(j*step,(j+1)*step));
  });
  // 层间按已排邻居的重心排序，减少长链交叉。
  if (!local) {
    const weights = new Map();
    for (let i=0; i<4; i++) {
      for (const column of (i%2 ? [...ordered].reverse() : ordered)) {
        const score = new Map(column.map(n => {
          const near = incident.get(n.id).map(e => weights.get(other(e,n.id).id)).filter(v => v !== undefined);
          return [n.id, near.length ? near.reduce((a,b) => a+b,0)/near.length : .5];
        }));
        column.sort((a,b) => score.get(a.id)-score.get(b.id));
        column.forEach((n,j) => weights.set(n.id, (j+.5)/column.length));
      }
    }
  }
  const w = ordered.length*(width+gap)-gap;
  const h = Math.max(1, ...ordered.map(col => col.length))*(height+row)-row;
  const points = new Map();
  ordered.forEach((col,ci) => {
    const first = (h-col.length*(height+row)+row)/2;
    col.forEach((n,i) => points.set(n.id, {x:ci*(width+gap),y:first+i*(height+row),ci}));
  });
  return {w, h, width, height, compact, points, local, dense, tight, size, pad:local ? 0 : 43};
}
function wire(e, index) {
  const {width, height, points, local, h} = layout;
  const a = points.get(e.from), b = points.get(e.to);
  const side = a.x <= b.x ? 1 : -1;
  const x1 = a.x + (side === 1 ? width : 0);
  const x2 = b.x + (side === 1 ? 0 : width);
  // 中心的上下入线分开，避免互相遮住方向。
  const shift = Math.max(-.32, Math.min(.32, (b.y-a.y)/Math.max(height,h-height)*.55))*height;
  const y1 = a.y + height/2 + (e.from === state.anchor ? shift : 0);
  const y2 = b.y + height/2 - (e.to === state.anchor ? shift : 0);
  const colors = evidence(e);
  let path, cx, cy;
  if (a.x === b.x) {
    const r = 32 + index%4*6;
    path = `M ${x1} ${y1} C ${x1+r} ${y1} ${x1+r} ${y2} ${x1} ${y2}`;
    cx = x1 + r*.75; cy = (y1+y2)/2;
  } else if (!local && Math.abs(a.ci-b.ci) > 1) {
    cy = (y1+y2 > h ? h+18+index%5*6 : -18-index%5*6);
    cx = (x1+x2)/2;
    path = `M ${x1} ${y1} C ${x1+side*40} ${y1} ${x1+side*12} ${cy} ${x1+side*44} ${cy} L ${x2-side*44} ${cy} C ${x2-side*12} ${cy} ${x2-side*40} ${y2} ${x2} ${y2}`;
  } else {
    const span = (x2-x1)*.56;
    path = `M ${x1} ${y1} C ${x1+span} ${y1} ${x2-span} ${y2} ${x2} ${y2}`;
    const t = !local || layout.compact ? .5 : e.from === state.anchor ? .61 : .39;
    cx = x1 + 3*(1-t)*(1-t)*t*span + 3*(1-t)*t*t*(x2-x1-span) + t*t*t*(x2-x1);
    cy = y1 + t*t*(3-2*t)*(y2-y1);
  }
  const title = esc(`${byId.get(e.from).title} → ${labelOf(e)}（${e.kind}）→ ${byId.get(e.to).title}`);
  const len = labelOf(e).length*12 + 16;
  const label = local || (!layout.dense && view.edges.length < 8 && Math.abs(a.ci-b.ci) === 1);
  return `<g class="wire ${colors} ${['推论','因果假设'].includes(e.kind) ? 'derived' : ''}" data-edge="${esc(e.id)}" role="button" aria-label="${title}" tabindex="0">
    <title>${title}</title><path class="hit" d="${path}"/><path class="link" d="${path}" marker-end="url(#arrow-${colors})"/>
    ${label ? `<g transform="translate(${cx} ${cy})"><rect x="${-len/2}" y="-11" width="${len}" height="22" rx="6"/><text y="4" text-anchor="middle">${esc(labelOf(e))}</text></g>` : ''}
  </g>`;
}
function paint() {
  if (!view.nodes.length) {
    scene.className = 'empty';
    scene.style.cssText = '';
    scene.innerHTML = `<strong>当前范围内没有匹配的节点</strong><button class="primary" data-act="clear">清除筛选</button><button data-mode="all">查看全局网络</button>`;
    $('#scale').textContent = '—';
    layout = null;
    return;
  }
  layout = arrange();
  const {width, height, w, h, compact, points} = layout;
  const markers = ['yes','no','other'].map(key => `<marker id="arrow-${key}" class="${key}" viewBox="0 0 10 10" refX="9" refY="5"
     markerUnits="userSpaceOnUse" markerWidth="10" markerHeight="10" orient="auto"><path d="M0,0 10,5 0,10 2,5Z"/></marker>`).join('');
  scene.className = (layout.dense ? 'compact dense' : compact ? 'compact' : '') + (layout.tight ? ' tight' : '');
  scene.style.cssText = `width:${w}px;height:${h}px`;
  scene.innerHTML = `<svg class="lines" width="${w}" height="${h}" aria-label="有向关联"><defs>${markers}</defs>${view.edges.map(wire).join('')}</svg>` +
    view.nodes.map(n => {
      const pos = points.get(n.id);
      const current = n.id === state.anchor && state.mode !== 'all';
      return `<button class="node ${current ? 'anchor' : ''}" data-node="${esc(n.id)}"
        style="left:${pos.x}px;top:${pos.y}px;width:${width}px;height:${height}px" title="${esc(n.title)}">
        <span class="node-meta">${symbol(n)}<b>${n.type === '结论' && !compact ? '综合结论' : esc(n.type)}</b>${grade(n)}
         ${compact ? '' : `<time>${displayDate(n.date)}</time>`}</span>
        <strong>${esc(n.title)}</strong>
      </button>`;
    }).join('');
  light();
  fit();
}
function light(hover) {
  const key = state.highlight;
  const hot = new Set();
  $$('.wire').forEach(el => {
    const e = edgeId.get(el.dataset.edge);
    const match = hover ? (e.from === hover || e.to === hover) : state.edge ? e.id === state.edge : key && evidence(e) === key;
    if (match) { hot.add(e.from); hot.add(e.to); }
    el.classList.toggle('bright', !!match);
    el.classList.toggle('dim', !!(hover || key || state.edge) && !match);
  });
  $$('.node').forEach(el => {
    const id = el.dataset.node;
    el.classList.toggle('dim', !!(hover || key || state.edge) && !hot.has(id) && id !== hover && id !== state.anchor);
    el.setAttribute('aria-pressed', id === state.selected && !state.edge);
  });
  $$('[data-highlight]').forEach(el => el.setAttribute('aria-pressed',el.dataset.highlight === key));
}
function transform() {
  if (!layout) return;
  scene.style.transform = `translate(${x}px,${y}px) scale(${zoom})`;
  $('#scale').textContent = Math.round(zoom*100)+'%';
}
function fit() {
  if (!layout) return;
  const margin = mobile() ? 14 : 32;
  zoom = Math.max(.02, Math.min((vp.clientWidth-margin)/(layout.w + layout.pad*2),
    (vp.clientHeight-margin)/(layout.h + layout.pad*2), 1.25));
  x = (vp.clientWidth-layout.w*zoom)/2;
  y = (vp.clientHeight-layout.h*zoom)/2;
  transform();
}
function scale(z, px = vp.clientWidth/2, py = vp.clientHeight/2) {
  if (!layout) return;
  z = Math.max(.02, Math.min(3,z));
  x = px-(px-x)*z/zoom;
  y = py-(py-y)*z/zoom;
  zoom = z;
  transform();
}
function selectNode(id, open = true) {
  state.selected = id;
  state.edge = '';
  state.detail = 'info';
  state.highlight = '';
  light();
  showDetail();
  if (open) document.body.classList.add('show-detail');
}
function selectEdge(id) {
  state.edge = id;
  state.highlight = '';
  light();
  showDetail();
  document.body.classList.add('show-detail');
}

function entry(n, tag = '', cls = '') {
  if (!n) return '';
  return `<button class="entry" data-go="${esc(n.id)}">${symbol(n)}
    <span><strong>${esc(n.title)}</strong><small>${esc(n.type)} · ${displayDate(n.date)}</small></span>
    ${tag ? `<em class="${cls}">${esc(tag)}</em>` : ''}${icon('next')}</button>`;
}
function fields(items) {
  return `<dl>${items.filter(([,v]) => list(v).length).map(([name,value]) =>
    `<dt>${esc(name)}</dt><dd>${esc(str(value))}</dd>`).join('')}</dl>`;
}
function sourceCards(ids) {
  return [...new Set(ids)].map(id => byId.get(id)).filter(Boolean).map(s =>
    `<article class="source"><small>${esc(s.publisher)} · ${displayDate(s.date)}</small>
      <strong>${external(s.url,s.title)}</strong><p>${esc(str(s.locator))}</p>
      <button data-go="${esc(s.id)}">证据记录 ${icon('next')}</button></article>`).join('');
}
function detailsHeader(title) {
  return `<div class="detail-head"><strong>${icon('panel')}${title}</strong>
    <button data-act="raw">${icon('raw')}原始记录</button>
    <button data-act="hide" class="icon-only" title="收起详情" aria-label="收起详情">${icon('close')}</button>
  </div>`;
}
function nodeInfo(n) {
  let out = '';
  if (n.superseded_by) out += '<h3>这是历史版本</h3>'+entry(byId.get(n.superseded_by),'查看后续版');
  if (n.revises) out += '<h3>修订沿革</h3>'+entry(byId.get(n.revises),'上一版')+
    fields([['修订方向',n.change_kind],['修订依据',n.revision_reason]]);
  if (n.type === '验证') out += '<h3>原始预测</h3>'+entry(byId.get(n.target))+
    fields([['判定',n.outcome],['实际结果',n.actual],['验证方法',n.method]]);
  if (n.type === '预测') {
    const verdicts = graph.nodes.filter(v=>v.type==='验证' && v.target===n.id && !v.superseded_by);
    if (verdicts.length) out += '<h3>验证记录</h3>'+verdicts.map(v=>entry(v,v.outcome)).join('');
  }
  if (list(n.chain).length) {
    out += `<h3>推导链路</h3><ol class="steps">${list(n.chain).map(step =>
      `<li>${byId.has(step) ? entry(byId.get(step)) : esc(str(step))}</li>`).join('')}</ol>`;
  }
  const citation = id => entry(byId.get(id)) + (n.basis?.[id] ? `<p class="basis">${esc(n.basis[id])}</p>` : '');
  if (list(n.support).length) out += `<h3 class="yes">支持证据</h3>`+list(n.support).map(citation).join('');
  if (list(n.counter).length) out += `<h3 class="no">反例与限定条件</h3>`+list(n.counter).map(citation).join('');
  if (n.url) out += `<article class="source"><strong>${external(n.url,'打开原文')}</strong><p>${esc(str(n.locator))}</p></article>`;
  out += fields([
    ['状态',n.status], ['确定性',n.certainty], ['影响等级',n.grade], ['证据强度',n.strength],
    ['发布机构', n.publisher || n.issuer], ['文件编号',n.document], ['发布层级',n.level], ['适用地区',n.regions],
    ['来源组',n.origin], ['可用日期',n.available_from], ['形成日期',n.formed], ['公开日期',n.published],
    ['发生日期',n.occurred], ['生效日期',n.effective], ['变化',n.change], ['分析',n.analysis], ['当前判断',n.finding],
    ['股票代码',n.code], ['交易所',n.exchange], ['链条位置',n.position], ['业务敞口',n.exposure], ['市场反应',n.market],
    ['提前消化',n.priced_in], ['传导机制',n.mechanism], ['观察指标',n.watch], ['正面影响',n.positive], ['负面影响',n.negative],
    ['间接影响',n.indirect], ['营收',n.revenue], ['利润',n.profit], ['现金流',n.cashflow], ['竞争格局',n.competition],
    ['影响程度',n.degree], ['提出时间',n.proposed], ['窗口开始',n.start], ['窗口结束',n.end], ['成立条件',n.condition],
    ['判断依据',n.reason], ['其他解释', n.alternatives], ['后续影响', n.effects], ['验证条件',n.verify],
    ['可核指标',n.indicator], ['证伪条件',n.falsify], ['评价规则',n.rubric], ['不确定性',n.uncertainty],
    ['首次发现',n.discovered], ['最近核实',n.checked], ['首次提出',n.first_proposed],
    [n.first_proposed?'本版更新':'记录时间',n.recorded], ['记录编号',n.id]
  ]);
  if (n.claims) out += '<h3>可核对的事实</h3>'+fields(Object.entries(n.claims));
  if (n.metrics?.length) out += `<h3>数据指标</h3><div class="metrics">${n.metrics.map(m =>
    `<article><p>${esc(m.period)} · ${esc(m.scope)}</p><div>${esc(m.name)}<b>${esc(m.value)} ${esc(m.unit)}</b></div></article>`).join('')}</div>`;
  if (list(n.sources).length) out += '<h3>原始来源</h3>'+sourceCards(n.sources);
  return out;
}
function showDetail() {
  const edge = edgeId.get(state.edge);
  if (edge) {
    detail.innerHTML = detailsHeader('关联详情') + `<div class="scroll">
      <div class="type-row"><b class="${evidence(edge)}">${esc(labelOf(edge))}</b><span>${esc(edge.kind)}</span></div>
      ${entry(byId.get(edge.from),'起点')}${entry(byId.get(edge.to),'终点')}
      <h3>研究依据</h3><p class="summary">${esc(str(edge.basis))}</p>
      ${fields([['证据强度',edge.strength],['建立时间',edge.created],['关联编号',edge.id]])}
      <h3>引用来源</h3>${sourceCards(list(edge.sources)) || '请检查关联两端的记录'}
      <button class="secondary" data-act="node-detail">${icon('back')}返回节点</button>
    </div>`;
    return;
  }
  const n = byId.get(state.selected);
  const links = incident.get(n.id);
  const sources = list(n.sources);
  const shown = view.nodes.some(v => v.id === n.id);
  const tabs = [['info',n.chain ? '研究推导' : '基本信息'],['relations',`关联 ${links.length}`],['sources',`来源 ${sources.length + Number(!!n.url)}`]];
  const action = ['政策','事件','信号','产业','地区','企业','证据'].includes(n.type) && links.some(e => direction(e)[0]===n.id) ? 'down' : 'up';
  const expanded = state.expanded.includes(n.id);
  const text = state.detail === 'info' ? nodeInfo(n) : state.detail === 'relations' ?
    (links.map(e => `<div class="related">${entry(other(e,n.id))}<button data-edge="${esc(e.id)}" class="${evidence(e)}" title="查看关联依据">${e.from === n.id ? '→' : '←'} ${esc(labelOf(e))} · ${esc(e.kind)}${icon('next')}</button></div>`).join('') || '<p>暂未记录关联。</p>') :
    (sourceCards(sources.concat(n.url ? [n.id] : [])) || '<p>没有直接来源，可上溯查看关联记录。</p>');
  detail.innerHTML = detailsHeader('节点详情') + `<div class="scroll">
    ${shown ? '' : '<button class="notice" data-act="clear">所选节点已被筛去，清除筛选</button>'}
    <div class="type-row">${symbol(n)}<b>${n.type==='结论' ? '综合结论' : esc(n.type)}</b>${grade(n)}<span>${displayDate(n.date)}</span></div>
    <h2>${esc(n.title)}</h2>
    <p class="summary">${esc(str(n.summary))}</p>
    ${n.confidence ? `<p class="confidence"><b>可信度</b> ${esc(str(n.confidence))}</p>` : ''}
    <div class="actions">
      <button class="primary" data-act="${action}">${icon(action==='up'?'upstream':'downstream')}${action==='up' ? '追溯证据' : '追踪影响'}</button>
      ${state.anchor!==n.id || state.mode==='all' ?
        '<button class="secondary" data-act="pivot">'+icon('focus')+'设为中心</button>' :
        `<button class="secondary" data-act="expand">${icon(expanded?'minus':'plus')}${expanded ? '收起关联' : '展开关联'}</button>`}
    </div>
    ${state.anchor !== n.id && state.mode !== 'all' ? `<button class="also" data-act="expand">${expanded ? '收起该节点关联' : '在当前图谱中展开该节点'}</button>` : ''}
    <div class="tabs sections">${tabs.map(([key,label]) => `<button data-tab="${key}" aria-pressed="${state.detail===key}">${label}</button>`).join('')}</div>
    <div class="body">${text}</div>
  </div>`;
}
function modal(title, content) {
  dialog.innerHTML = `<div class="modal-head"><h2 id="dialog-title">${esc(title)}</h2>
    <button data-act="close" class="icon-only" aria-label="关闭">${icon('close')}</button></div>${content}`;
  dialog.showModal();
}
function showIndex(conclusions) {
  const pool = graph.nodes.filter(n => !conclusions || n.type === '结论')
    .sort((a,b) => (b.date||'').localeCompare(a.date||''));
  const options = [...new Set(pool.map(n => n.type))];
  modal(conclusions ? '结论中心' : '记录索引', `<div class="query">
    <label>${icon('search')}<input id="search" placeholder="搜索标题、正文、编号或股票代码" type="search" aria-label="搜索全部记录"></label>
    ${conclusions ? '' : `<select id="kind" aria-label="类型"><option value="">全部类型</option>${options.map(k => `<option>${esc(k)}</option>`).join('')}</select>`}
    </div><div id="hits"></div>`);
  const input = $('#search');
  function results() {
    const needle = input.value.trim().toLowerCase();
    const type = $('#kind')?.value;
    const hits = pool.filter(n => (!type || type===n.type) && (!needle || JSON.stringify(Object.values(n)).toLowerCase().includes(needle)));
    $('#hits').innerHTML = `<small>匹配 ${hits.length} 项 · 选择记录后清除筛选并聚焦</small>` +
      hits.map(n => entry(n, n.superseded_by ? '历史版本' : conclusions ? str(n.confidence) : '')).join('');
  }
  input.oninput = results;
  input.onkeydown = event => { if (event.key === 'Enter' && !event.isComposing) $('#hits button')?.click(); };
  if (!conclusions) $('#kind').onchange = results;
  input.focus();
  results();
}
function help() {
  modal('图谱读法', `<article class="guide">
    <h3>从结论回到证据</h3><p>点击节点查阅详情。选择「设为中心」切换研究对象，或「展开关联」补充一跳的历史关系。局部视图优先显示研究节点，直接引用列在详情的「来源」中。</p>
    <h3>区分关系与因果</h3><p>箭头按记录方向绘制，虚线表示推论或因果假设。点连线查看依据，点图例突出支持、反驳或其他关联。图上相邻不代表因果成立。</p>
    <h3>切换范围</h3><p>「证据溯源」遍历上游，「影响传导」遍历下游，「来源于」关系按证据指向引用者追踪。全局视图按类型分列，点「显示全部来源」纳入证据节点。「限定」属于反面证据，用于限制结论的适用范围。路径包含相应方向的其他关系，请逐条核对关系性质。</p>
    <h3>日期与筛选</h3><p>时间轴按全库记录日期等距排列，保留年、月、日的原始精度。同年前缀较短的记录排在前面，不代表具体发生顺序。拖动两端滑块或点柱选择记录日期，缩小时间范围会隐藏无日期项。多选同一项表示“或”，不同项表示“且”。所有筛选在遍历后生效，链路可能中断。</p>
    <h3>操作</h3><p>拖动画布平移，滚轮缩放，点百分比恢复原始大小。方向键平移，按 / 搜索，Esc 关闭面板。地址末尾的 #编号 可分享中心节点。</p>
    <p>数据更新于 ${esc(graph.updated || '未知')} · ${graph.nodes.length} 个节点 · ${edges.length} 条关联</p>
  </article>`);
}
function raw() {
  const object = edgeId.get(state.edge) || byId.get(state.selected);
  modal('原始记录', `<p class="path">${esc(object.path || object.id)}</p><pre>${esc(JSON.stringify(object,null,2))}</pre>`);
}

function render() {
  view = portion();
  if (state.edge && !view.edges.some(e => e.id === state.edge)) state.edge = '';
  $$('.menu input').forEach(el => el.checked = state.filters[el.dataset.filter].includes(el.value));
  updateToolbar();
  updateTime();
  paint();
  showDetail();
}
function navigate(next, open = false) {
  if (dialog.open) dialog.close();
  if (next.anchor !== state.anchor || next.mode !== state.mode || next.expanded.length !== state.expanded.length) visits.push(structuredClone(state));
  state = next;
  history.replaceState(null, '', '#'+encodeURIComponent(state.anchor));
  document.body.classList.toggle('show-detail', open || !mobile());
  render();
}
function mode(which) {
  const allSources = state.allSources || (which === 'all' && byId.get(state.selected).type === '证据');
  navigate({...state, anchor:state.selected, mode:which, edge:'', detail:'info', highlight:'', expanded:[], allSources});
}
function clearFilters() {
  state.filters = initial().filters;
  state.start = 0;
  state.end = end;
  state.highlight = '';
  render();
}
const commands = {
  reset: () => navigate(initial()),
  home: () => navigate(initial()),
  clear: clearFilters,
  back: () => {
    if (!visits.length) return;
    state = visits.pop();
    history.replaceState(null, '', '#'+encodeURIComponent(state.anchor));
    document.body.classList.toggle('show-detail', !mobile());
    render();
  },
  raw, help, up: () => mode('up'), down: () => mode('down'), pivot: () => mode('local'),
  conclusions: () => showIndex(true), index: () => showIndex(false),
  close: () => dialog.close(),
  details: () => document.body.classList.add('show-detail'),
  hide: () => document.body.classList.remove('show-detail'),
  'node-detail': () => selectNode(state.selected),
  expand: () => {
    const id = state.selected;
    const items = state.expanded.includes(id) ? state.expanded.filter(v => v !== id) : [...state.expanded, id];
    navigate({...state, expanded: items});
  },
  dates: () => { state.start = 0; state.end = end; render(); },
  sources: () => {
    state.allSources = !state.allSources;
    if (!state.allSources && byId.get(state.selected).type === '证据') state.selected = defaultId;
    render();
  },
  plus: () => scale(zoom*1.25), minus: () => scale(zoom/1.25), one: () => scale(1), fit,
};
document.addEventListener('click', event => {
  const target = event.target;
  if (!target.closest('.filter')) closeFilters();
  if (target === dialog) {
    const rect = dialog.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right || event.clientY < rect.top || event.clientY > rect.bottom) dialog.close();
    return;
  }
  const control = target.closest('button,[data-edge]');
  if (!control) return;
  const d = control.dataset;
  if (d.act) commands[d.act]();
  else if (d.mode) mode(d.mode);
  else if (d.key) {
    const menu = control.nextElementSibling;
    const open = menu.hidden;
    closeFilters();
    if (open) {
      menu.hidden = false;
      control.setAttribute('aria-expanded',true);
    }
  } else if (d.clear) {
    state.filters[d.clear] = [];
    closeFilters();
    render();
  } else if (d.day !== undefined) {
    state.start = state.end = Number(d.day);
    render();
  } else if (d.highlight) {
    state.highlight = state.highlight === d.highlight ? '' : d.highlight;
    state.edge = '';
    light();
    showDetail();
  } else if (d.tab) {
    const scroll = $('.scroll').scrollTop;
    state.detail = d.tab;
    showDetail();
    $('.scroll').scrollTop = scroll;
  } else if (d.go) {
    navigate({...initial(), anchor:d.go, selected:d.go}, true);
  } else if (d.node) selectNode(d.node);
  else if (d.edge) selectEdge(d.edge);
});
document.addEventListener('keydown', event => {
  if (dialog.open || event.altKey || event.ctrlKey || event.metaKey) return;
  if (event.key === 'Escape') {
    const filtering = $('.menu:not([hidden])');
    closeFilters();
    if (!filtering && mobile()) commands.hide();
  }
  if (event.key === '/') { event.preventDefault(); closeFilters(); showIndex(false); }
  if (event.target.matches('g.wire') && ['Enter',' '].includes(event.key)) {
    event.preventDefault(); selectEdge(event.target.dataset.edge);
  }
  if (event.target !== vp) return;
  switch (event.key) {
    case 'ArrowLeft': x+=40; break;
    case 'ArrowRight': x-=40; break;
    case 'ArrowUp': y+=40; break;
    case 'ArrowDown': y-=40; break;
    case '=': case '+': commands.plus(); break;
    case '-': commands.minus(); break;
    case '0': commands.fit(); break;
    default: return;
  }
  event.preventDefault();
  transform();
});
window.addEventListener('hashchange', () => {
  const id = hashId();
  if (byId.has(id)) navigate({...initial(), anchor:id, selected:id});
});
let pan;
vp.addEventListener('pointerdown', event => {
  if (event.button || event.target.closest('button,[data-edge]')) return;
  vp.setPointerCapture(event.pointerId);
  vp.classList.add('panning');
  pan = {x:event.clientX-x, y:event.clientY-y};
});
vp.addEventListener('pointermove', event => {
  if (!pan) return;
  x = event.clientX-pan.x; y = event.clientY-pan.y;
  transform();
});
vp.addEventListener('lostpointercapture', () => { pan = null; vp.classList.remove('panning'); });
vp.addEventListener('wheel', event => {
  event.preventDefault();
  const r = vp.getBoundingClientRect();
  scale(zoom*Math.exp(-Math.sign(event.deltaY)*.14),event.clientX-r.left,event.clientY-r.top);
}, {passive:false});
scene.addEventListener('pointerover', event => {
  const node = event.target.closest('.node');
  if (!node || node.contains(event.relatedTarget) || event.pointerType==='touch' || state.highlight || state.edge) return;
  light(node.dataset.node);
});
scene.addEventListener('pointerout', event => {
  const node = event.target.closest('.node');
  if (node && !node.contains(event.relatedTarget)) light();
});
let narrow = mobile();
new ResizeObserver(() => {
  if (mobile() !== narrow) {
    narrow = mobile();
    document.body.classList.toggle('show-detail', !narrow);
    paint();
  } else if (layout && sizeClass() !== layout.size) paint();
  else fit();
}).observe(vp);

if (byId.has(hashId())) state.anchor = state.selected = hashId();
document.body.classList.toggle('show-detail', !mobile());
setupFilters();
setupTime();
render();
