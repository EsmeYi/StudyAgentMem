# Replication package: Can LLM Agents Use Correct Memories and Ignore Wrong Ones?

This package contains the code, task items, memory notes and all model outputs behind the paper.
The tables, figures and quoted numbers can be regenerated from the stored outputs without API calls
(a few minutes on a laptop). Re-running the experiments needs access to the models (Section 3).

## 1. Reproduce the paper from the stored outputs

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
bash reproduce.sh
```

`reproduce.sh` runs the scripts below and writes their outputs into this folder.

| Paper element | Script | Output |
|---|---|---|
| Per-configuration tables (App. C, Tables 5–10), ALFWorld table (App. E, Table 11), numbers quoted in the text, including agreement with the second wrong rules (Section 3.2 and the appendix paragraph "Second wrong rules"); Tables 1 and 2 take their values from Tables 5–11 | `paper_tables.py` | `paper/gen/tab_perconfig.tex`, `paper/gen/tab_alf.tex`, `paper_tables.md` |
| Figure 2 | `plot_override.py` | `figures/override.pdf`, `override.md` |
| Figures 3–6 | `plot_figures.py` | `figures/wrong_note.pdf`, `capability.pdf`, `hint.pdf`, `warning.pdf`, `figures.md` |
| Item-level comparisons in Section 3; strong warning versus no warning (App. K, Table 14) | `item_comparisons.py` | `item_comparisons.md` |
| Correlations between gain and agreement (Section 3.2) | `correlations.py` | `correlations.md` |
| Claims of Pro's induced Maze playbook checked against its training feedback (Section 5) | `claim_check.py` | `claim_check.md` |
| Verify-first policy replayed on archived Countdown answers (Section 5, App. M) | `verify_first.py` | `verify_first.md` |
| Code task, cluster bootstrap over updates | `cua_analysis.py` | `cua_tables.md` |
| Preliminary study on self-contained puzzles (App. G) | `phase1_summary.py` | `phase1_summary.md` |
| Playbook author (App. I) | `author_compare.py` | `author_compare.md` |
| Hidden-rule tasks per configuration, Gemini, Qwen3 and Llama 3.1 8B (App. J) | `hidden_rule_summary.py` | `hidden_rule_gemini.md`, `hidden_rule_qwen.md`, `hidden_rule_llama.md` |

`paper_data.py` loads the per-item results used by the tables and figures.

## 2. Layout

```
*.py                       code (flat layout; scripts import each other by module name)
data/codeupdatearena/      CodeUpdateArena items (MIT licence)
data/cua_ids_*.json        code items of the screen-failed and screen-passed sets (screened with Gemini 3.1 Pro)
mem/playbooks/             notes: correct, vague, wrong and induced notes, preliminary-study playbooks
mem/alfworld/              ALFWorld expert playbooks (correct and wrong syntax)
mem/pools/                 worked-example pools for the retrieval comparison (App. H)
runs_mem_inject*/          hidden-rule tasks, Gemini (default prefix); _u = control set;
                           _think = Gemini thinking levels; _m12 = task/memory conflict and second wrong rule;
                           _ind = induced notes; _head_none / _head_strong = prefix without / with a strong warning
runs_mem_inject_gpt*/      same, GPT-5.6
runs_mem_inject_qwen/, runs_mem_qwen_head_*/   same, Qwen3 4B / 8B / 14B (thinking off and on)
runs_mem_inject_llama_rp/  Llama 3.1 8B with repetition penalty 1.1 (App. J)
runs_cua/                  code task, all families
runs_alfworld/             ALFWorld episodes
runs_mem, runs_mem_*/      preliminary study on self-contained puzzles (App. G, H, I)
```

Each `.jsonl` file holds one sample per line with the item id, condition, sample index, correctness,
whether an answer was given, token counts and the full model output.

Condition names in file names: `M0` unaided (no note), `K_oracle` correct note, `K_vague` vague note (`K_h2`, `K_h3`: the more specific notes H2 and H3),
`K_wrong` wrong note (`K_wrong2`: second wrong rule), `P` generic advice, `K_prompt` fact in the task text, `K_dilute` correct fact among eight generic bullets,
`K_induced` note written by the model itself; `IW`, `IW_MT`, `IT_MW`: task text and memory in conflict (I = instruction, M = memory, T = true, W = wrong).
On the code task, `_nec` / `_unn` mark the screen-failed / screen-passed sets.
Gemini solvers: `actor_s` 3.1 Flash-Lite, `actor_m` 3.5 Flash, `actor_l` 3.1 Pro (`_low`, `_med`, `_hi`: thinking levels).
GPT-5.6 solvers: `gpt_luna`, `gpt_terra`, `gpt_sol` (`_hi`: high reasoning effort). Qwen3: `local_4b`, `local_8b`, `local_14b` (`_think`: thinking on).

## 3. Re-running the experiments

Re-running calls the models and is not needed to check the paper. Model identifiers and settings are in `config.py`.

* **Gemini** (Vertex AI): set `VERTEX_PROJECT` and Application Default Credentials.
* **GPT-5.6**: each call was one non-interactive turn in an empty directory, with tools and web search disabled. The responses are archived in `runs_*`; the calling code is not included, so `llm.py` raises an error for these models. All tables and figures are computed from the archived responses.
* **Qwen3 / Llama**: served with vLLM; set `LOCAL_BASE_URL` and `LOCAL_MODELS`, e.g.
  `LOCAL_MODELS="local_8b=Qwen/Qwen3-8B,local_8b_think=Qwen/Qwen3-8B"` (a name ending in `_think` turns thinking on).
* **Code task**: a conda env `cua` with the packages of CodeUpdateArena; `cua_harness.py` runs the hidden unit tests with the update installed.
* **ALFWorld**: a conda env `alfw` (Python 3.10) with `alfworld`, and the game files from `alfworld-download`; set `ALFWORLD_DATA` to their location.

Entry points (see `--help` of each):

```bash
python run_mem.py --actor actor_s --task maze_torus --level 2 --n-test 100 --k 3 --conds M0,K_oracle,K_vague,K_wrong
python run_cua.py --actor actor_l --pool ids --ids data/cua_ids_necessary.json --conds M0,K_oracle,K_vague,K_wrong
python alfworld_agent.py --actor actor_s --per-type 5 --memory-kind pb
python build_induced.py --author actor_l --task maze_torus
```

All calls are cached on disk (`cache.sqlite`) under the model, messages, temperature, token cap and sample index.
The cache itself is not included; the stored `.jsonl` outputs contain every model output used in the paper.

## 4. Licences

Code: MIT (see `LICENSE`). Task generators: Reasoning Gym (Apache-2.0). ALFWorld (MIT). CodeUpdateArena (MIT).
