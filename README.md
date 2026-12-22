# arXiv manuscripts

Each JSON file stores one verified public arXiv record. Recent arXiv manuscripts appear under [Preprints](preprints.html) in order of first submission, oldest first. For a verified published counterpart, the generator instead appends an arXiv link to its Publications citation.

Required fields: `id` (matching the filename), `arxivId`, `title`, `authors`, `year`, `url`, and `pdfUrl`. Optional fields include ISO `submitted` and `updated` dates, `journalRef`, and retained verification evidence. Use the canonical arXiv abstract and PDF URLs. A record such as `2609.24675` has filename `arxiv-2609-24675.json` and ID `arxiv-2609-24675`.

Use `publicationStatus: published` and `publishedPublicationIds: ["the-publication-id"]` for a confirmed published counterpart, or `publicationStatus: preprint` while no counterpart is confirmed. Record supporting source URLs in `publicationStatusEvidence`. The existing `publicationIds` field is historical relationship metadata and is not used to decide publication status; a partial conference version may be related without establishing that an expanded manuscript is published.

Other public manuscripts appear under [Working Papers](working-papers.html) in order of first upload, oldest first. Both lists are numbered independently. Use [preprint-pdfs](preprint-pdfs/) for public PDF files and see [NEWS_MAINTENANCE.md](NEWS_MAINTENANCE.md) for the site update procedure.
