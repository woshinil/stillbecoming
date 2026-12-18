/* 《史海浮沉》Phase 1 数据层
* 严格 1:1 映射 docs/history-game/huoqubing_v0.3.md（内容版本 v0.3.1）。
* 史实标签（historyLabel）与 matchesHistoricalOutcome 严格分离：
* matchesHistoricalOutcome 仅用于《史官录》第一段正史对照统计，
* 不参与结局、关系、军心、性格轴或解锁判定。
*/
(function (root, factory) {
var data = factory();
if (typeof module!== 'undefined' && module.exports) module.exports = data;
root.HISTORY_GAME_DATA = data;
})(typeof self!== 'undefined'? self: this, function () {
'use strict';

var NODES = [
{
id: 1,
title: '出塞初战',
era: '前123年 · 元朔六年 · 17岁\u3010待核\u3011',
body: '你十七岁，第一次随舅舅卫青出塞。陛下给了你八百轻骑\u3010待核\u3011，准你相机行事。前方地平线升起烟尘，看不清敌军虚实，大军尚在身后。',
options: [
{
key: 'A',
text: '“不等大军，率八百轻骑直扑敌阵。”',
historyLabel: '\u3010史载行为\u3011',
matchesHistoricalOutcome: true,
axes: { sharp: 1, lone: 1},
relations: { weiqing: -1, wudi: 1},
morale: 0,
tags: ['TAG_YOUNG_EDGE', 'TAG_CHAMPION'],
record: '年十七，轻骑独出，斩获过当\u3010待核\u3011，封冠军侯。史臣谨记之。',
recordAppendIf: { relation: 'weiqing', lte: -1, text: '舅忧其轻进，不能止。'}
},
{
key: 'B',
text: '“紧随大军，守住侧翼策应。”',
historyLabel: '\u3010演绎\u3011',
matchesHistoricalOutcome: false,
axes: { sharp: -1, lone: -1},
relations: { weiqing: 1},
morale: 0,
tags: ['TAG_STEADY_START'],
record: '年十七，从大将军出塞，谨守侧翼。史官查无奇功，亦无大过。'
},
{
key: 'C',
text: '“先遣二十骑探明虚实，再定进退。”',
historyLabel: '\u3010演绎\u3011',
matchesHistoricalOutcome: false,
axes: { sharp: -1},
relations: {},
morale: 0,
tags: ['TAG_SCOUT_FIRST'],
record: '年十七，先遣候骑而后动，虽无失着，所获不及奇兵。'
}
],
transition: {
ifTag: 'TAG_CHAMPION',
withTag: '此后两年，你以冠军侯之名声震长安，深得陛下赏识。',
withoutTag: '此后两年，你虽未在首战封侯\u3010演绎\u3011，仍凭外戚资历与军中历练留在近侍左右，渐入陛下视野。'
}
},
{
id: 2,
title: '陛下教兵法',
era: '前121年春前后 · 约19岁\u3010待核\u3011',
body: '陛下召你入宫，说要亲自教你孙、吴兵法。殿中近臣垂首而立，都在等你的回话。',
options: [
{
key: 'A',
text: '“臣顾方略何如耳，不至学古兵法。”',
historyLabel: '\u3010史载行为\u3011',
matchesHistoricalOutcome: true,
axes: { sharp: 1, lone: 1},
relations: { wudi: 1},
morale: 0,
tags: ['TAG_NO_OLD_BOOKS'],
record: '上欲教之孙吴兵法，对曰：顾方略何如耳，不至学古兵法。史官录其言，未录上之色。'
},
{
key: 'B',
text: '“臣年少浅陋，愿恭谨受教于陛下。”',
historyLabel: '\u3010演绎\u3011',
matchesHistoricalOutcome: false,
axes: { sharp: -1, lone: -1},
relations: { wudi: 1},
morale: 0,
tags: ['TAG_HUMBLE_STUDY'],
record: '上授以兵法，从之甚谨。史官曰：少年知所敬，然锋芒略敛。'
},
{
key: 'C',
text: '“臣愿受教，唯兵法须在临阵时验证。”',
historyLabel: '\u3010演绎\u3011',
matchesHistoricalOutcome: false,
axes: {},
relations: {},
morale: 0,
tags: ['TAG_TEST_IN_BATTLE'],
record: '对曰兵法在临阵，上颔之。史官不知天子意在嘉许，抑或观望。'
}
],
transition: {
ifTag: 'TAG_CHAMPION',
withTag: '前121年春，你拜骠骑将军，出陇西转战六日\u3010待核\u3011；入夏，再奉命与合骑侯公孙敖分道出北地。',
withoutTag: '前121年春，陛下仍擢你为骠骑将军\u3010演绎：跳过首战封侯之晋升衔接\u3011；入夏，命你与合骑侯公孙敖分道出北地。'
}
},
{
id: 3,
title: '祁连山，友军失期',
era: '前121年夏 · 约20岁\u3010待核\u3011',
body: '你已是骠骑将军。夏日分道进军，原定与合骑侯公孙敖会师，他那一路却在塞外迷失方向，迟迟未至。你部已深入敌境，军粮渐减，前方敌情不明。',
options: [
{
key: 'A',
text: '“不等了，孤军继续深入祁连山。”',
historyLabel: '\u3010史载行为\u3011',
matchesHistoricalOutcome: true,
axes: { sharp: 1, lone: 1},
relations: { wudi: 1},
morale: 0,
tags: ['TAG_SOLO_QILIAN'],
record: '夏，与合骑侯期会，侯失期，{称谓}不待，孤军深入祁连，斩获甚众\u3010待核：原稿记三万余\u3011。功归于独进，亦有人坐失期论罪。'
},
{
key: 'B',
text: '“原地扎营等候友军，会师后再进。”',
historyLabel: '\u3010演绎\u3011',
matchesHistoricalOutcome: false,
axes: { sharp: -1, lone: -1},
relations: { wudi: -1},
morale: 1,
tags: ['TAG_WAIT_ALLY'],
record: '夏，驻军待合骑侯，侯终不至，战机亦失。持重而无功，本不足书，史官姑存之。'
},
{
key: 'C',
text: '“分遣一支侧翼搜寻友军，主力缓步推进。”',
historyLabel: '\u3010演绎\u3011',
matchesHistoricalOutcome: false,
axes: { lone: -1},
relations: {},
morale: 1,
tags: ['TAG_SPLIT_SEARCH'],
record: '分兵寻友，主力缓进，军容虽整，所获不及全力突进者。'
}
],
transition: { fixed: '入秋，匈奴浑邪王部生变，遣使请降。'}
},
{
id: 4,
title: '浑邪王来降',
era: '前121年秋 · 约20岁\u3010待核\u3011',
body: '浑邪王率数万部众来降，陛下命你前往受降。隔水相望，对岸降众见汉军威仪，忽然骚动，已有人拨马欲逃。局面只在一瞬之间。',
options: [
{
key: 'A',
text: '“率轻骑直入其阵，当场斩杀欲逃者。”',
historyLabel: '\u3010史载行为\u3011',
matchesHistoricalOutcome: true,
axes: { sharp: 1, feeling: -1},
relations: { wudi: 1},
morale: 0,
tags: ['TAG_BLOOD_SURRENDER'],
record: '受降之际，降众骚动欲亡，{称谓}驰入其阵，诛欲逃者数千\u3010待核：原稿记八千\u3011，余众乃定。史官记其功，亦记其杀。'
},
{
key: 'B',
text: '“隔水高声安抚，静候浑邪王自行约束。”',
historyLabel: '\u3010演绎\u3011',
matchesHistoricalOutcome: false,
axes: { sharp: -1, feeling: 1},
relations: { wudi: -1},
morale: -1,
tags: ['TAG_FLED_SURRENDER'],
record: '欲缓言抚之，降众溃亡者甚众，汉军追抚疲惫。史官注：仁心可见，事则未成。'
},
{
key: 'C',
text: '“只带数骑直入浑邪王大帐，当面定盟稳局。”',
historyLabel: '\u3010演绎\u3011',
matchesHistoricalOutcome: false,
axes: { sharp: 1, feeling: 1},
relations: { wudi: 1},
morale: 1,
tags: ['TAG_SOLO_PACT'],
record: '单骑入王帐，与浑邪王当面定盟，降众遂安。此条史书无载，列为假设之笔。'
}
],
transition: { fixed: '两年后，汉军倾国北伐漠北。'}
},
{
id: 5,
title: '漠北，狼居胥与余粮',
era: '前119年 · 约21岁\u3010待核\u3011',
sceneTag: '\u3010场景演绎·史载习性\u3011',
body: '漠北大捷，封狼居胥，天下震动。\n凯旋的军阵中，太官辎重车仍随军而行。车上吃不完的粱肉被弃置道旁，不远处却有负伤疲惫的士卒捧着干粮发愣。',
options: [
{
key: 'A',
text: '“传令下去，把太官车上余下的酒肉分给士卒。”',
historyLabel: '\u3010演绎\u3011',
matchesHistoricalOutcome: false,
axes: { feeling: 1, lone: -1},
relations: {},
morale: 1,
tags: ['TAG_SHARE_FOOD'],
record: '归途见士有饥者，{称谓}命分太官余食予军中。此条史书无载，列为假设之笔。'
},
{
key: 'B',
text: '“不必过问，车中余弃粱肉听其自然。”',
historyLabel: '\u3010演绎\u3011',
matchesHistoricalOutcome: true,
axes: { feeling: -1, lone: 1},
relations: {},
morale: -1,
tags: ['TAG_IGNORE_HUNGER'],
record: '既还，太官重车余弃粱肉，而士有饥者；其在塞外，犹令穿域蹋鞠\u3010待核：出处与役次\u3011。史官之笔，至此一顿。'
},
{
key: 'C',
text: '“自己不动那些酒肉，也不过问车中处置。”',
historyLabel: '\u3010演绎\u3011',
matchesHistoricalOutcome: false,
axes: { lone: 1},
relations: {},
morale: 0,
tags: ['TAG_SILENT_FOOD'],
record: '于余食之事不食亦不问，士卒莫测其意，史官亦难断其心。'
}
],
transition: { fixed: '漠北凯旋后，你的声望彻底盖过舅舅卫青。'}
},
{
id: 6,
title: '旧部来投',
era: '前119—前118年 · 约22岁\u3010待核\u3011',
body: '大将军府渐渐冷清，你的门庭却日益喧闹。许多曾追随卫青的旧部与门客，陆续递上名刺，改投你的门下。卫青府中始终没有传出半句怨言。',
echoByTag: {
TAG_IGNORE_HUNGER: '只是塞外余弃粱肉之事传回军中，底层老卒私下多有微词，与你府前门庭若市的景象颇不相称。',
TAG_SHARE_FOOD: '前番归途分粮之举亦在营中传开，不少底层老卒私下赞你虽年少贵盛，却尚知军中疾苦。'
/* TAG_SILENT_FOOD 无追加 */
},
options: [
{
key: 'A',
text: '“来投者多得官爵，门下渐盛。”',
historyLabel: '\u3010史载结果\u3011',
matchesHistoricalOutcome: true,
axes: { sharp: 1, lone: -1},
relations: { weiqing: -1, wudi: 1},
morale: 0,
tags: ['TAG_LARGE_RETINUE'],
record: '大将军故人门下多去事{称谓}，辄得官爵。舅日退，甥日贵，史官直书其事，不加评语。'
},
{
key: 'B',
text: '“婉拒大半来投者，请他们仍以大将军府为重。”',
historyLabel: '\u3010演绎\u3011',
matchesHistoricalOutcome: false,
axes: { sharp: -1, feeling: 1},
relations: { weiqing: 1},
morale: 0,
tags: ['TAG_DEFER_UNCLE'],
record: '旧部来投，{称谓}多辞之，言不敢夺舅之门下。史官称其知礼。'
},
{
key: 'C',
text: '“不论旧主是谁，只留有真才实学者。”',
historyLabel: '\u3010演绎\u3011',
matchesHistoricalOutcome: false,
axes: { feeling: -1, lone: 1},
relations: {},
morale: 0,
tags: ['TAG_MERIT_ONLY'],
record: '取士不问旧主门第，门下不众而皆能。史官注：长安贵游多有不悦。'
}
],
transition: { fixed: '不久，长安暗流再起，旧怨终究找上了卫家。'}
},
{
id: 7,
title: '李敢之怒',
era: '约前118年 · 约22岁\u3010待核\u3011',
body: '李广将军自刎之后，其子李敢始终怨恨卫青。后来，他击伤了你的舅舅。卫青没有声张，你是从别处听来的消息。',
echoByWeiqing: {
lteMinus1: '你与舅舅近来渐生疏离，他挨了这一击，竟连半句口信也没递到你府上——你还是从门下宾客的议论里才得知此事。',
gtePlus1: '舅舅平素最护着你，此次强忍不发，更像是怕你年少气盛，平白卷入李氏旧怨。'
/* 卫青 == 0 无追加 */
},
options: [
{
key: 'A',
text: '“此事岂能善罢。从猎甘泉宫时，怨而射杀李敢。”',
historyLabel: '\u3010史载行为\u3011',
matchesHistoricalOutcome: true,
axes: { sharp: 1, lone: 1},
relations: { ligan: -2},
/* 汉武帝条件变化：当前 >=0 则 0，当前 <=-1 则 -1 */
conditionalRelation: { who: 'wudi', ifGte: 0, deltaWhenGte: 0, deltaWhenLt: -1},
morale: -1,
tags: ['TAG_KILL_LIGAN'],
record: '敢击伤大将军，{称谓}怨之，于甘泉从猎时射杀敢\u3010待核：年份\u3011。上讳言，云鹿触杀之。史官知其事，故存之。'
},
{
key: 'B',
text: '“亲往李敢处，代舅舅致意，劝其罢手息怨。”',
historyLabel: '\u3010演绎\u3011',
matchesHistoricalOutcome: false,
axes: { sharp: -1, feeling: 1, lone: -1},
relations: { ligan: 1, weiqing: 1},
morale: 1,
tags: ['TAG_RECONCILE_LIGAN'],
record: '敢怨大将军，{称谓}亲往解之，两家之怨遂释。此条史书无载，列为假设之笔。'
},
{
key: 'C',
text: '“将李敢伤人之事禀明陛下，请天子按法裁断。”',
historyLabel: '\u3010演绎\u3011',
matchesHistoricalOutcome: false,
axes: { sharp: -1, lone: -1},
relations: { ligan: -1, weiqing: 1},
morale: 0,
tags: ['TAG_REPORT_LIGAN'],
record: '以敢伤大将军闻于上，上命薄惩之，敢虽伏法，心中之怨未消。'
}
],
transition: { fixed: '转眼到了元狩六年。'}
}
];

var FINALE = {
title: '病',
era: '前117年 · 元狩六年\u3010待核\u3011 · 约23岁（一作24岁\u3010待核\u3011）',
body: '你病了。军医来过几次，只说脉象沉杂，说不清究竟是什么病。长安仍传闻陛下有意再图漠北，等着你披甲出征。',
/* 延迟回响三：按顺序判定，命中即追加 */
echoes: [
{ when: 'fallenAndMoraleGte1', text: '此前战事屡失圣心，府外门庭早已冷落；营中虽尚有旧卒私下为你祈福，面对圣意，却终无人敢入宫为你请医转圜。'},
{ when: 'fallenAndMoraleLte0', text: '此前战事屡失圣心，府外门庭早已冷落，病榻之外，竟无一人愿入宫为你请医转圜。'},
{ when: 'moraleGte1', text: '营中旧卒听闻你卧病，私下在营外为你祈福，有将校愿代你上书请假调养。'},
{ when: 'moraleLteMinus1AndWudiGte1', text: '营中并无多少人替你牵挂，好在榻前太医仍是陛下亲自遣来的。'}
],
fallenExit: '“沉默卧榻，无人敢替你叩宫门。”',
optionA: { key: 'A', text: '“隐忍不言，仍待随驾出征。”', historyLabel: '\u3010史载结果\u3011', ending: 'orthodox'},
optionB: {
key: 'B',
text: '“向陛下请辞兵权，退养病体。”',
historyLabel: '\u3010演绎\u3011',
ending: 'rewrite',
lockedHint: '圣眷未深或朝野乏人转圜，此时请辞恐招猜忌'
}
};

/* 全量标记字典（22 项）：权重 null 不参与第四段排序 */
var TAG_DICTIONARY = {
TAG_KILL_LIGAN: { name: '射杀李敢', node: 7, weight: 10, comment: '甘泉一箭，既护舅父，亦寒旧勋之心。'},
TAG_IGNORE_HUNGER: { name: '不恤士卒', node: 5, weight: 9, comment: '塞外余弃粱肉而士有饥者，功虽盖世，仁则有亏。'},
TAG_FLED_SURRENDER: { name: '降众逃散', node: 4, weight: 8, comment: '浑邪受降之际缓言失机，仁心虽在，大局已误。'},
TAG_SHARE_FOOD: { name: '同甘', node: 5, weight: 8, comment: '归途分食予卒，虽非史书旧笔，读之犹觉温厚。'},
TAG_RECONCILE_LIGAN: { name: '化怨', node: 7, weight: 8, comment: '亲赴李敢处解怨，化干戈于无形，较之快意恩仇更难。'},
TAG_WAIT_ALLY: { name: '等候友军', node: 3, weight: 7, comment: '祁连山前驻军待友，守礼有余，失机可惜。'},
TAG_BLOOD_SURRENDER: { name: '受降之血', node: 4, weight: 7, comment: '受降斩逃者数千\u3010待核\u3011，断决如雷，亦留血名。'},
TAG_SOLO_PACT: { name: '单骑定盟', node: 4, weight: 6, comment: '单骑入王帐定盟，胆气过人，亦近奇笔。'},
TAG_LARGE_RETINUE: { name: '门下众', node: 6, weight: 6, comment: '卫氏旧部半入其门，盛极之际，已伏消长之势。'},
TAG_DEFER_UNCLE: { name: '让贤念旧', node: 6, weight: 6, comment: '辞却旧部来投，盛年知止，不夺舅氏之望。'},
TAG_YOUNG_EDGE: { name: '少年锋芒', node: 1, weight: 5, comment: '年十七即敢孤军突进，天授锐气，非人力可学。'},
TAG_SOLO_QILIAN: { name: '孤军深入', node: 3, weight: 5, comment: '友军失期而不顾，独驱祁连，唯锐进二字足以名之。'},
TAG_NO_OLD_BOOKS: { name: '不拘古法', node: 2, weight: 4, comment: '殿上辞孙吴古法，少年意气，一览无余。'},
TAG_MERIT_ONLY: { name: '唯才是举', node: 6, weight: 4, comment: '择士不问旧主门第，虽孤傲，却少门户之见。'},
TAG_REPORT_LIGAN: { name: '交由圣裁', node: 7, weight: 4, comment: '借天子法度折冲旧怨，守礼而未尽消恨。'},
TAG_CHAMPION: { name: '冠军侯', node: 1, weight: null, comment: null},
TAG_STEADY_START: { name: '初战持重', node: 1, weight: null, comment: null},
TAG_SCOUT_FIRST: { name: '先探后击', node: 1, weight: null, comment: null},
TAG_HUMBLE_STUDY: { name: '恭谨受教', node: 2, weight: null, comment: null},
TAG_TEST_IN_BATTLE: { name: '临阵验法', node: 2, weight: null, comment: null},
TAG_SPLIT_SEARCH: { name: '分兵寻友', node: 3, weight: null, comment: null},
TAG_SILENT_FOOD: { name: '不言不问', node: 5, weight: null, comment: null}
};

var CHRONICLE = {
comparisonAllTrue: '\u3010正史对照\u3011七事走向皆与史载大略相合。须说明：其中节点五为据史载现象所作的抉择演绎，并非史载霍去病当时的具体行为。',
comparisonSomeFalse: '\u3010正史对照\u3011此生与史载走向相异者共 {N} 处（节点{列表}），皆作假设之笔存录。',
relations: {
weiqing: { gte1: '舅甥相安，大将军终无后顾之忧。', eq0: '舅甥虽无大隙，亦难言亲密。', lteMinus1: '舅忧之，终不能止。'},
wudi: { gte1: '上深倚之，宠信一时无两。', eq0: '上观其进退，宠信未笃。', lteMinus1: '上渐失所望，圣眷日薄。'},
morale: { gte1: '士卒感其恩，愿为之死。', eq0: '军中奉令唯谨，无大怨，亦无深恩。', lteMinus1: '军中怨之者众，特慑其威而不敢言。'},
liganByTag: {
TAG_RECONCILE_LIGAN: '李氏旧怨，卒由一言而释。',
TAG_REPORT_LIGAN: '敢虽受天子薄惩，终未释怀。',
TAG_KILL_LIGAN: '敢死于甘泉射猎，上讳言鹿触。'
}
},
axes: {
sharp: { gte2: '好疾驰独进，不顾后阵。', lteMinus2: '持重慎行，不轻涉险。', mid: '进退之间各有取舍，史官一时难断。'},
feeling: { gte2: '重袍泽与私情，不忍以冷铁论人。', lteMinus2: '重功轻情，凡事唯以成败论之。', mid: '情与功皆有所顾，难偏一端。'},
lone: { gte2: '不屑与人谋，独往独来。', lteMinus2: '善结众人，凡事留有余地。', mid: '时而独行，时而合众，性情莫测。'}
},
verdict: {
fallback: '一生行事皆有迹可循，毁誉留待后世。',
first: {
orthodox: '元狩六年\u3010待核\u3011，{称谓}卒，年约二十三（一作二十四）\u3010待核\u3011。史册未载死因，史官亦不敢妄揣。',
rewrite: '元狩六年\u3010待核\u3011，{称谓}辞兵归养，得保余年。自此以下，皆为假设之笔，不入正史。',
fallenMoraleGte1: '{称谓}卧病，圣意既疏，朝堂之上竟无人敢入宫进言。史官掩卷，只记一字：卒。',
fallenMoraleLte0: '{称谓}卧病，无人为之请医，无人为之进言。史官翻遍简牍，竟寻不到一个愿替{称谓}开口之人，遂只记一字：卒。'
},
last: {
orthodoxCold: '功名如流星划夜，耀眼之极，亦冷冽之极。',
orthodoxWarm: '少年早逝，未尽其才，史官掩卷而叹。',
rewriteMoraleLteMinus1: '功成身退，然军中怨之者不少。',
rewriteWeiqingLteMinus1: '虽得善终，然长安旧宅中，舅甥终未复初。',
rewriteElse: '虽违史册之命，终究无愧平生；唯盛名之下，余生亦难尽安。',
fallenMoraleGte1: '军中尚有人念其旧恩，然圣意既决，终无人敢叩宫门。',
fallenMoraleLte0: '生前既失圣心，又无死士相护，史笔至此，无可再书。'
}
}
};

return {
version: 'v0.3.1',
nodes: NODES,
finale: FINALE,
tagDictionary: TAG_DICTIONARY,
chronicle: CHRONICLE
};
});
