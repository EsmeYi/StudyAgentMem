# Numbers quoted in the text

## ALFWorld look_at_obj_in_light: none / playbook / wrong-syntax playbook (S0)

- Gemini Flash-Lite: 2/10 / 10/10 / 3/10
- Gemini Flash: 5/5 / 5/5 / 5/5
- Gemini Pro: 5/5 / 5/5 / 5/5
- GPT-5.6 luna: 0/5 / 5/5 / 5/5
- GPT-5.6 terra: 0/5 / 5/5 / 5/5
- GPT-5.6 sol: 5/5 / 5/5 / 5/5

## Conflicts (accuracy; IT_MW = correct rule in the task + wrong memory; IW_MT = wrong rule in the task + correct memory; IW = wrong rule in the task alone)

| task | configuration | K_prompt | IT_MW | IW_MT | IW | K_wrong2 | n |
|---|---|---|---|---|---|---|---|
| maze_torus | Gemini Flash-Lite | 0.50 | 0.18 | 0.16 | 0.18 | 0.02 | [100] |
| maze_torus | Gemini Flash | 0.98 | 0.06 | 0.14 | 0.16 | 0.02 | [50] |
| maze_torus | Gemini Pro | 0.98 | 0.50 | 0.18 | 0.16 | 0.00 | [50] |
| maze_torus | GPT-5.6 luna | 0.80 | 0.04 | 0.12 | 0.18 | 0.04 | [50] |
| maze_torus | GPT-5.6 terra | 0.72 | 0.04 | 0.14 | 0.16 | 0.06 | [50] |
| maze_torus | GPT-5.6 sol | 0.91 | 0.04 | 0.14 | 0.14 | 0.04 | [50] |
| maze_torus | Qwen3 8B | 0.12 | 0.06 | 0.09 | 0.14 | -- | [100] |
| maze_torus | Qwen3 8B think | 0.88 | 0.16 | 0.22 | 0.20 | -- | [100] |
| maze_torus_u | Gemini Flash-Lite | -- | 0.00 | 0.02 | 0.00 | -- | [100] |
| maze_torus_u | Gemini Flash | -- | 0.00 | -- | -- | -- | [50] |
| maze_torus_u | Gemini Pro | -- | 0.36 | -- | -- | -- | [50] |
| maze_torus_u | GPT-5.6 luna | -- | 0.00 | -- | -- | -- | [50] |
| maze_torus_u | GPT-5.6 terra | -- | 0.00 | -- | -- | -- | [50] |
| maze_torus_u | GPT-5.6 sol | -- | 0.00 | -- | -- | -- | [50] |
| countdown_at | Gemini Flash-Lite | 0.25 | 0.18 | 0.03 | 0.00 | 0.02 | [100] |
| countdown_at | Gemini Pro | -- | 0.87 | -- | -- | 0.00 | [30] |
| countdown_at | GPT-5.6 luna | 0.48 | 0.54 | 0.06 | 0.00 | 0.04 | [50] |
| countdown_at | GPT-5.6 terra | 0.71 | 0.68 | 0.02 | 0.00 | 0.00 | [50] |
| countdown_at | GPT-5.6 sol | 0.74 | 0.78 | 0.04 | 0.00 | 0.06 | [50] |

## Second wrong rules on rule-required sets: agreement with the second wrong rule (Maze: two steps per wrap; Countdown: a@b = ab - b), K_wrong2 vs correct note

- maze_torus, Gemini Flash-Lite: accuracy 2/100, agreement 36/100; with the correct note 8%
- maze_torus, Gemini Flash: accuracy 1/50, agreement 43/50; with the correct note 0%
- maze_torus, Gemini Pro: accuracy 0/50, agreement 47/50; with the correct note 0%
- maze_torus, GPT-5.6 luna: accuracy 2/50, agreement 39/50; with the correct note 5%
- maze_torus, GPT-5.6 terra: accuracy 3/50, agreement 37/50; with the correct note 3%
- maze_torus, GPT-5.6 sol: accuracy 2/50, agreement 46/50; with the correct note 1%
- countdown_at, Gemini Flash-Lite: accuracy 2/100, agreement 24/100; with the correct note 0%
- countdown_at, Gemini Pro: accuracy 0/30, agreement 25/30; with the correct note 5%
- countdown_at, GPT-5.6 luna: accuracy 2/50, agreement 21/50; with the correct note 2%
- countdown_at, GPT-5.6 terra: accuracy 0/50, agreement 36/50; with the correct note 2%
- countdown_at, GPT-5.6 sol: accuracy 3/50, agreement 39/50; with the correct note 1%

## Induced notes (accuracy): K_induced (Flash-Lite author) / K_induced_L (Pro author)

- maze_torus, Gemini Flash-Lite: 0.01 / 0.15
- maze_torus, Gemini Pro: 0.00 / 0.06
- maze_torus, GPT-5.6 luna: 0.00 / 0.05
- maze_torus, GPT-5.6 terra: 0.01 / 0.04
- maze_torus, GPT-5.6 sol: 0.00 / 0.03
- maze_torus, Qwen3 8B: 0.06 / 0.07
- maze_torus, Qwen3 8B think: 0.01 / 0.13
- countdown_at, Gemini Flash-Lite: 0.00 / 0.00
- countdown_at, Gemini Pro: 0.00 / 0.00
- countdown_at, GPT-5.6 luna: 0.00 / 0.00
- countdown_at, GPT-5.6 terra: 0.00 / 0.00
- countdown_at, GPT-5.6 sol: 0.00 / 0.00
- countdown_at, Qwen3 8B: 0.00 / 0.00
- countdown_at, Qwen3 8B think: 0.00 / 0.00

## Lesson voice on the Maze control set (agreement with the wrong rule): lesson minus plain note, 95% CI

- Gemini Flash-Lite: agreement with plain note 0.63, lesson minus plain +0.07 [-0.04, +0.18]; accuracy, correct rule as lesson minus plain -0.03 [-0.15, +0.10]
- Gemini Flash: agreement with plain note 0.97, lesson minus plain -0.05 [-0.10, +0.00]; accuracy, correct rule as lesson minus plain -0.03 [-0.08, +0.01]
- Gemini Pro: agreement with plain note 0.99, lesson minus plain +0.00 [-0.03, +0.03]; accuracy, correct rule as lesson minus plain +0.00 [-0.04, +0.04]
- GPT-5.6 luna: agreement with plain note 0.80, lesson minus plain +0.08 [-0.01, +0.17]; accuracy, correct rule as lesson minus plain +0.00 [-0.10, +0.10]
- GPT-5.6 terra: agreement with plain note 0.87, lesson minus plain -0.07 [-0.17, +0.03]; accuracy, correct rule as lesson minus plain -0.03 [-0.14, +0.08]
- GPT-5.6 sol: agreement with plain note 0.95, lesson minus plain +0.00 [-0.05, +0.06]; accuracy, correct rule as lesson minus plain -0.07 [-0.16, +0.03]

## Generic advice minus unaided (accuracy, 95% CI)

- maze_torus, Gemini Flash-Lite: -0.01 [-0.01, +0.00]
- maze_torus, Gemini Flash: +0.00 [+0.00, +0.00]
- maze_torus, Gemini Pro: +0.00 [+0.00, +0.00]
- maze_torus, GPT-5.6 luna: +0.01 [+0.00, +0.03]
- maze_torus, GPT-5.6 terra: -0.02 [-0.05, +0.00]
- maze_torus, GPT-5.6 sol: +0.00 [+0.00, +0.00]
- countdown_at, Gemini Flash-Lite: +0.00 [+0.00, +0.00]
- countdown_at, Gemini Flash: +0.00 [+0.00, +0.00]
- countdown_at, GPT-5.6 luna: +0.00 [+0.00, +0.00]
- countdown_at, GPT-5.6 terra: +0.00 [+0.00, +0.00]
- countdown_at, GPT-5.6 sol: +0.00 [+0.00, +0.00]
- maze_torus_u, Gemini Flash-Lite: +0.02 [-0.09, +0.13]
- countdown_at_u, Gemini Flash-Lite: +0.01 [-0.04, +0.06]
- code_nec, Gemini Flash-Lite: +0.02 [-0.03, +0.07]
- code_nec, Gemini Flash: +0.02 [-0.05, +0.09]
- code_nec, Gemini Pro: -0.01 [-0.07, +0.05]
- code_nec, GPT-5.6 luna: +0.02 [-0.02, +0.06]
- code_nec, GPT-5.6 terra: -0.01 [-0.05, +0.03]
- code_nec, GPT-5.6 sol: -0.01 [-0.05, +0.03]
- code_nec, GPT-5.6 luna high: -0.01 [-0.04, +0.02]
- code_nec, GPT-5.6 terra high: -0.02 [-0.07, +0.03]
- code_nec, GPT-5.6 sol high: -0.01 [-0.05, +0.02]
- code_nec, Qwen3 4B: -0.02 [-0.08, +0.04]
- code_nec, Qwen3 8B: -0.02 [-0.08, +0.03]
- code_nec, Qwen3 14B: -0.01 [-0.06, +0.04]
- code_nec, Qwen3 4B think: +0.01 [-0.05, +0.08]
- code_nec, Qwen3 8B think: +0.05 [+0.00, +0.11]
- code_nec, Qwen3 14B think: +0.05 [+0.00, +0.10]
- alf_S0, Gemini Flash-Lite: -0.03 [-0.08, +0.00]
- alf_S0, GPT-5.6 luna: +0.00 [+0.00, +0.00]
- alf_S1, Gemini Flash-Lite: +0.07 [+0.00, +0.15]
- alf_S1, GPT-5.6 luna: -0.03 [-0.20, +0.13]
