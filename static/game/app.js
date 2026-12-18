/* 《史海浮沉》Phase 1 逻辑与界面
* 规则基准：docs/history-game/huoqubing_v0.3.md v0.3.1 + PROJECT.md。
* 核心逻辑（createGame/choose/finaleState/buildChronicle/存档）与 DOM 解耦，
* 可在 Node 中直接加载测试；浏览器界面仅在存在 document 时初始化。
*/
(function (root, factory) {
var data = (typeof module!== 'undefined' && module.exports)
? require('./data.js')
: root.HISTORY_GAME_DATA;
var api = factory(data);
if (typeof module!== 'undefined' && module.exports) module.exports = api;
root.HISTORY_GAME = api;
if (typeof document!== 'undefined') api.initUI();
})(typeof self!== 'undefined'? self: this, function (DATA) {
'use strict';

var SAVE_KEY = 'history-game-save';
var SCHEMA_VERSION = 1;

function clamp(v) { return Math.max(-2, Math.min(2, v));}

function createGame() {
return {
schemaVersion: SCHEMA_VERSION,
stage: 'intro', /* intro | node | transition | finale | chronicle */
nodeIndex: 0, /* 0..6 对应节点一..七 */
axes: { sharp: 0, feeling: 0, lone: 0},
relations: { weiqing: 0, wudi: 0, ligan: 0},
morale: 0,
tags: [],
choices: [], /* [{nodeId, key}] 仅七节点 */
ending: null, /* orthodox | rewrite | fallen */
clearedOnce: false,
theme: 'paper' /* paper 素简 | ink 墨夜 */
};
}

function hasTag(state, tag) { return state.tags.indexOf(tag)!== -1;}
function title(state) { return hasTag(state, 'TAG_CHAMPION')? '君侯': '将军';}
function fillTitle(state, text) { return text.split('{称谓}').join(title(state));}

function currentNode(state) { return DATA.nodes[state.nodeIndex];}

/* 节点正文 + 延迟回响追加（节点六按标记、节点七按卫青关系） */
function nodeBody(state) {
var node = currentNode(state);
var parts = [node.body];
if (node.echoByTag) {
Object.keys(node.echoByTag).forEach(function (tag) {
if (hasTag(state, tag)) parts.push(node.echoByTag[tag]);
});
}
if (node.echoByWeiqing) {
if (state.relations.weiqing <= -1) parts.push(node.echoByWeiqing.lteMinus1);
else if (state.relations.weiqing >= 1) parts.push(node.echoByWeiqing.gtePlus1);
}
return parts.join('\n');
}

function choose(state, key) {
var node = currentNode(state);
var opt = null;
node.options.forEach(function (o) { if (o.key === key) opt = o;});
if (!opt) throw new Error('unknown option ' + key);
Object.keys(opt.axes || {}).forEach(function (k) { state.axes[k] += opt.axes[k];});
Object.keys(opt.relations || {}).forEach(function (k) {
state.relations[k] = clamp(state.relations[k] + opt.relations[k]);
});
if (opt.conditionalRelation) {
var c = opt.conditionalRelation;
var delta = state.relations[c.who] >= c.ifGte? c.deltaWhenGte: c.deltaWhenLt;
state.relations[c.who] = clamp(state.relations[c.who] + delta);
}
state.morale = clamp(state.morale + (opt.morale || 0));
(opt.tags || []).forEach(function (t) { if (!hasTag(state, t)) state.tags.push(t);});
/* recordAppendIf 在选择当下按当时关系值判定并记录，终局不再倒查 */
var choice = { nodeId: node.id, key: key};
if (opt.recordAppendIf) {
var rc = opt.recordAppendIf;
choice.recordAppend = state.relations[rc.relation] <= rc.lte? rc.text: null;
}
state.choices.push(choice);
return opt;
}

function transitionText(state) {
var node = currentNode(state);
var t = node.transition;
if (!t) return '';
if (t.fixed) return t.fixed;
return hasTag(state, t.ifTag)? t.withTag: t.withoutTag;
}

function isFallen(state) {
return (state.relations.wudi <= -1 && state.morale <= 0) || state.relations.wudi <= -2;
}

function rewriteUnlocked(state) {
return state.relations.wudi >= 1 &&
(state.morale >= 1 || hasTag(state, 'TAG_LARGE_RETINUE') || state.relations.weiqing >= 1);
}

/* 终局正文 + 延迟回响三（按文档顺序判定） */
function finaleBody(state) {
var fallen = isFallen(state);
var echo = null;
if (fallen && state.morale >= 1) echo = DATA.finale.echoes[0].text;
else if (fallen && state.morale <= 0) echo = DATA.finale.echoes[1].text;
else if (state.morale >= 1) echo = DATA.finale.echoes[2].text;
else if (state.morale <= -1 && state.relations.wudi >= 1) echo = DATA.finale.echoes[3].text;
return echo? DATA.finale.body + '\n' + echo: DATA.finale.body;
}

/* 终局只定结局，不改变性格轴，不计入七节点统计 */
function chooseFinale(state, key) {
if (isFallen(state)) {
state.ending = 'fallen';
} else if (key === 'B') {
if (!rewriteUnlocked(state)) throw new Error('rewrite locked');
state.ending = 'rewrite';
} else {
state.ending = 'orthodox';
}
state.stage = 'chronicle';
return state.ending;
}

function optionOf(nodeId, key) {
var found = null;
DATA.nodes.forEach(function (n) {
if (n.id === nodeId) n.options.forEach(function (o) { if (o.key === key) found = o;});
});
return found;
}

function triState(v, texts) {
if (v >= 1) return texts.gte1;
if (v <= -1) return texts.lteMinus1;
return texts.eq0;
}
function axisText(v, texts) {
if (v >= 2) return texts.gte2;
if (v <= -2) return texts.lteMinus2;
return texts.mid;
}

/* 第四段标记筛选：权重降序 → 来源节点降序 → 标记 ID 字典序升序，取前 2，不足兜底 */
function topTagComments(state) {
var held = state.tags
.filter(function (t) {
var d = DATA.tagDictionary[t];
return d && d.weight!== null && d.weight!== undefined;
})
.sort(function (a, b) {
var da = DATA.tagDictionary[a], db = DATA.tagDictionary[b];
if (db.weight!== da.weight) return db.weight - da.weight;
if (db.node!== da.node) return db.node - da.node;
return a < b? -1: (a > b? 1: 0);
});
var comments = held.slice(0, 2).map(function (t) { return DATA.tagDictionary[t].comment;});
while (comments.length < 2) comments.push(DATA.chronicle.verdict.fallback);
return comments;
}

function buildChronicle(state) {
var C = DATA.chronicle;
/* 第一段：七节点史官记录句 + 正史对照（仅按 matchesHistoricalOutcome 统计） */
var records = state.choices.map(function (ch) {
var opt = optionOf(ch.nodeId, ch.key);
var text = opt.record;
if (Object.prototype.hasOwnProperty.call(ch, 'recordAppend')) {
if (ch.recordAppend) text += ch.recordAppend;
} else if (opt.recordAppendIf) {
/* 旧存档无 recordAppend 字段：安全降级，按当前关系值判定 */
var cond = opt.recordAppendIf;
if (state.relations[cond.relation] <= cond.lte) text += cond.text;
}
return fillTitle(state, text);
});
var falseNodes = [];
state.choices.forEach(function (ch) {
var opt = optionOf(ch.nodeId, ch.key);
if (opt.matchesHistoricalOutcome === false && falseNodes.indexOf(ch.nodeId) === -1) {
falseNodes.push(ch.nodeId);
}
});
falseNodes.sort(function (a, b) { return a - b;});
var comparison = falseNodes.length === 0
? C.comparisonAllTrue
: C.comparisonSomeFalse
.replace('{N}', String(falseNodes.length))
.replace('{列表}', falseNodes.join('、'));
var part1 = records.concat([comparison]);

/* 第二段：卫青 / 汉武帝 / 李敢（按节点七标记） / 军心 */
var liganText = null;
Object.keys(C.relations.liganByTag).forEach(function (tag) {
if (hasTag(state, tag)) liganText = C.relations.liganByTag[tag];
});
var part2 = [
triState(state.relations.weiqing, C.relations.weiqing),
triState(state.relations.wudi, C.relations.wudi),
liganText,
triState(state.morale, C.relations.morale)
];

/* 第三段：三条性格轴 */
var part3 = [
axisText(state.axes.sharp, C.axes.sharp),
axisText(state.axes.feeling, C.axes.feeling),
axisText(state.axes.lone, C.axes.lone)
];

/* 第四段：首句 + 标记评语前 2 + 尾句 */
var first, last;
if (state.ending === 'orthodox') {
first = C.verdict.first.orthodox;
last = (hasTag(state, 'TAG_IGNORE_HUNGER') || hasTag(state, 'TAG_KILL_LIGAN'))
? C.verdict.last.orthodoxCold: C.verdict.last.orthodoxWarm;
} else if (state.ending === 'rewrite') {
first = C.verdict.first.rewrite;
if (state.morale <= -1) last = C.verdict.last.rewriteMoraleLteMinus1;
else if (state.relations.weiqing <= -1) last = C.verdict.last.rewriteWeiqingLteMinus1;
else last = C.verdict.last.rewriteElse;
} else { /* fallen */
if (state.morale >= 1) {
first = C.verdict.first.fallenMoraleGte1;
last = C.verdict.last.fallenMoraleGte1;
} else {
first = C.verdict.first.fallenMoraleLte0;
last = C.verdict.last.fallenMoraleLte0;
}
}
var part4 = [fillTitle(state, first)].concat(topTagComments(state)).concat([last]);

return [
{ heading: '这一生', lines: part1},
{ heading: '人物关系与军心', lines: part2},
{ heading: '你是怎样的人', lines: part3},
{ heading: '史官评语', lines: part4}
];
}

function chroniclePlainText(state) {
var parts = buildChronicle(state);
var out = ['《史官录》· 霍去病'];
parts.forEach(function (p) {
out.push('');
out.push('\u3010' + p.heading + '\u3011');
p.lines.forEach(function (l) { out.push(l);});
});
return out.join('\n');
}

/* ---------- 存档（localStorage，try/catch 降级内存态） ---------- */
var memoryStore = {};
var storage = {
get: function () {
try {
if (typeof localStorage!== 'undefined') return localStorage.getItem(SAVE_KEY);
} catch (e) { /* 降级 */}
return Object.prototype.hasOwnProperty.call(memoryStore, SAVE_KEY)? memoryStore[SAVE_KEY]: null;
},
set: function (v) {
try {
if (typeof localStorage!== 'undefined') { localStorage.setItem(SAVE_KEY, v); return;}
} catch (e) { /* 降级 */}
memoryStore[SAVE_KEY] = v;
},
remove: function () {
try {
if (typeof localStorage!== 'undefined') localStorage.removeItem(SAVE_KEY);
} catch (e) { /* 降级 */}
delete memoryStore[SAVE_KEY];
}
};

function save(state) {
try { storage.set(JSON.stringify(state));} catch (e) { /* 忽略 */}
}

function load() {
try {
var raw = storage.get();
if (!raw) return null;
var parsed = JSON.parse(raw);
if (!parsed || parsed.schemaVersion!== SCHEMA_VERSION) return null;
return parsed;
} catch (e) { return null;}
}

function resetSave() { storage.remove();}

/* ---------- 浏览器界面 ---------- */
function initUI() {
var state = load();
if (!state) {
state = createGame();
try { if (localStorage.getItem('theme') === 'dark') state.theme = 'ink'; } catch (e) {}
}
var app = document.getElementById('app');
var themeBtn = document.getElementById('theme-toggle');

function applyTheme() {
document.documentElement.setAttribute('data-theme', state.theme === 'ink'? 'ink': 'paper');
themeBtn.textContent = state.theme === 'ink'? '素简': '墨夜';
themeBtn.setAttribute('aria-label', state.theme === 'ink'? '切换为素简浅色': '切换为墨夜深色');
}
themeBtn.addEventListener('click', function () {
state.theme = state.theme === 'ink'? 'paper': 'ink';
applyTheme(); save(state);
});

function el(tag, cls, text) {
var n = document.createElement(tag);
if (cls) n.className = cls;
if (text!== undefined) n.textContent = text;
return n;
}
function labelClass(historyLabel) {
/* 【演绎】用墨灰，【史载行为】【史载结果】保留朱印红 */
return historyLabel === '\u3010\u6f14\u7ece\u3011'? 'option-label label-yanyi': 'option-label';
}
function button(label, cls, onClick) {
var b = el('button', cls, label);
b.type = 'button';
b.addEventListener('click', onClick);
return b;
}
function confirmTwice(btn, label, action) {
if (btn.dataset.armed === '1') { action(); return;}
btn.dataset.armed = '1';
btn.textContent = '再点一次确认：' + label;
setTimeout(function () {
if (btn.isConnected) { btn.dataset.armed = ''; btn.textContent = label;}
}, 4000);
}

function render() {
app.innerHTML = '';
window.scrollTo(0, 0);
if (state.stage === 'intro') return renderIntro();
if (state.stage === 'node') return renderNode();
if (state.stage === 'transition') return renderTransition();
if (state.stage === 'finale') return renderFinale();
if (state.stage === 'chronicle') return renderChronicle();
}

function footerControls() {
var bar = el('div', 'footer-controls');
var restart = button('重新开始', 'ghost-btn', function () {
confirmTwice(restart, '重新开始', function () {
var theme = state.theme, cleared = state.clearedOnce;
state = createGame();
state.theme = theme; state.clearedOnce = cleared;
state.stage = 'node';
save(state); render();
});
});
var reset = button('重置存档', 'ghost-btn', function () {
confirmTwice(reset, '重置存档', function () {
resetSave();
state = createGame();
applyTheme(); render();
});
});
bar.appendChild(restart);
bar.appendChild(reset);
return bar;
}

function renderIntro() {
var box = el('section', 'panel intro');
box.appendChild(el('p', 'kicker', '史海浮沉 · Phase 1'));
box.appendChild(el('h1', 'game-title', '霍去病'));
box.appendChild(el('p', 'body-text',
'你将以第二人称走过霍去病的七个人生节点。没有标准答案，只有你想成为怎样的人。终局，史官会根据你的真实选择，写下属于你的《史官录》。'));
var start = button(state.choices.length? '继续这一生': '开始这一生', 'primary-btn', function () {
state.stage = state.choices.length >= 7? 'finale': 'node';
state.nodeIndex = Math.min(state.choices.length, 6);
save(state); render();
});
box.appendChild(start);
if (state.clearedOnce) box.appendChild(el('p', 'cleared-note', '首局已通关 · 史官录已读'));
box.appendChild(footerControls());
app.appendChild(box);
}

function renderNode() {
var node = currentNode(state);
var box = el('section', 'panel');
box.appendChild(el('p', 'kicker', '节点' + '一二三四五六七'[node.id - 1] + ' · ' + node.era));
box.appendChild(el('h2', 'node-title', node.title));
if (node.sceneTag) box.appendChild(el('p', 'scene-tag', node.sceneTag));
nodeBody(state).split('\n').forEach(function (line) {
box.appendChild(el('p', 'body-text', line));
});
var list = el('div', 'options');
node.options.forEach(function (opt) {
var b = button('', 'option-btn', function () {
choose(state, opt.key);
state.stage = 'transition';
save(state); render();
});
b.appendChild(el('span', 'option-text', opt.text));
b.appendChild(el('span', labelClass(opt.historyLabel), opt.historyLabel));
list.appendChild(b);
});
box.appendChild(list);
box.appendChild(footerControls());
app.appendChild(box);
}

function renderTransition() {
var box = el('section', 'panel transition');
box.appendChild(el('p', 'transition-text', transitionText(state)));
var next = button('继续', 'primary-btn', function () {
if (state.nodeIndex >= 6) {
state.stage = 'finale';
} else {
state.nodeIndex += 1;
state.stage = 'node';
}
save(state); render();
});
box.appendChild(next);
app.appendChild(box);
}

function renderFinale() {
var box = el('section', 'panel');
box.appendChild(el('p', 'kicker', '终局 · ' + DATA.finale.era));
box.appendChild(el('h2', 'node-title', DATA.finale.title));
finaleBody(state).split('\n').forEach(function (line) {
box.appendChild(el('p', 'body-text', line));
});
var list = el('div', 'options');
if (isFallen(state)) {
var only = button('', 'option-btn', function () {
chooseFinale(state, 'A'); save(state); render();
});
only.appendChild(el('span', 'option-text', DATA.finale.fallenExit));
list.appendChild(only);
} else {
[DATA.finale.optionA, DATA.finale.optionB].forEach(function (opt) {
var locked = opt.key === 'B' &&!rewriteUnlocked(state);
var b = button('', 'option-btn' + (locked? ' locked': ''), function () {
if (locked) return;
chooseFinale(state, opt.key); save(state); render();
});
b.appendChild(el('span', 'option-text', opt.text));
b.appendChild(el('span', labelClass(opt.historyLabel), opt.historyLabel));
if (locked) {
b.disabled = true;
b.appendChild(el('span', 'locked-hint', opt.lockedHint));
}
list.appendChild(b);
});
}
box.appendChild(list);
box.appendChild(footerControls());
app.appendChild(box);
}

function renderChronicle() {
var box = el('section', 'panel chronicle');
box.appendChild(el('p', 'kicker', '史海浮沉'));
box.appendChild(el('h2', 'node-title', '《史官录》'));
var scroll = el('div', 'scroll');
var sealText = state.ending === 'rewrite'? '改命': (state.ending === 'fallen'? '绝笔': '正史');
var seal = el('span', 'scroll-seal', sealText);
seal.setAttribute('aria-hidden', 'true');
scroll.appendChild(seal);
buildChronicle(state).forEach(function (part) {
scroll.appendChild(el('h3', 'scroll-heading', part.heading));
part.lines.forEach(function (line) {
scroll.appendChild(el('p', 'scroll-line', line));
});
});
box.appendChild(scroll);

var copyBtn = button('复制《史官录》', 'primary-btn', function () {
var text = chroniclePlainText(state);
function done() {
copyBtn.textContent = '已复制';
setTimeout(function () { copyBtn.textContent = '复制《史官录》';}, 2000);
}
if (navigator.clipboard && navigator.clipboard.writeText) {
navigator.clipboard.writeText(text).then(done, function () { fallbackCopy(text); done();});
} else {
fallbackCopy(text); done();
}
});
box.appendChild(copyBtn);

var again = button('再活一世', 'primary-btn', function () {
var theme = state.theme;
state = createGame();
state.theme = theme;
state.clearedOnce = true;
state.stage = 'node';
save(state); render();
});
box.appendChild(again);
box.appendChild(footerControls());
app.appendChild(box);

/* 读完《史官录》写入首局通关标记 */
if (!state.clearedOnce) { state.clearedOnce = true; save(state);}
}

function fallbackCopy(text) {
var ta = document.createElement('textarea');
ta.value = text;
ta.style.position = 'fixed';
ta.style.opacity = '0';
document.body.appendChild(ta);
ta.select();
try { document.execCommand('copy');} catch (e) { /* 忽略 */}
document.body.removeChild(ta);
}

applyTheme();
render();
}

return {
DATA: DATA,
SAVE_KEY: SAVE_KEY,
SCHEMA_VERSION: SCHEMA_VERSION,
createGame: createGame,
hasTag: hasTag,
title: title,
nodeBody: nodeBody,
choose: choose,
transitionText: transitionText,
isFallen: isFallen,
rewriteUnlocked: rewriteUnlocked,
finaleBody: finaleBody,
chooseFinale: chooseFinale,
topTagComments: topTagComments,
buildChronicle: buildChronicle,
chroniclePlainText: chroniclePlainText,
save: save,
load: load,
resetSave: resetSave,
initUI: initUI
};
});
