# Forward choice before later scoring

[Design](PLAN4.md) committed at 5e34bc4. At the 2011–14 bases each format has 235 RB checkpoints. There are 79,126 SF and 82,304 1QB directed pairs. Only 2013 and 2014 can include next picks in these folds. Annual earnings stop in 2015. Fitted parameters roll by base under the frozen algorithm. No holdout results consulted.

All 512 active fits increased mean squared error averaged across formats. The registered fallback selects A for diagnosis only. Both family minima use the linear log-pick basis, constant horizon, two-class half-life, penalty 200 and 25% of the fitted update. A raises pooled MSE by 17.64 dollars squared and changes decisions by −$0.017 SF and +$0.104 1QB. B raises it by 31.00 and changes decisions by −$0.052 and +$0.036.

Since the safety restriction binds everywhere, also freeze each family's highest mean early dollar setting as a non-voting stress check. These are grid indices 190 and 313, with respective early gains of $0.501 and $0.438 per decision and MSE increases of 129.43 and 157.88. No change to the selection or adoption rule. Order in the interval arrays is live, A, B, A stress, B stress. All quotes and labels stay in private scratch. See [grid](grid4.csv) and [freeze](frozen4.json).
