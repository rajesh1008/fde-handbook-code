# Chapter 18 lab: Kestrel Review Desk (labeled synthetic, case KR-1810, seed 18)

Chapter 18 (Human-Centered Review: Oversight, Workload, Accessibility and Trust) is new in the Definitive
Edition and has no C053 original, so its lab lives here rather than under an original chapter number.

- `de_review.py` prints the whole lab report (`output/de_review.txt`).
- `make_outputs.sh` regenerates the report and runs the full fieldkit suite (`output/tests.txt`).
- The module is `fieldkit.review`; its tests are `fieldkit/tests/test_de_ch18.py`.
- Figures: `03-figures/de18/make_de_figures.py`.

Every count, rate, time, reviewer and screen in this lab is a stand-in invented for the book. The review-design
counts (Section 18.4), the proficiency-check counts (18.8) and the weekly adoption figures (18.9) are designed;
the queue simulation, catch trials and decision log are generated from seed 18. None of it is a measurement of
a real desk or a reproduction of a published study.
