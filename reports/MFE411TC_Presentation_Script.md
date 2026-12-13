# Presentation script — MFE411TC Coursework 1

**Length:** about 540 spoken words. At roughly 115 words per minute that is
4 min 40 s of speech, leaving room for pauses and for pointing at the charts.

**How to use this:** short sentences, common words, one number per sentence.
Do not add words while speaking. If you lose the thread, jump to the next line
and carry on — nobody compares your wording with this page.

Record with PowerPoint: *Slide Show → Record Slide Show*, then *File → Export → Create a Video*
(Full HD, 30 fps).

---

## Slide 1 — Title (0:00 – 0:15)

Hello, everyone. My name is Bowen Huang. My student number is 2685578.

Today I answer one question. Which process settings make the defect count go up?

## Slide 2 — The problem (0:15 – 0:55)

The defect is called E-SD-Damage. We find it at SD-ICP.

When the number goes up, it hides other defects and costs us yield. It also slows the QC team down.

A run is NG when the count is over 400.

I do not need a perfect prediction. I need to find which settings matter most.

## Slide 3 — The data (0:55 – 1:30)

The data has 2,358 runs and 93 columns. There are no missing values.

Three problems.

First, CF4 plus O2 is always 4,000. So I made one number: CF4 share.

Second, the six machines are very different. The NG rate goes from 4.4% to 24%.

Third, 14 rows have the same input but a different result.

## Slide 4 — Method (1:30 – 2:00)

Because the machines differ, how I test the model matters.

I used four tests. Random split: can the model fit this table? Leave one tool out: can it work on a new machine? Within-tool: can it predict the next run of the same machine?

In each test, I compared eight models.

## Slide 5 — Result one (2:00 – 2:45)

With a random split, the random forest gets an R-squared of 0.345.

But when I leave one whole machine out, it drops to 0.024. That is almost nothing.

I tested why. Adding the machine name lifts the random split to 0.428, but within-tool does not move. So the model was just memorising the machine.

Inside one machine, the data is useful. We can explain 32.9%.

## Slide 6 — Result two (2:45 – 3:25)

Second result.

On three machines, more CF4 means fewer defects. This matches the chemistry story.

But on ANMOR900, more CF4 means more defects. The effect is plus 497.

On ANMORC00 there is no clear effect. On ANMORE00 the recipe never changes, so we cannot tell.

If I mix all machines, I get minus 922. But that number is wrong for every machine.

## Slide 7 — Result three (3:25 – 4:00)

Third result. I used three methods, and they do not agree.

SHAP puts backside flow first, at 18%. Permutation puts the RF source first, at 25%. Incremental R-squared puts the gas ratio first, at 20.5%.

Why do they differ? Because gas changes the plasma, and the plasma changes the sensors.

But the APC valve is never first. Not in any of the three.

Gas is what we can change. RF and temperature are what we can see.

## Slide 8 — Conclusion (4:00 – 4:45)

Inside one machine, we can explain about one third of the change. And the CF4 share is the best setting to adjust.

What we cannot say: we cannot use this model on a new machine. And we cannot say it is cause and effect, because we only watched the process.

So what would I do? On ANMORB00, ANMORD00 and ANMORA00, raise the CF4 share. Do one machine at a time. Do not touch ANMOR900, because its slope is positive.

Use the model per machine as a monitor. And before any real change, run a small test.

All results are averages, and the data stayed in the lab. Thank you.

---

## Timing checkpoints

| After slide | Should be at | If you are late, skip |
|---|---|---|
| 1 | 0:15 | the greeting |
| 2 | 0:55 | "It also slows the QC team down." |
| 3 | 1:30 | "Third, 14 rows..." |
| 4 | 2:00 | "In each test, I compared eight models." |
| 5 | 2:45 | the sentence about adding the machine name |
| 6 | 3:25 | the ANMORC00 sentence |
| 7 | 4:00 | "Then bottom temperature, at 19.9%." |
| 8 | 4:40 | never cut slide 8 |

## Speaking notes

- Say **tool**, not "machine", after slide 1. Both are correct, but the charts say tool.
- Pause after **0.024**. It is the most surprising number in the talk.
- On slide 6, point at the red row before you say "plus 497".
- Never read a table. Say one number, then move on.
- If you forget a word, use a simpler one. Meaning matters more than vocabulary.
