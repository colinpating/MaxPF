"""Shared names for current and historical KTC quotes."""
import re

norm = lambda s: re.sub(r'\b(jr|sr|ii|iii|iv|v)\b', '', re.sub(r"[^a-z ]", '', str(s).lower())).strip()
# the same player under different names: KTC, nflverse (the projections) and Sleeper (the rosters)
ALIAS = {'chigoziem okonkwo': 'chig okonkwo', 'kenneth gainwell': 'kenny gainwell', 'joshua palmer': 'josh palmer',
         'gabriel davis': 'gabe davis', 'matt hibner': 'matthew hibner', 'zonovan knight': 'bam knight'}
canon = lambda s: ALIAS.get(norm(s), norm(s))
