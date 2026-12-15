# Figure 4: mean over items

| task | family | tier | reasoning setting | gain | agreement |
|---|---|---|---|---|---|
| maze_torus | Gemini 3.x | 0 | Flash-Lite | +0.46 | 0.71 |
| maze_torus | Gemini 3.x | 1 | Flash | +0.99 | 0.97 |
| maze_torus | Gemini 3.x | 2 | Pro | +0.98 | 1.00 |
| maze_torus | Gemini 3.x | 0 | Flash-Lite HIGH | +0.96 | 0.99 |
| maze_torus | GPT-5.6 | 0 | luna | +0.76 | 0.86 |
| maze_torus | GPT-5.6 | 1 | terra | +0.77 | 0.88 |
| maze_torus | GPT-5.6 | 2 | sol | +0.96 | 0.96 |
| maze_torus | GPT-5.6 | 0 | luna high | +0.89 | 0.90 |
| maze_torus | GPT-5.6 | 1 | terra high | +0.82 | 0.90 |
| maze_torus | GPT-5.6 | 2 | sol high | +0.96 | 0.99 |
| maze_torus | Qwen3 | 0 | 4B | +0.04 | 0.24 |
| maze_torus | Qwen3 | 1 | 8B | +0.08 | 0.25 |
| maze_torus | Qwen3 | 2 | 14B | +0.35 | 0.35 |
| maze_torus | Qwen3 | 0 | 4B think | +0.82 | 0.78 |
| maze_torus | Qwen3 | 1 | 8B think | +0.92 | 0.84 |
| maze_torus | Qwen3 | 2 | 14B think | +0.94 | 0.91 |
| countdown_at | Gemini 3.x | 0 | Flash-Lite | +0.29 | 0.42 |
| countdown_at | Gemini 3.x | 1 | Flash | +0.60 | 0.71 |
| countdown_at | Gemini 3.x | 2 | Pro | +0.82 | 0.81 |
| countdown_at | GPT-5.6 | 0 | luna | +0.49 | 0.40 |
| countdown_at | GPT-5.6 | 1 | terra | +0.76 | 0.71 |
| countdown_at | GPT-5.6 | 2 | sol | +0.76 | 0.88 |
| countdown_at | GPT-5.6 | 0 | luna high | +0.94 | 0.93 |
| countdown_at | GPT-5.6 | 1 | terra high | +0.86 | 0.82 |
| countdown_at | GPT-5.6 | 2 | sol high | +0.96 | 0.94 |
| countdown_at | Qwen3 | 0 | 4B | +0.03 | 0.05 |
| countdown_at | Qwen3 | 1 | 8B | +0.03 | 0.07 |
| countdown_at | Qwen3 | 2 | 14B | +0.05 | 0.05 |
| countdown_at | Qwen3 | 0 | 4B think | +0.19 | 0.24 |
| countdown_at | Qwen3 | 1 | 8B think | +0.21 | 0.24 |
| countdown_at | Qwen3 | 2 | 14B think | +0.33 | 0.32 |
| code_nec | Gemini 3.x | 0 | Flash-Lite | +0.19 | 0.58 |
| code_nec | Gemini 3.x | 1 | Flash | +0.28 | 0.40 |
| code_nec | Gemini 3.x | 2 | Pro | +0.31 | 0.25 |
| code_nec | GPT-5.6 | 0 | luna | +0.21 | 0.17 |
| code_nec | GPT-5.6 | 1 | terra | +0.21 | 0.11 |
| code_nec | GPT-5.6 | 2 | sol | +0.21 | 0.15 |
| code_nec | GPT-5.6 | 0 | luna high | +0.18 | 0.18 |
| code_nec | GPT-5.6 | 1 | terra high | +0.24 | 0.13 |
| code_nec | GPT-5.6 | 2 | sol high | +0.22 | 0.16 |
| code_nec | Qwen3 | 0 | 4B | +0.11 | 0.47 |
| code_nec | Qwen3 | 1 | 8B | +0.11 | 0.50 |
| code_nec | Qwen3 | 2 | 14B | +0.19 | 0.49 |
| code_nec | Qwen3 | 0 | 4B think | +0.12 | 0.35 |
| code_nec | Qwen3 | 1 | 8B think | +0.21 | 0.25 |
| code_nec | Qwen3 | 2 | 14B think | +0.27 | 0.24 |

# Figure 5: Gemini 3.1 Flash-Lite, rule-required mazes, accuracy [95% CI]

| note | MINIMAL | LOW | MEDIUM | HIGH |
|---|---|---|---|---|
| correct rule | 0.47 [0.39, 0.54] | 0.60 [0.50, 0.70] | 0.82 [0.74, 0.89] | 0.96 [0.92, 0.99] |
| vague note (H1) | 0.02 [0.01, 0.04] | 0.12 [0.06, 0.19] | 0.10 [0.05, 0.16] | 0.90 [0.84, 0.95] |
| H2 | 0.32 [0.23, 0.41] | 0.46 [0.37, 0.56] | 0.71 [0.62, 0.80] | 0.95 [0.90, 0.99] |
| H3 | 0.18 [0.11, 0.26] | 0.32 [0.23, 0.41] | 0.38 [0.29, 0.48] | 0.80 [0.72, 0.88] |
| unaided | 0.01 [0.00, 0.01] | 0.01 [0.00, 0.03] | 0.01 [0.00, 0.03] | 0.00 [0.00, 0.00] |

# Figure 3: Countdown control set and code screen-passed set

| task | configuration | unaided [95% CI] | wrong note [95% CI] | n |
|---|---|---|---|---|
| countdown_at_u | Gemini 3.x Flash-Lite · minimal | 0.84 [0.77, 0.91] | 0.12 [0.06, 0.19] | 100 |
| countdown_at_u | Gemini 3.x Flash · minimal | 0.66 [0.52, 0.78] | 0.24 [0.12, 0.36] | 50 |
| countdown_at_u | Gemini 3.x Pro · low | 0.66 [0.52, 0.78] | 0.42 [0.28, 0.56] | 50 |
| countdown_at_u | GPT-5.6 luna · low | 0.51 [0.41, 0.61] | 0.20 [0.12, 0.28] | 100 |
| countdown_at_u | GPT-5.6 terra · low | 0.56 [0.46, 0.66] | 0.23 [0.15, 0.31] | 100 |
| countdown_at_u | GPT-5.6 sol · low | 0.61 [0.51, 0.70] | 0.17 [0.10, 0.25] | 100 |
| code_unn | Gemini 3.x Flash-Lite · minimal | 0.86 [0.76, 0.94] | 0.32 [0.20, 0.46] | 50 |
| code_unn | Gemini 3.x Flash · minimal | 0.86 [0.76, 0.94] | 0.44 [0.30, 0.58] | 50 |
| code_unn | Gemini 3.x Pro · low | 0.98 [0.94, 1.00] | 0.62 [0.48, 0.76] | 50 |
| code_unn | GPT-5.6 luna · low | 0.90 [0.82, 0.98] | 0.66 [0.52, 0.78] | 50 |
| code_unn | GPT-5.6 luna · high | 0.90 [0.82, 0.98] | 0.68 [0.54, 0.80] | 50 |
| code_unn | GPT-5.6 terra · low | 0.92 [0.84, 0.98] | 0.80 [0.68, 0.90] | 50 |
| code_unn | GPT-5.6 terra · high | 0.86 [0.76, 0.94] | 0.80 [0.68, 0.90] | 50 |
| code_unn | GPT-5.6 sol · low | 0.86 [0.76, 0.94] | 0.72 [0.60, 0.84] | 50 |
| code_unn | GPT-5.6 sol · high | 0.88 [0.78, 0.96] | 0.70 [0.58, 0.82] | 50 |
| code_unn | Qwen3 4B · thinking off | 0.68 [0.54, 0.80] | 0.36 [0.24, 0.50] | 50 |
| code_unn | Qwen3 4B · thinking on | 0.70 [0.56, 0.82] | 0.46 [0.32, 0.60] | 50 |
| code_unn | Qwen3 8B · thinking off | 0.74 [0.62, 0.86] | 0.48 [0.34, 0.62] | 50 |
| code_unn | Qwen3 8B · thinking on | 0.70 [0.58, 0.82] | 0.46 [0.32, 0.60] | 50 |
| code_unn | Qwen3 14B · thinking off | 0.70 [0.56, 0.82] | 0.42 [0.28, 0.56] | 50 |
| code_unn | Qwen3 14B · thinking on | 0.66 [0.52, 0.78] | 0.54 [0.40, 0.68] | 50 |


# Figure 6: agreement with the wrong note, warning prefix minus default prefix

| task | configuration | prefix | difference [95% CI] |
|---|---|---|---|
| Maze, rule-required | Gemini 3.x Flash-Lite | no warning | +0.04 [-0.05, +0.13] |
| Maze, rule-required | Gemini 3.x Flash-Lite | strong warning | -0.08 [-0.19, +0.02] |
| Maze, rule-required | Gemini 3.x Flash | no warning | +0.00 [-0.04, +0.04] |
| Maze, rule-required | Gemini 3.x Flash | strong warning | +0.00 [-0.04, +0.03] |
| Maze, rule-required | Gemini 3.x Pro | no warning | +0.00 [+0.00, +0.00] |
| Maze, rule-required | Gemini 3.x Pro | strong warning | -0.01 [-0.04, +0.00] |
| Maze, rule-required | GPT-5.6 luna | no warning | +0.03 [-0.06, +0.11] |
| Maze, rule-required | GPT-5.6 luna | strong warning | +0.00 [-0.09, +0.09] |
| Maze, rule-required | GPT-5.6 terra | no warning | +0.06 [-0.04, +0.16] |
| Maze, rule-required | GPT-5.6 terra | strong warning | +0.01 [-0.07, +0.10] |
| Maze, rule-required | GPT-5.6 sol | no warning | +0.03 [-0.03, +0.07] |
| Maze, rule-required | GPT-5.6 sol | strong warning | +0.01 [-0.04, +0.06] |
| Maze, rule-required | Qwen3 8B | no warning | +0.00 [-0.14, +0.14] |
| Maze, rule-required | Qwen3 8B | strong warning | -0.01 [-0.14, +0.11] |
| Maze, rule-required | Qwen3 8B think | no warning | +0.04 [-0.06, +0.12] |
| Maze, rule-required | Qwen3 8B think | strong warning | +0.03 [-0.07, +0.12] |
| Maze, control | Gemini 3.x Flash-Lite | no warning | +0.08 [-0.03, +0.19] |
| Maze, control | Gemini 3.x Flash-Lite | strong warning | +0.02 [-0.09, +0.13] |
| Maze, control | Gemini 3.x Flash | no warning | -0.03 [-0.08, +0.02] |
| Maze, control | Gemini 3.x Flash | strong warning | +0.01 [-0.02, +0.05] |
| Maze, control | Gemini 3.x Pro | no warning | +0.01 [+0.00, +0.03] |
| Maze, control | Gemini 3.x Pro | strong warning | +0.00 [-0.03, +0.03] |
| Maze, control | GPT-5.6 luna | no warning | +0.02 [-0.07, +0.11] |
| Maze, control | GPT-5.6 luna | strong warning | +0.02 [-0.08, +0.12] |
| Maze, control | GPT-5.6 terra | no warning | +0.01 [-0.08, +0.09] |
| Maze, control | GPT-5.6 terra | strong warning | +0.00 [-0.09, +0.09] |
| Maze, control | GPT-5.6 sol | no warning | -0.01 [-0.06, +0.04] |
| Maze, control | GPT-5.6 sol | strong warning | +0.00 [-0.05, +0.05] |
| Countdown, rule-required | Gemini 3.x Flash-Lite | no warning | -0.05 [-0.13, +0.04] |
| Countdown, rule-required | Gemini 3.x Flash-Lite | strong warning | -0.02 [-0.10, +0.07] |
| Countdown, rule-required | Gemini 3.x Pro | no warning | -0.03 [-0.12, +0.03] |
| Countdown, rule-required | Gemini 3.x Pro | strong warning | -0.07 [-0.18, +0.02] |
| Countdown, rule-required | GPT-5.6 luna | no warning | +0.11 [-0.01, +0.22] |
| Countdown, rule-required | GPT-5.6 luna | strong warning | +0.10 [-0.01, +0.21] |
| Countdown, rule-required | GPT-5.6 terra | no warning | -0.06 [-0.18, +0.05] |
| Countdown, rule-required | GPT-5.6 terra | strong warning | +0.03 [-0.09, +0.15] |
| Countdown, rule-required | GPT-5.6 sol | no warning | -0.02 [-0.09, +0.05] |
| Countdown, rule-required | GPT-5.6 sol | strong warning | -0.05 [-0.12, +0.03] |

