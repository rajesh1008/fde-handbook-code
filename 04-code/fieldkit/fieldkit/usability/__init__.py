"""fieldkit.usability (Definitive Edition, backfill B1, Chapter 13): usability testing and accessibility of the
delivered end-user surface (not the review surface of Chapter 18).

Modules: sus (System Usability Scale scoring), stats (adjusted Wald intervals, geometric-mean task times, the
problem-discovery model and its optimism), plan (a lint for a usability test plan), study (a labeled synthetic
two-round study of an in-suite claims card), surface (an accessibility check of the end-user card that splits
findings between what the host platform renders and what the team ships).

Everything measured with this package is labeled synthetic (case UX-1321, seed 21): a stand-in insurer
(Wrenfield Mutual), stand-in adjusters, tasks, problems, times and questionnaire answers chosen to make the
methods visible. Nothing here is Caldwell, Greystone, Pennant or Harbourline data and nothing is an engagement event."""
from . import sus, stats, plan, study, surface  # noqa: F401
