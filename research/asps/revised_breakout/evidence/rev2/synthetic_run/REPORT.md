# Revised breakout run report (synthetic)

Definitions: net R = (exit − fill − $0.04)/planned risk; realized drawdown on the closed-trade equity in exit order; marked drawdown also applies each trade's conservative worst adverse excursion before its exit (overlaps not netted). Excursions are bounds (lo/hi). Every position carries 1 planned R; the swing quantity of 2 is recorded only. Comparisons in which several entry rules differ imply no causality.

Opportunities: {'active': 68, 'vetoed': 6, 'duplicate': 2}; re-breaks 19; C retest observations 204; A/D observations 1.

## setup_intraday

| Measure | Value |
|---|---|
| n | 18 |
| win_rate | 0.2777777777777778 |
| gross_expectancy_R | -0.464243321541286 |
| net_expectancy_R | -0.48980639749176674 |
| profit_factor | 0.12729093056551796 |
| avg_win_R | 0.25719050201536386 |
| avg_loss_R | -0.7771128973022017 |
| total_R | -8.816515154851801 |
| realized_drawdown_R | 8.816515154851801 |
| marked_drawdown_R | 9.044488095927754 |
| max_losing_streak | 7 |
| hold_min_median | 144.0 |
| actual_RR_below_1_share | 0.5555555555555556 |
| would_fill_under_former_c1_share | 0.4444444444444444 |
| net_exposure_R_mean | -0.39659744648720446 |
| week_block_ci95 | [-0.9502387690857632, -0.25959021169476854] |

Exposure: {'max_concurrent_positions': 3, 'max_concurrent_risk_R': 3.0, 'note': 'risk weight is 1 planned R per position; the swing quantity of 2 is recorded only'}

Decision categories: {'gate': 62, 'lifecycle_end': 49, 'filled': 18, 'recognition': 9, 'cancellation': 1}

Exit reasons: {'deadline': {'n': 11, 'net_R_mean': -0.13114322212741733}, 'stop': {'n': 5, 'net_R_mean': -1.0559041222594887}, 'stop_gap': {'n': 2, 'net_R_mean': -1.0472095500763836}}

By instrument: {'SYA': {'n': 7, 'win_rate': 0.42857142857142855, 'net_R_mean': -0.31020320930228235, 'total_R': -2.1714224651159766}, 'SYB': {'n': 7, 'win_rate': 0.14285714285714285, 'net_R_mean': -0.7118963313457485, 'total_R': -4.983274319420239}, 'SYC': {'n': 3, 'win_rate': 0.3333333333333333, 'net_R_mean': -0.548568284734024, 'total_R': -1.645704854202072}, 'SYD': {'n': 1, 'win_rate': 0.0, 'net_R_mean': -0.01611351611351303, 'total_R': -0.01611351611351303}}

By direction: {'long': {'n': 8, 'win_rate': 0.375, 'net_R_mean': -0.310062407163901, 'total_R': -2.480499257311208}, 'short': {'n': 10, 'win_rate': 0.2, 'net_R_mean': -0.6336015897540592, 'total_R': -6.336015897540593}}

By year: {'2030': {'n': 18, 'win_rate': 0.2777777777777778, 'net_R_mean': -0.48980639749176674, 'total_R': -8.816515154851801}}

By horizon: {'intraday': {'n': 18, 'win_rate': 0.2777777777777778, 'net_R_mean': -0.48980639749176674, 'total_R': -8.816515154851801}}

## setup_swing

| Measure | Value |
|---|---|
| n | 4 |
| win_rate | 0.5 |
| gross_expectancy_R | -0.017630436963416762 |
| net_expectancy_R | -0.04567858720116477 |
| profit_factor | 0.9112581872518453 |
| avg_win_R | 0.938114408081534 |
| avg_loss_R | -1.0294715824838636 |
| total_R | -0.1827143488046591 |
| realized_drawdown_R | 1.0866022778454716 |
| marked_drawdown_R | 1.1446146521598215 |
| max_losing_streak | 1 |
| hold_min_median | 1446.5 |
| actual_RR_below_1_share | 0.75 |
| would_fill_under_former_c1_share | 0.25 |
| net_exposure_R_mean | -0.036960064884583366 |
| week_block_ci95 | [-0.04567858720116477, -0.04567858720116477] |

Exposure: {'max_concurrent_positions': 1, 'max_concurrent_risk_R': 1.0, 'note': 'risk weight is 1 planned R per position; the swing quantity of 2 is recorded only'}

Decision categories: {'gate': 131, 'lifecycle_end': 64, 'recognition': 8, 'filled': 4}

Exit reasons: {'stop': {'n': 2, 'net_R_mean': -1.0294715824838636}, 'target': {'n': 2, 'net_R_mean': 0.938114408081534}}

By instrument: {'SYA': {'n': 2, 'win_rate': 1.0, 'net_R_mean': 0.938114408081534, 'total_R': 1.876228816163068}, 'SYB': {'n': 1, 'win_rate': 0.0, 'net_R_mean': -1.0525827231914509, 'total_R': -1.0525827231914509}, 'SYC': {'n': 1, 'win_rate': 0.0, 'net_R_mean': -1.0063604417762764, 'total_R': -1.0063604417762764}}

By direction: {'long': {'n': 3, 'win_rate': 0.6666666666666666, 'net_R_mean': 0.28995612479559724, 'total_R': 0.8698683743867918}, 'short': {'n': 1, 'win_rate': 0.0, 'net_R_mean': -1.0525827231914509, 'total_R': -1.0525827231914509}}

By year: {'2030': {'n': 4, 'win_rate': 0.5, 'net_R_mean': -0.04567858720116477, 'total_R': -0.1827143488046591}}

By horizon: {'swing': {'n': 4, 'win_rate': 0.5, 'net_R_mean': -0.04567858720116477, 'total_R': -0.1827143488046591}}

## portfolio

| Measure | Value |
|---|---|
| n | 14 |
| win_rate | 0.2857142857142857 |
| gross_expectancy_R | -0.39781931163180884 |
| net_expectancy_R | -0.42384832313824916 |
| profit_factor | 0.2911598209212893 |
| avg_win_R | 0.6093427252965624 |
| avg_loss_R | -0.837124742512174 |
| total_R | -5.9338765239354885 |
| realized_drawdown_R | 6.837764452976301 |
| marked_drawdown_R | 6.837764452976301 |
| max_losing_streak | 5 |
| hold_min_median | 189.0 |
| actual_RR_below_1_share | 0.5 |
| would_fill_under_former_c1_share | 0.5 |
| net_exposure_R_mean | -0.34285912455259476 |
| week_block_ci95 | [-1.0564148986090487, -0.17082169294992935] |

Exposure: {'max_concurrent_positions': 2, 'max_concurrent_risk_R': 2.0, 'note': 'risk weight is 1 planned R per position; the swing quantity of 2 is recorded only'}

Decision categories: {'gate': 74, 'lineage_closed': 45, 'filled': 14, 'capacity_block': 11, 'temporary_rejection': 2, 'cancellation': 1}

Exit reasons: {'deadline': {'n': 5, 'net_R_mean': -0.10442651649562747}, 'stop': {'n': 5, 'net_R_mean': -1.0387107314935304}, 'stop_gap': {'n': 2, 'net_R_mean': -1.0472095500763836}, 'target': {'n': 2, 'net_R_mean': 0.938114408081534}}

By instrument: {'SYA': {'n': 7, 'win_rate': 0.42857142857142855, 'net_R_mean': -0.11466875033610797, 'total_R': -0.8026812523527558}, 'SYB': {'n': 3, 'win_rate': 0.0, 'net_R_mean': -1.0552267990462896, 'total_R': -3.1656803971388685}, 'SYC': {'n': 3, 'win_rate': 0.3333333333333333, 'net_R_mean': -0.6498004527767837, 'total_R': -1.949401358330351}, 'SYD': {'n': 1, 'win_rate': 0.0, 'net_R_mean': -0.01611351611351303, 'total_R': -0.01611351611351303}}

By direction: {'long': {'n': 7, 'win_rate': 0.2857142857142857, 'net_R_mean': -0.2332539100471509, 'total_R': -1.6327773703300563}, 'short': {'n': 7, 'win_rate': 0.2857142857142857, 'net_R_mean': -0.6144427362293473, 'total_R': -4.301099153605431}}

By year: {'2030': {'n': 14, 'win_rate': 0.2857142857142857, 'net_R_mean': -0.42384832313824916, 'total_R': -5.9338765239354885}}

By horizon: {'intraday': {'n': 10, 'win_rate': 0.2, 'net_R_mean': -0.575116217513083, 'total_R': -5.75116217513083}, 'swing': {'n': 4, 'win_rate': 0.5, 'net_R_mean': -0.04567858720116477, 'total_R': -0.1827143488046591}}

## Identical-fill management comparison

{'n': 22, 'note': 'fixed entries from the setup books; separate from the capacity-aware portfolio; multiple entry rules differ from the benchmark, so no causal attribution is claimed', 'benchmark_mgmt_net_R_mean': -0.18158221256557242, 'structural_mgmt_net_R_mean': -0.4090558865298391, 'difference_mean': -0.2274736739642667}

## Frozen capped benchmark (verbatim)

source evidence/rev2/synthetic_run/_synthetic_benchmark_fixture/results.json sha256 8bb1c007f51fb4765c977d944814e690eae23849f0221f00a50505f8acb2197e
frozen capped immediate-breakout benchmark, reported verbatim: model.price_plan plan, evaluate_exit management (3-session horizon for every trade, al15 EMA exit), its own R and cost conventions; not recomputed
