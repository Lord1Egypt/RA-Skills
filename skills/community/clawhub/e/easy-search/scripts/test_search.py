#!/usr/bin/env python3
"""search.py 解析层的单元测试（全部用内联 HTML 夹具，不打网络）。

运行: python3 -m unittest test_search -v
夹具基于 2026-11 抓取的真实页面结构；引擎改版后先用 --diagnose 重建夹具。
"""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import search as S  # noqa: E402

BING_BLOCK = ('<li class="b_algo"><x/><h2 class=" b_topTitle"><a href="https://www.bing.com/ck/a?!&amp;&amp;p=abc'
              '&amp;u=a1aHR0cHM6Ly9leGFtcGxlLmNvbS9wYWdl&amp;ntb=1" h="ID=SERP,5224.1">'
              '<strong>测试</strong>页面标题</a></h2>'
              '<p class="b_lineclamp4 b_vtxt">这是<strong>摘要</strong>内容。</p></li>')

SOGOU_ANCHOR = ('<div class="vrwrap"><h3 class="vr-title "><a href="/link?url=abc123" target="_blank">'
                '新闻标题第一</a></h3><div class="text-layout">这里是摘要文本，包含<em>关键词</em>。</div></div>'
                '<div class="vrwrap"><h3 class="vr-title "><span>推广</span><a href="/link?url=ad456">广告标题</a>'
                '</h3><div class="ad-logo">广告</div></div>')

SO360_BLOCK = ('<li class="res-list"><h3 class="res-title"><a href="https://example.org/a" target="_blank">'
               '360结果标题</a></h3><p class="res-desc"><span class="res-list-summary">360摘要</span></p></li>'
               '<li class="res-list"><h3   class="res-title"><a href="https://www.so.com/link?m=xyz" target="_blank">'
               '跳转结果</a></h3></li>')

BAIDU_CONTAINER = ('<div class="result c-container new-pmd" tpl="se_com_default" mu="https://example.net/baike" id="1">'
                   '<h3 class="t ec_title"><a href="http://www.baidu.com/link?url=KZd42" target="_blank">'
                   '百度结果标题</a></h3><span class="content-right_8S3Zz">百度摘要文本。</span></div>'
                   '<div class="result c-container" mu="https://example.org/x" id="2">'
                   '<h3 class="t"><a href="https://www.baidu.com/baidu.php?url=ADCODE">推广标题</a></h3></div>')


class BingTest(unittest.TestCase):
    def test_decodes_u_param_and_extracts(self):
        res = S._extract_bing(BING_BLOCK)
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0]["url"], "https://example.com/page")
        self.assertEqual(res[0]["title"].replace(" ", ""), "测试页面标题")
        self.assertIn("摘要", res[0]["snippet"])

    def test_resolve_redirect_b64(self):
        url = "https://www.bing.com/ck/a?!&&p=x&u=a1" + "aHR0cHM6Ly9leGFtcGxlLmNvbS9wYWdl"
        self.assertEqual(S.resolve_redirect(url), "https://example.com/page")


class SogouTest(unittest.TestCase):
    def test_extracts_and_skips_ads(self):
        # 解包失败时保留跳转链接本身（不打网络：resolve 返回原链接）
        with mock.patch.object(S, "resolve_redirect", side_effect=lambda u, **k: u):
            res = S._extract_sogou(SOGOU_ANCHOR)
        titles = [r["title"] for r in res]
        self.assertIn("新闻标题第一", titles)
        self.assertNotIn("广告标题", titles)


class So360Test(unittest.TestCase):
    def test_direct_and_wrapped(self):
        with mock.patch.object(S, "resolve_redirect", return_value="https://example.org/wrapped"):
            res = S._extract_so360(SO360_BLOCK)
        self.assertEqual(res[0]["url"], "https://example.org/a")
        self.assertEqual(res[1]["url"], "https://example.org/wrapped")
        self.assertEqual(res[0]["snippet"], "360摘要")


class BaiduTest(unittest.TestCase):
    def test_uses_mu_attribute_and_skips_ads_and_own_pages(self):
        res = S._extract_baidu(BAIDU_CONTAINER)
        urls = [r["url"] for r in res]
        self.assertEqual(urls, ["https://example.net/baike"])  # 推广与无 mu 的被过滤

    def test_dedupe_keeps_first(self):
        items = [{"title": "a", "url": "https://x.com/p?utm=1", "snippet": ""},
                 {"title": "b", "url": "https://x.com/p?utm=2", "snippet": ""}]
        self.assertEqual(len(S._dedupe(items, 10)), 1)


class MaxResultsTest(unittest.TestCase):
    def test_hard_cap(self):
        ddgs_results = [{"title": "t", "url": f"https://a/{i}", "snippet": ""} for i in range(25)]
        with mock.patch.object(S, "get_best_available_engine", return_value=("duckduckgo", {})), \
             mock.patch.object(S, "HAS_DDGS", True), \
             mock.patch.object(S, "search_with_ddgs", return_value=(ddgs_results, None)), \
             mock.patch.object(S, "save_to_cache"):
            rep = S.search("q", engine="duckduckgo", max_results=99, use_cache=False)
        self.assertEqual(rep["total"], S.MAX_RESULTS)


class AggregationTest(unittest.TestCase):
    def test_normalize_url_strips_tracking_but_keeps_real_query(self):
        a = S.normalize_url("https://x.com/p?id=7&utm_source=a")
        b = S.normalize_url("https://x.com/p?utm_source=b&id=7")
        self.assertEqual(a, b)
        self.assertIn("id=7", a)

    def test_merge_ranks_multisource_first(self):
        per_engine = [
            ("bing", [{"title": "双源", "url": "https://e.com/p", "snippet": "来自必应"}]),
            ("baidu", [{"title": "单源", "url": "https://a.com/x", "snippet": ""},
                       {"title": "双源", "url": "https://e.com/p?utm_source=x", "snippet": ""}]),
        ]
        merged = S.merge_results(per_engine, 10)
        self.assertEqual(merged[0]["engines"], ["bing", "baidu"])
        self.assertEqual(merged[0]["snippet"], "来自必应")

    def test_build_links_preserves_operators(self):
        links = S.build_search_links(["bing-cn", "baidu", "sogou"], "site:github.com asyncio")
        self.assertIn("site:github.com", links["bing-cn"])
        self.assertTrue(links["bing-cn"].startswith("https://cn.bing.com/"))
        self.assertIn("%20", links["baidu"])

    def test_registry_counts(self):
        self.assertGreaterEqual(len(S.ENGINES), 16)
        self.assertEqual(len(S.VERTICAL_ENGINES), 9)
        self.assertIn("weixin", S.ENGINE_GROUPS)
        self.assertEqual(S.ENGINE_GROUPS["weixin"], "cn")

    def test_weixin_extractor(self):
        page = '<a href="https://mp.weixin.qq.com/s/abc123">公众号文章标题</a>'
        res = S._extract_weixin(page)
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0]["url"], "https://mp.weixin.qq.com/s/abc123")


class QueryIntentTest(unittest.TestCase):
    def test_parses_all_operators(self):
        i = S.parse_query_intent('site:github.com "asyncio" -tutorial filetype:md')
        self.assertEqual(i["sites"], ["github.com"])
        self.assertEqual(i["phrases"], ["asyncio"])
        self.assertEqual(i["excluded"], ["tutorial"])
        self.assertEqual(i["filetype"], "md")

    def test_chinese_query_is_tokenized(self):
        i = S.parse_query_intent("异步编程")
        self.assertIn("异步", i["keywords"])
        self.assertIn("步编", i["keywords"])

    def test_pure_operator_query_still_scores(self):
        i = S.parse_query_intent('site:github.com "asyncio"')
        item = {"title": "asyncio repo", "url": "https://github.com/a/b", "snippet": "asyncio"}
        self.assertGreater(S.relevance_score(i, item), 0)


class RelevanceRankingTest(unittest.TestCase):
    def test_authoritative_result_beats_spam_farm(self):
        per_engine = [("bing", [
            {"title": "内容聚合站 - 最新资讯汇总", "url": "https://spam-farm.example.com/hot",
             "snippet": "热门合集"},
            {"title": "Python asyncio 官方文档", "url": "https://docs.python.org/3/library/asyncio.html",
             "snippet": "asyncio 异步 I/O 官方文档"},
        ])]
        out = S.merge_results(per_engine, 5, "Python asyncio")
        self.assertIn("官方文档", out[0]["title"])

    def test_site_intent_boosts_target_domain(self):
        i = S.parse_query_intent("site:github.com asyncio")
        a = {"title": "asyncio repo", "url": "https://github.com/x/y", "snippet": "asyncio"}
        b = {"title": "asyncio article", "url": "https://blog.example.com/y", "snippet": "asyncio"}
        self.assertGreater(S.relevance_score(i, a), S.relevance_score(i, b))

    def test_excluded_term_is_penalized(self):
        i = S.parse_query_intent("asyncio -tutorial")
        a = {"title": "asyncio docs", "url": "https://docs.python.org/a", "snippet": "docs"}
        b = {"title": "asyncio tutorial", "url": "https://x.com/t", "snippet": "tutorial"}
        self.assertGreater(S.relevance_score(i, a), S.relevance_score(i, b))

    def test_ranking_is_stable_on_ties(self):
        items = [{"title": "a", "url": "https://x.com/1", "snippet": ""},
                 {"title": "b", "url": "https://x.com/2", "snippet": ""}]
        self.assertEqual([x["title"] for x in S.rank_by_relevance(items, {})], ["a", "b"])


class ParallelAggregationTest(unittest.TestCase):
    def test_failures_are_isolated(self):
        def fake(query, engine=None, **kwargs):
            if engine == "baidu":
                return {"error": "blocked"}
            return {"results": [{"title": engine, "url": f"https://{engine}.example.com/p",
                                 "snippet": engine}]}
        with mock.patch.object(S, "search", side_effect=fake):
            rep = S.search_multiple("q", ["bing", "baidu", "sogou"], parallel=True)
        self.assertTrue(rep["parallel"])
        self.assertIn("baidu", [f["engine"] for f in rep["engines_failed"]])
        self.assertEqual(len(rep["results"]), 2)

    def test_serial_mode_flag(self):
        with mock.patch.object(S, "search", return_value={"results": []}):
            rep = S.search_multiple("q", ["bing", "baidu"], parallel=False, delay=0)
        self.assertFalse(rep["parallel"])

    def test_aggregate_exposes_intent(self):
        with mock.patch.object(S, "search", return_value={"results": []}):
            rep = S.search_multiple("site:github.com asyncio", ["bing"], parallel=True)
        self.assertEqual(rep["intent"]["sites"], ["github.com"])


class VerticalResultTest(unittest.TestCase):
    def test_github_api_parsed_without_key(self):
        payload = json.dumps({"items": [
            {"full_name": "owner/repo", "html_url": "https://github.com/owner/repo",
             "description": "a repo"}]})
        with mock.patch.object(S, "fetch_html", return_value=(payload, None)):
            items, err = S.search_vertical("github", "test", 5)
        self.assertIsNone(err)
        self.assertEqual(items[0]["url"], "https://github.com/owner/repo")

    def test_vertical_failure_is_reported(self):
        with mock.patch.object(S, "fetch_html", return_value=(None, "network down")):
            items, err = S.search_vertical("github", "test", 5)
        self.assertEqual(items, [])
        self.assertEqual(err, "network down")


if __name__ == "__main__":
    unittest.main()
