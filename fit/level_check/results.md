# Replacement levels on matched forecasts

**Earlier aligned result.** The [league-specific follow-up](own.md) supersedes this proposal. No overall veteran, rookie, slot, pooled, close-trade or draft test shows a clear loss versus the December 17 started-lineup levels. Recent 1QB improves. This is a choice of target on a mostly tied comparison. The largest counterargument is the recent SF QB result. QB error rises .078 [.035, .117] and bias goes from +.126 to −.346. Recent SF TE error rises .024 [.001, .036]. The older full windows do not show either loss. SF overall becomes cheaper than realized by .140 in recent forecasts. Annual rookie values use their own refitted conversion and do not show that shortfall. Watch these groups as more outcomes arrive.

Use [the original decision](plan.md) on overall matched error, fairness and draft return. Position tests diagnose the tradeoffs. They overlap and have no adjustment for multiple comparisons. The November levels also improve the direct relation but fall short in 1QB over four draft rounds. The 95% change is −.384 to −.024 title points per choice.

## Reading the tables

Live means the starting December 17 veteran thresholds, also used by the December 18 rookie model. Nov means November 29 title levels without free agents. Dec means December 8 title levels with weekly pickups. All three score against the **same waiver-enabled replay outcomes**. Except for the draft and pair rows, lower is better. Ranges are paired changes from live, resampling whole bases, classes or NFL seasons. Positive bias means too expensive. All amounts are percentage points of title probability on the replay scale. The two scoring formats refer to the two actual league configurations.

## Veteran results

Each line gives RMSE [95% change] followed by signed bias. Same Week 14 player-bases. The first block in each league has all five seasons, the second has four through one complete seasons through 2025. Present roster membership never filters the test.

|League|Bases|Position|n|Live|Nov|Dec|
|---|---|---|---:|---:|---|---|
|SF|2016–20|all|2920|4.6091 (-0.011)|4.5989 [-0.0222, +0.0021] (-0.102)|4.6079 [-0.0327, +0.0389] (-0.164)|
|SF|2016–20|QB|317|6.2474 (+0.591)|6.1981 [-0.1382, +0.0036] (+0.185)|6.1964 [-0.2182, +0.0677] (-0.177)|
|SF|2016–20|RB|778|5.3858 (+0.008)|5.3712 [-0.0359, +0.0056] (-0.010)|5.3770 [-0.0431, +0.0367] (-0.077)|
|SF|2016–20|TE|637|4.7284 (-0.532)|4.6924 [-0.0560, -0.0164] (-0.499)|4.7324 [-0.0244, +0.0409] (-0.529)|
|SF|2016–20|WR|1188|3.2887 (+0.095)|3.3219 [-0.0073, +0.0722] (-0.025)|3.3165 [-0.0216, +0.0709] (-0.023)|
|SF|2021–24|all|2387|3.1142 (+0.003)|3.1172 [-0.0044, +0.0100] (-0.086)|3.1222 [-0.0048, +0.0176] (-0.140)|
|SF|2021–24|QB|282|3.6562 (+0.126)|3.7053 [+0.0242, +0.0790] (-0.147)|3.7337 [+0.0348, +0.1166] (-0.346)|
|SF|2021–24|RB|627|4.2153 (-0.272)|4.2062 [-0.0197, +0.0000] (-0.333)|4.2031 [-0.0258, -0.0008] (-0.394)|
|SF|2021–24|TE|517|2.4561 (+0.022)|2.4679 [-0.0079, +0.0367] (+0.020)|2.4801 [+0.0011, +0.0362] (-0.046)|
|SF|2021–24|WR|961|2.3083 (+0.137)|2.2991 [-0.0244, +0.0059] (+0.036)|2.2994 [-0.0282, +0.0077] (+0.036)|
|1QB|2016–20|all|2920|4.2391 (+0.178)|4.2435 [-0.0046, +0.0125] (+0.146)|4.2440 [-0.0226, +0.0267] (+0.096)|
|1QB|2016–20|QB|317|3.4317 (+0.159)|3.4438 [-0.0075, +0.0240] (+0.145)|3.4289 [-0.0690, +0.0648] (-0.085)|
|1QB|2016–20|RB|778|5.8990 (+0.311)|5.9027 [-0.0204, +0.0348] (+0.323)|5.9099 [-0.0417, +0.0811] (+0.238)|
|1QB|2016–20|TE|637|2.7561 (+0.001)|2.7555 [-0.0076, +0.0058] (+0.012)|2.7660 [-0.0065, +0.0299] (+0.001)|
|1QB|2016–20|WR|1188|3.7635 (+0.192)|3.7692 [-0.0329, +0.0441] (+0.103)|3.7627 [-0.0470, +0.0419] (+0.103)|
|1QB|2021–24|all|2387|2.9979 (+0.073)|2.9899 [-0.0096, -0.0072] (+0.037)|2.9762 [-0.0294, -0.0142] (+0.003)|
|1QB|2021–24|QB|282|2.0323 (+0.207)|2.0437 [+0.0078, +0.0149] (+0.210)|1.9820 [-0.0720, -0.0230] (+0.104)|
|1QB|2021–24|RB|627|4.6047 (-0.129)|4.5928 [-0.0187, -0.0035] (-0.151)|4.5778 [-0.0497, -0.0113] (-0.219)|
|1QB|2021–24|TE|517|1.4482 (+0.100)|1.4498 [+0.0000, +0.0036] (+0.100)|1.4322 [-0.0227, -0.0006] (+0.093)|
|1QB|2021–24|WR|961|2.4797 (+0.151)|2.4668 [-0.0216, -0.0045] (+0.075)|2.4641 [-0.0248, -0.0055] (+0.070)|

## Direct calibration

Here the model knows the season's realized production and games. It predicts actual player-season changes in title odds from positive PAR. The first row per league fits the slope through zero over 2015–25. The second uses only slopes from earlier seasons, predicting 2016–25. The three level tables themselves are fixed retrospective choices. Raw shows the league-specific title levels before the cross-league adjustment. A lower error using observed PAR need not carry over to forecasts with uncertain roles or availability.

|League|Slope|n|Live|Nov|Dec|Raw waiver|
|---|---|---:|---:|---|---|---|
|SF|full|6318|1.1487 (+0.116)|1.1021 [-0.0750, -0.0189] (+0.025)|1.1033 [-0.0867, -0.0054] (-0.017)|1.1003 [-0.0817, -0.0159] (+0.010)|
|SF|earlier|5771|1.1618 (+0.049)|1.1182 [-0.0720, -0.0158] (-0.026)|1.1218 [-0.0816, +0.0002] (-0.062)|1.1174 [-0.0777, -0.0119] (-0.039)|
|1QB|full|6318|1.1577 (+0.095)|1.1317 [-0.0404, -0.0114] (+0.058)|1.1189 [-0.0638, -0.0132] (+0.021)|1.1165 [-0.0735, -0.0080] (-0.003)|
|1QB|earlier|5771|1.1810 (+0.087)|1.1568 [-0.0429, -0.0049] (+0.054)|1.1456 [-0.0681, -0.0018] (+0.019)|1.1442 [-0.0796, +0.0070] (-0.004)|

## Whole-class tests

The pool includes all players and 48 slots per class with one equal weight per player or slot. For the seven-class pool, 4,055 veterans with the same first priced year have their rate and small-season coefficient estimated outside the rookie outcome window and excluding its entrants. For the five-class pool use the 2,920 strictly rolling veteran forecasts from 2016–20, matched to 2017–21 rookies and picks. These are two views of the same tests. The seven-class pool allows later seasons outside the excluded window, as in the annual study. The five-class pool is the check on timing of the veteran rates.

Slots average 4,000 fixed draft orders per class. RMSE includes the spread of the players actually available at that pick across draws. The pair test uses the mean price across the three recipes for each asset to select common veteran peers within one point or 25% of the rookie price, whichever is larger. Ignore ties on realized returns and credit forecast ties half. Average within rookie first. Pair values are fractions correct, followed by bias in the predicted rookie advantage in points. Two of 531 rookies have no qualifying peers.

|League|Test|n|Live|Nov|Dec|
|---|---|---:|---:|---|---|
|SF|Rookies|531|5.5839 (+0.012)|5.5505 [-0.1349, +0.0630] (+0.015)|5.5623 [-0.1487, +0.1016] (+0.016)|
|SF|Picks|336|7.2368 (+0.088)|7.2364 [-0.0753, +0.0534] (+0.061)|7.2498 [-0.0787, +0.0768] (+0.051)|
|SF|Pool 2015–21|4922|4.9257 (+0.243)|4.8923 [-0.0764, +0.0039] (+0.130)|4.8838 [-0.1102, +0.0203] (+0.065)|
|SF|Pool 2017–21|3543|4.9956 (-0.050)|4.9954 [-0.0165, +0.0188] (-0.127)|5.0081 [-0.0223, +0.0559] (-0.180)|
|SF|Pairs 2015–21|529|0.5164 (-0.288)|0.5158 [-0.0100, +0.0084] (-0.092)|0.5118 [-0.0183, +0.0083] (+0.012)|
|SF|Pairs 2017–21|381|0.5173 (-0.148)|0.5140 [-0.0093, +0.0034] (-0.000)|0.5112 [-0.0145, +0.0041] (+0.086)|
|SF|Rookies at constant premium|531|5.6004 (+0.011)|5.5639 [-0.1358, +0.0609] (+0.013)|5.5729 [-0.1538, +0.0970] (+0.014)|
|SF|First round|28000|13.5343|13.6966 [-0.3584, +1.0098]|13.9836 [-0.2763, +1.7581]|
|SF|All four rounds|28000|6.2455|6.4138 [-0.1425, +0.5240]|6.5185 [-0.1175, +0.7799]|
|SF|First, repeat|28000|13.4934|13.6452 [-0.3519, +0.9674]|13.9300 [-0.3117, +1.7479]|
|SF|All, repeat|28000|6.2268|6.3929 [-0.1390, +0.5113]|6.4948 [-0.1165, +0.7606]|
|1QB|Rookies|531|5.5239 (+0.016)|5.4923 [-0.1075, +0.0418] (+0.017)|5.4862 [-0.1481, +0.0649] (+0.019)|
|1QB|Picks|336|7.5391 (+0.080)|7.5474 [-0.0209, +0.0407] (+0.068)|7.5494 [-0.0268, +0.0496] (+0.060)|
|1QB|Pool 2015–21|4922|4.7008 (+0.216)|4.6895 [-0.0357, +0.0105] (+0.174)|4.6791 [-0.0660, +0.0186] (+0.124)|
|1QB|Pool 2017–21|3543|4.6723 (+0.120)|4.6802 [+0.0000, +0.0175] (+0.093)|4.6835 [-0.0153, +0.0368] (+0.050)|
|1QB|Pairs 2015–21|529|0.5179 (-0.233)|0.5201 [-0.0024, +0.0067] (-0.166)|0.5161 [-0.0103, +0.0064] (-0.068)|
|1QB|Pairs 2017–21|381|0.5247 (-0.323)|0.5259 [-0.0030, +0.0047] (-0.274)|0.5270 [-0.0036, +0.0080] (-0.189)|
|1QB|First round|28000|13.8924|13.5606 [-1.1875, +0.1764]|13.5337 [-1.2494, +0.1709]|
|1QB|All four rounds|28000|5.7074|5.5209 [-0.3841, -0.0239]|5.6023 [-0.3873, +0.1642]|
|1QB|First, repeat|28000|13.9195|13.5904 [-1.1563, +0.1523]|13.5644 [-1.2191, +0.1460]|
|1QB|All, repeat|28000|5.7160|5.5273 [-0.3822, -0.0246]|5.6166 [-0.3803, +0.1736]|

Draft results are return **per selection**. One manager chooses on the tested board in 4,000 random seats per class, with the same eleven opponents and linear order. The same random streams are reused across boards. The repeat uses a different seed. Actual NFL draft capital was available. Historical orders use a fixed consensus proxy. These tests cannot measure how well the 2027 draft capital guesses will work.

## Supplementary player ranges

Resample players within NFL draft rounds 1, 2–3 and 4–7. Pick and manager rows attribute the losses or returns to the realized players in the fixed draws. Use the whole-class ranges for decisions. Draft selections are dependent.

|League|Test|Nov player|Nov class|Dec player|Dec class|
|---|---|---|---|---|---|
|SF|Rookies|[-0.1259, +0.0539]|[-0.1349, +0.0630]|[-0.1404, +0.0866]|[-0.1487, +0.1016]|
|SF|Picks|[-0.0670, +0.0572]|[-0.0753, +0.0534]|[-0.0797, +0.0880]|[-0.0787, +0.0768]|
|SF|Pairs 2015–21|[-0.0084, +0.0072]|[-0.0100, +0.0084]|[-0.0155, +0.0063]|[-0.0183, +0.0083]|
|SF|First round|[-1.8579, +2.0246]|[-0.3584, +1.0098]|[-1.6583, +2.4398]|[-0.2763, +1.7581]|
|SF|All four rounds|[-0.4172, +0.7587]|[-0.1425, +0.5240]|[-0.4261, +1.0604]|[-0.1175, +0.7799]|
|1QB|Rookies|[-0.0933, +0.0289]|[-0.1075, +0.0418]|[-0.1310, +0.0453]|[-0.1481, +0.0649]|
|1QB|Picks|[-0.0199, +0.0400]|[-0.0209, +0.0407]|[-0.0339, +0.0556]|[-0.0268, +0.0496]|
|1QB|Pairs 2015–21|[-0.0025, +0.0069]|[-0.0024, +0.0067]|[-0.0083, +0.0045]|[-0.0103, +0.0064]|
|1QB|First round|[-1.8820, +0.8176]|[-1.1875, +0.1764]|[-1.9134, +0.7965]|[-1.2494, +0.1709]|
|1QB|All four rounds|[-0.6096, +0.1416]|[-0.3841, -0.0239]|[-0.5512, +0.2700]|[-0.3873, +0.1642]|

## Draft order diagnostic

Higher within-class rank correlation is better. Compute percentiles on the original classes and keep those ranks fixed in paired draws. The small declines are inconclusive.

|League|Live|Nov|Nov player|Nov class|Dec|Dec player|Dec class|
|---|---:|---:|---|---|---:|---|---|
|SF|.3659|.3619|[−.0123, +.0043]|[−.0096, +.0027]|.3608|[−.0158, +.0055]|[−.0135, +.0044]|
|1QB|.3263|.3258|[−.0060, +.0048]|[−.0044, +.0031]|.3245|[−.0091, +.0056]|[−.0079, +.0046]|

## Rookie detail

Each row gives RMSE (bias). Every class is predicted without its own outcomes. Group comparisons use the same within-class rows in all models.

|League|Class or position|n|Live|Nov|Dec|
|---|---|---:|---|---|---|
|SF|QB|77|6.3833 (-0.028)|6.4362 (-0.193)|6.4965 (-0.373)|
|SF|RB|143|6.6001 (-0.174)|6.5481 (-0.066)|6.5440 (-0.075)|
|SF|TE|93|4.3350 (+0.042)|4.3250 (+0.104)|4.3072 (+0.085)|
|SF|WR|218|4.9963 (+0.136)|4.9299 (+0.103)|4.9445 (+0.184)|
|SF|2015|74|5.1430 (+1.534)|4.8628 (+1.570)|4.8128 (+1.612)|
|SF|2016|74|5.1145 (-0.370)|4.9759 (-0.394)|4.9556 (-0.404)|
|SF|2017|77|7.4652 (-1.252)|7.3603 (-1.189)|7.3754 (-1.191)|
|SF|2018|78|5.6615 (+0.200)|5.7767 (+0.284)|5.8222 (+0.284)|
|SF|2019|80|4.0568 (-0.221)|4.0534 (-0.248)|4.0928 (-0.280)|
|SF|2020|76|5.6594 (+0.053)|5.7994 (+0.035)|5.8793 (+0.064)|
|SF|2021|72|5.4278 (+0.204)|5.4420 (+0.105)|5.3975 (+0.086)|
|1QB|QB|77|3.8131 (-0.031)|3.8190 (+0.008)|3.8276 (-0.090)|
|1QB|RB|143|7.6796 (-0.150)|7.6422 (-0.074)|7.6159 (-0.110)|
|1QB|TE|93|2.4995 (+0.280)|2.5005 (+0.300)|2.4808 (+0.335)|
|1QB|WR|218|5.2762 (+0.030)|5.2295 (-0.041)|5.2408 (+0.006)|
|1QB|2015|74|5.5706 (+1.337)|5.3423 (+1.334)|5.2358 (+1.367)|
|1QB|2016|74|5.4287 (-0.488)|5.3598 (-0.491)|5.3443 (-0.491)|
|1QB|2017|77|7.5666 (-1.326)|7.4827 (-1.288)|7.4771 (-1.289)|
|1QB|2018|78|4.6007 (+0.511)|4.6952 (+0.560)|4.7423 (+0.567)|
|1QB|2019|80|4.0420 (-0.316)|4.0337 (-0.317)|4.0538 (-0.335)|
|1QB|2020|76|5.8204 (+0.250)|5.8963 (+0.223)|5.9320 (+0.242)|
|1QB|2021|72|4.9785 (+0.200)|5.0078 (+0.145)|4.9891 (+0.118)|

## SF calendar check

Forecast all seasons with the original 1.25 TE scoring, matching the historical replay calendar. The primary forecast uses the page's 2027–31 scoring, with one season at 1.25 and four at 1.00. Neither historical title table specified a 1.00 TE threshold. The primary comparison interpolates that threshold linearly, and the constant-premium check avoids that assumption. The primary result holds.

|Veteran bases|Live|Nov|Dec|
|---|---:|---|---|
|2016 onward|4.5913 (+0.004)|4.5833 [-0.0244, +0.0086] (-0.074)|4.5851 [-0.0403, +0.0351] (-0.138)|
|2021 onward|3.1152 (+0.000)|3.1185 [-0.0026, +0.0093] (-0.080)|3.1203 [-0.0046, +0.0121] (-0.124)|

## Veteran year detail

|League|Base|n|Live|Nov|Dec|
|---|---|---:|---:|---|---|
|SF|2016|588|4.3883 (+0.261)|4.3734 (+0.150)|4.3505 (+0.087)|
|SF|2017|572|5.0941 (-0.305)|5.0691 (-0.334)|5.0645 (-0.393)|
|SF|2018|595|4.8148 (-0.047)|4.8173 (-0.109)|4.8356 (-0.169)|
|SF|2019|587|4.2984 (-0.032)|4.3087 (-0.149)|4.3700 (-0.214)|
|SF|2020|578|4.4069 (+0.061)|4.3840 (-0.073)|4.3775 (-0.139)|
|SF|2021|604|3.9166 (+0.044)|3.9293 (-0.073)|3.9388 (-0.142)|
|SF|2022|613|3.2902 (-0.032)|3.2925 (-0.135)|3.3005 (-0.197)|
|SF|2023|597|2.9342 (-0.023)|2.9303 (-0.107)|2.9337 (-0.158)|
|SF|2024|573|1.9183 (+0.026)|1.9128 (-0.026)|1.9064 (-0.057)|
|1QB|2016|588|4.2996 (+0.360)|4.3174 (+0.343)|4.2976 (+0.267)|
|1QB|2017|572|4.7923 (-0.095)|4.8022 (-0.100)|4.8033 (-0.150)|
|1QB|2018|595|4.1379 (+0.259)|4.1452 (+0.230)|4.1670 (+0.195)|
|1QB|2019|587|3.8813 (+0.169)|3.8756 (+0.113)|3.9150 (+0.069)|
|1QB|2020|578|4.0401 (+0.192)|4.0303 (+0.138)|3.9916 (+0.091)|
|1QB|2021|604|3.6557 (+0.196)|3.6483 (+0.147)|3.6227 (+0.102)|
|1QB|2022|613|3.1310 (+0.102)|3.1237 (+0.062)|3.1096 (+0.023)|
|1QB|2023|597|2.9233 (-0.013)|2.9128 (-0.047)|2.9070 (-0.079)|
|1QB|2024|573|1.9903 (+0.002)|1.9827 (-0.019)|1.9787 (-0.038)|
