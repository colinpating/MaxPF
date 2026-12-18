# Results of the longer history test

[Methods](README.md) · [Decision fixed before tuning](design.md) · [Frozen shortlist](selected.json)

## Confirmation of the early winner

The early choice was `short5_replace_11_current_1`. Early RMSE was 3.84902 live and 3.83699 with the selected feature. Ranges measure paired RMSE change. Bias is forecast minus outcome. Sample sizes count player-bases, including repeat players.

|Era|Group|SF / 1QB n|SF RMSE [95%]|SF bias|1QB RMSE [95%]|1QB bias|
|---|---|---:|---|---|---|---|
|2016–20|All|2920|4.6091 → 4.6275 [-0.0139, +0.0466]|-0.011 → -0.004|4.2391 → 4.2498 [-0.0268, +0.0459]|+0.178 → +0.181|
|2016–20|QB|317|6.2474 → 6.3602 [+0.0884, +0.1441]|+0.591 → +0.636|3.4317 → 3.4580 [-0.0076, +0.0475]|+0.159 → +0.188|
|2016–20|RB|778|5.3858 → 5.3635 [-0.1162, +0.0452]|+0.008 → +0.021|5.8990 → 5.8822 [-0.1279, +0.0853]|+0.311 → +0.337|
|2016–20|WR|1188|3.2887 → 3.3304 [+0.0197, +0.0649]|+0.095 → +0.094|3.7635 → 3.8074 [+0.0187, +0.0699]|+0.192 → +0.193|
|2016–20|TE|637|4.7284 → 4.7127 [-0.0680, +0.0423]|-0.532 → -0.533|2.7561 → 2.7466 [-0.0439, +0.0464]|+0.001 → -0.038|
|2016–20|Established|2038|4.0718 → 4.1129 [+0.0008, +0.0867]|+0.208 → +0.225|3.6478 → 3.6618 [-0.0250, +0.0557]|+0.332 → +0.342|
|2021–24|All|2387|3.1142 → 3.1144 [-0.0117, +0.0157]|+0.003 → +0.017|2.9979 → 2.9850 [-0.0391, +0.0228]|+0.073 → +0.077|
|2021–24|QB|282|3.6562 → 3.6138 [-0.1245, +0.0251]|+0.126 → +0.211|2.0323 → 2.0053 [-0.0740, -0.0001]|+0.207 → +0.238|
|2021–24|RB|627|4.2153 → 4.1857 [-0.1280, +0.0745]|-0.272 → -0.274|4.6047 → 4.5611 [-0.1570, +0.0691]|-0.129 → -0.132|
|2021–24|WR|961|2.3083 → 2.3192 [-0.0124, +0.0362]|+0.137 → +0.152|2.4797 → 2.4862 [-0.0202, +0.0352]|+0.151 → +0.165|
|2021–24|TE|517|2.4561 → 2.5323 [+0.0038, +0.1335]|+0.022 → +0.013|1.4482 → 1.4918 [+0.0004, +0.0884]|+0.100 → +0.080|
|2021–24|Established|1741|2.9097 → 2.9135 [-0.0145, +0.0194]|+0.019 → +0.034|2.7165 → 2.6981 [-0.0323, -0.0047]|+0.090 → +0.096|
|Both|All|5307|4.0063 → 4.0181 [-0.0086, +0.0315]|-0.005 → +0.006|3.7322 → 3.7343 [-0.0232, +0.0265]|+0.131 → +0.134|
|Both|QB|599|5.1912 → 5.2494 [+0.0259, +0.0867]|+0.372 → +0.436|2.8595 → 2.8673 [-0.0199, +0.0266]|+0.182 → +0.211|
|Both|RB|1405|4.8981 → 4.8732 [-0.0923, +0.0347]|-0.117 → -0.111|5.3601 → 5.3333 [-0.1071, +0.0474]|+0.115 → +0.127|
|Both|WR|2149|2.8917 → 2.9218 [+0.0136, +0.0461]|+0.114 → +0.120|3.2527 → 3.2829 [+0.0116, +0.0485]|+0.173 → +0.181|
|Both|TE|1154|3.8786 → 3.8901 [-0.0314, +0.0583]|-0.283 → -0.289|2.2655 → 2.2718 [-0.0224, +0.0460]|+0.045 → +0.015|
|Both|Established|3779|3.5836 → 3.6102 [+0.0010, +0.0537]|+0.121 → +0.137|3.2520 → 3.2535 [-0.0228, +0.0274]|+0.220 → +0.229|

## Injury and age diagnostics

A former star ranked in the position's top 12 in positive PAR per game over at least eight games in either of the prior two seasons. A down year means fewer than nine games through Week 14 or a decline of more than 30% from that prior peak. Injury requires fewer than nine games with at least two weeks listed Out with a named injury and no scoring appearance. Good WRs had at least three PAR per game over at least eight games in either prior season. These overlapping groups play no part in selection.

|Era|Group|SF / 1QB n|SF RMSE [95%]|SF bias|1QB RMSE [95%]|1QB bias|
|---|---|---:|---|---|---|---|
|Both|Down|437 / 458|6.7223 → 6.7965 [-0.0190, +0.1651]|-0.365 → -0.393|6.7430 → 6.8047 [-0.0440, +0.1491]|-0.234 → -0.251|
|Both|Down RB|120|9.4897 → 9.4622 [-0.2333, +0.1564]|-1.805 → -1.860|10.6218 → 10.6221 [-0.2697, +0.2373]|-1.554 → -1.617|
|Both|Star RB 1–4|17|8.5635 → 8.2098 [-0.6453, +0.1533]|-3.003 → -2.604|9.3600 → 8.9994 [-0.6723, +0.2158]|-3.299 → -2.817|
|Both|Star 1–4|38 / 37|6.3575 → 6.3655 [-0.3068, +0.5321]|-0.884 → -0.331|6.9315 → 6.8164 [-0.4254, +0.3620]|-1.057 → -0.635|
|Both|Injury|291|4.2167 → 4.1972 [-0.1598, +0.0972]|-0.361 → -0.312|4.1340 → 4.1349 [-0.0794, +0.0846]|-0.349 → -0.312|
|Both|Injured star|47 / 44|8.7934 → 8.8003 [-0.5143, +0.3461]|-2.065 → -1.849|8.8787 → 8.9313 [-0.2265, +0.3206]|-1.943 → -1.716|
|Both|RB 29+|209|2.3988 → 2.4084 [-0.0624, +0.0612]|-0.024 → -0.001|2.4057 → 2.4123 [-0.0860, +0.0687]|+0.003 → +0.031|
|Both|WR 31+|183|0.9466 → 0.9638 [-0.0036, +0.0457]|+0.092 → +0.104|1.0803 → 1.1083 [+0.0005, +0.0636]|+0.108 → +0.123|
|Both|Older|392|1.8671 → 1.8778 [-0.0378, +0.0494]|+0.030 → +0.048|1.9053 → 1.9173 [-0.0489, +0.0586]|+0.052 → +0.074|
|Both|Good WR 28+|129 / 111|3.6097 → 3.6964 [-0.0033, +0.1711]|+0.909 → +0.958|4.2531 → 4.3696 [-0.0132, +0.2423]|+1.253 → +1.316|
|2016–20|Down|250 / 259|6.9887 → 7.1613 [+0.0312, +0.2926]|-0.090 → -0.135|7.1184 → 7.2914 [+0.0644, +0.2652]|-0.019 → -0.038|
|2016–20|Down RB|71|8.8426 → 8.9300 [-0.1809, +0.2996]|-0.849 → -0.891|10.3878 → 10.5592 [-0.2227, +0.4905]|-0.727 → -0.777|
|2016–20|Star RB 1–4|10|9.4023 → 8.8895 [-0.8709, +0.1186]|-4.065 → -3.525|9.8962 → 9.3626 [-0.9108, +0.2742]|-4.249 → -3.585|
|2016–20|Star 1–4|25 / 24|6.8183 → 6.8320 [-0.4001, +0.7160]|-1.158 → -0.442|7.2500 → 7.1020 [-0.5588, +0.5103]|-1.209 → -0.652|
|2016–20|Injury|183|4.2548 → 4.3030 [-0.1697, +0.1974]|-0.394 → -0.374|3.9246 → 4.0004 [-0.0469, +0.1644]|-0.348 → -0.333|
|2016–20|Injured star|31 / 29|7.8299 → 8.0817 [-0.8543, +0.5995]|-1.141 → -1.021|7.1392 → 7.4559 [-0.2375, +0.4956]|-1.045 → -0.881|
|2016–20|RB 29+|119|1.3423 → 1.2754 [-0.1539, +0.0112]|+0.295 → +0.320|1.4409 → 1.3553 [-0.1991, +0.0387]|+0.309 → +0.339|
|2016–20|WR 31+|99|1.1759 → 1.1923 [-0.0121, +0.0586]|+0.138 → +0.143|1.3183 → 1.3441 [-0.0133, +0.0771]|+0.145 → +0.153|
|2016–20|Older|218|1.2694 → 1.2384 [-0.0866, +0.0286]|+0.224 → +0.239|1.3866 → 1.3502 [-0.1102, +0.0484]|+0.234 → +0.255|
|2016–20|Good WR 28+|68 / 57|3.4679 → 3.5152 [-0.0338, +0.1040]|+1.209 → +1.223|4.2838 → 4.3397 [-0.0349, +0.1146]|+1.732 → +1.754|
|2021–24|Down|187 / 199|6.3488 → 6.2757 [-0.1215, -0.0277]|-0.732 → -0.737|6.2206 → 6.1135 [-0.2158, -0.0239]|-0.513 → -0.529|
|2021–24|Down RB|49|10.3558 → 10.1841 [-0.4509, +0.0587]|-3.190 → -3.263|10.9521 → 10.7125 [-0.5628, +0.0240]|-2.752 → -2.834|
|2021–24|Star RB 1–4|7|7.1976 → 7.1272 [-0.1671, +0.5258]|-1.485 → -1.288|8.5359 → 8.4536 [-0.1852, +0.5944]|-1.943 → -1.720|
|2021–24|Star 1–4|13|5.3612 → 5.3553 [-0.1327, +0.4768]|-0.357 → -0.117|6.3014 → 6.2550 [-0.1608, +0.4346]|-0.776 → -0.602|
|2021–24|Injury|108|4.1514 → 4.0116 [-0.2122, -0.0653]|-0.304 → -0.208|4.4665 → 4.3532 [-0.1490, -0.0702]|-0.351 → -0.275|
|2021–24|Injured star|16 / 15|10.4093 → 10.0475 [-0.6448, -0.1661]|-3.855 → -3.453|11.5194 → 11.2479 [-0.4014, -0.1001]|-3.679 → -3.329|
|2021–24|RB 29+|90|3.3136 → 3.3643 [-0.0168, +0.1140]|-0.447 → -0.424|3.2702 → 3.3293 [-0.0131, +0.1220]|-0.400 → -0.375|
|2021–24|WR 31+|84|0.5678 → 0.5899 [+0.0039, +0.0342]|+0.038 → +0.059|0.7029 → 0.7395 [+0.0087, +0.0697]|+0.065 → +0.088|
|2021–24|Older|174|2.4155 → 2.4541 [-0.0096, +0.0876]|-0.213 → -0.191|2.4021 → 2.4489 [-0.0075, +0.0991]|-0.176 → -0.152|
|2021–24|Good WR 28+|61 / 54|3.7614 → 3.8884 [-0.0320, +0.2622]|+0.574 → +0.663|4.2205 → 4.4009 [-0.0795, +0.3829]|+0.747 → +0.853|

## All 12 early choices

Each row won a single development cell. Only the first row is the decision candidate. The others show how sensitive the result is to the feature definition. The name encodes history, mode, minimum games or short-season cutoff, summary and strength. Entries after development are changes from live RMSE with paired 95% ranges.

|Recipe|Early RMSE|SF 2016–20|SF 2021–24|1QB 2016–20|1QB 2021–24|
|---|---:|---|---|---|---|
|`short5_replace_11_current_1`|3.83699|+0.0185 [-0.0139, +0.0466]|+0.0002 [-0.0117, +0.0157]|+0.0107 [-0.0268, +0.0459]|-0.0129 [-0.0391, +0.0228]|
|`short4_replace_11_current_1`|3.83863|+0.0169 [-0.0155, +0.0478]|-0.0030 [-0.0165, +0.0162]|+0.0077 [-0.0295, +0.0400]|-0.0145 [-0.0447, +0.0242]|
|`total3_add_1_pace_1`|3.84208|+0.0757 [+0.0296, +0.1310]|+0.0086 [-0.0022, +0.0177]|+0.0365 [+0.0144, +0.0520]|-0.0042 [-0.0216, +0.0091]|
|`rate3_add_10_games_1`|3.84436|+0.0757 [+0.0346, +0.1214]|+0.0133 [+0.0062, +0.0244]|+0.0480 [+0.0222, +0.0682]|-0.0011 [-0.0160, +0.0162]|
|`rate4_add_12_games_0.25`|3.84888|+0.0060 [-0.0015, +0.0140]|+0.0008 [-0.0065, +0.0076]|+0.0038 [-0.0051, +0.0145]|+0.0038 [+0.0002, +0.0072]|
|`total4_add_6_pace_0.25`|3.84950|+0.0079 [+0.0017, +0.0142]|-0.0022 [-0.0097, +0.0047]|+0.0036 [-0.0003, +0.0075]|-0.0010 [-0.0059, +0.0027]|
|`total3_replace_10_pace_1`|3.85575|+0.1404 [+0.0668, +0.2330]|+0.0445 [+0.0182, +0.0781]|+0.1331 [+0.0559, +0.2176]|+0.0405 [+0.0180, +0.0750]|
|`rate3_replace_10_equal_1`|3.85919|+0.1580 [+0.0944, +0.2360]|+0.0382 [+0.0128, +0.0652]|+0.1525 [+0.0932, +0.2179]|+0.0406 [+0.0180, +0.0696]|
|`drop4_replace_1_rate_0.5`|3.87052|+0.0037 [-0.0143, +0.0204]|-0.0150 [-0.0174, -0.0112]|+0.0184 [-0.0063, +0.0444]|-0.0131 [-0.0145, -0.0118]|
|`drop5_replace_1_rate_0.5`|3.87546|+0.0006 [-0.0151, +0.0155]|-0.0099 [-0.0176, -0.0015]|+0.0139 [-0.0077, +0.0368]|-0.0069 [-0.0166, +0.0060]|
|`total4_replace_10_pace_1`|3.87814|+0.0781 [+0.0394, +0.1163]|+0.0659 [-0.0034, +0.1557]|+0.0871 [+0.0436, +0.1337]|+0.0497 [-0.0014, +0.1236]|
|`rate4_replace_10_equal_1`|3.88070|+0.0932 [+0.0571, +0.1290]|+0.0605 [-0.0040, +0.1395]|+0.0991 [+0.0621, +0.1388]|+0.0549 [+0.0055, +0.1232]|

## Year by year

|Base|n|SF RMSE|SF bias|1QB RMSE|1QB bias|
|---|---:|---|---|---|---|
|2016|588|4.3883 → 4.4008|+0.261 → +0.245|4.2996 → 4.3274|+0.360 → +0.371|
|2017|572|5.0941 → 5.1097|-0.305 → -0.301|4.7923 → 4.7782|-0.095 → -0.128|
|2018|595|4.8148 → 4.7769|-0.047 → -0.003|4.1379 → 4.0826|+0.259 → +0.288|
|2019|587|4.2984 → 4.3382|-0.032 → -0.051|3.8813 → 3.9359|+0.169 → +0.153|
|2020|578|4.4069 → 4.4763|+0.061 → +0.085|4.0401 → 4.0873|+0.192 → +0.209|
|2021|604|3.9166 → 3.9099|+0.044 → +0.055|3.6557 → 3.6079|+0.196 → +0.201|
|2022|613|3.2902 → 3.2887|-0.032 → -0.020|3.1310 → 3.1213|+0.102 → +0.103|
|2023|597|2.9342 → 2.9572|-0.023 → +0.001|2.9233 → 2.9579|-0.013 → -0.004|
|2024|573|1.9183 → 1.8998|+0.026 → +0.033|1.9903 → 1.9644|+0.002 → +0.003|

## What changed and why keep live

The winner replaces the scoring level for 2,127 of 5,307 player-bases. If a player has one to ten games this year and has played in any of the past four seasons, use only those earlier years for his rate. Retain their original games and decay weights. The model still sees current games and recent change. The ten-game cutoff is at the high end of the grid. It removes much more than brief absences. Even a player with ten good games can lose his newest evidence.

All four overall intervals span zero. That meets the required overall condition as a tie. There is little reason to switch. Both combined RMSE estimates rise. In SF the increase survives omitting any one career. The position breakdown shows the cost. Added squared error across all years is +364 for QBs, −342 for RBs, +377 for WRs and +102 for TEs in SF. In 1QB the changes are +27, −404, +425 and +33. WR error increases in both leagues. SF QB error rises too. The subgroup ranges are descriptive given the number of comparisons.

* In the 17 short-season star RB forecasts, the RMSE improvement survives deleting any one career. Removing the two biggest contributors, Saquon Barkley and Christian McCaffrey, leaves 14 forecasts and reverses the gain. SF goes 1.824 → 1.864, 1QB 1.901 → 1.970. The seven recent forecasts alone improve by .070 and .082, with wide ranges.
* Broaden the injury proxy to include players with at least two reserve weeks through Week 14. The resulting 863 short seasons go 3.471 → 3.487 SF and 3.417 → 3.434 1QB. Restricting to the 689 who played yields 3.818 → 3.840 and 3.782 → 3.802. These checks use the weekly roster only for evaluation.
* Adding the best three season totals loses on both full-window tests. Substituting either the best three or best four also loses on both. The halfway move toward removing the worst per-game season of four is interesting in the recent prefixes, improving SF by .015 and 1QB by .013. It lost development and ties across both eras, 4.006 → 4.003 and 3.732 → 3.739. It also raises combined WR RMSE by .024 [.006, .045] and .029 [.011, .053]. Selecting it now would use the confirmation data.
* With historically refitted decay the overall comparisons still all span zero. For 2016–20 the SF and 1QB errors go 4.624 → 4.636 and 4.247 → 4.254. For 2021–24 they go 3.131 → 3.124 and 3.013 → 2.995. Changing the availability fits alone or the conditional scoring fits alone also gives four unresolved comparisons each.

## Production cross-check

The selected design and live replay agree with the respective direct runs through one_method at all four verification bases. All 620 current annual projection rows per format match the production control. For illustration the discounted five-year price of De'Von Achane rises 5.57 → 7.42 SF and 5.93 → 8.03 1QB. Kenneth Walker III drops 13.60 → 7.41 and 14.95 → 7.91. These examples show how much information the rule discards. Scenario files stayed in scratch. No change to the page, engine, locked forecast or scoring.
