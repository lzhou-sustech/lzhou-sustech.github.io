#!/usr/bin/env python3
"""Maintain the bibliography, paper lists, homepage and News.

Run after maintain_public_site.py. The canonical year/type bibliography and its
derived topics view share stable publication numbers. Preprints and working papers are numbered within each topic by
first submission and first upload, respectively, except for the curated lists in
Shannon Theory, Statistical Inference and Covert Communication. Only News and arXiv
preprints use the rolling two-year display window.
"""
from __future__ import annotations

import re
import json
from datetime import date, datetime
from hashlib import sha256
from html import escape, unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from maintain_public_site import normalize_navigation

ROOT = Path(__file__).resolve().parent
VERSION = 'publication-views-20261229-1'
GROUP_BEGIN = '<!-- PUBLICATION-GROUPS:START -->'
GROUP_END = '<!-- PUBLICATION-GROUPS:END -->'
CATEGORIES = (
    ('book', 'B', 'Books and monographs'),
    ('magazine', 'M', 'Magazines'),
    ('journal', 'J', 'Journal articles'),
    ('conference', 'C', 'Conference papers'),
)
MAGAZINE_IDS = frozenset({
    'journal-lawn-survey-2026',
    'survey-fanets-2026',
    'survey-dd-isac-2024',
})
NUMBER_STYLE = '''  <style id="paper-list-presentation">
    ol.publication-list, ol.arxiv-list {padding-left:0;list-style:none;}
    li.publication, li.arxiv-paper {position:relative;list-style:none;padding-left:3.8em;}
    .paper-number {position:absolute;left:0;top:0;font-weight:700;font-variant-numeric:tabular-nums;white-space:nowrap;}
    .publication-group > h2 {margin-top:25px;}
    .publication-group[hidden], li.publication[hidden] {display:none!important;}
    .publication-views {display:flex;gap:8px;flex-wrap:wrap;margin:0 0 15px;}
    .publication-views a {padding:5px 12px;border:1px solid #c9cdd2;border-radius:3px;font-size:.94rem;}
    .publication-views a[aria-current="page"] {font-weight:700;background:#f1f5fc;border-color:#416caa;}
    @media(max-width:430px) {li.publication, li.arxiv-paper {padding-left:3.5em;}}
    @media print {.publication-group[hidden] {display:block!important;} li.publication[hidden] {display:list-item!important;}}
  </style>
'''


class StartTag(HTMLParser):
    def __init__(self, tag: str) -> None:
        super().__init__(convert_charrefs=True)
        self.attrs: dict[str, str | None] = {}
        self.feed(tag)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.attrs = dict(attrs)


def attrs(tag: str) -> dict[str, str | None]:
    return StartTag(tag).attrs


def remove_attrs(attributes: str, names: str) -> str:
    return re.sub(
        rf'''\s+(?:{names})(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+))?(?=\s|$)''',
        '', attributes, flags=re.I,
    )


def items(source: str, item_class: str) -> list[tuple[str, str, dict[str, str | None]]]:
    found = []
    for match in re.finditer(r'<li\b(?P<attrs>[^>]*)>(?P<body>.*?)</li>', source, re.S):
        values = attrs('<li' + match['attrs'] + '>')
        if item_class not in (values.get('class') or '').split():
            continue
        if '<li' in match['body'] or re.search(r'<(?:ol|ul)\b', match['body']):
            raise ValueError('Nested paper content requires review')
        body = re.sub(r'^\s*<span class="paper-number"[^>]*>.*?</span>', '', match['body'], count=1, flags=re.S)
        found.append((remove_attrs(match['attrs'], 'value|hidden|data-paper-number'), body, values))
    return found


def labelled_item(attributes: str, body: str, number: int, prefix: str, label: str) -> str:
    identifier = f'{prefix}{number}'
    return (f'<li{attributes} value="{number}" data-paper-number="{identifier}">'
            f'<span class="paper-number" aria-label="{escape(label)} {number}">'
            f'[{identifier}]</span>{body}</li>')


def remove_total_summary(source: str, section: str) -> str:
    """Remove the old page-level count sentence without touching paper labels."""
    pattern = rf'\s*<p\b[^>]*\bid="{section}-total"[^>]*>.*?</p>'
    return re.sub(pattern, '', source, flags=re.S)


def presentation(source: str, *, publication: bool) -> str:
    source = re.sub(r'\s*<style id="paper-list-presentation">.*?</style>', '', source, flags=re.S)
    # A new script URL avoids reuse of the old cached filter/renumbering code.
    source = re.sub(r'\s*<script\b[^>]*\bsrc="(?:script|paper-filters)\.js(?:\?[^"<>]*)?"[^>]*>\s*</script>', '', source, flags=re.S)
    addition = NUMBER_STYLE
    if not publication:
        addition = addition.replace('  </style>', """    .latest-paper {white-space:nowrap;}
    .arxiv-paper:target {background:#f1f5fc;outline:4px solid #f1f5fc;scroll-margin-top:1em;}
    @media print {.latest-paper {display:none;} .arxiv-paper {break-inside:avoid;}}
  </style>""")
    if publication:
        addition += f'  <script src="paper-filters.js?v={VERSION}" defer></script>\n'
    if source.count('</head>') != 1:
        raise ValueError('Expected one document head')
    return source.replace('</head>', addition + '</head>', 1)


def publication_category(values: dict[str, str | None], body: str) -> str:
    """Classify magazine, survey, and review pieces separately from journals."""
    category = values.get('data-type')
    if category not in {c for c, _, _ in CATEGORIES}:
        raise ValueError('Unknown publication type requires review')
    if category not in ('journal', 'magazine'):
        return str(category)
    # Explicit decisions for existing papers; titles and venues classify new ones.
    title_match = re.search(r'<span class="publication-title">(.*?)</span>', body, re.S)
    venue_match = re.search(r'<cite>(.*?)</cite>', body, re.S)
    title = re.sub(r'<[^>]*>', '', title_match[1]) if title_match else ''
    venue = re.sub(r'<[^>]*>', '', venue_match[1]) if venue_match else ''
    if (values.get('id') in MAGAZINE_IDS or
            re.search(r'\b(survey|review|tutorial)\b', title, re.I) or
            re.search(r'\bmagazine\b|\bIEEE Wireless Communications\b', venue, re.I)):
        return 'magazine'
    return str(category)


def unlinked_publication_title(body: str) -> str:
    """Remove only title anchors after verifying their trailing links remain."""
    title = re.search(r'<span class="publication-title">(.*?)</span>', body, re.S)
    if not title:
        raise ValueError('Publication citation has no title')
    trailing_urls = {
        attrs(tag).get('href')
        for tag in re.findall(r'<a\b[^>]*>', body[title.end():])
    }
    for tag in re.findall(r'<a\b[^>]*>', title[1]):
        url = attrs(tag).get('href')
        if url and url not in trailing_urls:
            raise ValueError('Publication title needs a separate trailing link: ' + url)
    content = re.sub(r'</?a\b[^>]*>', '', title[1])
    return body[:title.start(1)] + content + body[title.end(1):]


def publications(source: str, *, view: str = 'year') -> str:
    """Render the same canonical citations by publication type or by topic."""
    if view not in ('year', 'topics'):
        raise ValueError('Unknown publications view: ' + view)
    original_papers = items(source, 'publication')
    if not original_papers:
        raise ValueError('Publication list is missing; refusing to remove it')
    papers = []
    for attributes, body, values in original_papers:
        body = unlinked_publication_title(body)
        category = publication_category(values, body)
        attributes = re.sub(r'\bdata-type="[^"]+"', f'data-type="{category}"', attributes)
        papers.append((attributes, body, {**values, 'data-type': category}))
    known = {name for name, _, _ in CATEGORIES}
    identifiers = [values.get('id') for _, _, values in papers]
    if not all(identifiers) or len(set(identifiers)) != len(identifiers):
        raise ValueError('Every publication must have one unique existing ID')
    counts = {category: sum(v.get('data-type') == category for _, _, v in papers) for category in known}
    # Keep the bibliography identifiers independent of topic and list position.
    details = {p['id']: p for p in publication_details(source)}
    group_labels = ([(key, name) for key, _, name in CATEGORIES] if view == 'year'
                    else list(PAPER_TOPICS))
    buckets = {key: [] for key, _ in group_labels}
    for type_order, (category, prefix, label) in enumerate(CATEGORIES):
        subset = [(a,b,v) for a,b,v in papers if v['data-type'] == category]
        used = set()
        pending = []
        for a, body, v in subset:
            code = v.get('data-paper-number') or ''
            number = int(code[1:]) if re.fullmatch(prefix + r'\d+', code) else None
            if number in used:
                raise ValueError('Duplicate publication identifier: ' + code)
            if number is not None:
                used.add(number)
            pending.append((a, body, v, number))
        next_number = max(used, default=0) + len(pending) - len(used)
        for a, body, v, number in pending:
            if number is None:
                number = next_number
                next_number -= 1
            paper = details[v['id']]
            topic_key, topic_name = PAPER_TOPICS[paper['theme']]
            key = category if view == 'year' else topic_key
            a = remove_attrs(a, 'data-topic') + f' data-topic="{escape(topic_name, quote=True)}"'
            entry = labelled_item(a, body, number, prefix, label)
            buckets[key].append(((-paper['year'], type_order, -number), entry))
    groups = []
    for key, name in group_labels:
        if not buckets[key]:
            continue
        entries = [row[1] for row in sorted(buckets[key], key=lambda row: row[0])]
        heading_id = key + '-publications-title' if view == 'year' else key
        ordering = f' reversed start="{len(entries)}"' if view == 'year' else ''
        groups.append(
            f'<div class="publication-group" data-category="{key}" aria-labelledby="{heading_id}">\n'
            f'<h2 id="{heading_id}">{name}</h2>\n'
            f'<ol class="publication-list"{ordering} role="list" aria-label="{name}">\n'
            + '\n'.join(entries) + '\n</ol>\n</div>')
    source = re.sub(r'(<p class="results-count"[^>]*>).*?</p>',
                    lambda m: m[1] + str(len(papers)) + ' publications</p>', source)
    links = ' · '.join(
        f'<a href="#{key + "-publications-title" if view == "year" else key}">{name} ({len(buckets[key])})</a>'
        for key, name in group_labels if buckets[key])
    jump_id = 'publication-types' if view == 'year' else 'publication-topics'
    jump_label = 'Jump to publication type' if view == 'year' else 'Jump to topic'
    replacement = GROUP_BEGIN + f'\n<nav id="{jump_id}" aria-label="{jump_label}">{links}</nav>' + '\n<div id="publication-list">\n' + '\n'.join(groups) + '\n</div>\n' + GROUP_END
    if GROUP_BEGIN in source or GROUP_END in source:
        if source.count(GROUP_BEGIN) != 1 or source.count(GROUP_END) != 1:
            raise ValueError('Incomplete publication group markers')
        pattern = re.escape(GROUP_BEGIN) + r'.*?' + re.escape(GROUP_END)
    else:
        pattern = r'<ol\b[^>]*\bid="publication-list"[^>]*>.*?</ol>'
    source, count = re.subn(pattern, lambda _: replacement, source, flags=re.S)
    if count != 1:
        raise ValueError('Expected one complete publication-list container')
    # Publication type remains an independent filter across topics.
    # Insert the magazine button when refreshing an older publication layout.
    if 'data-filter="magazine"' not in source:
        pattern = r'(<button\b[^>]*data-filter="journal"[^>]*>.*?</button>)'
        source, count = re.subn(
            pattern,
            lambda match: match[1] + '\n            <button type="button" data-filter="magazine">Magazines</button>',
            source, count=1, flags=re.S,
        )
        if count != 1:
            raise ValueError('Expected a journal filter to add Magazines')
    button = re.compile(r'<button\b(?P<attrs>[^>]*\bdata-filter="(?P<filter>[^"]+)"[^>]*)>(?P<body>.*?)</button>', re.S)
    labels = {'selected': 'Selected', 'all': 'All', 'journal': 'Journals', 'magazine': 'Magazines', 'conference': 'Conferences', 'book': 'Books'}
    counts['all'] = len(papers)
    counts['selected'] = sum(v.get('data-selected') == 'true' for _, _, v in papers)
    def update_button(match: re.Match[str]) -> str:
        name = match['filter']
        if name not in labels:
            raise ValueError('Unknown publication filter')
        attributes = remove_attrs(match['attrs'], 'aria-pressed')
        return f'<button{attributes} aria-pressed="{str(name == "all").lower()}">{labels[name]} <span>({counts[name]})</span></button>'
    source = button.sub(update_button, source)
    # Keep filter tabs in the same category order as the displayed sections.
    filter_group = re.compile(
        r'(?P<open><div class="filter-group"[^>]*>)(?P<body>.*?)(?P<close></div>)', re.S)
    def order_filter_buttons(match: re.Match[str]) -> str:
        seen = list(button.finditer(match['body']))
        desired = ('selected', 'all', 'book', 'magazine', 'journal', 'conference')
        by_name = {item['filter']: item[0] for item in seen}
        if len(seen) != len(desired) or set(by_name) != set(desired):
            raise ValueError('Expected one button per publication filter')
        return (match['open'] + '\n            ' +
                '\n            '.join(by_name[name] for name in desired) +
                '\n          ' + match['close'])
    source, group_count = filter_group.subn(order_filter_buttons, source, count=1)
    if group_count != 1:
        raise ValueError('Expected exactly one publication filter group')
    source = re.sub(r'\s*<script id="publication-topic-links">.*?</script>', '', source, flags=re.S)
    if view == 'year':
        topics = json.dumps([key for key, _ in PAPER_TOPICS])
        legacy = ('  <script id="publication-topic-links">\n'
                  '    (() => {\n'
                  f'      const topics = new Set({topics});\n'
                  '      const redirect = () => {\n'
                  '        if (topics.has(window.location.hash.slice(1))) {\n'
                  "          window.location.replace('publications-by-topics.html' + window.location.hash);\n"
                  '        }\n'
                  '      };\n'
                  '      redirect();\n'
                  "      window.addEventListener('hashchange', redirect);\n"
                  '    })();\n'
                  '  </script>\n')
        source = source.replace('</head>', legacy + '</head>', 1)
    filename = 'publications.html' if view == 'year' else 'publications-by-topics.html'
    return normalize_navigation(
        presentation(remove_total_summary(source, 'publications'), publication=True), filename)


def publication_today() -> date:
    """Use the site's owner's calendar date, including on UTC build runners."""
    return datetime.now(ZoneInfo('Asia/Shanghai')).date()


def recent_cutoff(as_of: date | None = None) -> date:
    """Two calendar years ago, inclusive; Feb 29 anniversaries clamp to Feb 28."""
    as_of = as_of or publication_today()
    try:
        return as_of.replace(year=as_of.year - 2)
    except ValueError:
        return as_of.replace(year=as_of.year - 2, day=28)


def is_recent(value: str, *, as_of: date | None = None) -> bool:
    """Retain a source period only if its earliest possible date is in range.

    Missing month/day components are used only to compare the source period
    with the cutoff; the source's displayed date and precision never change.
    """
    as_of = as_of or publication_today()
    year, month, day = news_date(value)
    earliest = date(year, month or 1, day or 1)
    return recent_cutoff(as_of) <= earliest <= as_of


def paper_dates(body: str, values: dict[str, str | None]) -> list[str]:
    """Read genuine source dates without promoting website bookkeeping dates."""
    dated = re.findall(r'<span\b[^>]*class="arxiv-dates"[^>]*>(.*?)</span>', body, re.S)
    if len(dated) != 1:
        raise ValueError('Preprint needs one labeled source-date block: ' + str(values.get('id')))
    working = 'preprint-working' in (values.get('class') or '').split()
    source_dates = []
    for segment in unescape(dated[0]).split('·'):
        label = plain_text(segment).lstrip(' (').lower()
        if 'linked here' in label:
            continue
        if not working and any(word in label for word in ('website', 'pdf', 'uploaded')):
            continue
        accepted_labels = r'(?:arxiv\s+)?(?:submitted|first submitted|updated|last updated|revised|last revised|revision)\b'
        if working:
            accepted_labels = (r'(?:first uploaded|uploaded|pdf uploaded|first pdf uploaded|'
                               r'manuscript revision|manuscript revised|revised manuscript|'
                               r'submitted|first submitted|updated|last updated|revised|last revised|revision)\b')
        if not re.match(accepted_labels, label):
            continue
        for value in re.findall(r'<time\b[^>]*datetime="([^"]+)"', segment):
            news_date(value)
            if len(value) != 10:
                raise ValueError('Preprint source date must be exact: ' + str(values.get('id')))
            source_dates.append(value)
    if not source_dates:
        raise ValueError('Preprint has no genuine submission or revision date: ' + str(values.get('id')))
    return source_dates


def preprint_latest_date(body: str, values: dict[str, str | None]) -> str:
    return max(paper_dates(body, values))


PAPER_TOPICS = (
    ('shannon-theory', 'Shannon Theory'),
    ('statistical-inference', 'Statistical Inference'),
    ('statistical-learning', 'Statistical Learning'),
    ('rdp', 'Rate–Distortion–Perception Theory'),
    ('covert-communication', 'Covert Communication'),
    ('wireless-communications', 'Wireless Communications'),
)

WORKING_INFERENCE_SUBTOPICS = (
    ('sequence-matching', 'Sequence Matching'),
    ('outlier-hypothesis-testing', 'Outlier Hypothesis Testing'),
)


def topic_heading(key, name):
    return f'<h2 id="{key}">{name}</h2>'


def is_learning(title):
    return bool(re.search(r'\b(?:twenty|20)[ -]questions?\b|\badaptive querying\b|\bnoisy search\b|\bstatistical learning\b', title))


def paper_topic(body):
    title = re.search(r'<span class="publication-title">(.*?)</span>', body, re.S)
    text = plain_text(title[1] if title else body).casefold()
    if 'covert' in text:
        return 'covert-communication'
    if 'perception' in text or re.search(r'\brdp\b', text):
        return 'rdp'
    if is_learning(text):
        return 'statistical-learning'
    if any(term in text for term in ('matching', 'outlier', 'hypothesis testing', 'classification')):
        return 'statistical-inference'
    if 'wireless networks' in text or 'mobility information capacity in the sky' in text:
        return 'wireless-communications'
    return 'shannon-theory'


def preprints(source: str, *, as_of: date | None = None, working: bool = False) -> str:
    as_of = as_of or publication_today()
    # Remove legacy disclosure wrappers before retaining only recent papers.
    disclosure = re.compile(
        r'<details\b(?P<attrs>[^>]*)>(?P<body>.*?)</details>', re.S)

    def unwrap_older(match: re.Match[str]) -> str:
        values = attrs('<details' + match['attrs'] + '>')
        if 'older-arxiv' not in (values.get('class') or '').split():
            return match[0]
        if re.search(r'<details\b', match['body']):
            raise ValueError('Nested preprint disclosure requires review')
        body, count = re.subn(r'^\s*<summary\b[^>]*>.*?</summary>\s*', '',
                              match['body'], count=1, flags=re.S)
        if count != 1:
            raise ValueError('Expected one older-preprints disclosure label')
        return body

    source = disclosure.sub(unwrap_older, source)
    source = re.sub(r'\s*<p class="preprint-retention-empty">.*?</p>', '', source, flags=re.S)
    block_pattern = re.compile(
        r'<(?P<tag>ol|ul)\b(?P<attrs>[^>]*\bclass="arxiv-list"[^>]*)>'
        r'(?P<body>.*?)</(?P=tag)>', re.S)
    # Remove only headings generated by the previous build.
    for key, name in PAPER_TOPICS:
        source = source.replace(topic_heading(key, name) + '\n', '')
    if working:
        for key, name in WORKING_INFERENCE_SUBTOPICS:
            source = source.replace(f'<h3 id="{key}">{name}</h3>\n', '')
    # Migrate the previous combined heading and its nested bookmark.
    source = source.replace('<h2 id="statistical-inference"><span id="statistical-learning">Statistical Inference and Learning</span></h2>\n', '')
    blocks = list(block_pattern.finditer(source))
    if not blocks:
        raise ValueError('Preprint list is missing; refusing to remove it')
    # Merge only adjacent lists. Unexpected content between lists is not deleted.
    for left, right in zip(blocks, blocks[1:]):
        if source[left.end():right.start()].strip():
            raise ValueError('Unexpected content between preprint lists requires review')
    papers = []
    for block in blocks:
        block_papers = items(block['body'], 'arxiv-paper')
        if (re.search(r'<(?:ol|ul)\b', block['body']) or
                len(re.findall(r'<li\b', block['body'])) != len(block_papers)):
            raise ValueError('Unexpected preprint-list structure requires review')
        papers.extend(block_papers)
    if len(papers) != len(items(source, 'arxiv-paper')):
        raise ValueError('Could not account for every arXiv paper')
    identifiers = [values.get('id') for _, _, values in papers]
    if not all(identifiers) or len(set(identifiers)) != len(identifiers):
        raise ValueError('Every preprint must have one unique existing ID')
    # Use revisions only for arXiv retention. A revision never moves a paper
    # past a newer submission. Stable sorting preserves same-day upload order.
    dated = []
    for attributes, body, values in papers:
        if ('preprint-working' in (values.get('class') or '').split()) != working:
            raise ValueError('Paper on the wrong page: ' + str(values['id']))
        dates = paper_dates(body, values)
        if working or is_recent(max(dates), as_of=as_of):
            dated.append((min(dates), attributes, body, values['id']))
    # Restore upload order across topics, including ties on the same day.
    numbers = {v['id']: int(v.get('data-upload-order') or v.get('data-paper-number') or len(papers) + 1)
               for _, _, v in papers}
    dated.sort(key=lambda paper: numbers[paper[3]])
    dated.sort(key=lambda paper: paper[0])
    label = 'Working paper' if working else 'Preprint'
    section = 'working-papers' if working else 'preprints'
    attributes = remove_attrs(blocks[0]['attrs'], 'start|reversed|role')
    opening = f'<ol{attributes} role="list">'
    replacement = opening + '\n</ol>'
    if working:
        intro = 'Numbering starts at 1 within each topic.'
    else:
        intro = ('This page lists arXiv preprints submitted or revised in the past two years. '
                 'Within each topic, numbering starts at 1 and follows the first submission date, oldest first. '
                 'See also <a href="working-papers.html">Working Papers</a>.')
    groups = {key: [] for key, _ in PAPER_TOPICS}
    if working:
        groups.update({key: [] for key, _ in WORKING_INFERENCE_SUBTOPICS})
    # Keep chronological metadata and the latest link independent of display order.
    display = list(enumerate(dated, start=1))
    if working:
        ranked = (
            # Shannon Theory
            'working-gaussian-wyner-ziv-2026',
            'working-discrete-causal-wyner-ziv-second-order-2026',
            'working-gaussian-gray-wyner-third-order-2026',
            'working-gaussian-md-third-order-2026',
            'working-gaussian-wyner-ziv-third-order-2026',
            'working-discrete-causal-wyner-ziv-third-order-2026',
            'working-discrete-heegard-berger-2026',
            'working-gaussian-heegard-berger-2026',
            # Statistical Inference
            'working-sequence-matching-temporal-within-database-dependence-2026',
            'working-sequential-outlier-testing-bandit-feedback-2026',
            'working-sequence-matching-exponential-family-2026',
            'working-continuous-sequence-matching-memory-2026',
            'working-discrete-sequence-matching-combined-2026',
            'working-sequential-sequence-matching-controlled-sampling-2026',
            'working-continuous-sequence-matching-fixed-length-2026',
            'working-continuous-outlier-hypothesis-testing-exact-ld-2026',
            'working-discrete-sequence-matching-memory-2026',
            'working-continuous-sequence-matching-exact-ld-2026',
            # Statistical Learning
            'working-optimal-adaptive-20-questions-estimation-2026',
            'working-privacy-resolution-adaptive-noisy-twenty-questions-2026',
            'working-adaptive-twenty-questions-multiple-targets-2026',
            # Covert Communication
            'working-covert-mimo-gaussian-mac-second-order-2026',
        )
        ranks = {key: i for i, key in enumerate(ranked)}
        # Stable sorting leaves other topics chronological. New inference
        # papers follow the ranked entries.
        def display_rank(item):
            key = item[1][3]
            return ranks.get(key, len(ranked))
        display.sort(key=display_rank)
    for order, (_, a, body, _) in display:
        key = paper_topic(body)
        if working and key == 'statistical-inference':
            title = re.search(r'<span class="publication-title">(.*?)</span>', body, re.S)
            text = plain_text(title[1] if title else body).casefold()
            if 'outlier' in text:
                key = 'outlier-hypothesis-testing'
            elif 'matching' in text:
                key = 'sequence-matching'
        group = groups[key]
        a = remove_attrs(a, 'data-upload-order') + f' data-upload-order="{order}"'
        group.append(labelled_item(a, body, len(group) + 1, '', label))
    links, sections = [], []
    for key, name in PAPER_TOPICS:
        subtopics = (WORKING_INFERENCE_SUBTOPICS
                     if working and key == 'statistical-inference' else ())
        if not groups[key] and not any(groups[child] for child, _ in subtopics):
            continue
        links.append(f'<a href="#{key}">{name}</a>')
        section_parts = [topic_heading(key, name)]
        if groups[key]:
            section_parts.append(f'<ol{attributes} role="list">\n'
                                 + '\n'.join(groups[key]) + '\n</ol>')
        for child, child_name in subtopics:
            if groups[child]:
                section_parts.append(f'<h3 id="{child}">{child_name}</h3>\n'
                                     + f'<ol{attributes} role="list">\n'
                                     + '\n'.join(groups[child]) + '\n</ol>')
        sections.append('\n'.join(section_parts))
    if sections:
        replacement = '\n'.join(sections)
    if dated:
        latest = escape(str(dated[-1][3]), quote=True)
        intro += f' <a class="latest-paper" href="#{latest}">Jump to latest ↓</a>'
        intro += '<br>' + ' · '.join(links)
    else:
        empty = ('No working papers are currently listed.' if working else
                 'No preprints have been submitted or revised in the past two years.')
        replacement += f'<p class="preprint-retention-empty">{empty}</p>'
    source = source[:blocks[0].start()] + replacement + source[blocks[-1].end():]
    source, intro_count = re.subn(
        r'<p class="publication-intro">.*?</p>',
        lambda _: f'<p class="publication-intro">{intro}</p>', source, count=1, flags=re.S)
    if intro_count != 1:
        raise ValueError(f'Expected one {section} introduction')
    return presentation(remove_total_summary(source, section), publication=False)


def expand_homepage(source: str) -> str:
    pattern = re.compile(r'<details\b(?P<attrs>[^>]*\bclass="background-details"[^>]*)>(?P<body>.*?)</details>', re.S)
    def expand(match: re.Match[str]) -> str:
        if '<details' in match['body']:
            raise ValueError('Nested homepage disclosure requires review')
        body, count = re.subn(r'\s*<summary\b[^>]*>.*?</summary>', '', match['body'], count=1, flags=re.S)
        if count != 1:
            raise ValueError('Expected one homepage disclosure label')
        return '<div class="background-details">' + body + '</div>'
    result = pattern.sub(expand, source)
    # Only the biography must be permanently expanded. News archive disclosures
    # are intentional and must be preserved across subsequent site refreshes.
    if re.search(r'<details\b[^>]*\bclass="background-details"', result):
        raise ValueError('A collapsed biography section remains on the homepage')
    return result



# Publication features use the existing bibliography and preprints.
# The complete Publications Map, selected TIT citation list, and News feed
# are rebuilt from source citations during website updates.
ATLAS_START = '<!-- PUBLICATION-ATLAS:START -->'
ATLAS_END = '<!-- PUBLICATION-ATLAS:END -->'
HOME_ATLAS_START = '<!-- HOMEPAGE-ATLAS:START -->'
HOME_ATLAS_END = '<!-- HOMEPAGE-ATLAS:END -->'
HOME_NEWS_START = '<!-- HOMEPAGE-NEWS:START -->'
HOME_NEWS_END = '<!-- HOMEPAGE-NEWS:END -->'
ATLAS_CSS = 'publication-atlas.css?v=research-map-20261013-1'

# Complete-bibliography map, separate from the 10-paper TIT citation list.
HOME_FULL_MAP_START = '<!-- HOMEPAGE-PUBLICATIONS-MAP:START -->'
HOME_FULL_MAP_END = '<!-- HOMEPAGE-PUBLICATIONS-MAP:END -->'
PAGE_FULL_MAP_START = '<!-- PAGE-PUBLICATIONS-MAP:START -->'
PAGE_FULL_MAP_END = '<!-- PAGE-PUBLICATIONS-MAP:END -->'
FULL_MAP_SCRIPT = 'publications-map.js?v=mobile-20261229-1'
FULL_MAP_CSS = 'publications-map.css?v=mobile-20261229-1'

def plain_text(fragment: str) -> str:
    """Extract the visible citation text without introducing new metadata."""
    fragment = re.sub(r'<sup\b[^>]*>.*?</sup>', '', fragment, flags=re.S)
    return ' '.join(unescape(re.sub(r'<[^>]+>', '', fragment)).split())


def publication_details(source: str) -> list[dict]:
    result = []
    for _, body, values in items(source, 'publication'):
        title_markup = re.search(
            r'<span class="publication-title">(.*?)</span>', body, flags=re.S)
        title_anchor = re.search(
            r'<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>', title_markup[1], flags=re.S
        ) if title_markup else None
        venue_markup = re.search(r'<cite>(.*?)</cite>', body, flags=re.S)
        year_match = re.search(r'\b(20\d{2})\.', body)
        if not (title_markup and venue_markup and year_match and values.get('id')):
            raise ValueError('Incomplete publication citation: ' + str(values.get('id')))
        pub_id = str(values['id'])
        title = plain_text(title_anchor[2] if title_anchor else title_markup[1]).strip('“”')
        if not title_anchor:
            title = title.removesuffix('.')
        trailing_links = (
            attrs(tag) for tag in re.findall(r'<a\b[^>]*>', body[title_markup.end():])
        )
        publisher_url = next((
            link.get('href') for link in trailing_links
            if 'publication-publisher' in (link.get('class') or '').split()
            and link.get('href')
        ), '')
        # Read older citations too; new listings use the separate publisher link.
        if not publisher_url and title_anchor:
            publisher_url = unescape(title_anchor[1])
        authors_markup = body.split('<span class="publication-title">', 1)[0]
        authors = plain_text(authors_markup).strip().rstrip('.')
        arxiv = re.search(
            r'<a\b[^>]*class="publication-arxiv"[^>]*href="([^"]+)"',
            body, flags=re.S)
        # Some older records place class after href; retain the exact source URL.
        if not arxiv:
            arxiv = re.search(
                r'<a\b[^>]*href="([^"]+)"[^>]*class="publication-arxiv"',
                body, flags=re.S)
        topic = full_map_theme({'title': title})
        result.append({
            'id': pub_id,
            'number': str(values.get('data-paper-number') or ''),
            'title': title,
            'authors': authors,
            'venue': plain_text(venue_markup[1]),
            'year': int(year_match[1]),
            'publisherUrl': publisher_url,
            'forthcoming': (values.get('data-status') in ('accepted', 'forthcoming') or
                           bool(re.search(r'\(to appear\)', body, flags=re.I))),
            'arxivUrl': unescape(arxiv[1]) if arxiv else '',
            'theme': topic,
            'selected': values.get('data-selected') == 'true',
            'type': values.get('data-type'),
        })
    if not result or len({p['id'] for p in result}) != len(result):
        raise ValueError('Publication identities are missing or duplicated')
    return result


def selected_tit_papers(publication_source: str, *, as_of: date | None = None):
    """Select up to ten recent eligible TIT papers with balanced topic coverage.

    Use the current year and four preceding years. Accepted papers retain
    their explicit status and recorded acceptance-announcement year.
    A missing corresponding-author marker is not assumed to be present.
    """
    as_of = as_of or publication_today()
    candidates = []
    identifiers = set()
    for _, body, values in items(publication_source, 'publication'):
        if (values.get('data-type') != 'journal' or
                not re.search(r'<cite>\s*IEEE Transactions on Information Theory\s*</cite>',
                              body, re.S)):
            continue
        year_match = re.search(r'\b(20\d{2})\.', body)
        if not year_match:
            raise ValueError('TIT citation needs its recorded year: ' + str(values.get('id')))
        year = int(year_match[1])
        if not as_of.year - 4 <= year <= as_of.year:
            continue
        author_markup = body.split('<span class="publication-title">', 1)[0]
        first_author = bool(re.search(
            r'<p>\s*<strong>Lin Zhou</strong>', author_markup))
        corresponding = bool(re.search(
            r'<strong>Lin Zhou</strong>\s*<sup\b[^>]*class="corresponding-marker"',
            author_markup))
        if not (first_author or corresponding):
            continue
        paper_id = values.get('id')
        number = values.get('data-paper-number')
        if not paper_id or not number or not re.fullmatch(r'J\d+', number):
            raise ValueError('Selected paper needs a stable journal identifier')
        if paper_id in identifiers:
            raise ValueError('Duplicate selected paper: ' + paper_id)
        identifiers.add(paper_id)
        candidates.append((year, int(number[1:]), paper_id, number, body))
    # Use exactly the same topic assignments as the complete publication map.
    topic_by_id = {paper['id']: paper['theme']
                   for paper in publication_details(publication_source)}
    topic_counts = dict.fromkeys(range(len(PAPER_TOPICS)), 0)
    chosen = []
    while candidates and len(chosen) < 10:
        # Cover every available topic before selecting a second paper from one.
        # Then favor the least represented topic, using recency to break ties.
        paper = min(candidates, key=lambda row: (
            topic_counts[topic_by_id[row[2]]], -row[0], -row[1]))
        chosen.append(paper)
        topic_counts[topic_by_id[paper[2]]] += 1
        candidates.remove(paper)
    # Keep the displayed bibliography newest first after choosing the set.
    chosen.sort(key=lambda paper: (paper[0], paper[1]), reverse=True)
    return [(paper_id, number, body)
            for _, _, paper_id, number, body in chosen]


def refresh_selected_tit(publication_source: str, *, as_of: date | None = None) -> str:
    """Keep both bibliography Selected filters aligned with the homepage."""
    selected = {paper_id for paper_id, _, _ in
                selected_tit_papers(publication_source, as_of=as_of)}

    def update(match: re.Match[str]) -> str:
        values = attrs(match[0])
        if 'publication' not in (values.get('class') or '').split():
            return match[0]
        value = str(values.get('id') in selected).lower()
        if values.get('data-selected') == value:
            return match[0]
        if 'data-selected' in values:
            return re.sub(r'''\bdata-selected=(?:"[^"]*"|'[^']*')''',
                          f'data-selected="{value}"', match[0])
        return '<li' + match['attrs'] + f' data-selected="{value}">'

    return re.sub(r'<li\b(?P<attrs>[^>]*)>', update, publication_source)


def selected_tit_markup(publication_source: str, *, as_of: date | None = None) -> str:
    """Reuse eligible citation HTML and stable journal identifiers."""
    as_of = as_of or publication_today()
    selected = selected_tit_papers(publication_source, as_of=as_of)
    topic_by_id = {paper['id']: paper['theme']
                   for paper in publication_details(publication_source)}
    counts = dict.fromkeys(range(len(PAPER_TOPICS)), 0)
    for paper_id, _, _ in selected:
        counts[topic_by_id[paper_id]] += 1
    topic_links = ' · '.join(
        f'<a href="publications-by-topics.html#{key}">{name} ({counts[index]})</a>'
        for index, (key, name) in enumerate(PAPER_TOPICS) if counts[index])
    coverage = (f'<p class="home-feature-intro selected-topic-coverage">'
                f'Topics represented: {topic_links}.</p>' if topic_links else '')
    entries = []
    for paper_id, number, body in selected:

        body = unlinked_publication_title(body)
        href = 'publications.html#' + escape(paper_id, quote=True)
        entries.append(
            '<li class="selected-tit-item">'
            f'<a class="selected-tit-number" href="{href}">[{escape(number)}]</a>'
            f'<div class="selected-tit-citation">{body}</div></li>'
        )
    return (
        '<div id="selected-publications" class="home-feature selected-tit-section" '
        'aria-labelledby="selected-publications-title">'
        '<div class="home-feature-heading"><h2 id="selected-publications-title">'
        'Selected Publications</h2><a class="home-feature-link" '
        'href="publications.html">All publications →</a></div>'
        '<p class="home-feature-intro">Selected papers in <em>IEEE Transactions on '
        'Information Theory</em> from the past five publication years '
        f'({as_of.year - 4}–{as_of.year}), for which I am first author or corresponding '
        'author. An asterisk marks corresponding authorship.</p>'
        + coverage + '<ol class="selected-tit-list" role="list">'
        + '\n'.join(entries) +
        '</ol></div>'
    )


def news_date(value: str) -> tuple[int, int, int]:
    """Validate a source date without filling unknown months or days."""
    if not isinstance(value, str) or not re.fullmatch(
            r'\d{4}(?:-\d{2}(?:-\d{2})?)?', value):
        raise ValueError('Invalid News date: ' + repr(value))
    pattern = {4: '%Y', 7: '%Y-%m', 10: '%Y-%m-%d'}[len(value)]
    datetime.strptime(value, pattern)
    parts = [int(part) for part in value.split('-')]
    return tuple(parts + [0] * (3 - len(parts)))


def news_url(value: str) -> str:
    """Accept an explicit public HTTPS source, never executable markup."""
    if not isinstance(value, str):
        raise ValueError('News URLs must be strings')
    parsed = urlsplit(value)
    if (parsed.scheme != 'https' or not parsed.hostname or parsed.username
            or parsed.password or any(c.isspace() for c in value)):
        raise ValueError('News needs a public HTTPS URL: ' + repr(value))
    return value


def arxiv_identity(url: str) -> str:
    parsed = urlsplit(news_url(url))
    match = re.fullmatch(r'/(?:abs|pdf)/(\d{4}\.\d{4,5})(?:v\d+)?(?:\.pdf)?/?',
                         parsed.path)
    if parsed.hostname not in ('arxiv.org', 'export.arxiv.org') or not match:
        raise ValueError('News needs an official arXiv paper URL: ' + url)
    return match[1]


def news_events(publication_source: str, preprint_source: str,
                ledger: dict | None, *, as_of: date | None = None) -> tuple[list[dict], str | None]:
    """Combine source-backed events with existing citation dates.

    The ledger records a publication check; rendering this page does not perform
    one. Year-only legacy citations sort after more precise dates in that year,
    while their visible dates retain their original precision.
    """
    as_of = as_of or publication_today()
    papers = publication_details(publication_source)
    publications_by_id = {paper['id']: paper for paper in papers}
    arxiv_by_record = {}
    for paper in papers:
        if paper['arxivUrl']:
            identity = arxiv_identity(paper['arxivUrl'])
            arxiv_by_record[paper['id']] = identity
            arxiv_by_record['arxiv-' + identity.replace('.', '-')] = identity
    submissions = {}
    for _, body, values in items(preprint_source, 'arxiv-paper'):
        if 'preprint-working' in (values.get('class') or '').split():
            continue
        title_markup = re.search(
            r'<span class="publication-title">(.*?)</span>', body, re.S)
        submitted = re.search(
            r'<time\b[^>]*datetime="(\d{4}-\d{2}-\d{2})"', body)
        arxiv_links = [attrs(anchor)['href'] for anchor in re.findall(
            r'<a\b[^>]*>', body) if 'publication-arxiv' in
            (attrs(anchor).get('class') or '').split()]
        # A submitted manuscript can be listed before its public abstract exists.
        if (values.get('data-arxiv-status') == 'pending' and not arxiv_links
                and title_markup and submitted and values.get('id')):
            paper_dates(body, values)
            continue
        if not (title_markup and submitted and len(arxiv_links) == 1 and values.get('id')):
            raise ValueError('Missing arXiv citation field: ' + str(values.get('id')))
        url = str(arxiv_links[0])
        identity = arxiv_identity(url)
        news_date(submitted[1])
        if identity in submissions:
            raise ValueError('Duplicate arXiv citation: ' + identity)
        arxiv_by_record[str(values['id'])] = identity
        arxiv_by_record['arxiv-' + identity.replace('.', '-')] = identity
        submissions[identity] = {
            'id': 'arxiv-submission-' + identity,
            'recordId': str(values['id']), 'kind': 'arxiv-submission',
            'date': submitted[1], 'title': plain_text(title_markup[1]).strip('“”.'),
            'url': url,
        }

    events = []
    checked = None
    ledger_submissions = set()
    covered_publications = set()
    if ledger is not None:
        if (not isinstance(ledger, dict) or type(ledger.get('schemaVersion')) is not int
                or ledger['schemaVersion'] != 1):
            raise ValueError('Unsupported publication-news.json schemaVersion')
        checked = ledger.get('lastChecked')
        news_date(checked)
        if len(checked) != 10 or not isinstance(ledger.get('events'), list):
            raise ValueError('News ledger needs an exact lastChecked date and events list')
        identifiers, event_keys = set(), set()
        kinds = {'arxiv-submission', 'arxiv-revision', 'publication-online',
                 'publication-issue', 'publication-verified', 'accepted'}
        for event in ledger['events']:
            if not isinstance(event, dict):
                raise ValueError('News events must be objects')
            for field in ('id', 'recordId', 'kind', 'date', 'title', 'url'):
                if not isinstance(event.get(field), str) or not event[field].strip():
                    raise ValueError('Missing News event field: ' + field)
            identifier, kind, record = event['id'], event['kind'], event['recordId']
            if identifier in identifiers or not re.fullmatch(r'[A-Za-z0-9._:-]+', identifier):
                raise ValueError('Invalid or duplicate News event ID: ' + identifier)
            identifiers.add(identifier)
            if kind not in kinds:
                raise ValueError('Unknown News event kind: ' + kind)
            # A dated author report verifies one acceptance, not a full source check.
            author_confirmation = event.get('authorConfirmation')
            event_checked = checked
            # An individually verified arXiv event does not establish a complete author search.
            if 'checkedDate' in event:
                event_checked = event['checkedDate']
                if (not kind.startswith('arxiv-') or author_confirmation is not None or
                        not isinstance(event_checked, str) or len(event_checked) != 10):
                    raise ValueError('Invalid individual arXiv check date: ' + identifier)
                news_date(event_checked)
                if date.fromisoformat(event_checked) > as_of:
                    raise ValueError('Individual arXiv check cannot be future-dated: ' + identifier)
            if author_confirmation is not None:
                if (kind != 'accepted' or not isinstance(author_confirmation, dict) or
                        any(not isinstance(author_confirmation.get(field), str) or
                            not author_confirmation[field].strip()
                            for field in ('author', 'date', 'statement'))):
                    raise ValueError('Invalid author-confirmed acceptance: ' + identifier)
                event_checked = author_confirmation['date']
                news_date(event_checked)
                if (len(event_checked) != 10 or event.get('dateType') != 'announcement' or
                        event['date'] != event_checked):
                    raise ValueError('Author-confirmed acceptance needs its announcement date: ' + identifier)
                if date.fromisoformat(event_checked) > as_of:
                    raise ValueError('Author-confirmed acceptance cannot be future-dated: ' + identifier)
            if news_date(event['date']) > news_date(event_checked):
                raise ValueError('News event is later than its source check: ' + identifier)
            news_url(event['url'])
            sources = event.get('sources')
            if not isinstance(sources, list) or not sources:
                raise ValueError('News event needs primary sources: ' + identifier)
            for source in sources:
                news_url(source)
            if event.get('venue') is not None and not isinstance(event['venue'], str):
                raise ValueError('News event venue must be text: ' + identifier)
            # Expired ledger entries can outlive their public Preprints row.
            # Validate their basic data, then skip record-identity checks.
            if not is_recent(event['date'], as_of=as_of):
                continue
            if kind.startswith('arxiv-'):
                identity = arxiv_identity(event['url'])
                if arxiv_by_record.get(record) != identity:
                    raise ValueError('News arXiv event does not match its paper: ' + identifier)
                if not any(arxiv_identity(source) == identity for source in sources
                           if urlsplit(source).hostname in ('arxiv.org', 'export.arxiv.org')):
                    raise ValueError('News arXiv event needs its own arXiv source: ' + identifier)
                key = (identity, kind, event['date'] if kind == 'arxiv-revision' else '')
                if kind == 'arxiv-submission':
                    if identity in submissions and event['date'] != submissions[identity]['date']:
                        raise ValueError('News and Preprints submission dates disagree: ' + identifier)
                    ledger_submissions.add(identity)
            else:
                if record not in publications_by_id:
                    raise ValueError('Unknown News publication record: ' + record)
                paper = publications_by_id[record]
                if kind != 'accepted' and paper['forthcoming']:
                    raise ValueError('A forthcoming citation cannot be announced as published: ' + record)
                if author_confirmation is not None:
                    author = author_confirmation['author'].strip()
                    if (event.get('venue') != paper['venue'] or
                            not re.search(r'\b' + re.escape(author) + r'\b', paper['authors'])):
                        raise ValueError('Author confirmation does not match its citation: ' + record)
                    if paper['arxivUrl'] and not any(
                            arxiv_identity(source) == arxiv_identity(paper['arxivUrl'])
                            for source in sources
                            if urlsplit(source).hostname in ('arxiv.org', 'export.arxiv.org')):
                        raise ValueError('Author confirmation needs its manuscript source: ' + record)
                if kind == 'publication-verified':
                    if len(event['date']) != 10:
                        raise ValueError('Publication verification needs an exact check date: ' + identifier)
                    known_url = paper['publisherUrl'].rstrip('/')
                    if event['url'].rstrip('/') != known_url:
                        raise ValueError('Verified publication must link to its publisher citation: ' + identifier)
                    if 'publicationYear' in event and (
                            type(event['publicationYear']) is not int or
                            not 1000 <= event['publicationYear'] <= 9999):
                        raise ValueError('Invalid publication year: ' + identifier)
                if 'IEEE' in paper['venue'] and author_confirmation is None:
                    hosts = [urlsplit(source).hostname or '' for source in sources]
                    if not any(host == 'ieee.org' or host.endswith('.ieee.org') or
                               host in ('api.crossref.org', 'doi.org') for host in hosts):
                        raise ValueError('IEEE News needs a publisher or DOI source: ' + identifier)
                # Once an exact online date is known, replace the verification
                # event instead of announcing the same publication twice.
                key = (record, 'publication-online' if kind == 'publication-verified' else kind, '')
                covered_publications.add(record)
            if key in event_keys:
                raise ValueError('Duplicate News event for a paper: ' + identifier)
            event_keys.add(key)
            events.append(dict(event))

    events.extend(event for identity, event in submissions.items()
                  if identity not in ledger_submissions)
    # Retain familiar historical summaries until their verified event dates are
    # recorded. The publication year is not presented as an online/acceptance date.
    journals = [p for p in papers if p['type'] == 'journal']
    journals.sort(key=lambda p: int(p['number'][1:] or 0), reverse=True)
    for paper in journals[:3]:
        if paper['id'] not in covered_publications:
            events.append({
                'id': 'publication-summary-' + paper['id'], 'recordId': paper['id'],
                'kind': 'forthcoming-summary' if paper['forthcoming'] else 'publication-summary',
                'date': str(paper['year']), 'title': paper['title'].rstrip('.'),
                'url': paper['publisherUrl'] or ('publications.html#' + paper['id']),
                'venue': paper['venue'],
            })
    events = [event for event in events if is_recent(event['date'], as_of=as_of)]
    events.sort(key=lambda event: (news_date(event['date']), event['id']), reverse=True)
    return events, checked


def news_markup(publication_source: str, preprint_source: str,
                ledger: dict | None = None, *, as_of: date | None = None) -> str:
    """Render one chronological feed from verified, distinct paper events."""
    ledger_path = ROOT / 'publication-news.json'
    if ledger is None and ledger_path.is_file():
        ledger = json.loads(ledger_path.read_text(encoding='utf-8'))
    events, checked = news_events(publication_source, preprint_source, ledger, as_of=as_of)
    labels = {
        'arxiv-submission': 'New arXiv preprint',
        'arxiv-revision': 'Revised arXiv preprint',
        'publication-online': 'Published online',
        'publication-issue': 'Journal issue publication',
        'publication-verified': 'Online publication verified',
        'accepted': 'Accepted / forthcoming',
        'forthcoming-summary': 'Forthcoming journal article',
        'publication-summary': 'Journal publication',
    }
    entries = []
    for event in events:
        date = event['date']
        pattern = {4: '%Y', 7: '%Y-%m', 10: '%Y-%m-%d'}[len(date)]
        display = datetime.strptime(date, pattern).strftime(
            {4: '%Y', 7: '%b %Y', 10: '%d %b %Y'}[len(date)]).lstrip('0')
        if event['kind'] == 'publication-verified':
            display = 'Verified ' + display
        elif event.get('dateType') == 'announcement':
            display = 'Announced ' + display
        label = labels[event['kind']]
        if event.get('venue'):
            label += ' · ' + event['venue']
        title = event['title'].rstrip('.')
        ending = '' if title.endswith(('?', '!')) else '.'
        entries.append(
            '<li class="news-entry" data-news-id="' + escape(event['id'], quote=True) + '">'
            f'<time class="news-date" datetime="{date}">{display}</time>'
            f'<div class="news-copy"><p class="news-type">{escape(label)}</p>'
            f'<a href="{escape(event["url"], quote=True)}">{escape(title)}</a>{ending}'
            '</div></li>')
    html_news = ('<ul class="news-feed">' + '\n'.join(entries[:6]) + '</ul>' if entries
                 else '<p class="secondary">No publication updates from the past two years.</p>')
    if len(entries) > 6:
        html_news += ('<details class="news-older"><summary>More updates from the past two years</summary>'
                      '<ul class="news-feed">' + '\n'.join(entries[6:]) + '</ul></details>')
    check_note = ''
    if checked:
        display = datetime.strptime(checked, '%Y-%m-%d').strftime('%d %b %Y').lstrip('0')
        check_note = (f'Last publication check: <time datetime="{checked}">{display}</time>. ')
    return (
        '<div id="news" class="home-feature" aria-labelledby="news-title">'
        '<div class="home-feature-heading"><h2 id="news-title">News</h2>'
        '<a class="home-feature-link" href="preprints.html">Preprints →</a></div>'
        '<p class="news-intro">Preprints, revisions, and formal publications from the past '
        'two years, newest first. '
        '“Verified” marks when a publication record was confirmed if its exact online '
        'publication date is unavailable.</p>'
        + html_news + '<p class="news-meta-note">' + check_note +
        'See <a href="preprints.html">Preprints</a> and '
        '<a href="publications.html">Publications</a> for the full records.</p></div>'
    )


def marked_area(source: str, start: str, end: str, markup: str,
                *, insert_before: str) -> str:
    block = start + '\n' + markup + '\n' + end
    if start in source or end in source:
        if source.count(start) != 1 or source.count(end) != 1:
            raise ValueError('Incomplete feature markers: ' + start)
        regex = re.escape(start) + r'.*?' + re.escape(end)
        return re.sub(regex, lambda _: block, source, count=1, flags=re.S)
    if source.count(insert_before) != 1:
        raise ValueError('Cannot find a unique feature placement for ' + start)
    return source.replace(insert_before, block + '\n' + insert_before, 1)


def feature_scripts(source: str) -> str:
    # The shared stylesheet also provides homepage News and list formatting.
    link = f'<link rel="stylesheet" href="{ATLAS_CSS}">'
    if 'publication-atlas.css?' not in source:
        source = source.replace('</head>', '  ' + link + '\n</head>', 1)
    # No second interactive atlas: retain only the complete Publications Map.
    source = re.sub(
        r'\s*<script src="publication-atlas\.js\?[^"]+" defer></script>',
        '', source)
    full_css = f'<link rel="stylesheet" href="{FULL_MAP_CSS}">'
    full_script = f'<script src="{FULL_MAP_SCRIPT}" defer></script>'
    if 'publications-map.css?' not in source:
        source = source.replace('</head>', '  ' + full_css + '\n</head>', 1)
    source = re.sub(r'(?<=src=")publications-map\.js(?:\?[^"]*)?(?=")',
                    FULL_MAP_SCRIPT, source)
    if 'publications-map.js?' not in source:
        source = source.replace('</head>', '  ' + full_script + '\n</head>', 1)
    return source


def full_map_theme(paper: dict) -> int:
    """Group works by the research subject of the title (not journal quality)."""
    title = paper['title'].casefold()
    if 'covert' in title:
        return 4
    if 'perception' in title or re.search(r'\brdp\b', title):
        return 3
    if is_learning(title):
        return 2
    if any(word in title for word in (
            'outlier', 'outlying',
            'matching', 'hypothesis test', 'classification', 'distributed detection',
            'content identification')):
        return 1
    if any(word in title for word in (
            'wireless', 'fanet', 'otfs', 'satellite', 'space-air', 'space–air',
            'drone', 'reflecting surface', 'uav', '6g ', 'terrestrial')):
        return 5
    return 0


def build_full_publications_map_data(publications_page: str) -> tuple[str, int, int, int]:
    papers = publication_details(publications_page)
    if not papers:
        raise ValueError('Cannot draw a complete publications map without papers')
    types = {'journal', 'conference', 'magazine', 'book'}
    if any(paper['type'] not in types for paper in papers):
        raise ValueError('Unknown publication type in publications map')
    for paper in papers:
        paper['mapTheme'] = paper['theme']
        if not paper['number']:
            raise ValueError('Missing canonical publication number: ' + paper['id'])
    fields = ('id', 'number', 'title', 'authors', 'venue', 'year',
              'publisherUrl', 'arxivUrl', 'type', 'mapTheme')
    data = [{key: paper[key] for key in fields} for paper in papers]
    for record, paper in zip(data, papers):
        if paper['forthcoming']:
            record['forthcoming'] = True
    rendered = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    return rendered.replace('<', '\\u003c'), len(data), min(
        p['year'] for p in papers), max(p['year'] for p in papers)


def full_map_markup(data: str, count: int, first_year: int,
                    last_year: int, *, homepage: bool) -> str:
    if homepage:
        opener = ('<div id="publications-map" class="home-feature full-map-section" '
                  'aria-labelledby="publications-map-title">')
        intro = (
            '<div class="home-feature-heading">'
            '<h2 id="publications-map-title">Publications Map</h2>'
            '<a class="home-feature-link" href="publications.html">'
            'View publications →</a></div>'
        )
    else:
        opener = ('<div id="publication-map-on-publications" '
                  'class="full-map-section" '
                  'aria-labelledby="full-publication-map-title">')
        intro = (
            '<div class="home-feature-heading">'
            '<h2 id="full-publication-map-title">Publications Map</h2>'
            '<a class="home-feature-link" href="#publication-list">'
            'Full publication list ↓</a></div>'
        )
    summary = (
        '<p class="home-feature-intro">Explore all '
        f'{count} works by research topic and year. '
        'Bubble numbers show how many works belong to each group. '
        'Select one to see the papers and their links. '
        'Topic assignments are approximate; arXiv-only preprints are listed separately.</p>'
    )
    controls = (
        '<div class="full-map-shell" data-full-publications-map>'
        '<div class="full-map-topbar">'
        '<div class="full-map-mode" role="group" aria-label="Publications map mode">'
        '<button type="button" data-full-map-mode="map" aria-pressed="true">Map</button>'
        '<button type="button" data-full-map-mode="list" aria-pressed="false">List</button>'
        '</div>'
        f'<p class="full-map-meta">{count} works · '
        f'{first_year}–{last_year}</p></div>'
        '<div class="full-map-filters" data-full-map-filters '
        'role="group" aria-label="Filter the map by publication type"></div>'
        '<div class="full-map-chart" data-full-map-chart></div>'
        '<ol class="full-map-list" data-full-map-list hidden></ol>'
        '<div class="full-map-detail" data-full-map-detail '
        'aria-label="Publication group details" aria-live="polite"></div>'
        '<p class="full-map-fallback">Browse the full bibliography at '
        '<a href="publications.html">Publications</a>.</p>'
        '<script type="application/json" data-full-map-data>'
        + data +
        '</script></div>'
    )
    return opener + '\n' + intro + '\n' + summary + '\n' + controls + '\n</div>'


def update_research_features(homepage: str, publications_page: str,
                             preprints_page: str, *, as_of: date | None = None) -> tuple[str, str]:
    homepage = marked_area(
        homepage, HOME_ATLAS_START, HOME_ATLAS_END,
        selected_tit_markup(publications_page, as_of=as_of),
        insert_before='      </section>\n      <footer>'
    )
    homepage = marked_area(
        homepage, HOME_NEWS_START, HOME_NEWS_END,
        news_markup(publications_page, preprints_page, as_of=as_of),
        insert_before='      </section>\n      <footer>'
    )
    # Keep homepage quicklinks without modifying the shared page navigation.
    if 'id="home-quicklinks"' not in homepage:
        anchor = '        <div id="about">'
        links = ('        <div id="home-quicklinks" class="home-quicklinks">'
                 '<a href="#selected-publications">Selected Publications</a>'
                 '<a href="#news">News</a></div>\n')
        if homepage.count(anchor) != 1:
            raise ValueError('Cannot locate homepage About section')
        homepage = homepage.replace(anchor, links + anchor, 1)
    # Retire the second, redundant Selected Publications visualization.
    # The Publications page keeps the full map and matching Selected filter.
    if ATLAS_START in publications_page or ATLAS_END in publications_page:
        if (publications_page.count(ATLAS_START) != 1 or
                publications_page.count(ATLAS_END) != 1):
            raise ValueError('Incomplete legacy selected-map markers')
        publications_page = re.sub(
            re.escape(ATLAS_START) + r'.*?' + re.escape(ATLAS_END),
            '', publications_page, count=1, flags=re.S)
    all_data, n_all, oldest, newest = build_full_publications_map_data(publications_page)
    homepage = marked_area(
        homepage, HOME_FULL_MAP_START, HOME_FULL_MAP_END,
        full_map_markup(all_data, n_all, oldest, newest, homepage=True),
        insert_before=HOME_ATLAS_START
    )
    publications_page = marked_area(
        publications_page, PAGE_FULL_MAP_START, PAGE_FULL_MAP_END,
        full_map_markup(all_data, n_all, oldest, newest, homepage=False),
        insert_before='        <div class="publication-tools" id="publication-tools" hidden>'
    )
    # Keep quick navigation aligned with the on-page section order.
    if '<a href="#publications-map">Publications Map</a>' not in homepage:
        selected_link = '<a href="#selected-publications">Selected Publications</a>'
        if homepage.count(selected_link) != 1:
            raise ValueError('Could not locate selected-publications navigation link')
        homepage = homepage.replace(
            selected_link,
            '<a href="#publications-map">Publications Map</a>' + selected_link,
            1
        )
    return feature_scripts(homepage), feature_scripts(publications_page)


def version_paper_links(homepage: str, filename: str, page: str) -> str:
    """Refresh the menu, News links and legacy redirects when the list changes."""
    revision = sha256(page.encode('utf-8')).hexdigest()[:12]
    return re.sub(rf"""(?<=["']){re.escape(filename)}(?:\?v=[0-9a-f]+)?(?=["'])""",
                  f'{filename}?v={revision}', homepage)


def main(*, as_of: date | None = None) -> None:
    as_of = as_of or publication_today()
    names = ('index.html', 'publications.html', 'preprints.html', 'working-papers.html')
    original = {name: (ROOT / name).read_text(encoding='utf-8') for name in names}
    topics_name = 'publications-by-topics.html'
    if (ROOT / topics_name).is_file():
        original[topics_name] = (ROOT / topics_name).read_text(encoding='utf-8')
    updated = {'index.html': expand_homepage(original['index.html']),
               'publications.html': publications(refresh_selected_tit(
                   original['publications.html'], as_of=as_of)),
               'preprints.html': preprints(original['preprints.html'], as_of=as_of),
               'working-papers.html': preprints(original['working-papers.html'], working=True,
                                                as_of=as_of)}
    updated['index.html'], updated['publications.html'] = update_research_features(
        updated['index.html'], updated['publications.html'], updated['preprints.html'], as_of=as_of)
    # The topics page always derives from the canonical citations and fresh map.
    updated[topics_name] = publications(updated['publications.html'], view='topics')
    for filename in ('preprints.html', 'working-papers.html'):
        updated['index.html'] = version_paper_links(updated['index.html'], filename, updated[filename])
    # Permit only removal of title anchor wrappers; preserve all citation text
    # and trailing links by ID, independently of category order.
    for name, item_class in [('publications.html', 'publication'),
                             ('preprints.html', 'arxiv-paper'), ('working-papers.html', 'arxiv-paper')]:
        before = {v['id']: unlinked_publication_title(body) if item_class == 'publication' else body
                  for _, body, v in items(original[name], item_class)
                  if name != 'preprints.html' or
                  is_recent(preprint_latest_date(body, v), as_of=as_of)}
        after = {v['id']: body for _, body, v in items(updated[name], item_class)}
        if before != after:
            raise ValueError(f'{name}: retained citation content or identities changed; refusing to write')
    canonical = {v['id']: (body, v['data-paper-number'])
                 for _, body, v in items(updated['publications.html'], 'publication')}
    by_topics = {v['id']: (body, v['data-paper-number'])
                 for _, body, v in items(updated[topics_name], 'publication')}
    if canonical != by_topics:
        raise ValueError('The two publication views must contain the same citations and numbers')
    for name, content in updated.items():
        if content != original.get(name):
            (ROOT / name).write_text(content, encoding='utf-8')
            print(f'Updated presentation: {name}')


if __name__ == '__main__':
    main()
