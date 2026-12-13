# 演示讲稿 · 中英逐段对照（简易口语版）

**英文 539 词，按每分钟 115 词算约 4 分 40 秒。**
**怎么用**：先看中文确认意思，再照英文短句念。只有数字不能改，别的词忘了就换成更简单的说法。

---

## 第 1 页 · 标题（0:00 – 0:15）

**EN** Hello, everyone. My name is Bowen Huang. My student number is 2685578.

**中** 大家好，我叫 Bowen Huang，学号 2685578。

**EN** Today I answer one question. Which process settings make the defect count go up?

**中** 今天我只回答一个问题：哪些工艺设置会让缺陷数变高。

---

## 第 2 页 · 问题（0:15 – 0:55）

**EN** The defect is called E-SD-Damage. We find it at SD-ICP.

**中** 这个缺陷叫 E-SD-Damage，我们在 SD-ICP 这一步发现它。

**EN** When the number goes up, it hides other defects and costs us yield. It also slows the QC team down.

**中** 这个数一涨，就会盖住别的缺陷，良率跟着掉；同时 QC 的速度也会被拖慢。

**EN** A run is NG when the count is over 400.

**中** 数量超过 400，这批就算 NG。

**EN** I do not need a perfect prediction. I need to find which settings matter most.

**中** 我不需要预测得多准，我需要找出哪些设置影响最大。

---

## 第 3 页 · 数据（0:55 – 1:30）

**EN** The data has 2,358 runs and 93 columns. There are no missing values.

**中** 数据有 2358 次运行、93 列，没有缺失值。

**EN** Three problems.

**中** 但有三个问题。

**EN** First, CF4 plus O2 is always 4,000. So I made one number: CF4 share.

**中** 第一，CF4 加 O2 永远等于 4000。所以我把它变成一个数：CF4 占比。

**EN** Second, the six machines are very different. The NG rate goes from 4.4% to 24%.

**中** 第二，六台机差别很大，NG 率从 4.4% 一直到 24%。

**EN** Third, 14 rows have the same input but a different result.

**中** 第三，有 14 行输入完全一样，结果却不一样。

---

## 第 4 页 · 方法（1:30 – 2:00）

**EN** Because the machines differ, how I test the model matters.

**中** 正因为机台不一样，所以怎么测这个模型很关键。

**EN** I used four tests. Random split: can the model fit this table? Leave one tool out: can it work on a new machine? Within-tool: can it predict the next run of the same machine?

**中** 我用了四种测法。随机切分：模型能不能拟合这张表？留一机台：换了新机台还灵不灵？机台内：能不能预测同一台机的下一次？

**EN** In each test, I compared eight models.

**中** 每种测法里我都比了八个模型。

---

## 第 5 页 · 结果一（2:00 – 2:45）

**EN** With a random split, the random forest gets an R-squared of 0.345.

**中** 随机切分下，随机森林的 R² 是 0.345。

**EN** But when I leave one whole machine out, it drops to 0.024. That is almost nothing.

**中** 但只要把一整台机拿出去，分数就掉到 0.024，基本等于没有。

**EN** I tested why. Adding the machine name lifts the random split to 0.428, but within-tool does not move. So the model was just memorising the machine.

**中** 我去查了原因。把机台名字加进去，随机切分能涨到 0.428；但机台内的分数完全不动。说明模型只是在背机台。

**EN** Inside one machine, the data is useful. We can explain 32.9%.

**中** 但在同一台机内部，数据是有用的，能解释 32.9%。

---

## 第 6 页 · 结果二（2:45 – 3:25）

**EN** Second result.

**中** 第二个结果。

**EN** On three machines, more CF4 means fewer defects. This matches the chemistry story.

**中** 在三台机上，CF4 越多、缺陷越少，这跟化学机理一致。

**EN** But on ANMOR900, more CF4 means more defects. The effect is plus 497.

**中** 但在 ANMOR900 上，CF4 越多、缺陷反而越多，效应是正 497。

**EN** On ANMORC00 there is no clear effect. On ANMORE00 the recipe never changes, so we cannot tell.

**中** ANMORC00 看不出明显效应。ANMORE00 的配方从来没变过，所以判断不了。

**EN** If I mix all machines, I get minus 922. But that number is wrong for every machine.

**中** 如果把所有机台混在一起，得到负 922，但这个数对任何一台机都是错的。

---

## 第 7 页 · 结果三（3:25 – 4:00）

**EN** Third result. I used three methods, and they do not agree.

**中** 第三个结果。我用了三种方法，结论并不一致。

**EN** SHAP puts backside flow first, at 18%. Permutation puts the RF source first, at 25%. Incremental R-squared puts the gas ratio first, at 20.5%.

**中** SHAP 把背吹流量排第一，18%；置换重要性把 RF 源排第一，25%；增量 R² 把气体配比排第一，20.5%。

**EN** Why do they differ? Because gas changes the plasma, and the plasma changes the sensors.

**中** 为什么不一致？因为气体先改变等离子体，等离子体再改变传感器读数。

**EN** But the APC valve is never first. Not in any of the three.

**中** 但 APC 阀从来不是第一，三种方法里都不是。

**EN** Gas is what we can change. RF and temperature are what we can see.

**中** 气体是我们可以调的，RF 和温度是我们能看到的。

---

## 第 8 页 · 结论（4:00 – 4:45）

**EN** Inside one machine, we can explain about one third of the change. And the CF4 share is the best setting to adjust.

**中** 在同一台机内部，大约三分之一的波动可以被解释，而 CF4 占比是最值得调的设置。

**EN** What we cannot say: we cannot use this model on a new machine. And we cannot say it is cause and effect, because we only watched the process.

**中** 不能说的是：这个模型不能直接用到新机台；也不能说是因果关系，因为我们只是观察，没动过任何东西。

**EN** So what would I do? On ANMORB00, ANMORD00 and ANMORA00, raise the CF4 share. Do one machine at a time. Do not touch ANMOR900, because its slope is positive.

**中** 那我会怎么做？先在 ANMORB00、ANMORD00、ANMORA00 三台上把 CF4 份额调高，一次只动一台。ANMOR900 先不要碰，因为它的斜率是正的。

**EN** Use the model per machine as a monitor. And before any real change, run a small test.

**中** 模型按机台分开用，当监测工具。真正改产线之前，先做一次小试验。

**EN** All results are averages, and the data stayed in the lab. Thank you.

**中** 所有结果都是平均值，数据没有离开实验室。谢谢。

---

## 时间检查点

| 讲完第几页 | 应到 | 超时就跳过这句 |
|---|---|---|
| 1 | 0:15 | 问候语 |
| 2 | 0:55 | "QC 速度被拖慢" 那句 |
| 3 | 1:30 | "14 行输入相同" 那句 |
| 4 | 2:00 | "比了八个模型" 那句 |
| 5 | 2:45 | 加机台名字那段 |
| 6 | 3:25 | ANMORC00 那句 |
| 7 | 4:00 | "底部温度 19.9%" 那句 |
| 8 | 4:40 | 第 8 页绝不能砍 |

## 口播小提示

- 语速放慢，一句一停。句子本来就短，慢一点反而显得稳。
- **0.024** 后面停半拍，这是全场最反直觉的数字。
- 第 6 页先说 "plus 497"，再用手指红色那一行。
- 表格不要念，挑一个数字就往下走。
- 忘词就换简单词，意思对就行，没人拿稿子对。
- 遇到 **R-squared**、**within-tool** 这类词卡住，就只说数字，跳过名称也不影响。
