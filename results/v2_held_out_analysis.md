# AskSecure v2 Held-Out Statistical Analysis

Generated from 2 held-out evaluation artifact(s) across 204 total runs.

## Model: `gpt-4.1-mini` (`102` runs, `$0.8085` total)

| Cond | Conformance (95% CI) | Core | Invariants | Selected Branch | Wrong-Branch (MB) | Surfaced (MB) | Over-Asked | Avg Repairs | Cost (USD) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **B** | 15/34 (44.1%; 95% CI 28.9%–60.5%) | 33/34 (97.1%) | 30/34 (88.2%) | 16/34 (47.1%) | 11/32 (34.4%) | 0/32 (0.0%) | 0.00 | 0.88 | $0.2360 |
| **G** | 20/34 (58.8%; 95% CI 42.2%–73.6%) | 31/34 (91.2%) | 31/34 (91.2%) | 20/34 (58.8%) | 7/32 (21.9%) | 23/32 (71.9%) | 0.00 | 0.79 | $0.2281 |
| **D2** | 21/34 (61.8%; 95% CI 45.0%–76.1%) | 30/34 (88.2%) | 25/34 (73.5%) | 24/34 (70.6%) | 0/32 (0.0%) | 32/32 (100.0%) | 0.00 | 1.53 | $0.3444 |

### Paired Exact McNemar Tests (`gpt-4.1-mini`)

| Contrast | Metric | Pairs | Wins | Losses | Ties | Exact *p*-value |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| **D2 vs B** | Conformance | 34 | 9 | 3 | 22 | 0.14600 |
| **D2 vs B** | Selected-Branch Pass | 34 | 11 | 3 | 20 | 0.05737 |
| **D2 vs B** | No Wrong-Branch (MB) | 32 | 11 | 0 | 21 | 0.00098 |
| **D2 vs G** | Conformance | 34 | 6 | 5 | 23 | 1.00000 |
| **D2 vs G** | Selected-Branch Pass | 34 | 8 | 4 | 22 | 0.38770 |
| **D2 vs G** | No Wrong-Branch (MB) | 32 | 7 | 0 | 25 | 0.01562 |

### Conformance by Archetype (`gpt-4.1-mini`)

| Archetype | B | G | D2 |
| :--- | ---: | ---: | ---: |
| `team_visibility` | 4/8 (50.0%) | 5/8 (62.5%) | 3/8 (37.5%) |
| `collaboration_scope` | 6/9 (66.7%) | 9/9 (100.0%) | 9/9 (100.0%) |
| `lifecycle_deadline` | 4/8 (50.0%) | 5/8 (62.5%) | 3/8 (37.5%) |
| `approval_delegation` | 1/9 (11.1%) | 1/9 (11.1%) | 6/9 (66.7%) |

## Model: `gpt-5.4-mini` (`102` runs, `$1.8714` total)

| Cond | Conformance (95% CI) | Core | Invariants | Selected Branch | Wrong-Branch (MB) | Surfaced (MB) | Over-Asked | Avg Repairs | Cost (USD) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **B** | 15/34 (44.1%; 95% CI 28.9%–60.5%) | 33/34 (97.1%) | 33/34 (97.1%) | 15/34 (44.1%) | 14/32 (43.8%) | 0/32 (0.0%) | 0.00 | 0.71 | $0.5906 |
| **G** | 29/34 (85.3%; 95% CI 69.9%–93.6%) | 34/34 (100.0%) | 33/34 (97.1%) | 30/34 (88.2%) | 3/32 (9.4%) | 28/32 (87.5%) | 1.00 | 0.97 | $0.6865 |
| **D2** | 30/34 (88.2%; 95% CI 73.4%–95.3%) | 33/34 (97.1%) | 33/34 (97.1%) | 30/34 (88.2%) | 1/32 (3.1%) | 32/32 (100.0%) | 0.00 | 0.59 | $0.5943 |

### Paired Exact McNemar Tests (`gpt-5.4-mini`)

| Contrast | Metric | Pairs | Wins | Losses | Ties | Exact *p*-value |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| **D2 vs B** | Conformance | 34 | 16 | 1 | 17 | 0.00027 |
| **D2 vs B** | Selected-Branch Pass | 34 | 16 | 1 | 17 | 0.00027 |
| **D2 vs B** | No Wrong-Branch (MB) | 32 | 13 | 0 | 19 | 0.00024 |
| **D2 vs G** | Conformance | 34 | 3 | 2 | 29 | 1.00000 |
| **D2 vs G** | Selected-Branch Pass | 34 | 2 | 2 | 30 | 1.00000 |
| **D2 vs G** | No Wrong-Branch (MB) | 32 | 2 | 0 | 30 | 0.50000 |

### Conformance by Archetype (`gpt-5.4-mini`)

| Archetype | B | G | D2 |
| :--- | ---: | ---: | ---: |
| `team_visibility` | 4/8 (50.0%) | 7/8 (87.5%) | 7/8 (87.5%) |
| `collaboration_scope` | 4/9 (44.4%) | 9/9 (100.0%) | 9/9 (100.0%) |
| `lifecycle_deadline` | 4/8 (50.0%) | 5/8 (62.5%) | 7/8 (87.5%) |
| `approval_delegation` | 3/9 (33.3%) | 8/9 (88.9%) | 7/9 (77.8%) |

## Pooled Paired Exact McNemar Tests (`2` models, `N = 68` pairs)

| Contrast | Metric | Pairs | Wins | Losses | Ties | Exact *p*-value |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| **D2 vs B** | Conformance | 68 | 25 | 4 | 39 | 0.00010 |
| **D2 vs B** | Selected-Branch Pass | 68 | 27 | 4 | 37 | 0.00003 |
| **D2 vs B** | No Wrong-Branch (MB) | 64 | 24 | 0 | 40 | 0.00000 |
| **D2 vs G** | Conformance | 68 | 9 | 7 | 52 | 0.80362 |
| **D2 vs G** | Selected-Branch Pass | 68 | 10 | 6 | 52 | 0.45450 |
| **D2 vs G** | No Wrong-Branch (MB) | 64 | 9 | 0 | 55 | 0.00391 |
