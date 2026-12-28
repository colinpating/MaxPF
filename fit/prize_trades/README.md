# Prize test

Dynasty Desk ranks trades by your projected discounted lineup gain. Trades that meet both adjusted KTC limits and improve each lineup by at least $1 come first. A starter gap explains where a gain comes from. It adds no extra dollars.

**Prize test** is an experimental second opinion on the Trade Finder's single swaps and the two-player packages that passed the lineup and price screens. Historical checks did not establish a reliable improvement over the lineup ranking. A different result in one replay can come from a single playoff game.

Each comparison uses the same simulated seasons with and without the trade. Both teams change. The estimate includes weekly highs, playoff finishes, the effect of those results on later draft positions and an estimate of remaining career and draft value. It counts next year in full and discounts later seasons by 8% per year. Selling next December is a separate scenario.

We model five seasons of team scores. Forecasts for later drafts represent the expected strength of the class at each slot. Real players, injuries, roster moves and future picks can turn out very differently. The reported standard error measures only the noise from simulating a limited number of seasons. A difference of a few dollars is a close call.

The regular Desk export requires Python with NumPy, Node and a C++17 compiler. OpenMP is optional. Check divisions and roster rules on rollover. [draft_scale.py](draft_scale.py) rebuilds the draft multipliers in every refresh and `tools/copy_redux.py` hands them to the Desk resale data. The paired test checks the finish engine, traded rights and the continuation adjustment against the existing season simulator.
