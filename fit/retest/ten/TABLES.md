# Ten side-by-side research quotes

December 21 · See [results](RESULTS.md) for the verdicts, the earlier specification for each and which refinements followed inspection. All numbers below are descriptive reruns. Read the original and refined variants together.

## Dollars per matched decision

N counts player snapshots. Matched excludes snapshots without a qualifying alternative. Both 95% ranges carry unchanged calls at zero. Changed includes a change to or from a tie. The −$1 screen uses the lower block endpoint. MDE is an approximate detectable effect in dollars, unstable with so few years.

| Test | N | Matched | Pairs | Changed | Gain | Year 95% | Player 95% | MDE | −$1 |
|---|---|---|---|---|---|---|---|---|---|
| A02 SF | 169 | 169 | 46377 | 7 | +0.258 | [+0.000, +0.626] | [+0.000, +0.720] | 0.447 | clears |
| A02 1QB | 169 | 169 | 49266 | 9 | +0.080 | [-0.004, +0.244] | [-0.004, +0.256] | 0.177 | clears |
| A03 SF | 2263 | 2263 | 695967 | 840 | +0.150 | [-0.122, +0.357] | [+0.033, +0.282] | 0.342 | clears |
| A03 1QB | 2263 | 2263 | 773838 | 974 | +0.143 | [-0.114, +0.400] | [-0.094, +0.390] | 0.367 | clears |
| A08 SF | 109 | 109 | 12050 | 405 | +18.447 | [-1.567, +42.757] | [+0.450, +40.472] | 31.660 | open |
| A08 1QB | 109 | 109 | 19425 | 508 | +5.445 | [-2.370, +15.082] | [-0.561, +12.069] | 12.465 | open |
| A13 SF | 329 | 329 | 36639 | 58 | +2.193 | [+0.000, +6.190] | [+0.237, +5.950] | 4.422 | clears |
| A13 1QB | 329 | 329 | 60395 | 44 | +0.083 | [-0.000, +0.225] | [+0.009, +0.203] | 0.161 | clears |
| A14 SF | 776 | 776 | 201417 | 984 | +1.231 | [+0.189, +2.887] | [+0.184, +2.699] | 1.927 | clears |
| A14 1QB | 776 | 774 | 211318 | 1038 | +0.866 | [+0.115, +1.749] | [-0.100, +2.503] | 1.167 | clears |
| A24 SF | 2103 | 2103 | 376996 | 5908 | +1.491 | [+0.602, +2.376] | [+0.609, +2.452] | 1.267 | clears |
| A24 1QB | 2667 | 2665 | 599860 | 7910 | +1.654 | [+0.902, +2.464] | [+0.912, +2.428] | 1.116 | clears |
| A31 SF | 2812 | 2812 | 857900 | 44961 | +4.868 | [+2.308, +6.998] | [+3.223, +6.678] | 3.350 | clears |
| A31 1QB | 3976 | 3974 | 1354034 | 69773 | +3.656 | [+0.522, +5.904] | [+2.138, +5.139] | 3.844 | clears |
| A42 SF | 5098 | 5098 | 1541167 | 1318 | +0.149 | [-0.199, +0.462] | [-0.100, +0.403] | 0.472 | clears |
| A42 1QB | 5098 | 5096 | 1708796 | 983 | +0.160 | [-0.006, +0.343] | [-0.023, +0.348] | 0.249 | clears |
| A60 SF | 2263 | 2263 | 695967 | 386 | -0.115 | [-0.238, +0.027] | [-0.251, +0.008] | 0.189 | clears |
| A60 1QB | 2263 | 2263 | 773838 | 441 | -0.021 | [-0.105, +0.087] | [-0.166, +0.112] | 0.138 | clears |
| A83 SF | 200 | 200 | 382 | 7 | +3.059 | [+0.141, +6.718] | [-0.604, +8.483] | 4.698 | clears |
| A83 1QB | 323 | 323 | 638 | 6 | +1.566 | [+0.000, +4.698] | [-0.114, +4.126] | 3.356 | clears |

## Forecasts on all eligible snapshots

Dollar RMSE, its paired change from incumbent by year, signed bias (quote minus settlement), slope, 80% coverage in percent, mean full width and interval score. Lower interval scores are better. Coverage is reconstructed from other evaluation years and is not a live confidence guarantee.

| Test | RMSE | Δ RMSE 95% | Bias | Slope | Coverage % | Width | Interval score |
|---|---|---|---|---|---|---|---|
| A02 SF | 235.038 → 234.909 | [-0.225, -0.043] | -28.418 → -28.267 | 1.532 → 1.531 | 72.579 → 72.926 | 195.205 → 195.162 | 739.540 → 739.011 |
| A02 1QB | 232.041 → 231.935 | [-0.200, -0.024] | -23.010 → -22.858 | 1.440 → 1.439 | 72.890 → 72.890 | 148.669 → 149.034 | 714.035 → 714.112 |
| A03 SF | 165.616 → 165.455 | [-0.201, -0.102] | -12.073 → -11.798 | 1.179 → 1.177 | 79.105 → 79.150 | 172.472 → 172.767 | 358.058 → 357.840 |
| A03 1QB | 152.550 → 152.240 | [-0.395, -0.222] | -10.889 → -10.179 | 1.217 → 1.205 | 79.874 → 79.962 | 148.783 → 148.817 | 314.806 → 313.902 |
| A08 SF | 478.165 → 472.620 | [-12.040, +2.550] | -109.008 → -95.735 | 0.925 → 0.938 | 80.585 → 79.474 | 673.860 → 680.625 | 1691.797 → 1653.760 |
| A08 1QB | 360.040 → 357.294 | [-5.930, +1.461] | -109.094 → -101.714 | 0.930 → 0.932 | 75.759 → 76.614 | 356.692 → 344.768 | 1302.355 → 1284.115 |
| A13 SF | 302.659 → 300.889 | [-4.613, +0.000] | -21.480 → -21.012 | 1.028 → 1.038 | 78.771 → 78.771 | 493.171 → 493.171 | 920.095 → 916.639 |
| A13 1QB | 221.662 → 221.589 | [-0.158, +0.001] | -40.947 → -40.885 | 1.091 → 1.092 | 79.103 → 79.103 | 288.328 → 288.328 | 663.204 → 663.112 |
| A14 SF | 269.355 → 268.121 | [-1.570, -0.806] | -39.279 → -38.769 | 1.489 → 1.472 | 79.873 → 79.746 | 289.843 → 288.853 | 646.676 → 645.157 |
| A14 1QB | 264.978 → 263.702 | [-1.671, -0.773] | -30.962 → -30.416 | 1.413 → 1.397 | 79.625 → 79.766 | 277.754 → 276.666 | 614.249 → 611.748 |
| A24 SF | 197.940 → 197.141 | [-1.208, -0.342] | -16.653 → -16.841 | 1.217 → 1.207 | 78.995 → 78.887 | 241.897 → 238.357 | 474.988 → 473.064 |
| A24 1QB | 177.778 → 177.160 | [-0.966, -0.315] | -13.577 → -13.743 | 1.238 → 1.236 | 79.400 → 79.259 | 200.123 → 199.840 | 400.800 → 398.352 |
| A31 SF | 169.076 → 165.729 | [-4.152, -2.490] | -11.731 → -11.731 | 1.208 → 1.220 | 79.236 → 79.367 | 182.356 → 174.793 | 362.391 → 356.520 |
| A31 1QB | 162.531 → 160.208 | [-3.795, -0.596] | -10.650 → -10.650 | 1.232 → 1.236 | 80.013 → 80.048 | 156.905 → 156.754 | 328.740 → 325.859 |
| A42 SF | 188.441 → 188.239 | [-0.348, -0.037] | -10.145 → -9.827 | 1.219 → 1.212 | 79.723 → 79.702 | 190.863 → 190.485 | 391.605 → 391.170 |
| A42 1QB | 172.039 → 171.815 | [-0.411, -0.056] | -9.863 → -9.658 | 1.244 → 1.239 | 79.932 → 79.990 | 158.849 → 158.887 | 343.589 → 343.193 |
| A60 SF | 165.616 → 165.504 | [-0.146, -0.066] | -12.073 → -11.552 | 1.179 → 1.172 | 79.105 → 79.105 | 172.472 → 173.335 | 358.058 → 357.840 |
| A60 1QB | 152.550 → 152.421 | [-0.180, -0.076] | -10.889 → -10.350 | 1.217 → 1.207 | 79.874 → 79.917 | 148.783 → 148.729 | 314.806 → 314.281 |
| A83 SF | 381.357 → 379.244 | [-2.548, -1.529] | -130.159 → -124.260 | 1.536 → 1.528 | 78.726 → 79.214 | 702.293 → 694.325 | 1327.132 → 1316.134 |
| A83 1QB | 399.019 → 397.759 | [-3.458, -0.003] | -108.589 → -104.745 | 1.313 → 1.290 | 79.242 → 78.647 | 679.409 → 683.608 | 1402.510 → 1399.139 |

## What drives the results?

Earned drops the closing balance. Year and player deletion columns span all remaining estimates, not confidence intervals. The named player moves the estimate most in either direction when deleted from both sides. Each years file gives every omission by rule and league.

| Test | Earned | Years positive | Drop year | Largest influence | Without | Drop player | Detail |
|---|---|---|---|---|---|---|---|
| A02 SF | +0.234 | 3/9 | [+0.083, +0.290] | Clyde Edwards-Helaire | +0.076 | [+0.076, +0.270] | [years](checks-years.csv) |
| A02 1QB | -0.112 | 1/9 | [-0.002, +0.091] | Javonte Williams | -0.002 | [-0.002, +0.092] | [years](checks-years.csv) |
| A03 SF | +0.104 | 3/4 | [+0.063, +0.280] | Saquon Barkley | +0.109 | [+0.109, +0.173] | [years](lineup-years.csv) |
| A03 1QB | +0.101 | 3/4 | [+0.027, +0.270] | Cooper Kupp | +0.032 | [+0.032, +0.210] | [years](lineup-years.csv) |
| A08 SF | +13.957 | 7/9 | [+9.079, +24.136] | Patrick Mahomes | +11.715 | [+11.715, +21.388] | [years](direction-years.csv) |
| A08 1QB | +3.944 | 6/9 | [+1.399, +8.047] | Anthony Richardson | +7.187 | [+3.802, +7.187] | [years](direction-years.csv) |
| A13 SF | +1.851 | 3/9 | [+0.218, +2.467] | Lamar Jackson | +0.199 | [+0.199, +2.284] | [years](direction-years.csv) |
| A13 1QB | +0.085 | 2/9 | [+0.014, +0.094] | Lamar Jackson | +0.013 | [+0.013, +0.102] | [years](direction-years.csv) |
| A14 SF | +1.182 | 8/9 | [+0.457, +1.410] | Odell Beckham Jr. | +0.399 | [+0.399, +1.453] | [years](checks-years.csv) |
| A14 1QB | +0.778 | 5/9 | [+0.575, +0.993] | Ezekiel Elliott | +0.165 | [+0.165, +1.023] | [years](checks-years.csv) |
| A24 SF | +1.057 | 5/5 | [+1.068, +1.807] | Jonathan Taylor | +0.998 | [+0.998, +1.717] | [years](market-years.csv) |
| A24 1QB | +1.472 | 6/6 | [+1.338, +1.892] | George Kittle | +1.407 | [+1.407, +1.864] | [years](market-years.csv) |
| A31 SF | +3.630 | 5/5 | [+4.227, +6.001] | Trey McBride | +4.104 | [+4.104, +5.142] | [years](checks-years.csv) |
| A31 1QB | +2.710 | 6/7 | [+3.132, +5.109] | Saquon Barkley | +4.210 | [+3.165, +4.210] | [years](checks-years.csv) |
| A42 SF | -0.004 | 6/9 | [+0.087, +0.247] | Josh Allen | +0.061 | [+0.061, +0.198] | [years](durable-years.csv) |
| A42 1QB | +0.006 | 5/9 | [+0.093, +0.202] | CeeDee Lamb | +0.102 | [+0.102, +0.202] | [years](durable-years.csv) |
| A60 SF | -0.066 | 1/4 | [-0.186, -0.057] | James Cook | -0.055 | [-0.140, -0.055] | [years](lineup-years.csv) |
| A60 1QB | -0.012 | 1/4 | [-0.077, +0.012] | Jonathan Taylor | +0.041 | [-0.056, +0.041] | [years](lineup-years.csv) |
| A83 SF | +2.695 | 3/5 | [+1.334, +3.968] | Austin Ekeler | +0.946 | [+0.946, +4.056] | [years](swaps-years.csv) |
| A83 1QB | +1.570 | 1/7 | [+0.000, +1.827] | Dalvin Cook | +0.615 | [+0.615, +2.410] | [years](swaps-years.csv) |

## Five examples per change

Largest combined absolute changes among players in both formats, one origin per person. Observed settlements can be negative when the replacement lineup would have done better. A83 shows the RB decision quote at the August match, not a universal roster price.

### A02 · Medical return with recent role

[roleRB in checks.csv](checks.csv)

| Player | Origin | SF old → new (settled) | 1QB old → new (settled) |
|---|---|---|---|
| James Conner | 2019 | 308.49 → 310.71 (997.11) | 312.65 → 314.90 (933.25) |
| Saquon Barkley | 2020 | 512.62 → 514.70 (1563.48) | 539.93 → 542.11 (1450.92) |
| Javonte Williams | 2022 | 246.43 → 248.33 (465.27) | 250.90 → 252.83 (312.18) |
| Kerryon Johnson | 2019 | 270.74 → 272.58 (-12.74) | 278.10 → 279.99 (-15.30) |
| D'Andre Swift | 2021 | 563.54 → 565.19 (698.17) | 600.80 → 602.55 (628.18) |

### A03 · Displaced starter, split by prize and phase

[A03 in lineup.csv](lineup.csv)

| Player | Origin | SF old → new (settled) | 1QB old → new (settled) |
|---|---|---|---|
| Jonathan Taylor | 2021 | 726.73 → 731.10 (1400.18) | 805.23 → 813.86 (1282.76) |
| C.J. Stroud | 2023 | 660.29 → 664.01 (198.89) | 403.44 → 412.34 (152.41) |
| Saquon Barkley | 2024 | 581.59 → 585.32 (620.31) | 590.67 → 599.08 (599.78) |
| Ja'Marr Chase | 2023 | 797.40 → 801.81 (1353.61) | 794.36 → 801.71 (1391.07) |
| Leonard Fournette | 2021 | 495.86 → 499.50 (183.86) | 507.69 → 515.55 (200.99) |

### A08 · QB job paths with performance guard

[guarded in direction.csv](direction.csv)

| Player | Origin | SF old → new (settled) | 1QB old → new (settled) |
|---|---|---|---|
| Anthony Richardson | 2023 | 266.27 → 426.12 (94.44) | 155.64 → 264.97 (31.66) |
| Drake Maye | 2024 | 317.94 → 455.98 (878.01) | 179.53 → 268.88 (531.88) |
| Tua Tagovailoa | 2020 | 193.35 → 282.82 (385.98) | 79.86 → 137.34 (164.05) |
| Justin Herbert | 2020 | 614.23 → 703.96 (812.25) | 347.34 → 398.59 (418.59) |
| Sam Darnold | 2018 | 218.76 → 302.42 (331.81) | 62.34 → 114.92 (213.16) |

### A13 · Actual short cameo and retained job

[cameos in direction.csv](direction.csv)

| Player | Origin | SF old → new (settled) | 1QB old → new (settled) |
|---|---|---|---|
| Lamar Jackson | 2018 | 107.43 → 225.60 (1705.02) | 36.55 → 39.68 (1447.84) |
| Ryan Tannehill | 2019 | 183.30 → 213.39 (222.53) | 78.11 → 92.37 (161.08) |
| Jameis Winston | 2024 | 27.75 → 35.19 (18.41) | 12.82 → 15.89 (8.37) |
| Tua Tagovailoa | 2020 | 193.35 → 194.73 (385.98) | 79.86 → 79.86 (164.05) |
| Ryan Fitzpatrick | 2019 | 56.10 → 57.14 (36.48) | 30.21 → 30.21 (6.54) |

### A14 · Young back investment with fade

[fadeRB in checks.csv](checks.csv)

| Player | Origin | SF old → new (settled) | 1QB old → new (settled) |
|---|---|---|---|
| Saquon Barkley | 2018 | 1549.49 → 1598.58 (1777.66) | 1700.92 → 1754.70 (1734.88) |
| Christian McCaffrey | 2018 | 1610.10 → 1643.23 (2807.12) | 1827.44 → 1864.94 (3035.60) |
| Ezekiel Elliott | 2016 | 963.61 → 989.15 (1370.20) | 999.43 → 1025.89 (1416.22) |
| Bijan Robinson | 2023 | 894.62 → 913.36 (2038.05) | 942.62 → 962.33 (2190.41) |
| Todd Gurley | 2016 | 979.38 → 998.05 (2154.77) | 1011.38 → 1030.64 (2356.78) |

### A24 · Dated consensus check

[A24 in market.csv](market.csv)

| Player | Origin | SF old → new (settled) | 1QB old → new (settled) |
|---|---|---|---|
| Brock Bowers | 2024 | 1129.79 → 1066.98 (901.10) | 783.14 → 757.03 (626.41) |
| Jonathan Taylor | 2022 | 443.56 → 487.92 (1453.33) | 457.16 → 500.22 (1354.75) |
| Tyreek Hill | 2021 | 443.14 → 487.45 (763.20) | 424.15 → 465.66 (796.91) |
| A.J. Brown | 2023 | 530.71 → 567.40 (545.31) | 513.38 → 550.51 (502.17) |
| Kenneth Walker III | 2022 | 361.30 → 397.43 (465.72) | 373.44 → 410.79 (442.72) |

### A31 · Season close on the same dollar scale

[news in checks.csv](checks.csv)

| Player | Origin | SF old → new (settled) | 1QB old → new (settled) |
|---|---|---|---|
| Amon-Ra St. Brown | 2021 | 199.93 → 472.17 (1604.02) | 170.85 → 436.69 (1544.01) |
| Brian Thomas Jr. | 2024 | 594.35 → 750.32 (269.18) | 565.97 → 705.42 (240.55) |
| Jonathan Taylor | 2024 | 223.61 → 358.05 (1046.63) | 216.47 → 356.68 (1007.08) |
| Xavier Worthy | 2024 | 292.32 → 422.44 (92.52) | 239.19 → 375.42 (56.91) |
| Cooper Kupp | 2021 | 613.17 → 729.09 (213.29) | 615.68 → 749.02 (157.19) |

### A42 · Extra tail credit conditional on staying power

[supported in durable.csv](durable.csv)

| Player | Origin | SF old → new (settled) | 1QB old → new (settled) |
|---|---|---|---|
| Kyle Pitts | 2021 | 724.97 → 746.99 (566.74) | 617.03 → 646.75 (408.66) |
| Christian McCaffrey | 2017 | 1287.08 → 1306.29 (3338.16) | 1364.08 → 1392.30 (3622.43) |
| Brock Bowers | 2024 | 1129.79 → 1151.95 (901.10) | 783.14 → 805.93 (626.41) |
| Malik Nabers | 2024 | 858.13 → 874.83 (487.91) | 850.37 → 871.44 (469.68) |
| Ja'Marr Chase | 2021 | 911.32 → 926.53 (1448.64) | 949.81 → 971.86 (1414.24) |

### A60 · Separate upside and bust slopes

[A60 in lineup.csv](lineup.csv)

| Player | Origin | SF old → new (settled) | 1QB old → new (settled) |
|---|---|---|---|
| Josh Allen | 2022 | 1046.19 → 1051.27 (1573.33) | 694.36 → 702.59 (1043.54) |
| Patrick Mahomes | 2022 | 940.53 → 945.66 (723.36) | 604.26 → 612.21 (409.91) |
| Jalen Hurts | 2022 | 859.21 → 864.28 (893.78) | 540.78 → 547.93 (743.09) |
| Lamar Jackson | 2024 | 805.29 → 810.28 (384.58) | 509.99 → 517.14 (242.16) |
| Joe Burrow | 2022 | 749.29 → 754.18 (616.51) | 456.86 → 463.79 (348.29) |

### A83 · Matched August RB vs WR, rolling fit

[modernA83 in swaps.csv](swaps.csv)

| Player | Origin | SF old → new (settled) | 1QB old → new (settled) |
|---|---|---|---|
| Derrick Henry | 2023 | 309.85 → 324.94 (1267.08) | 306.05 → 307.06 (1179.31) |
| Josh Jacobs | 2023 | 590.75 → 605.90 (811.40) | 624.66 → 625.60 (747.22) |
| Saquon Barkley | 2023 | 573.39 → 587.98 (1340.25) | 592.52 → 593.41 (1236.16) |
| Christian McCaffrey | 2023 | 700.50 → 713.92 (1784.87) | 714.49 → 715.33 (1846.40) |
| Nick Chubb | 2023 | 358.87 → 371.42 (-3.03) | 365.59 → 366.32 (13.05) |
