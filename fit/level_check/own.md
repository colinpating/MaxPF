# Should we use each league’s own replacement levels?

> Historical level comparison. “Live” below refers to the baseline used in this study. Use the [current payout levels and rates](../ktc/README.md#one-price-for-trades-and-the-rookie-draft) for pricing.

**Recommend the league-specific waiver title levels for both trades and the draft.** The league-specific thresholds preserve each replay’s original scale. They improve recent 1QB veteran error versus live. No primary outcome shows a clear loss against either live or aligned. Against aligned the overall tests are inconclusive. This is the tie preference in the [decision rule](own-plan.md). Wide ranges leave room for real losses, especially in 1QB draft return.

The cost is real in some positions. In 2021–24 SF, QB error rises .065 and TE error rises .021 versus live. SF QBs are less underpriced than under aligned levels. In 2016–20, 1QB TEs lose against both alternatives and SF TEs lose against aligned. The small 1QB rookie rank decline against aligned is also detectable. Those were secondary checks. Revisit when the 2022 class has five full returns.

**KTC is closer to live lineup-based pricing in how it splits value between stars and depth.** Even live prices are much more concentrated than KTC. The [market comparison](#market-steepness) has no role in the adoption rule.

## What changed

All estimates come from the same 2015–25 waiver-enabled replays, 6,318 player-seasons per league. Live uses the started-lineup thresholds. Aligned uses December 8 title thresholds after pooling RB and WR and offsetting QB and TE. Raw uses the full precision of each league’s own linear title fit. Both title versions interpolate SF at 1.00 per TE catch two thirds of the way from .50 to 1.25. This is an assumption for 2028 onward.

|Raw levels|QB|RB|WR|TE|Veteran rate|Rookie rate|
|---|---:|---:|---:|---:|---:|---:|
|SF 2027|15.15107|9.25721|9.85106|9.33774|7.57453|9.36368|
|SF 2028+|15.15107|9.25721|9.85106|9.14036|7.57453|9.36368|
|1QB|18.91303|9.92246|10.47705|8.74562|9.39692|11.32041|

Rates are current percentage points of title probability per 100 PAR before small-season corrections. Each position’s play, games, share above replacement and margin regressions were fitted again in each test. Play and games have unchanged targets. Use only completed seasons before each test base for the veteran rate and correction. Rookie annual targets and rates use the original nested whole-class procedure. Every season after the first is discounted by another factor of 1/1.08.

## Matched accuracy

Each price entry gives RMSE (signed bias). Positive bias means overpriced. Ranges are paired 95% changes, raw minus the indicated control. Negative favors raw on error. Positive favors raw on accuracy and return. Draw complete seasons, forecast bases or draft classes together. Enumerate up to five bases and use 50,000 draws for longer series. Within-round player ranges supplement the class results. The windows overlap and have been examined repeatedly. The historical thresholds are fixed retrospective estimates.

### Direct title odds

Use realized PAR and a common zero-intercept slope across positions. Full uses the fitting sample. Earlier uses only slopes from preceding seasons for 2016–25.

|League|Rate|n|Live|Aligned|Raw|vs live|vs aligned|
|---|---|---|---|---|---|---|---|
|SF|Full|6318|1.1487 (+0.116)|1.1033 (-0.017)|1.1003 (+0.010)|[-0.0817, -0.0159]|[-0.0108, +0.0053]|
|SF|Earlier|5771|1.1618 (+0.049)|1.1218 (-0.062)|1.1174 (-0.039)|[-0.0777, -0.0119]|[-0.0124, +0.0040]|
|1QB|Full|6318|1.1577 (+0.095)|1.1189 (+0.021)|1.1165 (-0.003)|[-0.0735, -0.0080]|[-0.0099, +0.0053]|
|1QB|Earlier|5771|1.1810 (+0.087)|1.1456 (+0.019)|1.1442 (-0.004)|[-0.0796, +0.0070]|[-0.0115, +0.0089]|
A further check refits the thresholds themselves on earlier years. Started / aligned / raw RMSE becomes 1.152 / 1.140 / 1.130 SF and 1.173 / 1.153 / 1.160 1QB. Raw changes versus started are −.022 [−.067,+.023] and −.014 [−.066,+.044]. All three approaches have similar out-of-year performance on this stricter check. The replay parameters themselves remain retrospective.

### Week 14 veteran forecasts

2016–20 has all five outcomes. 2021–24 has four, three, two and one completed seasons through 2025 respectively. The calendar check holds SF TE premium at the historical 1.25 throughout.

|League|Base|Position|n|Live|Aligned|Raw|vs live|vs aligned|
|---|---|---|---|---|---|---|---|---|
|SF|2016–20|all|2920|4.6091 (-0.011)|4.6079 (-0.164)|4.6049 (-0.140)|[-0.0242, +0.0214]|[-0.0168, +0.0116]|
|SF|2016–20|QB|317|6.2474 (+0.591)|6.1964 (-0.177)|6.1798 (-0.059)|[-0.2038, +0.0252]|[-0.0424, +0.0189]|
|SF|2016–20|RB|778|5.3858 (+0.008)|5.3770 (-0.077)|5.3688 (-0.051)|[-0.0359, +0.0022]|[-0.0404, +0.0224]|
|SF|2016–20|TE|637|4.7284 (-0.532)|4.7324 (-0.529)|4.7460 (-0.544)|[-0.0095, +0.0565]|[+0.0097, +0.0163]|
|SF|2016–20|WR|1188|3.2887 (+0.095)|3.3165 (-0.023)|3.3130 (-0.004)|[-0.0166, +0.0563]|[-0.0163, +0.0093]|
|SF|2021–24|all|2387|3.1142 (+0.003)|3.1222 (-0.140)|3.1219 (-0.116)|[-0.0037, +0.0167]|[-0.0012, +0.0020]|
|SF|2021–24|QB|282|3.6562 (+0.126)|3.7337 (-0.346)|3.7214 (-0.277)|[+0.0276, +0.1004]|[-0.0162, -0.0071]|
|SF|2021–24|RB|627|4.2153 (-0.272)|4.2031 (-0.394)|4.2094 (-0.364)|[-0.0131, +0.0029]|[-0.0019, +0.0158]|
|SF|2021–24|TE|517|2.4561 (+0.022)|2.4801 (-0.046)|2.4767 (-0.035)|[+0.0131, +0.0272]|[-0.0116, +0.0101]|
|SF|2021–24|WR|961|2.3083 (+0.137)|2.2994 (+0.036)|2.2987 (+0.049)|[-0.0248, +0.0027]|[-0.0052, +0.0062]|
|SF|2016–20 fixed|all|2920|4.5913 (+0.004)|4.5851 (-0.138)|4.5780 (-0.106)|[-0.0347, +0.0103]|[-0.0242, +0.0096]|
|SF|2021–24 fixed|all|2387|3.1152 (+0.000)|3.1203 (-0.124)|3.1204 (-0.100)|[-0.0021, +0.0101]|[-0.0020, +0.0027]|
|1QB|2016–20|all|2920|4.2391 (+0.178)|4.2440 (+0.096)|4.2561 (+0.058)|[-0.0191, +0.0536]|[-0.0016, +0.0309]|
|1QB|2016–20|QB|317|3.4317 (+0.159)|3.4289 (-0.085)|3.4498 (-0.198)|[-0.0689, +0.1210]|[-0.0056, +0.0563]|
|1QB|2016–20|RB|778|5.8990 (+0.311)|5.9099 (+0.238)|5.9322 (+0.209)|[-0.0473, +0.1484]|[-0.0080, +0.0706]|
|1QB|2016–20|TE|637|2.7561 (+0.001)|2.7660 (+0.001)|2.7839 (-0.029)|[+0.0045, +0.0572]|[+0.0032, +0.0338]|
|1QB|2016–20|WR|1188|3.7635 (+0.192)|3.7627 (+0.103)|3.7611 (+0.074)|[-0.0538, +0.0562]|[-0.0135, +0.0151]|
|1QB|2021–24|all|2387|2.9979 (+0.073)|2.9762 (+0.003)|2.9750 (-0.030)|[-0.0262, -0.0184]|[-0.0049, +0.0036]|
|1QB|2021–24|QB|282|2.0323 (+0.207)|1.9820 (+0.104)|1.9557 (+0.049)|[-0.1034, -0.0397]|[-0.0320, -0.0168]|
|1QB|2021–24|RB|627|4.6047 (-0.129)|4.5778 (-0.219)|4.5795 (-0.254)|[-0.0421, -0.0143]|[-0.0053, +0.0076]|
|1QB|2021–24|TE|517|1.4482 (+0.100)|1.4322 (+0.093)|1.4347 (+0.060)|[-0.0318, +0.0132]|[-0.0149, +0.0157]|
|1QB|2021–24|WR|961|2.4797 (+0.151)|2.4641 (+0.070)|2.4641 (+0.045)|[-0.0292, +0.0001]|[-0.0060, +0.0058]|
### Rookies, picks, pooled trades and draft return

Hold out each class from every annual fit. Refit the calibration forecasts also excluding one inner class at a time. Calibrate on the other six classes. Later classes and actual NFL draft capital are allowed in this design. Slot error includes the variance of the individual returns across 4,000 identical draft orders per class. The pool gives one weight to each of 4,055 veterans, 531 rookies and 336 picks. Veteran calibration excludes the corresponding class and outcome window. The second pool uses the five aligned forward veteran bases for first priced seasons 2017–21.

Pairs report the fraction correct (bias in predicted rookie advantage). Select common peers within one point or 25% of the mean rookie price across these three tables, using the larger tolerance. The new three-way mean changes peer membership slightly from the November comparison. Exclude realized ties, credit forecast ties half and average within rookie. 529 rookies have peers. Manager returns use 4,000 random seats per year, the same eleven opponents and the same linear picks across all three boards. Score return per pick. The second seed repeats the simulation.

|League|Test|n|Live|Aligned|Raw|vs live|vs aligned|
|---|---|---|---|---|---|---|---|
|SF|Rookies|531|5.5839 (+0.012)|5.5623 (+0.016)|5.5591 (+0.017)|[-0.1316, +0.0821]|[-0.0214, +0.0177]|
|SF|Picks|336|7.2368 (+0.088)|7.2498 (+0.051)|7.2480 (+0.060)|[-0.0682, +0.0652]|[-0.0134, +0.0129]|
|SF|Pool|4922|4.9257 (+0.243)|4.8838 (+0.065)|4.8902 (+0.091)|[-0.0871, +0.0104]|[-0.0103, +0.0244]|
|SF|Pool 2017–21|3543|4.9956 (-0.050)|5.0081 (-0.180)|5.0030 (-0.160)|[-0.0160, +0.0384]|[-0.0178, +0.0068]|
|SF|Pairs|529|0.5167 (-0.301)|0.5123 (+0.001)|0.5138 (-0.043)|[-0.0154, +0.0081]|[-0.0006, +0.0040]|
|SF|Pairs 2017–21|381|0.5182 (-0.157)|0.5117 (+0.078)|0.5136 (+0.038)|[-0.0110, +0.0021]|[-0.0026, +0.0049]|
|SF|Fixed TE|531|5.6004 (+0.011)|5.5729 (+0.014)|5.5728 (+0.014)|[-0.1348, +0.0778]|[-0.0194, +0.0193]|
|SF|First|28000|13.5343|13.9836|14.0780|[-0.2949, +1.8933]|[-0.0221, +0.2652]|
|SF|Four rounds|28000|6.2455|6.5185|6.5416|[-0.1194, +0.8321]|[-0.0238, +0.0765]|
|SF|First repeat|28000|13.4934|13.9300|14.0429|[-0.3235, +1.8994]|[-0.0154, +0.3084]|
|SF|Four repeat|28000|6.2268|6.4948|6.5219|[-0.1221, +0.8182]|[-0.0232, +0.0874]|
|1QB|Rookies|531|5.5239 (+0.016)|5.4862 (+0.019)|5.4755 (+0.020)|[-0.1964, +0.0851]|[-0.0463, +0.0210]|
|1QB|Picks|336|7.5391 (+0.080)|7.5494 (+0.060)|7.5501 (+0.057)|[-0.0360, +0.0608]|[-0.0094, +0.0118]|
|1QB|Pool|4922|4.7008 (+0.216)|4.6791 (+0.124)|4.6788 (+0.090)|[-0.0803, +0.0309]|[-0.0150, +0.0147]|
|1QB|Pool 2017–21|3543|4.6723 (+0.120)|4.6835 (+0.050)|4.6946 (+0.018)|[-0.0126, +0.0600]|[-0.0016, +0.0273]|
|1QB|Pairs|529|0.5181 (-0.232)|0.5160 (-0.064)|0.5134 (-0.003)|[-0.0154, +0.0067]|[-0.0072, +0.0015]|
|1QB|Pairs 2017–21|381|0.5245 (-0.324)|0.5268 (-0.188)|0.5255 (-0.126)|[-0.0074, +0.0102]|[-0.0051, +0.0024]|
|1QB|First|28000|13.8924|13.5337|13.6437|[-1.2025, +0.3800]|[-0.0082, +0.3399]|
|1QB|Four rounds|28000|5.7074|5.6023|5.6522|[-0.4101, +0.3311]|[-0.0339, +0.1863]|
|1QB|First repeat|28000|13.9195|13.5644|13.6735|[-1.1841, +0.3671]|[-0.0094, +0.3389]|
|1QB|Four repeat|28000|5.7160|5.6166|5.6633|[-0.4032, +0.3284]|[-0.0365, +0.1807]|
### Supplementary 95% ranges

Resample players within NFL draft rounds 1, 2–3 and 4–7, 10,000 draws. Attribute each fixed draft return and slot loss to the actual player selected. Picks in a draft are dependent. Use the whole-class columns for decisions.

|League|Test|Player vs live|Class vs live|Player vs aligned|Class vs aligned|
|---|---|---|---|---|---|
|SF|Rookies|[-0.1293, +0.0692]|[-0.1316, +0.0821]|[-0.0194, +0.0138]|[-0.0214, +0.0177]|
|SF|Picks|[-0.0727, +0.0779]|[-0.0682, +0.0652]|[-0.0122, +0.0084]|[-0.0134, +0.0129]|
|SF|Pairs|[-0.0124, +0.0066]|[-0.0154, +0.0081]|[-0.0012, +0.0042]|[-0.0006, +0.0040]|
|SF|First|[-1.7169, +2.6985]|[-0.2949, +1.8933]|[-0.5767, +0.8404]|[-0.0221, +0.2652]|
|SF|Four rounds|[-0.4380, +1.1052]|[-0.1194, +0.8321]|[-0.1546, +0.2189]|[-0.0238, +0.0765]|
|1QB|Rookies|[-0.1725, +0.0602]|[-0.1964, +0.0851]|[-0.0418, +0.0153]|[-0.0463, +0.0210]|
|1QB|Picks|[-0.0471, +0.0688]|[-0.0360, +0.0608]|[-0.0147, +0.0145]|[-0.0094, +0.0118]|
|1QB|Pairs|[-0.0129, +0.0034]|[-0.0154, +0.0067]|[-0.0056, +0.0004]|[-0.0072, +0.0015]|
|1QB|First|[-1.8085, +0.9308]|[-1.2025, +0.3800]|[-0.0157, +0.3516]|[-0.0082, +0.3399]|
|1QB|Four rounds|[-0.5144, +0.3608]|[-0.4101, +0.3311]|[-0.0272, +0.1595]|[-0.0339, +0.1863]|
Within-class rank correlation uses original percentile ranks in each class. The 1QB raw-minus-aligned change is small but the upper class endpoint is just below zero. Enumerating all 823,543 ordered class resamples confirms [−.0033313, −.0000081]. This diagnostic favors aligned for rank correlation. The actual draft returns are inconclusive.

|League|Live|Aligned|Raw|Player vs live|Class vs live|Player vs aligned|Class vs aligned|
|---|---|---|---|---|---|---|---|
|SF|.36588|.36083|.36092|[−.01409,+.00416]|[−.01238,+.00323]|[−.00307,+.00314]|[−.00222,+.00233]|
|1QB|.32630|.32453|.32279|[−.01213,+.00513]|[−.01014,+.00371]|[−.00463,+.00115]|[−.003328,−.000004]|

### Detail by class and position

|League|Group|n|Live|Aligned|Raw|
|---|---|---|---|---|---|
|SF|QB|77|6.3833 (-0.028)|6.4965 (-0.373)|6.4749 (-0.310)|
|SF|RB|143|6.6001 (-0.174)|6.5440 (-0.075)|6.5362 (-0.047)|
|SF|TE|93|4.3350 (+0.042)|4.3072 (+0.085)|4.3032 (+0.032)|
|SF|WR|218|4.9963 (+0.136)|4.9445 (+0.184)|4.9539 (+0.167)|
|SF|2015|74|5.1430 (+1.534)|4.8128 (+1.612)|4.8651 (+1.608)|
|SF|2016|74|5.1145 (-0.370)|4.9556 (-0.404)|4.9704 (-0.395)|
|SF|2017|77|7.4652 (-1.252)|7.3754 (-1.191)|7.3716 (-1.202)|
|SF|2018|78|5.6615 (+0.200)|5.8222 (+0.284)|5.7991 (+0.275)|
|SF|2019|80|4.0568 (-0.221)|4.0928 (-0.280)|4.0965 (-0.280)|
|SF|2020|76|5.6594 (+0.053)|5.8793 (+0.064)|5.8365 (+0.067)|
|SF|2021|72|5.4278 (+0.204)|5.3975 (+0.086)|5.3892 (+0.102)|
|1QB|QB|77|3.8131 (-0.031)|3.8276 (-0.090)|3.8352 (-0.132)|
|1QB|RB|143|7.6796 (-0.150)|7.6159 (-0.110)|7.5956 (-0.096)|
|1QB|TE|93|2.4995 (+0.280)|2.4808 (+0.335)|2.4671 (+0.333)|
|1QB|WR|218|5.2762 (+0.030)|5.2408 (+0.006)|5.2337 (+0.016)|
|1QB|2015|74|5.5706 (+1.337)|5.2358 (+1.367)|5.1231 (+1.375)|
|1QB|2016|74|5.4287 (-0.488)|5.3443 (-0.491)|5.3225 (-0.492)|
|1QB|2017|77|7.5666 (-1.326)|7.4771 (-1.289)|7.4555 (-1.276)|
|1QB|2018|78|4.6007 (+0.511)|4.7423 (+0.567)|4.7925 (+0.579)|
|1QB|2019|80|4.0420 (-0.316)|4.0538 (-0.335)|4.0573 (-0.346)|
|1QB|2020|76|5.8204 (+0.250)|5.9320 (+0.242)|5.9641 (+0.248)|
|1QB|2021|72|4.9785 (+0.200)|4.9891 (+0.118)|4.9859 (+0.098)|
### Sensitivity to which model chooses nearby peers

Each row uses one recipe to choose the common set of pairs. The verdict holds for all three definitions. Separately rounding simulated choices to the dashboard’s six decimal places of probability leaves the first-seed draft results unchanged to four decimal places.

|League|Peers chosen by|Pairs|Live|Aligned|Raw|vs live|vs aligned|
|---|---|---|---|---|---|---|---|
|SF|live|102121|0.5161 (-0.289)|0.5142 (-0.003)|0.5137 (-0.046)|[-0.0131, +0.0068]|[-0.0021, +0.0015]|
|SF|aligned|101195|0.5185 (-0.330)|0.5157 (-0.011)|0.5170 (-0.057)|[-0.0132, +0.0098]|[-0.0010, +0.0040]|
|SF|raw|101948|0.5184 (-0.299)|0.5150 (+0.011)|0.5162 (-0.033)|[-0.0144, +0.0090]|[-0.0010, +0.0039]|
|1QB|live|110888|0.5168 (-0.230)|0.5152 (-0.067)|0.5130 (-0.007)|[-0.0136, +0.0068]|[-0.0066, +0.0016]|
|1QB|aligned|110778|0.5191 (-0.227)|0.5168 (-0.055)|0.5141 (+0.007)|[-0.0156, +0.0065]|[-0.0073, +0.0014]|
|1QB|raw|111472|0.5216 (-0.231)|0.5188 (-0.056)|0.5161 (+0.007)|[-0.0162, +0.0066]|[-0.0075, +0.0016]|
## What happens to the low-value correction?

The higher threshold takes over some of its job. For an annual price f below two, the multiplier is 1 + b × (1 − f/2). For a one-point WR season, the current multiplier rises from .542 to .712 SF and .543 to .696 1QB under raw. Neither QB nor RB gets a current adjustment. Both TE coefficients go to zero. Each row shows b at Week 14, using completed outcomes through 2025.

|League|Table|QB|RB|WR|TE|
|---|---|---|---|---|---|
|SF|live|0.0000|0.0000|-0.9165|-0.1767|
|SF|aligned|0.0000|0.0000|-0.4822|0.0000|
|SF|raw|0.0000|0.0000|-0.5751|0.0000|
|1QB|live|0.0000|0.0000|-0.9142|-0.3651|
|1QB|aligned|0.0000|0.0000|-0.6766|0.0000|
|1QB|raw|0.0000|0.0000|-0.6086|0.0000|
To check the mechanism, switch off only the last correction for the exact same raw forecasts and rates. The table gives RMSE (bias) using the earlier refits in each fold. The 2021–24 correction on live prices clearly reduces overall error in both formats. On title prices its gains are small and unresolved for that window. It still reduces receiver overpricing, and helps older 1QB forecasts. Keep fitting it. The two procedures overlap, without proving that one caused the other.

|League|Bases|Position|Table|Off|On|95% on − off|
|---|---|---|---|---|---|---|
|SF|2016–20|all|live|4.6244 (+0.164)|4.6091 (-0.011)|[-0.0296, -0.0044]|
|SF|2016–20|TE|live|4.6989 (-0.281)|4.7284 (-0.532)|[+0.0043, +0.0580]|
|SF|2016–20|WR|live|3.3635 (+0.392)|3.2887 (+0.095)|[-0.1352, -0.0206]|
|SF|2016–20|all|aligned|4.6062 (-0.107)|4.6079 (-0.164)|[-0.0027, +0.0060]|
|SF|2016–20|TE|aligned|4.7084 (-0.418)|4.7324 (-0.529)|[+0.0027, +0.0472]|
|SF|2016–20|WR|aligned|3.3293 (+0.059)|3.3165 (-0.023)|[-0.0265, -0.0012]|
|SF|2016–20|all|raw|4.6054 (-0.069)|4.6049 (-0.140)|[-0.0066, +0.0042]|
|SF|2016–20|TE|raw|4.7211 (-0.429)|4.7460 (-0.544)|[+0.0032, +0.0483]|
|SF|2016–20|WR|raw|3.3335 (+0.109)|3.3130 (-0.004)|[-0.0412, -0.0028]|
|SF|2021–24|all|live|3.1255 (+0.101)|3.1142 (+0.003)|[-0.0165, -0.0040]|
|SF|2021–24|TE|live|2.4522 (+0.088)|2.4561 (+0.022)|[-0.0037, +0.0083]|
|SF|2021–24|WR|live|2.3482 (+0.345)|2.3083 (+0.137)|[-0.0582, -0.0122]|
|SF|2021–24|all|aligned|3.1221 (-0.110)|3.1222 (-0.140)|[-0.0018, +0.0019]|
|SF|2021–24|TE|aligned|2.4801 (-0.046)|2.4801 (-0.046)|[+0.0000, +0.0000]|
|SF|2021–24|WR|aligned|2.2992 (+0.111)|2.2994 (+0.036)|[-0.0063, +0.0071]|
|SF|2021–24|all|raw|3.1227 (-0.076)|3.1219 (-0.116)|[-0.0035, +0.0020]|
|SF|2021–24|TE|raw|2.4767 (-0.035)|2.4767 (-0.035)|[+0.0000, +0.0000]|
|SF|2021–24|WR|raw|2.3014 (+0.150)|2.2987 (+0.049)|[-0.0119, +0.0071]|
|1QB|2016–20|all|live|4.2712 (+0.350)|4.2391 (+0.178)|[-0.0496, -0.0160]|
|1QB|2016–20|TE|live|2.7623 (+0.157)|2.7561 (+0.001)|[-0.0195, +0.0037]|
|1QB|2016–20|WR|live|3.8487 (+0.523)|3.7635 (+0.192)|[-0.1377, -0.0388]|
|1QB|2016–20|all|aligned|4.2573 (+0.178)|4.2440 (+0.096)|[-0.0257, -0.0017]|
|1QB|2016–20|TE|aligned|2.7641 (+0.031)|2.7660 (+0.001)|[+0.0001, +0.0040]|
|1QB|2016–20|WR|aligned|3.8000 (+0.289)|3.7627 (+0.103)|[-0.0750, -0.0049]|
|1QB|2016–20|all|raw|4.2668 (+0.122)|4.2561 (+0.058)|[-0.0212, -0.0009]|
|1QB|2016–20|TE|raw|2.7837 (-0.024)|2.7839 (-0.029)|[+0.0000, +0.0007]|
|1QB|2016–20|WR|raw|3.7908 (+0.230)|3.7611 (+0.074)|[-0.0616, -0.0023]|
|1QB|2021–24|all|live|3.0123 (+0.171)|2.9979 (+0.073)|[-0.0222, -0.0038]|
|1QB|2021–24|TE|live|1.4605 (+0.182)|1.4482 (+0.100)|[-0.0246, -0.0013]|
|1QB|2021–24|WR|live|2.5189 (+0.349)|2.4797 (+0.151)|[-0.0568, -0.0117]|
|1QB|2021–24|all|aligned|2.9793 (+0.054)|2.9762 (+0.003)|[-0.0073, +0.0018]|
|1QB|2021–24|TE|aligned|1.4322 (+0.093)|1.4322 (+0.093)|[+0.0000, +0.0000]|
|1QB|2021–24|WR|aligned|2.4735 (+0.196)|2.4641 (+0.070)|[-0.0227, +0.0062]|
|1QB|2021–24|all|raw|2.9769 (+0.013)|2.9750 (-0.030)|[-0.0057, +0.0020]|
|1QB|2021–24|TE|raw|1.4347 (+0.060)|1.4347 (+0.060)|[+0.0000, +0.0000]|
|1QB|2021–24|WR|raw|2.4697 (+0.153)|2.4641 (+0.045)|[-0.0170, +0.0072]|
## Market steepness

**The market gives much more value to depth.** Among rostered players with KTC coverage and a five-year price under all three methods, the top dozen take about 9–10% of KTC, 22–27% of live, and 24–30% of the league-specific price. The median top-12 SF player costs 1.84 times the median player ranked 60–80 on KTC. The league-specific ratio is 4.48. In 1QB these ratios are 1.59 and 5.85. Live is closer on both ratios and on average across the full cumulative share curve. Live still converts production to title points. This compares three actual pricing rules and cannot identify what KTC voters optimize.

Use the same 304 of 313 SF and 290 of 295 1QB players. Exclude missing observations and draft picks. Use December 16 rosters and December 17 KTC, TE+ in SF and standard 1QB. Rebuild Week 14 totals before rounding, including the remaining career years for the 15 SF and 12 1QB prospect-priced players. Match page prices after their display rounding. Each column of shares is a percent of the total matched value, ranking within that measure. Gap is the mean absolute percentage-point difference from KTC’s cumulative share at every rank.

|League|Measure|1–12|13–36|37–72|73–150|151+|Top median|60–80 median|Ratio|Gap|
|---|---|---|---|---|---|---|---|---|---|---|
|SF|KTC|9.94|14.70|18.06|26.43|30.87|8614.00|4690.00|1.84|0.00|
|SF|Live|21.51|26.84|24.41|20.76|6.47|19.39|5.57|3.48|18.11|
|SF|Aligned|24.47|27.47|22.70|18.76|6.60|19.80|4.16|4.76|18.86|
|SF|Raw|23.90|27.37|23.06|19.05|6.63|19.75|4.41|4.48|18.70|
|1QB|KTC|8.95|13.77|17.63|28.20|31.45|7757.50|4869.00|1.59|0.00|
|1QB|Live|27.47|29.94|21.08|16.26|5.27|18.28|3.58|5.11|22.26|
|1QB|Aligned|29.57|29.69|19.52|15.63|5.60|17.75|3.06|5.80|22.43|
|1QB|Raw|30.25|29.95|19.10|15.17|5.53|17.13|2.93|5.85|22.66|
### Elasticity and low prices

Ordinary least squares with an intercept predicts log KTC from log five-season price. Every unrounded price in the matched sample is positive. Near zero means under 1% of the highest price on that scale. The under-0.1 column counts tiny model prices in value points. The displayed zero counts are after page rounding. Core removes players near zero on any scale, leaving 239 SF and 219 1QB.

Title models have slightly larger log slopes. This can coexist with greater top concentration. The slope equals the log correlation times the ratio of log standard deviations. Live discounts cheap WR and TE seasons more, stretching out the bottom on a log scale. The title thresholds reduce the number of tiny prices even as they make the middle ranks cheaper relative to the stars. Excluding the low end brings all three slopes within .003 of one another. KTC coverage itself omits some deep players.

|League|Measure|Slope|Log correlation|Log SD|Near zero|Under 0.1|Display zeros|Core slope|
|---|---|---|---|---|---|---|---|---|
|SF|KTC|1.0000|1.000|0.511|0|—|0|1.0000|
|SF|Live|0.2022|0.759|1.918|63|35|25|0.3577|
|SF|Aligned|0.2444|0.810|1.694|55|26|10|0.3584|
|SF|Raw|0.2394|0.803|1.713|54|27|9|0.3601|
|1QB|KTC|1.0000|1.000|0.460|0|—|0|1.0000|
|1QB|Live|0.1824|0.723|1.821|67|37|22|0.2990|
|1QB|Aligned|0.2133|0.755|1.626|68|25|13|0.3010|
|1QB|Raw|0.2201|0.767|1.600|69|25|11|0.2999|
### Common KTC ranks

The same tendency holds if all four shares are computed for the same players in each band defined by KTC rank.

|League|Measure|1–12|13–36|37–72|73–150|151+|
|---|---|---|---|---|---|---|
|SF|KTC|9.94|14.70|18.06|26.43|30.87|
|SF|Live|20.43|23.89|25.66|20.49|9.54|
|SF|Aligned|22.77|23.92|25.07|19.06|9.19|
|SF|Raw|22.31|23.91|25.19|19.31|9.28|
|1QB|KTC|8.95|13.77|17.63|28.20|31.45|
|1QB|Live|25.27|26.59|25.09|15.76|7.29|
|1QB|Aligned|26.87|26.08|24.31|15.10|7.65|
|1QB|Raw|27.43|26.17|24.23|14.73|7.45|
### Sensitivities

NFL-only drops the prospect prices from every series. Page uses displayed prices, excluding displayed zeros only from the slope for each model.

|League|Sample|Measure|n|Top share|Ratio|Gap|Positive n|Slope|
|---|---|---|---|---|---|---|---|---|
|SF|NFL-only|KTC|289|10.24|1.84|0.00|289|1.0000|
|SF|NFL-only|Live|289|21.94|3.62|18.16|289|0.2041|
|SF|NFL-only|Aligned|289|25.03|4.87|19.06|289|0.2536|
|SF|NFL-only|Raw|289|24.43|4.56|18.87|289|0.2476|
|SF|page|KTC|304|9.94|1.84|0.00|304|1.0000|
|SF|page|Live|304|21.50|3.46|18.12|279|0.2642|
|SF|page|Aligned|304|24.48|4.71|18.86|294|0.2756|
|SF|page|Raw|304|23.88|4.49|18.68|295|0.2735|
|1QB|NFL-only|KTC|278|9.18|1.59|0.00|278|1.0000|
|1QB|NFL-only|Live|278|27.77|5.11|22.37|278|0.1817|
|1QB|NFL-only|Aligned|278|29.96|5.80|22.62|278|0.2125|
|1QB|NFL-only|Raw|278|30.65|5.85|22.87|278|0.2194|
|1QB|page|KTC|290|8.95|1.59|0.00|290|1.0000|
|1QB|page|Live|290|27.46|5.07|22.29|268|0.2283|
|1QB|page|Aligned|290|29.59|5.73|22.48|277|0.2375|
|1QB|page|Raw|290|30.26|5.90|22.69|279|0.2396|
## Proposed Week 14 snapshot

The earlier review mistakenly summed the undiscounted annual slot values. The page and MaxPF already discounted them. These are the post-NFL-draft simulation prices for each 2027 spot over five seasons, multiplied once by 1/1.08^h for h = 0 through 4. All 60 values agree with MaxPF’s tank calculation and all twelve KTC tier averages per format match the page.

|Pick|SF live|SF aligned|SF raw|1QB live|1QB aligned|1QB raw|
|---|---:|---:|---:|---:|---:|---:|
|1.01|17.30|15.70|16.07|17.49|16.15|15.97|
|1.06|7.31|6.57|6.70|5.87|5.52|5.45|
|1.12|5.36|4.95|4.99|3.56|3.42|3.39|
|2.06|3.85|3.67|3.68|2.49|2.43|2.41|

|Largest absolute roster move vs live|SF|1QB|
|---|---|---|
|QB|Cam Ward 8.7 → 6.6|Josh Allen 10.4 → 8.9|
|RB|Jahmyr Gibbs 22.7 → 24.2|Jahmyr Gibbs 25.7 → 26.9|
|WR|Luther Burden III 7.6 → 5.4|Luther Burden III 7.6 → 5.4|
|TE|Kenyon Sadiq 6.1 → 5.0|Harold Fannin Jr. 8.4 → 7.0|

Jeremiah Smith leads the 2027 moves, 19.76 → 18.24 SF and 19.67 → 17.81 1QB. The engine’s separate KTC comparison fits a curve on 367 veterans. Its mean absolute gap moves 528.03 → 527.92 SF and 603.26 → 593.35 1QB. Those residuals after fitting a curve measure disagreement about individual prices, a different question from concentration.

The proposal covers veteran forecasts, annual rookie prices, historical pick fallback and the year-six and year-seven shares for recent rookies. Historical fallback uses the historical replay scoring. The simulator uses these prices for the manager’s board and the tank comparisons. Leave consensus order and the separately fitted MaxPF veteran simulation alone. The December 16 simulation stays dated to that run. No rerun of its season odds. The December 17 lock and January 6 scoring are unchanged.
