#!/usr/bin/env python3
"""Maintain the public pages, shared navigation and legacy links.

Keep the arXiv and working-paper lists separate. Citation ordering and
numbering are handled by update_page_presentation.py.
"""
from __future__ import annotations

import html
import re
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PAGES = (
    ('home', 'index.html', 'Home / About'),
    ('research', 'research.html', 'Research'),
    ('publications', 'publications.html', 'Publications (by year)'),
    ('publications-by-topics', 'publications-by-topics.html', 'Publications (by topics)'),
    ('preprints', 'preprints.html', 'Preprints'),
    ('working-papers', 'working-papers.html', 'Working Papers'),
    ('teaching', 'teaching.html', 'Teaching & service'),
    ('contact', 'contact.html', 'Contact'),
)
BEGIN = '<!-- PUBLIC-PDFS:START -->'
END = '<!-- PUBLIC-PDFS:END -->'
LEGACY = '''  <script id="legacy-section-links">
    (() => {
      const pages = {research: 'research.html', publications: 'publications.html',
        'publications-by-topics': 'publications-by-topics.html',
        preprints: 'preprints.html', 'working-papers': 'working-papers.html',
        'ai-papers': 'working-papers.html',
        teaching: 'teaching.html', contact: 'contact.html'};
      const openLegacyLink = () => {
        const destination = pages[window.location.hash.slice(1)];
        if (destination) window.location.replace(destination);
      };
      openLegacyLink();
      window.addEventListener('hashchange', openLegacyLink);
    })();
  </script>
'''


class Audit(HTMLParser):
    """Read the structural facts required to validate every generated page."""
    def __init__(self, source: str) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.sections: list[str] = []
        self.nav: list[tuple[str, str | None]] = []
        self.classes: list[str] = []
        self.h1 = 0
        self.in_nav = False
        self.feed(source)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if values.get('id'):
            self.ids.append(values['id'])
        self.classes.extend((values.get('class') or '').split())
        if tag == 'section':
            self.sections.append(values.get('id', ''))
        if tag == 'h1':
            self.h1 += 1
        if tag == 'nav' and values.get('aria-label') == 'Main navigation':
            self.in_nav = True
        if tag == 'a' and self.in_nav:
            self.nav.append((values.get('href', ''), values.get('aria-current')))

    def handle_endtag(self, tag: str) -> None:
        if tag == 'nav':
            self.in_nav = False


def strip_controls(source: str) -> str:
    source = re.sub(r'<div class="preprint-upload">.*?</div>', '', source, flags=re.S)
    return re.sub(r'<details class="paper-manager">.*?</details>', '', source, flags=re.S)


def navigation(filename: str) -> str:
    links = []
    for _, target, label in PAGES:
        active = ' aria-current="page"' if target == filename else ''
        links.append(f'        <a href="{target}"{active}>{html.escape(label)}</a>')
    return '<nav aria-label="Main navigation">\n' + '\n'.join(links) + '\n      </nav>'


def publication_view_header(source: str, filename: str) -> str:
    """Identify the two publication views without changing their citations."""
    if filename not in ('publications.html', 'publications-by-topics.html'):
        return source
    topics = filename == 'publications-by-topics.html'
    section = 'publications-by-topics' if topics else 'publications'
    label = 'Publications (by topics)' if topics else 'Publications (by year)'
    description = ('Publications by Lin Zhou, grouped by research topic.' if topics else
                   'Publications by Lin Zhou, newest first within books, magazines, journal articles, and conference papers.')
    source = re.sub(r'<title>.*?</title>', f'<title>{label} — Lin Zhou</title>',
                    source, count=1, flags=re.S)
    source = re.sub(r'<meta name="description" content="[^"]*">',
                    '<meta name="description" content="' + description + '">', source, count=1)
    source, count = re.subn(
        r'<section\b[^>]*\bid="publications(?:-by-topics)?"[^>]*>',
        f'<section id="{section}" aria-labelledby="{section}-title">', source, count=1)
    if count != 1:
        raise ValueError(f'{filename}: expected one publication section')
    source, count = re.subn(
        r'<h1\b[^>]*\bid="publications(?:-by-topics)?-title"[^>]*>.*?</h1>',
        f'<h1 id="{section}-title">{label}</h1>', source, count=1, flags=re.S)
    if count != 1:
        raise ValueError(f'{filename}: expected one publication heading')
    intro = ('Papers are grouped by topic, newest first.' if topics else
             'Papers are listed newest first within each publication type, across all topics.')
    intro += ' The letters B, M, J and C identify books, magazines, journal articles and conference papers.'
    def update_intro(match: re.Match[str]) -> str:
        references = re.search(r' See also .*', match[1], re.S)
        return '<p class="publication-intro">' + intro + (references[0] if references else '') + '</p>'
    source = re.sub(r'<p class="publication-intro">(.*?)</p>', update_intro,
                    source, count=1, flags=re.S)
    source = re.sub(r'\s*<nav class="publication-views"[^>]*>.*?</nav>', '', source, flags=re.S)
    links = []
    for target, text in (('publications.html', 'By year'),
                         ('publications-by-topics.html', 'By topics')):
        active = ' aria-current="page"' if target == filename else ''
        links.append(f'<a href="{target}"{active}>{text}</a>')
    switcher = '<nav class="publication-views" aria-label="Publication views">' + ''.join(links) + '</nav>'
    heading = f'<h1 id="{section}-title">{label}</h1>'
    return source.replace(heading, heading + '\n        ' + switcher, 1)


def normalize_navigation(source: str, filename: str) -> str:
    source = strip_controls(source)
    source = publication_view_header(source, filename)
    source, count = re.subn(r'<nav aria-label="Main navigation">.*?</nav>',
                            lambda _: navigation(filename), source, flags=re.S)
    if count != 1:
        raise ValueError(f'{filename}: expected one navigation menu')
    for section, target, _ in PAGES:
        for old in (f'#{section}', f'index.html#{section}'):
            source = source.replace(f'href="{old}"', f'href="{target}"')
    if filename == 'index.html' and 'id="legacy-section-links"' in source:
        source = re.sub(r'<script id="legacy-section-links">.*?</script>',
                        lambda _: LEGACY.strip(), source, count=1, flags=re.S)
    return source


def extract_section(source: str, section: str) -> str:
    pattern = rf'<section\b[^>]*\bid="{re.escape(section)}"[^>]*>.*?</section>'
    matches = re.findall(pattern, source, flags=re.S)
    if len(matches) != 1:
        raise ValueError(f'Expected exactly one original {section} section')
    # The original site's sections are not nested; fail rather than truncate one.
    if len(Audit(matches[0]).sections) != 1:
        raise ValueError(f'Nested sections require manual migration: {section}')
    return matches[0]


def arxiv_only(source: str) -> str:
    source = strip_controls(source)
    source = re.sub(re.escape(BEGIN) + r'.*?' + re.escape(END), '', source, flags=re.S)
    source = re.sub(r'<h3>Uploaded PDFs</h3>', '', source)
    source = re.sub(r'<div class="preprint-empty">.*?</div>', '', source, flags=re.S)
    source = re.sub(r'<ul class="preprint-list">.*?</ul>', '', source, flags=re.S)
    source = re.sub(r'<p class="secondary">AI-assisted working drafts are listed.*?</p>',
                    '', source, flags=re.S)
    return source


def render_page(template: str, section: str, filename: str, label: str) -> str:
    if filename != 'index.html':
        section = re.sub(r'<h2(\s+id="[^\"]+-title")>(.*?)</h2>',
                         r'<h1\1>\2</h1>', section, count=1, flags=re.S)
    title = 'Lin Zhou — Academic Homepage' if filename == 'index.html' else f'{label} — Lin Zhou'
    source = re.sub(r'<title>.*?</title>', lambda _: f'<title>{html.escape(title)}</title>',
                    template, count=1, flags=re.S)
    descriptions = {
        'research.html': 'Research interests of Lin Zhou at SUSTech.',
        'publications.html': 'Publications by Lin Zhou, newest first within each publication type.',
        'publications-by-topics.html': 'Publications by Lin Zhou, grouped by research topic.',
        'preprints.html': 'Recent arXiv preprints by Lin Zhou.',
        'working-papers.html': 'Working papers by Lin Zhou and coauthors, with downloadable manuscripts.',
        'teaching.html': 'Teaching and professional service of Lin Zhou.',
        'contact.html': 'Contact information for Lin Zhou at SUSTech.',
    }
    if filename in descriptions:
        source = re.sub(r'<meta name="description" content="[^"]*">',
                        lambda _: '<meta name="description" content="' +
                        html.escape(descriptions[filename], quote=True) + '">', source, count=1)
    footer = ('<footer><span>© Lin Zhou</span>'
              '<a href="#main">Back to top</a></footer>')
    replacement = f'<main id="main">\n      {section}\n      {footer}\n    </main>'
    source, count = re.subn(r'<main id="main">.*?</main>', lambda _: replacement,
                            source, count=1, flags=re.S)
    if count != 1:
        raise ValueError('Could not identify the original page content')
    if filename == 'index.html' and 'id="legacy-section-links"' not in source:
        source = source.replace('</head>', LEGACY + '</head>', 1)
    return normalize_navigation(source, filename)


def validate(pages: dict[str, str]) -> None:
    expected_nav = [filename for _, filename, _ in PAGES]
    for section, filename, _ in PAGES:
        source = pages[filename]
        audit = Audit(source)
        if audit.sections != [section] or audit.h1 != 1:
            raise ValueError(f'{filename}: expected one dedicated section and one main heading')
        if len(audit.ids) != len(set(audit.ids)):
            raise ValueError(f'{filename}: duplicate element IDs')
        # Homepage paper links may carry the generated content-version query.
        nav = [(re.sub(r'\?v=[0-9a-f]+$', '', href), current)
               for href, current in audit.nav]
        if [href for href, _ in nav] != expected_nav:
            raise ValueError(f'{filename}: incorrect page navigation')
        if [href for href, current in nav if current == 'page'] != [filename]:
            raise ValueError(f'{filename}: incorrect active navigation item')
        if any(c in audit.classes for c in ('preprint-upload', 'paper-manager', 'remove-paper')):
            raise ValueError(f'{filename}: public editing controls remain')
    preprints = pages['preprints.html']
    if any(text in preprints for text in ('Uploaded PDFs', BEGIN, 'preprint-list', 'preprint-empty')):
        raise ValueError('Preprints contain legacy public upload controls')


def main() -> None:
    originals = {filename: (ROOT / filename).read_text(encoding='utf-8')
                 for _, filename, _ in PAGES if (ROOT / filename).is_file()}
    if 'index.html' not in originals:
        raise ValueError('The homepage must exist')
    pages = dict(originals)
    if 'publications' in Audit(originals['index.html']).sections:
        # One-time migration: copy the existing HTML, preserving every citation.
        for section, filename, label in PAGES:
            if filename != 'index.html' and filename in originals:
                raise ValueError(f'Refusing to overwrite existing page during migration: {filename}')
            if section == 'publications-by-topics':
                content = extract_section(originals['index.html'], 'publications')
            elif section == 'working-papers':
                content = ('<section id="working-papers" aria-labelledby="working-papers-title">'
                           '<h1 id="working-papers-title">Working Papers</h1>'
                           '<p class="publication-intro">Working papers by Lin Zhou.</p>'
                           '<ol class="arxiv-list" role="list"></ol></section>')
            else:
                content = extract_section(originals['index.html'], section)
            if section == 'preprints':
                content = arxiv_only(content)
            pages[filename] = render_page(originals['index.html'], content, filename, label)
    # Bootstrap the derived view before validating the complete navigation.
    if 'publications-by-topics.html' not in pages and 'publications.html' in pages:
        pages['publications-by-topics.html'] = publication_view_header(
            pages['publications.html'], 'publications-by-topics.html')
    missing = [filename for _, filename, _ in PAGES if filename not in pages]
    if missing:
        raise ValueError('Missing dedicated pages: ' + ', '.join(missing))
    for _, filename, _ in PAGES:
        pages[filename] = normalize_navigation(pages[filename], filename)
    pages['preprints.html'] = arxiv_only(pages['preprints.html'])
    validate(pages)
    # Validate all eight outputs before changing any file. Never delete assets.
    pending = [(filename, source) for filename, source in pages.items()
               if source != originals.get(filename)]
    for filename, source in pending:
        (ROOT / filename).write_text(source, encoding='utf-8')
        print(f'Updated {filename}')
    if not pending:
        print('All eight public pages are already current')


if __name__ == '__main__':
    main()
