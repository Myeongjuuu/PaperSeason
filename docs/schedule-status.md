# Publication status and collection audit

Maintainer reference. Checked 2026-12-11. This report is deliberately separate from the user README and public site interface.

## Why the old healthy-source fraction was misleading

The former ratio counted every non-synced collector result as a problem, including unannounced dates and explanatory prose. The old coverage count also assumed every venue used the full shared stage registry. Neither number measured user-facing schedule completeness.

## Findings and corrections

| Case | Finding | Handling |
| --- | --- | --- |
| ICCV 2027 | Dates page currently lists meeting, demo and workshop dates; no main-paper section | Submission schedule pending; do not substitute demo/workshop deadlines |
| NeurIPS 2027 | Main Dates URL is not live; FutureMeetings has only a region | Upcoming-edition schedule pending |
| UAI 2027 | Association site currently points to UAI 2026 | Upcoming-edition schedule pending |
| COLM / CoRL 2027 | Stable homepage currently identifies 2026 | Upcoming-edition schedule pending; no previous-edition dates copied |
| EMNLP 2027 | Organiser joint call names the edition and marks dates TBA; ARR has not listed it | Use that organiser announcement; do not parse other venues’ workshop dates as EMNLP dates |
| EMBC 2028 | Welcome page publishes 24–28 July 2028, but no submission timetable | Read the meeting range; submission schedule pending |
| AISTATS 2027 | Camera-ready explicitly says To be announced; conference range uses two full dates | Recognise TBA as publication status and parse the range |
| CVPR 2027 | Supplementary-material explanation was mistaken for a date field | Ignore prose without a date; retain published deadlines |
| ICML 2026 | Parenthetical UTC representation was mistaken for another deadline | Use the primary AoE deadline without inventing a conflict |
| IJCAI 2027 | Author-response prose and a two-location meeting description cannot be single deadlines | Ignore prose; keep existing official meeting information and the source for the compound notice |
| OHBM 2027 | Old abstract PDF (1) is 404; current official content page links revised guidelines (2) and instructions | Discover current abstract PDFs, verify December 14 2026 23:59 EST, and preserve February 2027 decision month without an invented day |
| NAACL / ACL / EACL 2027 | Venue pages and ARR give different dates for a review-cycle stage | Keep dated evidence and show a neutral expandable comparison; ARR-cycle dates follow ARR |
| MICCAI 2027 | Official rebuttal range currently prints 2026 inside a 2027 timetable | Do not correct the year by inference; link directly to the official notice |
| COSYNE 2027 | Official banner says abstract submissions are closed, while the review outcome is published only as December 2026 | Mark submissions closed, preserve the published month, and do not call the deadline unannounced |
| CNS* / IROS 2027 | Meeting information is available; submission dates are not yet in the checked notices | Show known meeting dates and pending submission status |

## Reader-facing model

`data/conferences.json` carries a `schedule` view derived from edition-specific records. A published author journey includes actual published phases, plus explicit TBA entries. A venue without submission dates gets a short venue-appropriate pending journey. Abstract-only venues do not inherit full-paper, ARR, ORCID or OpenReview requirements.

Committee-only review and meta-review deadlines are tagged separately and hidden from author preparation by default. A failed fetch or unsupported date representation is `official_reference`, never silently asserted to be unannounced. Ended editions do not accumulate perpetual pending phases. Raw page errors and parser diagnostics remain in `data/sync-status.json` for maintainers.

## UI and release checks

Public pages show official dates, official links and a last-updated time. They do not show extractor health ratios, page counts, missing-registry counts or discovery probe failures. README.md and README.ko.md are parallel user guides. `build_site.py` gives every asset a content-based query version so a fresh page does not reuse scripts or styles from an earlier release.
