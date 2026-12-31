# Weekly publication news

The authorized Weekly Research and Publication Watch checks Lin Zhou's arXiv and IEEE records on Mondays at approximately 09:54 Asia/Shanghai. It updates verified publication records, this site's News event ledger, and the live GitHub Pages site. The Monday GitHub Actions job is a deterministic rebuild of those records; running that build is not itself a new publication search.

## Verify sources

Use Lin Zhou's ORCID `0000-0002-5173-320X`, SUSTech affiliation, title, coauthors, and existing records to resolve author identity. Search both newly published papers and status changes to existing papers. Do not rely only on indexed web search or DBLP.

- Check the official arXiv author API, sorted by both submission and last-update date, plus abstract pages and version histories. The author query `au:"Zhou_Lin"` also returns unrelated same-name authors; identity must be verified.
- Check IEEE Xplore and IEEE publisher-deposited Crossref records. Query Crossref by exact ORCID and use an overlapping update-date window; also search titles and author/coauthor combinations because not every record contains an ORCID. Crossref can be read with ordinary Python `urllib.request` if a web-search open cannot retrieve its API.
- Deduplicate by DOI, arXiv ID, title, authors, and version lineage. Similar titles are insufficient to merge papers. The continuous-sequence TIT paper and the sole-author low-complexity sequence-matching preprint are different papers.
- Use actual arXiv submission/revision dates and publisher publication dates. Crossref `created`, `deposited`, and `indexed` timestamps, license-start defaults, conference dates, and provisional pages are not evidence of an exact first-online date.
- If a publisher record is verified but its online date is unavailable, use `publication-verified` and the date of the first verified website announcement. Keep that date fixed on later checks. Do not infer Early Access, a final volume/issue, pagination, or corresponding authorship when the source does not specify it.

## Update records and News

Keep the eight-page navigation, including Publications (by year) and Publications (by topics). List arXiv manuscripts on Preprints and the other public manuscripts on Working Papers. Number each list separately from 1, oldest first, by the first submission or first upload date. A revision keeps its original place. The former AI-Aided Papers page remains retired. Only the owner's verified work belongs in the website; related-literature alerts do not authorize publishing other researchers' papers or private research details.

### Rolling two-year window

News and Preprints show only updates from the preceding two calendar years, using the current date in `Asia/Shanghai`. The cutoff is inclusive and advances automatically on each scheduled rebuild; for example, on November 22, 2026 it is November 22, 2024. A February 29 cutoff is clamped to February 28 when the earlier year is not a leap year.

- News uses each announcement's event date, including explicitly labeled publication-verification dates. Remove expired events from the active `publication-news.json` ledger during maintenance. The renderer also excludes expired events from the visible feed and its disclosure list, so an old event cannot reappear after a rebuild.
- Preprints uses the latest genuine arXiv submission/revision date. Working Papers retains all current working manuscripts regardless of age. Linking an old paper to the website or uploading a PDF copy of an existing arXiv paper does not reset its age.
- Remove expired rows from the public Preprints listing and renumber the remaining papers. Retain source metadata and PDF files; Git history preserves earlier listing versions. A genuinely new arXiv revision can make an older paper eligible again.
- Keep source-date precision. For a month-only or year-only News date straddling the cutoff, include it only if its earliest possible date falls within the window; do not invent an exact displayed date.
- Apply the cutoff even when no new publications are found. A retention-only rebuild must not advance `lastChecked`, which records an actual source check.

Update the canonical citation in `publications.html`, `preprints.html` or `working-papers.html` and any associated JSON metadata. Preserve stable publication IDs and historical submission/upload dates. Keep a published paper's arXiv link where a counterpart is verified. Add magazine articles with `data-type="magazine"`; do not add them to the journal count.

`publications.html` is Publications (by year): separate books, magazines, journal articles and conference papers, newest first within each type, across all topics. `publications-by-topics.html` is Publications (by topics), generated from the same canonical citations. Edit publication records in `publications.html` and regenerate both views; do not maintain independent citation copies. Both views retain identical stable IDs, B/M/J/C numbers, statuses and links. Point Research topic links to the topics page. Include both pages when committing regenerated HTML.

Display publication titles as plain text in the bibliography, homepage selected citations, and publication-map details. Place IEEE/publisher, DOI, arXiv, and PDF links after the citation; retain the existing link targets. Publisher links use `class="publication-publisher"` so the maps and News validation can read them without relying on linked titles. Keep the linked publication-number navigation and interactive map controls. Keep linked titles in News, Preprints and Working Papers.

The homepage Selected Publications and both bibliography Selected filters share an automatically refreshed selection of up to ten IEEE Transactions on Information Theory papers. Use the current publication year in `Asia/Shanghai` and the four preceding years (2022–2026 as of December 31, 2026). Lin Zhou must be the first author or have an explicit corresponding-author marker supported by the existing record; never infer corresponding authorship from author position. Use the same topic assignments as the complete publication map. Prioritize topics with the fewest papers already selected, breaking ties by newest eligible publication year and then descending stable journal number. This covers every topic with an eligible paper before adding a second paper to any topic, and balances the remaining places across available topics. Display the final set newest first. Never relax the venue, author-role, or year rules to populate a topic without eligible papers. Show fewer papers when fewer qualify instead of filling the selection with older or otherwise ineligible entries. Retain accepted papers with their explicit accepted status and recorded acceptance-announcement year. Refresh the `data-selected` flags from these criteria during each rebuild, keeping the complete bibliography and citation contents intact. The homepage topic links report the actual selected counts. This selection window is independent of the rolling two-year News and Preprints window.

Record announcements in `publication-news.json`:

- `schemaVersion`: `1`.
- `lastChecked`: the actual date of a completed source check, `YYYY-MM-DD`. Advance it even when a completed check finds no new paper. Do not advance it for a build alone or an incomplete/failed check.
- `events`: stable unique event `id`, canonical `recordId`, `kind`, `date`, `title`, `url`, and nonempty primary `sources`; include `venue` for publications.
- Kinds: `arxiv-submission`, `arxiv-revision`, `publication-online`, `publication-issue`, `publication-verified`, or `accepted`.
- Source dates may be `YYYY-MM-DD`, `YYYY-MM`, or `YYYY` and must retain that precision. A `publication-verified` event requires a full check date, may include `publicationYear`, and is visibly labeled as verification rather than publication date.
- Replace a `publication-verified` event with `publication-online` when its exact source date is later confirmed; do not announce the same online publication twice.
- An individually verified arXiv submission or revision may specify its own exact `checkedDate` when a comprehensive source check is incomplete. Keep `lastChecked` unchanged; the event date must not exceed its individual check date, and the check date must not be in the future.
- Keep only events within the rolling two-year window in the active News ledger. Deduplicate arXiv submission events against the citation records. Accepted/forthcoming status must stay distinct from online publication.

For an acceptance explicitly reported by an author before a publisher record is available, use `kind: accepted`, `dateType: announcement`, and an `authorConfirmation` object with the author's `author` name, full report `date`, and `statement`. The event date must equal that report date; it is displayed as an announcement date, not an inferred acceptance or online-publication date. Link the paper's verified bibliographic source in `sources`. Until journal publication is verified, mark the citation with `data-status="accepted"` (or an existing to-appear label). The confirming author and venue must match the citation. This narrowly permits an author-confirmed acceptance without an IEEE publisher URL; actual publication events still require publisher/DOI evidence. Retain the historical acceptance event when a later verified journal publication is added. Keep `lastChecked` unchanged for an isolated author-reported status update. Preserve the arXiv metadata and dates when moving a paper into Publications, and mark its publication-map entry as forthcoming until publication.

If source access is partial, retain the last completed check date and report the limitation in the task result. Individual unavailable exact dates do not prevent a completed check when publisher-deposited evidence establishes the underlying record; preserve the uncertainty explicitly.

## Rebuild, publish, and verify

Read current `main` before editing. Run:

```sh
python3 -m unittest -v test_publication_news.py
python3 maintain_public_site.py
python3 update_page_presentation.py
```

Check that News contains eligible events in chronological order, all public News and Preprints rows meet the rolling two-year rule, both publication maps agree with the citations, and the selected TIT list and navigation remain consistent. Re-running the presentation script should produce no further changes. Commit the source records, ledger, and generated HTML through authorized GitHub access. Use an expected-head check to avoid overwriting concurrent updates.

Verify the maintenance and GitHub Pages workflows and the live homepage before reporting publication as complete. If a write, build, or deployment fails, report the failure and retain the prepared changes for recovery. Do not substitute a successful build for a successful source check or a successful deployment.
