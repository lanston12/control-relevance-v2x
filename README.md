# Control-relevance-aware V2X for heavy-duty platoons

Minimal reproducibility package for *Control-Relevance-Aware LEO-Context-Assisted V2X Co-Design for Safety-Critical Heavy-Duty Platoons under Intermittent Connectivity*, by Jianbo Feng, Zepeng Gao, Bingying Guo, Yanxue Wang, Zhenkun Guo and Shahid Mumtaz.

## Reproduce the reported comparisons

Download and extract the v1.0 release, install Python 3.9 or later, and run the following from the extracted directory.

    python -m pip install -r requirements.txt
    python reproduce.py --out results

The command verifies the input and source hashes and reads the archived tables. It generates main Figs. 3 and 4, Supplement Figs. S5 and S6, arm-level values, per-seed differences, paired intervals, and a summary of the physical, safety, fleet and satellite-context evidence. PDF and CSV outputs are under the selected results directory. All records come from simulations or analytical design calculations. The package reproduces results from those records. The separate native archive described in the paper supplies the event-level logs, pinned simulator sources and build procedures for the 80-run experiment.

## Evidence and units

| Files | Study |
|---|---|
| `evidence/native80.csv` | Five native services crossed with two radar conditions, two background loads and four matched seeds (12701–12704). The 75-second runs contain 5,250 follower ticks each. |
| `comparison/native_75s_source.csv` | Independent 32-run ADD/fixed-heartbeat comparison, seeds 12601–12604. |
| `comparison/native_runs.csv`, `native_ordinary_source.csv` and `fleet_adjacent.csv` | Earlier native cohorts, including eight ordinary-sensing seed pairs, all-link interruptions and fixed-heartbeat 20/40-vehicle tests. Fleet ratios use forced-minus-quiet incremental speed RMS. |
| `comparison/opportunity_grid.csv` and `seven_design_points.csv` | All 6,480 physical design points and all 840 original-spacing information conditions. |
| `comparison/mismatch_grid.csv` | All 3,024 physical sensitivity starts, including buffer crossings. |
| `comparison/route24.csv` | All four service arms for six paired historical cross-tile runs. These use the guarded quadratic-program tracker and rate-lease service. |
| `model/physics.py` and `service.py` | Frozen finite-candidate vehicle controller and additive reporting calculations. |
| `comparison/author_independent_contrasts.csv` | Independent numerical cross-check of the two-load ADD/pacing contrasts. |

In the 80-run study, `hot` is thermal additive reporting (ADD), `periodic` is the 1.5-second heartbeat and `paced` is fractional periodic pacing. `missing` marks the prescribed interruption on links 4 and 7. The load keys `credit1` and `credit3` describe one and three background datagrams per user equipment per tick. `actual_rescue` counts control ticks where joint information restores full-guard tracking authorization. `bytes` is attempted service IP bytes per link-second, including forward states and reverse advice. `rb` counts allocated sidelink resource-block symbols per second across the network.

Ordinary-load ADD/pacing totals were 279/196, or 83 additional strict authorizations over 21,000 follower ticks per policy. Under triple load the paired recovery interval spans zero. Recovery intervals against the 1.5-second heartbeat span zero at both loads. These exploratory comparisons pair by run seed at a common budget cap with unequal actual expenditure. All confidence intervals accompanying these comparisons are unadjusted two-sided paired Student-t intervals.