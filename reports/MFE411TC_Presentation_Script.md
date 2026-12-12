# Presentation script — MFE411TC Coursework 1

**Target length:** about 610 spoken words, 4 min 30 s to 4 min 50 s at a measured pace
**Hard limit:** 5 minutes, 8 slides, file under 50 MB

Record with PowerPoint: *Slide Show → Record Slide Show*, then *File → Export → Create a Video*
(Full HD, 30 fps, "Use Recorded Timings").

---

## Slide 1 — Title (0:00 – 0:15)

Good morning. I am Bowen Huang, student 2685578.

This project asks which of ninety process variables actually drive the inline defect count in a dry-etch step, and whether that answer transfers between machines.

## Slide 2 — The problem (0:15 – 1:00)

The defect is E-SD-Damage, detected at SD-ICP. When it surges it masks other defect types, costing yield, and floods the review queue. A run is NG above four hundred.

The brief is explicit: the goal is attribution, not prediction accuracy. And the answer has to name an input a process engineer can actually change.

## Slide 3 — The data (1:00 – 1:40)

The dataset is 2,358 runs and 93 columns, with no missing values. Three constraints shaped the analysis.

First, CF4 plus O2 equals four thousand in every run — a correlation of minus one. One degree of freedom, not two, so both flows became a single gas ratio.

Second, the tools differ: the NG rate spans 4.4 to 24 percent, wider than the variation we are trying to explain.

Third, fourteen rows share a feature vector with different outcomes, which sets a hard noise floor.

## Slide 4 — Method (1:40 – 2:10)

Because the tools differ, the validation protocol is the experiment, not a detail.

A random split asks whether the model fits this table. Leave-one-tool-out asks whether it transfers to an unseen machine. Within-tool asks whether it predicts the next run of the same tool, which is the realistic monitoring case.

Eight models were compared under each protocol, and importance was measured two independent ways.

## Slide 5 — Result one (2:10 – 2:55)

Here is the headline. Under a random split the random forest reaches 0.345, which looks usable.

Hold out one entire tool, and the best model falls to 0.024 — essentially nothing. Every flexible learner sits at or below zero.

And here is the proof: adding the machine identifier lifts the random split from 0.308 to 0.428, a thirty-nine percent gain, while the within-tool score does not move at all. The model was recognising the machine.

Inside a tool, though, the data are genuinely informative: 32.9 percent of the remaining variance is explained out of fold.

## Slide 6 — Result two (2:55 – 3:35)

On three tools, a higher CF4 share significantly reduces damage, consistent with the fluorine-rich chemistry in the scenario.

But on ANMOR900 the effect is *significantly positive*: plus 497, with an interval that excludes zero. On ANMORC00 it is not significant. On ANMORE00 the recipe never changes, so it cannot be identified.

The pooled coefficient of minus 922 describes none of these machines. A single global recipe is not defensible.

## Slide 7 — Result three (3:35 – 4:15)

Ranking the sensors: RF source and bias first at 25 percent, then bottom temperature, then residence time. The APC valve position — the preliminary suspect in the scenario pack — ranks sixth, at 7.9 percent.

The gas ratio ranks seventh, which is mediation, not contradiction: gas changes the plasma, which changes the readings, so the effect is recoverable downstream. Gas is the most *actionable* factor; RF and temperature are the most *observable*.

## Slide 8 — Critical interpretation (4:15 – 4:50)

What the evidence supports: inside a tool, a third of the run-to-run variation is explainable, and the CF4 share is the leading adjustable input.

What it does not support: a pooled model on a newly installed machine, where the score is effectively zero, or any causal claim, because the data are observational.

The recommendation is two-stage. Short term, adjust the gas ratio on the tools that show the negative effect, one at a time. Medium term, run the model per tool as a monitoring instrument, flagging runs that are high relative to that tool's own baseline. A confirmatory experiment comes before any production change.

On responsible use: only aggregate results are reported, no restricted data left the workspace, and the model ranks runs for human review rather than disposing of them.

Thank you.

---

## Timing checkpoints

| After slide | Should be at | If you are late, cut this |
|---|---|---|
| 1 | 0:15 | the greeting |
| 2 | 1:00 | the NG-threshold sentence |
| 3 | 1:40 | the noise-floor remark |
| 4 | 2:10 | the model list |
| 5 | 2:55 | the ablation numbers |
| 6 | 3:35 | the ANMORC00 clause |
| 7 | 4:15 | the mediation explanation |
| 8 | 4:50 | never cut slide 8; it carries 10 marks |

## Delivery notes

- Say "tool" after slide 1, not "machine": it matches the data and the report.
- Pause after "0.024". It is the most surprising number in the talk.
- On slide 6, point at the red row before saying "significantly positive".
- Never read a table aloud; state the one number that matters and move on.
