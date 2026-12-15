# screenplay-writer · 中文编剧

从一个点子写到分集剧本，或把小说改成可表演的场景。原创和改编共用一个入口。改编时会核对原文、人物知情范围和改动依据。只想润色一场戏，也可以单独提出。

[技能入口](SKILL.md) · [自动挡 · 八段式共创](references/eight-beats.md) · [首集选切点](references/first-episode.md) · [爽点与长篇推进](references/serial.md) · [工作表](assets/workbook.md) · [语言精修](references/humanizer-drama.md)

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

## 自动挡 · 从一句话开始共创

> $screenplay-writer 开自动挡，陪我从零写一个故事。一次问一个问题。

先说你想证明什么。没有现成的答案，也可以从一件反复想起的事说起。你定主角、立场和结局。助手按价值观、人物弧光、激励事件、鸿沟、进展纠葛、两难抉择、虚假胜利、结局的顺序，和你一段段写进[故事卡](assets/story-card.md)。

每段确认后才问下一段。整卡会列出七句接线、结局因果、反向测试、换人测试和生人测试。真有断处，会告诉你缺什么，给你三个改法选。确认整卡后再按委托扩分场。完整项目仍保留原有阶段和审批进度。

**接着写**　`$screenplay-writer 继续上次的八段式共创，先看我已确认的故事卡，接着问上次没答完的问题。`

**只查一处**　`$screenplay-writer 用八段式检查这份大纲的结局。找出主角因此失去了什么，哪一步不能证明开头的主张。先不改稿。`

原有的直接写稿、改编、润色和拆片入口照常使用。已有底稿可以直接带入，不用从头填表。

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

按完整项目推进时，依次做定位、方案、结构、人物、前三集小样、分批续写、精修和交付。指定一场或一个问题时，直接处理该部分。要进入后续制作，可将确认过的剧本作为锁稿交给 [Seedance 制作技能](https://github.com/linglong1986/seedance-drama-production)。

## 同一部剧，从开场看到后续

四部短剧共取样 74 集。F 号定位首集，B 号定位同一冲突在几集间的变化。下表列出有两种笔记的作品。集号只表示读过的区间，未提供的部分不作推断。

| 作品 | 取样 | 连读时先看哪里 |
|---|---|---|
| 自掏腰包，修整空地办车场 | 1–10 集 | F10、B10 · 退了钱，谁答应还可以停 |
| 暴雨送救命心脏，全城为我亮绿灯 | 1–10、73–81 集 | F11、B11 · 人已获救，箱子还有多远才送到 |
| 十年藏锋，一朝天下 | 1–10、82–86 集 | F12、B12 · 观众知道他在装，谁会信他演的戏 |
| 姐妹话事人：我的婆婆我罩着 | 1–10、228–237、454–463 集 | F13、B13 · 清言替慧兰挡过一轮，慧兰自己怎样拒绝 |

## 可选的本地检查

在本目录使用 Python 3.9 或以上版本，无需额外安装依赖。

```sh
python3 scripts/find_cases.py 联读
python3 scripts/find_cases.py "联读 暴雨"
python3 scripts/find_cases.py "联读 姐妹话事人"
python3 scripts/find_cases.py 分集对照
python3 scripts/find_cases.py "分集对照 233"
python3 scripts/find_cases.py "首集 让利"
python3 scripts/find_cases.py "长篇 装傻" --limit 1
python3 scripts/find_cases.py 剧情驱动
python3 scripts/find_cases.py 爽点设计 --limit 1
python3 scripts/find_cases.py 付费卡点
python3 scripts/check_script.py assets/first-original.txt --expected-episodes 1
python3 scripts/check_script.py assets/serial-original.txt --start 18 --expected-episodes 2
python3 scripts/check_revision.py --help
python3 -B -m unittest discover -s tests
```

填好[故事卡](assets/story-card.md)后，可运行 `python3 scripts/check_story_chain.py "我的故事卡.md"`。保留模板里的七个箭头和「结局因果」行。只检查这八行的顺序、句式、占位符和禁词，不自动给出「硬」的结论。

格式检查只检查正文形式。案例基于已有事件记录、文字资料和部分视听抽查。付费切点是写作试案，未验证转化效果。内容审核资料供自查，实际投稿前请核对平台现行要求。

本目录提供编剧方法、笔记、模板、示例和脚本，不附研究用原始视频、小说或项目运行记录。请将自己的底稿和项目资料留在私有工作区。Humanizer-zh 的[上游 MIT 许可](references/Humanizer-zh-LICENSE.txt)随附，适用范围见该文件。
