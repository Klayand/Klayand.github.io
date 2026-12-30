import copy
import json
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import update_metrics as metrics
import sync_scholar

CONFIG = json.loads((ROOT / "data/metrics-config.json").read_text())
# Keep parser/recovery expectations stable while the real snapshot is refreshed.
SEED = json.loads((ROOT / "tests/fixtures/metrics.json").read_text())
NOW = "2026-12-12T01:17:00+00:00"


def profile(rows, more=False):
    table = ''.join(f'<tr><td class="gsc_rsb_std">{n}</td><td class="gsc_rsb_std">0</td></tr>'
                    for n in ['1,234', '12', '13'])
    articles = ''.join(f'<tr class="gsc_a_tr"><td><a class="gsc_a_at" href="/citations?citation_for_view=u6TjscAAAAAJ:{uid}">{title}</a></td><td><a class="gsc_a_ac">{count}</a></td></tr>'
                       for uid, title, count in rows)
    disabled = '' if more else ' disabled=""'
    return f'<meta charset="ISO-8859-1"><div id="gsc_prf_in">Zikai Zhou</div><table id="gsc_rsb_st">{table}</table><table>{articles}</table><button id="gsc_bpf_more"{disabled}>More</button>'.encode('latin1')


class ParsingTests(unittest.TestCase):
    def test_counts_encoding_and_explicit_zero(self):
        totals, papers, more = metrics.parse_scholar_page(profile([
            ('a', 'Paper\xa0One', '1,000'), ('b', 'Uncited paper', '')]), CONFIG['profile_id'])
        self.assertEqual(totals, {'citations':1234, 'h_index':12, 'i10_index':13})
        self.assertEqual(papers['u6TjscAAAAAJ:a']['citations'], 1000)
        self.assertEqual(papers['u6TjscAAAAAJ:b']['citations'], 0)
        self.assertFalse(more)

    def test_blocked_or_incomplete_pages_are_not_zero_counts(self):
        for payload in [b'<html>Verify you are human</html>', profile([('a','Paper','N/A')]),
                        profile([('a','Paper','3')]).replace(b'gsc_a_at', b'wrong-class')]:
            with self.subTest(payload=payload[:60]), self.assertRaises(ValueError):
                metrics.parse_scholar_page(payload, CONFIG['profile_id'])

    def test_only_use_public_profile_and_reject_partial_lists(self):
        calls = []
        def fetch(url):
            calls.append(url)
            return profile([('a','First','1')], more=True)
        with self.assertRaisesRegex(ValueError,'full profile'):
            metrics.fetch_scholar(CONFIG['profile_id'], fetch)
        self.assertEqual(calls, ['https://scholar.google.com/citations?user=u6TjscAAAAAJ&hl=en&pagesize=100'])

    def test_stable_id_survives_renamed_paper(self):
        uid, paper = metrics.resolve_paper('qwen-flash', 'A different title', CONFIG, SEED['scholar']['papers'])
        self.assertEqual(uid, CONFIG['papers']['qwen-flash']['scholar_id'])
        self.assertEqual(paper['citations'],2)

    def test_unmatched_and_ambiguous_titles_do_not_invent_counts(self):
        self.assertEqual(metrics.resolve_paper('smooth-initialization','Unknown title',CONFIG,SEED['scholar']['papers']),(None,None))
        duplicate={'x':{'title':'Same title'}, 'y':{'title':'Same title'}}
        self.assertEqual(metrics.resolve_paper('new','Same title',CONFIG,duplicate),(None,None))


class RefreshTests(unittest.TestCase):
    def test_failures_preserve_values_and_success_dates(self):
        def fail(url):
            raise urllib.error.HTTPError(url,429,'Rate limited',None,None)
        result=metrics.refresh(CONFIG,SEED,NOW,fetch=fail,force=True)
        for group,field in [('github','stars'),('huggingface','downloads')]:
            for key,old in SEED[group].items():
                self.assertEqual(result[group][key][field],old[field])
                self.assertEqual(result[group][key]['updated_at'],old['updated_at'])
                self.assertEqual(result[group][key]['status'],'cached')
        self.assertEqual(result['scholar']['papers'],SEED['scholar']['papers'])
        self.assertEqual(result['scholar']['totals'],SEED['scholar']['totals'])
        self.assertEqual(result['scholar']['updated_at'],SEED['scholar']['updated_at'])

    def test_one_failed_source_does_not_block_other_updates_or_valid_zero(self):
        def fetch(url):
            if url.endswith('/Qwen-Image-2.1') and 'api.github.com' in url:
                return json.dumps({'full_name':'QwenLM/Qwen-Image-2.1','stargazers_count':0}).encode()
            if url.endswith('/Qwen-Image-Bench') and 'huggingface.co' in url:
                return json.dumps({'id':'Qwen/Qwen-Image-Bench','downloads':101}).encode()
            raise OSError('temporarily unavailable')
        result=metrics.refresh(CONFIG,SEED,NOW,fetch=fetch,force=True)
        self.assertEqual(result['github']['QwenLM/Qwen-Image-2.1']['stars'],0)
        self.assertEqual(result['huggingface']['Qwen/Qwen-Image-Bench']['downloads'],101)
        self.assertEqual(result['github']['QwenLM/Qwen-SVG']['updated_at'],SEED['github']['QwenLM/Qwen-SVG']['updated_at'])

    def test_wrong_ids_and_invalid_api_counts_retain_snapshot(self):
        result=metrics.refresh(CONFIG,SEED,NOW,fetch=lambda url: b'{"full_name":"Wrong/Repo","downloads":null}',force=True)
        self.assertEqual(result['github']['QwenLM/Qwen-Image-2.1']['stars'],2336)
        self.assertEqual(result['huggingface']['Qwen/Qwen-Image-2.1']['downloads'],310925)

    def test_fresh_snapshots_skip_network(self):
        seed=copy.deepcopy(SEED)
        for entry in [seed['scholar'],*seed['github'].values(),*seed['huggingface'].values()]:
            entry['updated_at']=NOW
        def unexpected(url):
            self.fail('Fresh snapshots must not trigger network requests')
        metrics.refresh(CONFIG,seed,NOW,fetch=unexpected)

    def test_incomplete_article_list_is_not_published(self):
        result=metrics.refresh(CONFIG,SEED,NOW,fetch=lambda url:profile([('a','Only one row','8')]),force=True)
        self.assertEqual(result['scholar']['papers'],SEED['scholar']['papers'])
        self.assertEqual(result['scholar']['updated_at'],SEED['scholar']['updated_at'])

    def test_cache_rejects_wrong_profile_invalid_numbers_and_keeps_newer_values(self):
        metrics.validate_cache(json.loads((ROOT / "data/metrics.json").read_text()),CONFIG)
        metrics.validate_cache(SEED,CONFIG)
        for bad in [-1,True,'123']:
            candidate=copy.deepcopy(SEED)
            candidate['github']['QwenLM/Qwen-SVG']['stars']=bad
            with self.assertRaises(ValueError):metrics.validate_cache(candidate,CONFIG)
        candidate=copy.deepcopy(SEED);candidate['profile_id']='someone-else'
        with self.assertRaises(ValueError):metrics.validate_cache(candidate,CONFIG)
        candidate=copy.deepcopy(SEED)
        candidate['github']['QwenLM/Qwen-SVG'].update(stars=2000,updated_at=NOW)
        merged=metrics.combine_cache(SEED,candidate)
        self.assertEqual(merged['github']['QwenLM/Qwen-SVG']['stars'],2000)
        self.assertEqual(metrics.combine_cache(candidate,SEED)['github']['QwenLM/Qwen-SVG']['stars'],2000)


class ScholarRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.config = dict(CONFIG, github_repositories=[], huggingface_models=[])
        self.snapshot = {
            "profile_id": CONFIG["profile_id"], "updated_at": NOW,
            "totals": dict(SEED["scholar"]["totals"], citations=580),
            "papers": {key: {"title": paper["title"], "citations": paper["citations"]}
                       for key, paper in SEED["scholar"]["papers"].items()},
        }
        uid = CONFIG["papers"]["golden-noise"]["scholar_id"]
        self.snapshot["papers"][uid]["citations"] = 142

    def test_recovery_after_block_and_late_scheduled_job(self):
        failed = metrics.refresh(self.config, SEED, NOW, fetch=lambda url: b'challenge', force=True)
        self.assertEqual(failed["scholar"]["status"], "cached")
        def unexpected(url):
            self.fail("A verified same-day snapshot must not be replaced by another request")
        recovered = metrics.refresh(self.config, failed, NOW, fetch=unexpected, snapshot=self.snapshot)
        late = metrics.refresh(self.config, recovered, "2026-12-12T15:59:00+00:00",
                               fetch=unexpected, scheduled=True)
        self.assertEqual(late["scholar"]["status"], "ok")
        self.assertEqual(late["scholar"]["totals"]["citations"], 580)
        uid = CONFIG["papers"]["golden-noise"]["scholar_id"]
        self.assertEqual(late["scholar"]["papers"][uid]["citations"], 142)
        self.assertEqual(late["github"], SEED["github"])
        self.assertFalse(metrics.checked_today(late["scholar"], "2026-12-12T16:01:00+00:00"))

    def test_invalid_snapshots_cannot_replace_live_counts(self):
        for change in [{"profile_id": "someone-else"}, {"papers": {}},
                       {"totals": dict(self.snapshot["totals"], citations=0)},
                       {"updated_at": "2099-01-01T00:00:00+00:00"}]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                metrics.refresh(self.config, SEED, NOW, snapshot=dict(self.snapshot, **change))
        stale = dict(self.snapshot, updated_at="2020-12-11T01:00:00+00:00")
        result = metrics.refresh(self.config, SEED, NOW, snapshot=stale)
        self.assertEqual(result["scholar"], SEED["scholar"])

    def test_local_sync_dispatches_only_once_and_checks_publication(self):
        published = metrics.refresh(self.config, SEED, NOW, snapshot=self.snapshot)
        with patch.object(metrics, "published_cache", side_effect=[SEED, published, published]), \
             patch.object(metrics, "timestamp", return_value=NOW), \
             patch.object(metrics, "scholar_snapshot", return_value=self.snapshot) as fetch, \
             patch.object(sync_scholar, "dispatch") as send, patch("time.sleep"):
            sync_scholar.sync(self.config)
            sync_scholar.sync(self.config)
        fetch.assert_called_once()
        send.assert_called_once_with(self.snapshot)

    def test_no_dispatch_if_scholar_is_unavailable(self):
        with patch.object(metrics, "published_cache", return_value=SEED), \
             patch.object(metrics, "timestamp", return_value=NOW), \
             patch.object(metrics, "scholar_snapshot", side_effect=OSError("403")), \
             patch.object(sync_scholar, "dispatch") as send, self.assertRaises(OSError):
            sync_scholar.sync(self.config)
        send.assert_not_called()


class RenderingTests(unittest.TestCase):
    def test_citation_labels_and_existing_content(self):
        original=BeautifulSoup((ROOT/'index.html').read_text(),'html.parser')
        rendered=BeautifulSoup(metrics.render_html(str(original),CONFIG,SEED),'html.parser')
        self.assertEqual(len(rendered.select('.paper-citation')),len(CONFIG['papers']))
        self.assertEqual({a['data-paper-id'] for a in rendered.select('article.publication')}, set(CONFIG['papers']))
        unavailable = {badge.find_parent('article')['data-paper-id']
                       for badge in rendered.select('.paper-citation.is-unavailable')}
        self.assertEqual(unavailable, {'qwen-image-21', 'qwen-svg', 'smooth-initialization'})
        self.assertEqual(len(rendered.select('.paper-citation a')),len(CONFIG['papers'])-len(unavailable))
        self.assertEqual(rendered.select_one('[data-paper-id="da-dmd"] .paper-citation').get_text(),'0 citations')
        self.assertEqual(rendered.select_one('[data-paper-id="golden-noise"] .paper-citation').get_text(),'138 citations')
        self.assertEqual(rendered.select_one('[data-paper-id="qwen-layered-15"] .paper-citation').get_text(),'1 citation')
        self.assertEqual(rendered.select_one('#qwen-svg .project-meta strong').get_text(),'Contributor')
        self.assertIn('Contributor',rendered.select_one('#qwen-svg-paper .authors').get_text())
        self.assertIn('Technical Report 2026',rendered.select_one('#qwen-svg-paper .pub-meta').get_text())
        for old,new in zip(original.select('.publication'),rendered.select('.publication')):
            for selector in ['h3','.authors','.summary']:
                self.assertEqual(old.select_one(selector).get_text(),new.select_one(selector).get_text())
        # Rendering twice must not duplicate per-paper counts.
        rerendered=BeautifulSoup(metrics.render_html(str(rendered),CONFIG,SEED),'html.parser')
        self.assertEqual(len(rerendered.select('.paper-citation')),len(CONFIG['papers']))

    def test_daily_refresh_preserves_arena_snapshot(self):
        html = (ROOT / 'index.html').read_text()
        source = BeautifulSoup(html, 'html.parser')
        rendered = BeautifulSoup(metrics.render_html(html, CONFIG, SEED), 'html.parser')
        for version, lm_count in [('35', 3), ('30', 1), ('21', 2), ('20', 2)]:
            with self.subTest(version=version):
                selector = f'#qwen-image-{version} .arena-ranks'
                groups = rendered.select(selector)
                self.assertEqual(groups, source.select(selector))
                self.assertEqual(len(groups), 2)
                lm, aa = groups
                self.assertEqual(len(lm.select('a[href^="https://arena.ai/"]')), lm_count)
                self.assertEqual(len(aa.select('a[href^="https://artificialanalysis.ai/"]')), 2)
                self.assertEqual('Pro' in lm.p.get_text(), version in ('20', '30'))
                self.assertNotIn('Pro', aa.p.get_text())

    def test_failed_refresh_is_marked_without_falsely_advancing_dates(self):
        def fail(url):raise OSError('temporarily unavailable')
        data=metrics.refresh(CONFIG,SEED,NOW,fetch=fail,force=True)
        soup=BeautifulSoup(metrics.render_html((ROOT/'index.html').read_text(),CONFIG,data),'html.parser')
        self.assertIn('last available figures',soup.select_one('.citation-update-note').get_text())
        self.assertEqual(soup.select_one('.metrics-updated time')['datetime'],'2026-12-11')
        self.assertIn('last successful value',soup.select_one('#qwen-svg .project-stat')['title'])


if __name__=='__main__':
    unittest.main()
