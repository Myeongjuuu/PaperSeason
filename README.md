# Paper Season

**English** | [한국어](README.ko.md)

[Open Paper Season](https://openprojectarchive.github.io/PaperSeason/) · [Explore workshops](https://openprojectarchive.github.io/PaperSeason/workshops.html)

Discover research conferences, save the editions you care about, and follow the submission process from the call for papers to presentation and publication.

## Getting started

1. **Save venues** — open **Add conference** in **Saved venue plans**, search or filter by field, and select an edition, or use the star in a venue’s details.
2. **Follow the preparation order** — see submission, decision and camera-ready dates alongside the full submission journey. No paper upload or registration is needed.
3. **Compare upcoming dates** — use the schedule board, calendar, and 7-, 30- or 90-day timeline.
4. **Check the official instructions** — every dated stage links to its source. Export individual events to your calendar when needed.

## Features

- Search and filter by research field, venue type, saved venues and event status.
- All conference dates are available on the main board, with upcoming dates first and past dates included by default.
- A compact saved-venue workspace with a searchable edition picker; detailed preparation journeys expand on demand.
- Preparation plans and edition-specific submission journeys.
- Reviews, responses, meta-reviews, ARR commitment, decisions, final papers and presentation material deadlines.
- Separate conference and workshop pages.
- Korean and English interfaces.
- Published dates, times and timezones shown first; the Korean interface also shows KST.
- Calendar grouping by the original timezone, KST or UTC. Unpublished times and timezones remain explicitly unverified.
- Regular official-source checks, deadline-change history and collection-health indicators.

## Frequently asked questions

**Where can I find saved conferences?**

Open **Saved venue plans**, or enable **Saved only** on the schedule board.

**Do I need to register a paper?**

No. Saving a venue is enough to see its preparation order. There is no paper upload or paper-record form.

**Are schedules updated automatically?**

A GitHub Actions workflow checks official schedules, linked calls for papers, author instructions and ARR cycles every six hours. New editions are added only after their official identity is verified. Source disagreements, missing stages and collection failures remain visible. The collector cannot automatically complete every stage for every venue.

**How are times displayed?**

The published local date, clock time and timezone come first. For example, an AoE deadline stays in AoE; Korean also shows the corresponding KST date and time, including any date rollover. Exact timestamps are shown only when the published clock and timezone can be verified. A published clock without a timezone is shown with “timezone not announced”; a date without a clock stays date-only.

**Where are personal preferences stored?**

Saved venues stay in the current device and browser. Conference and workshop selections are shown separately. Preferences are not synchronized between devices.

**How are research fields assigned?**

AAAI and IJCAI belong to **Artificial Intelligence**. NeurIPS, ICML and ICLR belong to machine learning. A venue is not classified as specializing in generative AI merely because it accepts generative AI papers.

**What if a workshop changes its name next year?**

Check its parent conference and edition. Similar names do not make different editions the same event.

[Collector and maintenance guide](docs/maintenance.md)

## Research fields

| Field | Included venues |
| --- | --- |
| Artificial Intelligence | AAAI, IJCAI |
| Biomedical Engineering | EMBC, BHI |
| Biomedical Imaging | ISBI, MICCAI |
| Brain-Computer Interface | BCI Meeting, Winter BCI |
| Neuroscience | SfN, OHBM |
| Computational Neuroscience | COSYNE, CNS*, CCN |
| AI for Science | Explicitly scoped workshops and special tracks at established AI conferences |

Biomedical venues are classified by their own disciplines. AI for Science currently appears on the workshop page, rather than as a standalone conference category. We do not add venues merely to populate a category. BHI currently lists its verified 2026 edition; an unverified 2027 edition is not created.
