# screenplay-writer · 中文编剧

从一个点子写到分集剧本，或把小说改成可表演的场景。原创和改编共用一个入口。改编时会核对原文、人物知情范围和改动依据。只想润色一场戏，也可以单独提出。

[安装](#安装) · [技能入口](SKILL.md) · [红果十讲](references/hongguo.md) · [爆款潜力诊断](references/hit-review.md) · [故事因果检查](references/eight-beats.md) · [首集选切点](references/first-episode.md) · [爽点与长篇推进](references/serial.md) · [工作表](assets/workbook.md) · [语言精修](references/humanizer-drama.md) · [台词容量与节奏](references/dialogue-density.md)

## 编剧方法默认参与创作和审稿

直接说要写什么、交什么即可。写作、续写、改编、下达指令和审稿都会用[编剧五书](references/craft.md)推演，短剧同时用红果十讲和八段因果。人物怎么选、对方为什么改变反应、结尾在哪儿停，都用当前稿里的细节回答。只要正文时不附理论过程。

> $screenplay-writer 给我第 19 集创作指令。

看[总编给执行编剧的示例](references/editorial.md)和[对照成稿的审查](references/full-review.md)。两张订单撞期，租一台相机就能两单都接。可女儿要独自掏钱，母亲答不答应？创作指令把这一轮交给编剧去写。审稿时再查母亲说了什么，女儿才改了账。

## 用编剧五书改一场戏

儿子刚起了个头，台下的母亲就笑了。散场后，儿子嫌她笑早了。母亲把晚场票往他手上一拍，让他退钱。可他掏出钱包，她又一把按住了。

先读[《笑早了》两场正文](assets/laugh-original.txt)，再看[三稿为什么换掉最后一句](references/craft-practice.md)。技能会从[八个练习](references/craft.md)里选用适合本稿的方法。原创和改编共用，沿用现有阶段和工作表。

> $screenplay-writer 这两个人每句话都很顺，戏却推不动。替双方各想一次对方会怎么答。把最有理由拒绝的人写到真的拒绝，只改这一轮，保留结尾。

> $screenplay-writer 只审人物弧光。结尾他是真的换了做法，还是观众才知道他一直如此？用前后两处行动说明，证据不够的地方标出来。

> $screenplay-writer 这三场可以互换。试换顺序，看哪种排法让观众带着不同的判断看最后一场。只给建议，保留原稿。

在技能根目录可以[离线查询](scripts/find_cases.py)，也能按原行号[分读纸稿](scripts/read_scene.py)。`action` 看动作、特写和字幕，`sound` 看发声和音效，`blind` 遮去发言人和提示。创作稿加 `--format draft`。工具按标记筛选文本，实际听见什么、停多久还要结合原稿和读演。

```sh
python3 scripts/find_cases.py 五书
python3 scripts/find_cases.py "五书 对手戏"
python3 scripts/find_cases.py CW05
python3 scripts/find_cases.py 五书练习
python3 scripts/find_cases.py 创作指令
python3 scripts/read_scene.py assets/laugh-original.txt --view action
python3 scripts/read_scene.py assets/laugh-original.txt --scene 1-2 --view sound
python3 scripts/read_scene.py assets/drafts/example.txt --format draft --view blind
```

## SOP 1.9 · 全维度审核与总编终审

有短剧正文时，直接说「全维度审查」「严格审查」「严审」或「帮我从头到尾把把关」即可。意思相近的整体审稿请求都按 [SOP 1.9](references/full-review.md) 执行，无需每次列出方法和项目。

先对照本项目锁定大纲，结合[编剧五书 CW01–CW08](references/craft.md)和[红果短剧编剧十讲 HG01–HG10](references/hongguo.md)，每集查完 18 项，再做 8 项整批连读复核。每集先单看能否入戏，再接上集尾看有没有推进。若结果符合大纲却缺少成立的过程，指出最早缺哪一步、影响什么、改后如何验收。缺大纲时先审能判的内容，标明待核集段和所需版本。

> $screenplay-writer 严格审查，重点看人物动机。

这句会做完整审查并详述动机。「只查人物动机」只做专项。「只给 Gemini 修改指令」保留原审查范围，只改变交付内容。

> $screenplay-writer 请按锁定大纲对第 6–10 集做严格全方位审查。逐集给结论，再汇总整批问题，分开列出必须修改、可选优化和制作端处理。保留原稿。

> $screenplay-writer 全维度审核这批剧本，只给 Gemini 修改指令。

第二种用法在内部完成同样的检查与分级，最终只交可转发的修改要求。你也可以直接让助手担任[总编](references/editorial.md)。

> $screenplay-writer 这次你担任总编。我做最终决定，另有执行编剧。请检查这一集，先给结论。若需退修，给我能转发的修改任务。若通过，直接给我下一集的创作指令。不要改正文或同步仓库。

纸稿全审默认单集 60–90 秒、每秒 4 个汉字。现场对白、OS、人物 VO 分开统计并合计，另留不与发声重叠的动作、停顿和转场时间。连续发言超过 25 字复核，达到 40 字重点复核。连续无人物发声满 3 秒复核，超过 5 秒重点复核。可指定项目参数，最终时长由配音及成片验证。

沿用 P01–P08、T01–T20 和严格 O2 投稿检查。已有同名技能时，请先备份本地改动，再按下方说明更新。

## 安装

在 Codex 中向技能安装器发送下面这句话。

```text
$skill-installer 请从 https://github.com/linglong1986/screenplay-write 的根目录（路径为 .）安装技能，安装目录名指定为 screenplay-writer。
```

手动安装时，在项目根目录执行以下命令。

```sh
git clone https://github.com/linglong1986/screenplay-write.git .agents/skills/screenplay-writer
```

如果下载 ZIP，请将解压后的 `screenplay-write-main` 文件夹改名为 `screenplay-writer`，再放入项目的 `.agents/skills/`。确认 `SKILL.md` 直接位于 `.agents/skills/screenplay-writer/` 内。重启 Codex 后，用 `$screenplay-writer` 调用。语言精修流程 `humanizer-drama` 已内置，无需另装。

## 从一个点子到交稿

> $screenplay-writer 我想写一对母女合开照相馆的故事。先给我一句话故事和项目定位，每个阶段等我审核。

完整项目按 [P01–P08](SKILL.md) 推进。[八段式](references/eight-beats.md)直接用在每次写稿和改稿里。给一个点子即可。有旧稿就从原阶段接着写。只有影响当前稿的关键决定还缺答案时，才一次问一个问题。

| 阶段 | 你会看到什么 |
| --- | --- |
| P01 定位 | 比较两种卖点，推荐一句话故事。谁为什么一直这样做？这回出了什么事？记下时代、地域、季节和视觉风格。 |
| P02 方案 | 沿用定位，把第一次失手、接连失去的东西、两难选择、短暂胜利和结局串起来。一并核对因果和剧情离不开的场景、服装。 |
| P03 结构 | 写到结局的全剧大纲、分集和前三集分场。按事件拆集，按故事日规划复用场景与换装节点。 |
| P04 人物 | 依据经历、选择和代价写人物小传，核对关系与知情范围，建立基础造型与服装档案，按人编号并标出适用场合。 |
| P05 小样 | 前三集正文。让人物在场上做出选择，逐场登记场景、人物和实际穿着。 |
| P06 续写 | 按批交正文，看上次的得失怎样逼出下一招。沿用已有编号，补登临时场景与换装。 |
| P07 精修 | 用正文核对前因后果，拿掉解释后再看结局是否有说服力。全剧查漏登和穿帮。 |
| P08 交付 | 整理定稿，制作前确认实际场景、服装与参考图需求，内部检查记录另存。 |

默认逐阶段审核，P06 按批审核。明确要求“一次写到 P03”时，会在 P03 交审，中间各版保留自审记录。单说“继续”或“自动挡”不会扩大授权。无需再批八段或另交故事卡。只想改一句台词、审一个结局或试写一场，直接说明范围即可。

## 场景与服装先规划，逐场登记，制作前确认

> $screenplay-writer 按全剧大纲和人物小传规划场景、常服与剧情服装。先列复用范围和换装原因，还没写到的场次不提前定款色。

> $screenplay-writer 把现有第18、19集的场景和人物服装登记出来。标清哪些是正文写明的、哪些还要设计，检查跨集接戏，保留原稿。

[规划和登记办法](references/scene-wardrobe.md)适用于原创、改编和旧稿接续。按故事时间安排服装，跨集直连沿用原套。先看[落稿前的规划](assets/scene-wardrobe-plan.json)，再对[实写后的登记](assets/scene-wardrobe-example.json)。已写几集却缺档时，沿用现有决定补规划，再回填正文。只交正文时记录另存。

例如[照相馆两集](assets/serial-original.txt)里，罗桂兰在 18-2 摘下围裙。19-1 紧接她手捏纸角的动作，不能又穿回围裙。梁叔只在电话里发声，团员们没台词却入画。

## 把红果十讲用进短剧创作

从[十讲的用法和学习来源](references/hongguo.md)按问题进入。完整短剧项目在当前阶段自动检查，保留原来的八段因果和逐阶段审核。也能单独检验一个点子、一对集尾集头或一份锁稿。只依据提供的材料判断，不能预测市场结果。

> $screenplay-writer 给这个点子做两版定位。换一个真正会改变行动的条件。各拟一个片名，指出第一次让人信服的动作。只做 P01。

> $screenplay-writer 只诊断这版大纲的爆款潜力。第一次反击成功以后，观众还在等哪件事？找出一处最该保留的回报和一处可能放弃追看的位置。保留锁稿，不推进阶段。

[《我外婆是那场雨》三集短样](assets/hongguo-original.txt)与[创作取舍](references/hongguo-practice.md)展示一次完整尝试。孩子画纸上擦掉的一朵云，怎样让一次如愿以偿变成下一集的难题？

[《妈，往我正手喂》逆袭练习](references/hongguo-rally.md)把同一个动作写三次。第一次是照顾女儿，第二次是为了赢球，第三次却差点输掉比赛。

可在技能根目录离线查方法。原文链接仅供追溯。

```sh
python3 scripts/find_cases.py 红果
python3 scripts/find_cases.py "红果 信息差"
python3 scripts/find_cases.py HG07
python3 scripts/find_cases.py 爆款诊断
python3 scripts/find_cases.py 红果练习
python3 scripts/find_cases.py "红果 逆袭练习"
```

## 单集独立入戏

> $screenplay-writer 假设观众从第三集点进来，先只看这一集，再连着第二集结尾看。哪里缺了前提，哪里可以留悬念？只给 Gemini 修改方向和验收标准，不代写台词。

短剧从分集设计到逐集复审都用[单集独立入戏](references/episode-entry.md)。单看时找本集的证据，连看时找第一处新进展。两项分开判断。只给一集也能检查单看效果，缺失的上集衔接留待核实。

## 试写一场

**原创**

> $screenplay-writer 一位开照相馆的女儿替离异的父亲报了相亲会。母亲抱着外孙女来问，能不能也替她报一个？试两个开头，选一个写成第一集。只交正文。

**小说改编**

> $screenplay-writer 把我附上的这章小说改成两集。保留人物关系和最后一句。先列出原文里不能挪的因果，再给分场正文，把补写内容另列。

**中后段改稿**

> $screenplay-writer 比较这几集里的三次反击，找出拿掉后不影响剧情的一场。换成上次胜利带来的新难题。给两种集尾，并各写下一集的第一个回应。

**从连续视频学写法**

> $screenplay-writer 从我给的连续几集里选一处爽点，把上集最后的动作和下集第一个回应并排。指出拿掉哪一步就不成立。换到我的故事里，给一版集尾和下一集开场，缺集不要补猜。

**对照两版分集**

> $screenplay-writer 对照两个版本，找出当事人第一次亲自拒绝的那场。把预演和正叙分开，找不到就标缺口。在她回答前后各试一个集尾，接写下一集的第一轮对白，告诉我哪一刀更适合这场戏。

**只调台词**

> $screenplay-writer 只改母亲的对白。她想留下女儿吃饭，又不肯承认自己怕冷清。保留原有动作、女儿的答话和最后一句。

## 按写作问题查示例

| 要解决的问题 | 方法与示范 |
|---|---|
| 第一集从哪里开始 | [十三部首集拆解](references/first-cases.md) · [两种写法对照](references/first-practice.md) |
| 一场冲突怎样推过几集 | [同题三写《末场》](references/driver-practice.md) · 人情与利益、限时接力、装傻与知情差 |
| 一句答复放在哪一集 | [108 集与 463 集的事件对照、27 处衔接和两版《加急》](references/version-cuts.md) |
| 剧情重复、角色被动、误会拖戏 | [问题索引](references/cases.md) · [70 个场面](references/scenes.md) |
| 爽点怎样逐次升级 | [十三组跨集对照](references/serial-cases.md) · [两种断集与解锁后的接戏](references/serial-practice.md) |
| 看同一组人物如何写到中段 | 《往左一点》[第一集](assets/first-original.txt) · [第18–19集试写](assets/serial-original.txt) |
| 改编中调序、删合、换说话人 | [拆书与决策](references/source-map.md) · [七组细读](references/close-reading.md) |
| 审稿和交付 | [逐集检查](references/episode.md) · [改稿范围](references/revision-check.md) · [正文和投稿](references/delivery.md) |

要进入后续制作，可将确认过的剧本作为锁稿交给 [Seedance 制作技能](https://github.com/linglong1986/seedance-drama-production)。

## 同一部剧，从开场看到后续

四部短剧共取样 74 集。F 号定位首集，B 号定位同一冲突在几集间的变化。下表列出有两种笔记的作品。集号只表示读过的区间，未提供的部分不作推断。

| 作品 | 取样 | 连读时先看哪里 |
|---|---|---|
| 自掏腰包，修整空地办车场 | 1–10 集 | F10、B10 · 退了钱，谁答应还可以停 |
| 暴雨送救命心脏，全城为我亮绿灯 | 1–10、73–81 集 | F11、B11 · 人已获救，箱子还有多远才送到 |
| 十年藏锋，一朝天下 | 1–10、82–86 集 | F12、B12 · 观众知道他在装，谁会信他演的戏 |
| 姐妹话事人：我的婆婆我罩着 | 1–10、228–237、454–463 集 | F13、B13 · 清言替慧兰挡过一轮，慧兰自己怎样拒绝 |

## AI 短剧与漫剧怎样从文字走到制作

使用[官方指南整理版的编剧与制作检查](references/ai-production.md)，对照[三集实查示例](references/ai-production-practice.md)。前五集核观众何时看懂核心信息。每集看情绪和主线各发生什么变化，强钩子留给关键节点。制作交接重点保住会改变观众理解的动作、物件和声音。只有纸稿时列风险，有对应画面或音轨再查呈现。

> $screenplay-writer 只审这五集 AI 漫剧大纲。哪件事观众只看正片还不知道？逐集找出一次情绪变化和一项剧情进展。保留锁稿，不写对白。

> $screenplay-writer 这场要交给配音和动画。列出不能被音乐盖住的词、动作先后和道具交接。纸稿能判的先判，样片才能验证的单列。

## 短剧台词容量与节奏

> $screenplay-writer 只查这批稿子的台词节奏。分开统计现场对白、OS 和人物 VO，找出最需要读演的一处。保留已定原话，只给定位和理由。

同一个人一口气说了多久，不能只看最长的一行。工具列出分场总量、连续发言起止行、最长一轮和按标点粗分的最长句。全审使用脚本时加 `--review-turns --details`，也可以人工逐轮核对。可按[分集试算参数](assets/dialogue-budget-example.json)估算发声空间。提醒与试算均不作官方限制。

只做大纲时检查事件、必要信息和反应时间，不为凑统计试写。已有正文时，按集记录条数、字数、发言轮次、最长一条和人物分布。动作、字幕和纯音效单列。读演后再判断节奏。外部样本区间默认关闭，不设统一条数配额。

[专项说明](references/dialogue-density.md)包括 P01–P08 用法、统计口径、分集时长输入和来源限制。统计只读本地文件，输出 JSON，不修改剧本。

## 连续无台词时长

> $screenplay-writer 从开场查到集尾，单列每集人物声音中断的位置。连续操作和转场要连起来看，区分有效沉默与可压缩的过程。只给修改方向。

**开场首句有效人声逐集必查。** 新写、续写、审稿、改稿和复审都从本集第一帧查到第一句起作用的人物台词。逐集记声源、位置、前置动作、时间和依据。漏查先补，待核不得通过。首秒优先，超过 2 秒必试前移或同步，满 3 秒逐集说明保留理由，无必要戏剧价值则退修。超过 5 秒原则上退修，特殊情绪留白须单独论证。这是技能内部标准，不能靠填充语气词或旁白过关。

[统计脚本](scripts/analyze_dialogue.py)默认每集输出 `voice_gaps.opening`，起声时间未知时提示待核。纸稿可在分集资料中填 `"opening_estimate": [1.5, 3]`，有完整时间轴可另用 `effective_start` 标出首句有效人声。用 `python3 scripts/find_cases.py 开场没台词` 查看判定与示例。 分镜与 G7 沿用同一计时方法。跨镜、跨场、跨 Clip 满 3 秒复核，超过 5 秒重点复核。按正文和发声证据核对每句覆盖的画面。创作稿支持 `内/外` 及末行 `（全剧终）`。

**逐场零对白检查。** 默认报告的 `zero_dialogue_review` 列已查场数、整场无台词和仅 OS／人物 VO 的场号。每集 `voice_gaps.zero_dialogue_scenes` 给出各场原行范围和前后发声行。不到 3 秒的过场、无人场和集尾钩子也查。逐场说明保留理由或修改目标，漏查或待核不得通过。给 Gemini 的修复指令列齐需改场次。用 `python3 scripts/find_cases.py 逐场零对白检查` 查看示例。

每集交稿前另查[全片人物声音分布与连续无台词时长](references/voice-gaps.md)。满 3 秒复核戏剧价值和声音设计，超过 5 秒重点复核。统计脚本自动给出候选行段，提供整集发声时间轴后可计算间隔。保留有意义的沉默。

## 可选的本地检查

在本目录使用 Python 3.9 或以上版本，无需额外安装依赖。

```sh
python3 scripts/find_cases.py 严格审查
python3 scripts/find_cases.py 全维度审核
python3 scripts/find_cases.py 联读
python3 scripts/find_cases.py "联读 暴雨"
python3 scripts/find_cases.py "联读 姐妹话事人"
python3 scripts/find_cases.py 分集对照
python3 scripts/find_cases.py "分集对照 233"
python3 scripts/find_cases.py "首集 让利"
python3 scripts/find_cases.py 单集独立入戏
python3 scripts/find_cases.py "长篇 装傻" --limit 1
python3 scripts/find_cases.py 剧情驱动
python3 scripts/find_cases.py 爽点设计 --limit 1
python3 scripts/find_cases.py 付费卡点
python3 scripts/check_script.py assets/first-original.txt --expected-episodes 1
python3 scripts/check_script.py assets/serial-original.txt --start 18 --expected-episodes 2
python3 scripts/scene_wardrobe.py assets/serial-original.txt --start 18 --plan assets/scene-wardrobe-plan.json
python3 scripts/scene_wardrobe.py assets/serial-original.txt --start 18 --check assets/scene-wardrobe-example.json
python3 scripts/analyze_dialogue.py assets/sample-original.txt
python3 scripts/analyze_dialogue.py assets/hongguo-original.txt --expected-episodes 3 --review-turns --details --context assets/dialogue-budget-example.json
python3 scripts/analyze_dialogue.py assets/serial-original.txt --start 18 --expected-episodes 2
python3 scripts/check_revision.py --help
python3 scripts/check_script.py assets/drafts/example.txt --format draft --expected-episodes 2
python3 scripts/analyze_dialogue.py assets/drafts/example.txt --format draft --review-turns
python3 scripts/scene_wardrobe.py assets/drafts/example.txt --format draft
python3 scripts/check_progress.py assets/drafts/example.txt --state assets/state.json
python3 -B -m unittest discover -s tests
```

如需检查 P02 方案中[七句接线与结局因果](assets/story-card.md)的书写格式，可运行 `python3 scripts/check_story_chain.py "P02-方案.md"`。脚本检查顺序、句式、占位符和禁用的解释句式。可能代替动作的词只提醒人工复核，姓名和具体动作可保留。脚本无法判定剧情是否成立。

格式检查只检查正文形式。案例基于已有事件记录、文字资料和部分视听抽查。付费切点是写作试案，未验证转化效果。内容审核资料供自查，实际投稿前请核对平台现行要求。

本目录提供编剧方法、笔记、模板、示例和脚本，不附研究用原始视频、小说或项目运行记录。请将自己的底稿和项目资料留在私有工作区。Humanizer-zh 的[上游 MIT 许可](references/Humanizer-zh-LICENSE.txt)随附，适用范围见该文件。
