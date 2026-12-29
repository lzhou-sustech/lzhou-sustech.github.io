"""Regression checks for dated publication announcements and safe rebuilding."""
import contextlib
from datetime import date
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import update_page_presentation as presentation
import maintain_public_site as maintenance


PUBLICATIONS = '''<ul>
<li class="publication" id="journal-online" data-type="journal">
<p>Lin Zhou. <span class="publication-title"><a href="https://ieeexplore.ieee.org/document/1/">Online article</a></span>
<cite>IEEE Transactions on Information Theory</cite>, 2026.
<a class="publication-arxiv" href="https://arxiv.org/abs/2501.00001">[arXiv]</a></p></li>
<li class="publication" id="journal-forthcoming" data-type="journal">
<p>Lin Zhou. <span class="publication-title">Forthcoming article</span>
<cite>IEEE Transactions on Information Theory</cite> (to appear), 2026.</p></li></ul>'''


def preprints():
    result = ['<ul>']
    for number in range(1, 8):
        identity = f'2610.{number:05d}'
        date = f'2026-10-{29-number:02d}'
        result.append(
            f'<li class="arxiv-paper" id="arxiv-{identity.replace(".", "-")}">'
            f'<span class="publication-title"><a href="https://arxiv.org/pdf/{identity}">'
            f'Preprint {number}</a></span><a class="publication-arxiv" '
            f'href="https://arxiv.org/abs/{identity}">[arXiv]</a>'
            f'<time datetime="{date}">{date}</time></li>')
    result.append('<li class="arxiv-paper preprint-working" id="working">Private draft</li></ul>')
    return ''.join(result)


def event(**changes):
    result = {
        'id': 'online-1', 'recordId': 'journal-online', 'kind': 'publication-online',
        'date': '2026-11-20', 'title': 'Online article',
        'url': 'https://ieeexplore.ieee.org/document/1/',
        'venue': 'IEEE Transactions on Information Theory',
        'sources': ['https://ieeexplore.ieee.org/document/1/'],
    }
    result.update(changes)
    return result


def ledger(*events):
    return {'schemaVersion': 1, 'lastChecked': '2026-11-21', 'events': list(events)}


class PublicationNewsTests(unittest.TestCase):
    def setUp(self):
        clock = patch.object(presentation, 'publication_today', return_value=date(2026, 11, 22))
        clock.start()
        self.addCleanup(clock.stop)

    def test_pending_preprint_waits_for_public_arxiv_link(self):
        pending = ('<li class="arxiv-paper" id="pending" data-arxiv-status="pending">'
                   '<span class="publication-title">Pending paper</span>'
                   '<span class="arxiv-dates">(Submitted <time datetime="2026-11-20">2026-11-20</time>'
                   ' · First uploaded <time datetime="2026-11-21">2026-11-21</time>)</span></li>')
        _, body, values = next(iter(presentation.items(pending, 'arxiv-paper')))
        self.assertEqual(presentation.paper_dates(body, values), ['2026-11-20'])
        def announcements(source):
            events, _ = presentation.news_events(PUBLICATIONS, source, ledger())
            return [e for e in events if e['recordId'] == 'pending']

        self.assertEqual(announcements(pending), [])
        with self.assertRaisesRegex(ValueError, 'Missing arXiv citation'):
            announcements(pending.replace(' data-arxiv-status="pending"', ''))
        link = '<a class="publication-arxiv" href="https://arxiv.org/abs/2611.00001">[arXiv]</a>'
        self.assertEqual(len(announcements(pending.replace('</li>', link + '</li>'))), 1)

    def test_online_publications_and_revisions_mix_with_all_submissions(self):
        revision = event(
            id='revision-1', recordId='arxiv-2610-00001', kind='arxiv-revision',
            date='2026-11-19', title='Preprint 1', venue='',
            url='https://arxiv.org/abs/2610.00001v2',
            sources=['https://arxiv.org/abs/2610.00001'])
        data = ledger(event(), revision)
        events, checked = presentation.news_events(PUBLICATIONS, preprints(), data)
        self.assertEqual([e['id'] for e in events[:2]], ['online-1', 'revision-1'])
        self.assertEqual(sum(e['kind'] == 'arxiv-submission' for e in events), 7)
        self.assertNotIn('working', [e['recordId'] for e in events])
        self.assertEqual(checked, '2026-11-21')
        markup = presentation.news_markup(PUBLICATIONS, preprints(), data)
        self.assertIn('datetime="2026-11-20">20 Nov 2026', markup)
        self.assertIn('Revised arXiv preprint', markup)
        visible, archived = markup.split('<details class="news-older">', 1)
        self.assertEqual(visible.count('class="news-entry"'), 6)
        self.assertIn('Preprint 7', archived)

    def test_explicit_arxiv_submission_deduplicates_derived_submission(self):
        submission = event(
            id='verified-submission-1', recordId='arxiv-2610-00001',
            kind='arxiv-submission', date='2026-10-28', title='Preprint 1', venue='',
            url='https://arxiv.org/abs/2610.00001',
            sources=['https://arxiv.org/abs/2610.00001'])
        events, _ = presentation.news_events(PUBLICATIONS, preprints(), ledger(submission))
        matching = [e for e in events if e['recordId'] == 'arxiv-2610-00001']
        self.assertEqual([e['id'] for e in matching], ['verified-submission-1'])
        # A published paper's arXiv ID remains valid after it leaves Preprints.
        older = dict(submission, id='older', recordId='arxiv-2501-00001',
                     date='2025-01-01', url='https://arxiv.org/abs/2501.00001',
                     sources=['https://arxiv.org/abs/2501.00001'])
        presentation.news_events(PUBLICATIONS, preprints(), ledger(older))

    def test_individual_arxiv_check_keeps_the_last_full_check(self):
        recent = preprints().replace('2026-10-28', '2026-12-24')
        submission = event(
            id='verified-recent', recordId='arxiv-2610-00001',
            kind='arxiv-submission', date='2026-12-24', title='Preprint 1',
            url='https://arxiv.org/abs/2610.00001',
            sources=['https://arxiv.org/abs/2610.00001'], checkedDate='2026-12-28')
        data = ledger(submission)
        events, checked = presentation.news_events(
            PUBLICATIONS, recent, data, as_of=date(2026, 12, 28))
        self.assertEqual(events[0]['id'], 'verified-recent')
        self.assertEqual(checked, '2026-11-21')
        self.assertEqual(data['lastChecked'], '2026-11-21')
        with self.assertRaises(ValueError):
            presentation.news_events(PUBLICATIONS, recent, data, as_of=date(2026, 12, 27))
        with self.assertRaises(ValueError):
            presentation.news_events(PUBLICATIONS, recent,
                                     ledger(dict(submission, checkedDate='2026-12-23')),
                                     as_of=date(2026, 12, 28))

    def test_forthcoming_status_cannot_be_reported_as_published(self):
        accepted = event(id='acceptance', recordId='journal-forthcoming',
                         kind='accepted', title='Forthcoming article')
        markup = presentation.news_markup(PUBLICATIONS, preprints(), ledger(accepted))
        self.assertIn('Accepted / forthcoming', markup)
        self.assertNotIn('Published online', markup)
        with self.assertRaisesRegex(ValueError, 'forthcoming citation'):
            presentation.news_events(PUBLICATIONS, preprints(),
                                     ledger(dict(accepted, kind='publication-online')))

    def test_author_confirmed_acceptance_keeps_the_last_full_check(self):
        source = PUBLICATIONS.replace(
            'id="journal-online" data-type="journal"',
            'id="journal-online" data-type="journal" data-status="accepted"')
        accepted = event(
            kind='accepted', date='2026-11-30', dateType='announcement',
            url='https://arxiv.org/abs/2501.00001',
            sources=['https://arxiv.org/abs/2501.00001'],
            authorConfirmation={'author': 'Lin Zhou', 'date': '2026-11-30',
                                'statement': 'Accepted to IEEE TIT; reported by the author.'})
        data = ledger(accepted)
        events, checked = presentation.news_events(source, preprints(), data,
                                                  as_of=date(2026, 11, 30))
        self.assertEqual(events[0]['kind'], 'accepted')
        self.assertEqual(checked, '2026-11-21')
        self.assertEqual(data['lastChecked'], '2026-11-21')
        # The acceptance remains historical News after journal publication.
        published_events, _ = presentation.news_events(
            PUBLICATIONS, preprints(), data, as_of=date(2026, 11, 30))
        self.assertEqual(published_events[0]['kind'], 'accepted')
        markup = presentation.news_markup(source, preprints(), data,
                                         as_of=date(2026, 11, 30))
        self.assertIn('datetime="2026-11-30">Announced 30 Nov 2026', markup)
        self.assertIn('Accepted / forthcoming', markup)
        self.assertNotIn('Published online', markup)
        source = source.replace('data-status="accepted"',
                                'data-status="accepted" data-paper-number="J2"')
        source = source.replace('id="journal-forthcoming"',
                                'id="journal-forthcoming" data-paper-number="J1"')
        map_json, _, _, _ = presentation.build_full_publications_map_data(source)
        self.assertTrue(json.loads(map_json)[0]['forthcoming'])

    def test_author_report_cannot_establish_online_publication_or_future_acceptance(self):
        source = PUBLICATIONS.replace(
            'id="journal-online" data-type="journal"',
            'id="journal-online" data-type="journal" data-status="accepted"')
        accepted = event(
            kind='accepted', date='2026-11-30', dateType='announcement',
            url='https://arxiv.org/abs/2501.00001',
            sources=['https://arxiv.org/abs/2501.00001'],
            authorConfirmation={'author': 'Lin Zhou', 'date': '2026-11-30',
                                'statement': 'Accepted to IEEE TIT; reported by the author.'})
        invalid = [
            dict(accepted, kind=kind) for kind in
            ('publication-online', 'publication-issue', 'publication-verified')]
        invalid += [
            dict(accepted, authorConfirmation=None),
            dict(accepted, authorConfirmation={'author': 'Other Person', 'date': '2026-11-30',
                                              'statement': 'Accepted.'}),
            dict(accepted, authorConfirmation={'author': 'Lin Zhou', 'date': '2026-11-30'}),
            dict(accepted, dateType='acceptance'),
            dict(accepted, venue='Different Journal'),
            dict(accepted, sources=['https://arxiv.org/abs/2501.00002']),
        ]
        for item in invalid:
            with self.subTest(item=item):
                with self.assertRaises(ValueError):
                    presentation.news_events(source, preprints(), ledger(item),
                                             as_of=date(2026, 11, 30))
        with self.assertRaisesRegex(ValueError, 'future-dated'):
            presentation.news_events(source, preprints(), ledger(accepted),
                                     as_of=date(2026, 11, 29))
        with self.assertRaisesRegex(ValueError, 'publisher or DOI'):
            presentation.news_events(PUBLICATIONS, preprints(), ledger(event(
                sources=['https://arxiv.org/abs/2501.00001'])))

    def test_online_verification_date_is_explicitly_distinguished(self):
        verified = event(kind='publication-verified', date='2026-11-21', publicationYear=2026)
        markup = presentation.news_markup(PUBLICATIONS, preprints(), ledger(verified))
        self.assertIn('datetime="2026-11-21">Verified 21 Nov 2026', markup)
        self.assertIn('Online publication verified', markup)
        self.assertIn('exact online publication date is unavailable', markup)
        with self.assertRaisesRegex(ValueError, 'publisher citation'):
            presentation.news_events(PUBLICATIONS, preprints(),
                                     ledger(dict(verified, url='https://ieeexplore.ieee.org/document/2/')))
        with self.assertRaisesRegex(ValueError, 'Duplicate News event'):
            presentation.news_events(PUBLICATIONS, preprints(),
                                     ledger(verified, event(id='exact-online-date')))

    def test_bad_dates_records_sources_and_duplicate_events_fail(self):
        cases = [
            ledger(event(date='2026-02-30')),
            ledger(event(date='2026-13')),
            ledger(event(date='yesterday')),
            ledger(event(date='2026-12-01')),
            ledger(event(recordId='unknown')),
            ledger(event(sources=[])),
            ledger(event(url='javascript:alert(1)')),
            ledger(event(), event()),
            ledger(event(), event(id='another-id')),
            ledger(event(kind='invented-status')),
        ]
        for data in cases:
            with self.subTest(data=data):
                with self.assertRaises(ValueError):
                    presentation.news_events(PUBLICATIONS, preprints(), data)

    def test_imprecise_dates_remain_imprecise_and_checks_are_not_invented(self):
        data = ledger(event(date='2026-10'))
        events, _ = presentation.news_events(PUBLICATIONS, preprints(), data)
        self.assertEqual(events[0]['date'], '2026-10-28')
        self.assertEqual(events[-1]['date'], '2026')
        markup = presentation.news_markup(PUBLICATIONS, preprints(), data)
        self.assertIn('datetime="2026-10">Oct 2026', markup)
        self.assertNotIn('datetime="2026-01-01"', markup)
        with tempfile.TemporaryDirectory() as directory, patch.object(
                presentation, 'ROOT', Path(directory)):
            without_ledger = presentation.news_markup(PUBLICATIONS, preprints())
        self.assertNotIn('Last publication check', without_ledger)
        self.assertNotIn('Checked weekly', without_ledger)

    def test_rolling_cutoff_is_inclusive_and_preserves_date_precision(self):
        self.assertEqual(presentation.recent_cutoff(), date(2024, 11, 22))
        self.assertEqual(presentation.recent_cutoff(date(2028, 2, 29)), date(2026, 2, 28))
        self.assertFalse(presentation.is_recent('2024-11-21'))
        self.assertTrue(presentation.is_recent('2024-11-22'))
        self.assertFalse(presentation.is_recent('2024-11'))
        self.assertFalse(presentation.is_recent('2024'))
        self.assertTrue(presentation.is_recent('2024-12'))
        self.assertTrue(presentation.is_recent('2025'))
        self.assertFalse(presentation.is_recent('2027'))

    def test_expired_ledger_records_do_not_require_retained_preprints(self):
        expired = event(id='removed-paper', recordId='removed-arxiv', kind='arxiv-submission',
                        date='2024-11-21', url='https://arxiv.org/abs/2411.00001',
                        sources=['https://arxiv.org/abs/2411.00001'])
        boundary = event(id='boundary', date='2024-11-22')
        month = event(id='month', recordId='journal-forthcoming', kind='accepted', date='2024-12')
        data = ledger(expired, boundary, month)
        events, checked = presentation.news_events(PUBLICATIONS, preprints(), data)
        self.assertNotIn('removed-paper', [e['id'] for e in events])
        self.assertIn('boundary', [e['id'] for e in events])
        self.assertIn('month', [e['id'] for e in events])
        self.assertEqual(checked, '2026-11-21')
        markup = presentation.news_markup(PUBLICATIONS, preprints(), data)
        self.assertNotIn('2024-11-21', markup)
        self.assertIn('datetime="2024-12">Dec 2024', markup)
        with self.assertRaisesRegex(ValueError, 'does not match its paper'):
            presentation.news_events(PUBLICATIONS, preprints(),
                                     ledger(dict(expired, date='2024-11-22')))

    def test_preprint_retention_uses_source_revisions_not_link_or_pdf_dates(self):
        def time(value):
            return f'<time datetime="{value}">{value}</time>'

        def row(identity, dates, working=False):
            extra = ' preprint-working' if working else ''
            return (f'<li class="arxiv-paper{extra}" id="{identity}"><p>Paper {identity} '
                    f'<span class="arxiv-dates">({dates})</span></p></li>')

        original = ('<html><head>\n</head><body><p class="publication-intro">Preprints.</p>'
                    '<ol class="arxiv-list">' +
                    row('boundary', 'Submitted ' + time('2024-11-22')) +
                    row('revised', 'Submitted ' + time('2020-01-01') + ' · Updated ' + time('2024-11-22')) +
                    row('website-only', 'Submitted ' + time('2020-01-01') +
                        ' · Linked here ' + time('2026-11-20') + ' · PDF uploaded ' + time('2026-11-20') +
                        ' · Earlier website PDF: first uploaded ' + time('2026-11-20') +
                        ', updated ' + time('2026-11-21')) +
                    row('expired', 'Submitted ' + time('2024-11-21')) + '</ol></body></html>')
        updated = presentation.preprints(original)
        retained = presentation.items(updated, 'arxiv-paper')
        self.assertEqual([v['id'] for _, _, v in retained], ['revised', 'boundary'])
        self.assertEqual([v['data-paper-number'] for _, _, v in retained], ['1', '2'])
        before = {v['id']: b for _, b, v in presentation.items(original, 'arxiv-paper')}
        self.assertEqual({v['id']: b for _, b, v in retained}, {key: before[key] for key in
                         ('boundary', 'revised')})
        self.assertEqual(presentation.preprints(updated), updated)
        mixed = original.replace('Paper boundary', 'Covert communication')
        grouped = presentation.preprints(mixed)
        rows = presentation.items(grouped, 'arxiv-paper')
        self.assertEqual([(v['id'], v['data-paper-number']) for _, _, v in rows],
                         [('revised', '1'), ('boundary', '1')])
        self.assertIn('href="#boundary"', grouped)
        self.assertEqual(presentation.preprints(grouped), grouped)
        empty = presentation.preprints(updated, as_of=date(2030, 1, 1))
        self.assertEqual(presentation.items(empty, 'arxiv-paper'), [])
        self.assertIn('No preprints have been submitted or revised', empty)
        self.assertEqual(presentation.preprints(empty, as_of=date(2030, 1, 1)), empty)

    def test_working_papers_keep_first_upload_order_and_all_versions_of_record(self):
        def row(key, first, update=''):
            dates = f'First uploaded <time datetime="{first}">{first}</time>'
            if update:
                dates += f'; updated <time datetime="{update}">{update}</time>'
            return (f'<li class="arxiv-paper preprint-working" id="{key}"><p>{key} '
                    f'<span class="arxiv-dates">({dates})</span></p></li>')

        source = ('<html><head>\n</head><body><p class="publication-intro">Papers</p>'
                  '<ol class="arxiv-list" reversed start="3">' +
                  row('second', '2026-10-21') + row('third', '2026-10-21') +
                  row('first', '2020-01-01', '2026-11-20') + '</ol></body></html>')
        result = presentation.preprints(source, working=True, as_of=date(2030, 1, 1))
        rows = presentation.items(result, 'arxiv-paper')
        self.assertEqual([v['id'] for _, _, v in rows], ['first', 'second', 'third'])
        self.assertEqual([v['data-paper-number'] for _, _, v in rows], ['1', '2', '3'])
        self.assertIn('href="#third"', result)
        self.assertNotIn('reversed', result)
        self.assertEqual(presentation.preprints(result, working=True), result)
        with self.assertRaises(ValueError):
            presentation.preprints(source)

        mixed = source.replace('<p>second ', '<p>Covert communication ')
        grouped = presentation.preprints(mixed, working=True)
        rows = presentation.items(grouped, 'arxiv-paper')
        self.assertEqual([(v['id'], v['data-paper-number']) for _, _, v in rows],
                         [('first', '1'), ('third', '2'), ('second', '1')])
        self.assertIn('href="#third"', grouped)
        self.assertEqual(presentation.preprints(grouped, working=True), grouped)

    def test_future_rebuild_expires_every_news_event_without_advancing_check(self):
        data = ledger(event())
        events, checked = presentation.news_events(PUBLICATIONS, preprints(), data,
                                                 as_of=date(2030, 1, 1))
        self.assertEqual(events, [])
        self.assertEqual(checked, '2026-11-21')
        markup = presentation.news_markup(PUBLICATIONS, preprints(), data, as_of=date(2030, 1, 1))
        self.assertIn('No publication updates from the past two years', markup)
        self.assertNotIn('class="news-entry"', markup)
        self.assertNotIn('news-older', markup)
        self.assertIn('Last publication check: <time datetime="2026-11-21">', markup)

    def test_publication_topics_and_map_agree(self):
        source = Path(__file__).with_name('publications.html').read_text(encoding='utf-8')
        page = presentation.publications(source, view='topics')
        self.assertEqual(page, presentation.publications(page, view='topics'))
        records = json.loads(presentation.build_full_publications_map_data(page)[0])
        by_id = {row['id']: row for row in records}
        self.assertEqual(len({r['number'] for r in records}), len(records))
        groups = page.split('<div class="publication-group"')[1:]
        seen = set()
        for group in groups:
            key = group.split('data-category="')[1].split('"')[0]
            for _, _, attrs in presentation.items(group, 'publication'):
                paper = by_id[attrs['id']]
                self.assertEqual(key, presentation.PAPER_TOPICS[paper['mapTheme']][0])
                self.assertEqual(attrs['data-paper-number'], paper['number'])
                self.assertNotIn(paper['id'], seen)
                seen.add(paper['id'])
        self.assertEqual(seen, set(by_id))

    def test_publication_views_share_citations_numbers_and_year_order(self):
        source = Path(__file__).with_name('publications.html').read_text(encoding='utf-8')
        year = presentation.publications(source, view='year')
        topics = presentation.publications(year, view='topics')
        def records(markup):
            return {v['id']: (body, v['data-paper-number'], v['data-type'],
                              v.get('data-status'), v.get('data-selected'))
                    for _, body, v in presentation.items(markup, 'publication')}
        self.assertEqual(records(year), records(topics))
        self.assertEqual(records(year), records(source))
        groups = year.split('<div class="publication-group"')[1:]
        self.assertEqual([g.split('data-category="')[1].split('"')[0] for g in groups],
                         [key for key, _, _ in presentation.CATEGORIES])
        for group in groups:
            key = group.split('data-category="')[1].split('"')[0]
            papers = presentation.publication_details(group)
            self.assertTrue(all(p['type'] == key for p in papers))
            self.assertEqual([p['year'] for p in papers],
                             sorted((p['year'] for p in papers), reverse=True))
        self.assertIn('Publications (by year)', year)
        self.assertIn('Publications (by topics)', topics)
        self.assertIn('id="publication-topic-links"', year)
        self.assertNotIn('id="publication-topic-links"', topics)
        self.assertEqual(year, presentation.publications(topics, view='year'))

    def test_navigation_bootstraps_the_topics_page(self):
        source = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            for _, name, _ in maintenance.PAGES:
                if name != 'publications-by-topics.html':
                    (target / name).write_text((source / name).read_text(encoding='utf-8'),
                                               encoding='utf-8')
            with patch.object(maintenance, 'ROOT', target), contextlib.redirect_stdout(io.StringIO()):
                maintenance.main()
                pages = {name: (target / name).read_text(encoding='utf-8')
                         for _, name, _ in maintenance.PAGES}
                maintenance.validate(pages)
            self.assertEqual(len(pages), 8)
            for markup in pages.values():
                self.assertIn('>Publications (by year)</a>', markup)
                self.assertIn('>Publications (by topics)</a>', markup)

    def test_real_page_generation_is_idempotent_and_preserves_citations(self):
        source = Path(__file__).resolve().parent
        names = ('index.html', 'preprints.html', 'working-papers.html', 'publications.html',
                 'publications-by-topics.html')
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            for name in names:
                (target / name).write_text((source / name).read_text(encoding='utf-8'),
                                           encoding='utf-8')
            (target / 'publication-news.json').write_text(json.dumps(ledger()), encoding='utf-8')
            with patch.object(presentation, 'ROOT', target), contextlib.redirect_stdout(io.StringIO()):
                presentation.main()
                first = {name: (target / name).read_bytes() for name in names}
                # A stale derived copy is rebuilt from the canonical citations.
                (target / 'publications-by-topics.html').write_text('stale derived page',
                                                                  encoding='utf-8')
                presentation.main()
            self.assertEqual(first, {name: (target / name).read_bytes() for name in names})
            self.assertEqual(json.loads((target / 'publication-news.json').read_text()), ledger())

    def test_existing_map_script_uses_the_current_version(self):
        original = '<html><head><script src="publications-map.js?v=old" defer></script></head></html>'
        updated = presentation.feature_scripts(original)
        self.assertNotIn('publications-map.js?v=old', updated)
        self.assertEqual(updated.count('src="' + presentation.FULL_MAP_SCRIPT + '"'), 1)
        self.assertEqual(presentation.feature_scripts(updated), updated)


if __name__ == '__main__':
    unittest.main()
