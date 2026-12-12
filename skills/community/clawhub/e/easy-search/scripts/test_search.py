#!/usr/bin/env python3
"""search.py 解析层的单元测试（全部用内联 HTML 夹具，不打网络）。

运行: python3 -m unittest test_search -v
夹具基于 2026-11 抓取的真实页面结构；引擎改版后先用 --diagnose 重建夹具。
"""
import io
import json
import os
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


class UsabilityFixTest(unittest.TestCase):
    """Regressions for the four 'not usable' findings from the 2026-11-30 live test."""

    def test_clean_snippet_strips_embedded_json(self):
        raw = ('新一代模型 Kimi K3参数规模达2.8万亿,标志着迈出新的一步。 '
               '"}],"clamp":2}],"isSingleLine":false},"isPc":true,"summarySpan":12,')
        cleaned = S.clean_snippet(raw)
        self.assertNotIn("clamp", cleaned)
        self.assertNotIn("isSingleLine", cleaned)
        self.assertIn("Kimi K3", cleaned)

    def test_clean_snippet_keeps_plain_text(self):
        self.assertEqual(S.clean_snippet("  普通  摘要  文本  "), "普通 摘要 文本")

    def test_language_bonus_prefers_local_engines(self):
        self.assertGreater(S.language_bonus("baidu", "zh"), S.language_bonus("bing", "zh"))
        self.assertGreater(S.language_bonus("bing", "en"), S.language_bonus("sogou", "en"))

    def test_engine_score_explicit_region_still_wins(self):
        self.assertGreater(S.engine_score("baidu", "auto", "zh"),
                           S.engine_score("bing", "auto", "zh"))
        # An explicit --region cn must override the language heuristic.
        self.assertGreater(S.engine_score("bing", "cn", "zh"),
                           S.engine_score("baidu", "cn", "zh"))

    def test_auto_selection_follows_query_language(self):
        healthy = {e: {"healthy": True, "response_time": 0.1, "method": "html"}
                   for e in ("bing", "baidu", "sogou", "so360")}
        with mock.patch.object(S, "ENGINE_HEALTH_CACHE",
                               {"last_check": S.time.time(), "ttl": 300, "data": healthy,
                                "best_engine": None}):
            zh, _ = S.get_best_available_engine(lang="zh")
            en, _ = S.get_best_available_engine(lang="en")
        self.assertEqual(zh, "baidu")
        self.assertEqual(en, "bing")

    def test_site_operator_is_a_hard_filter(self):
        intent = S.parse_query_intent("site:github.com asyncio")
        items = [
            {"title": "repo", "url": "https://github.com/a/b", "snippet": "asyncio"},
            {"title": "blog", "url": "https://blog.example.com/a", "snippet": "asyncio"},
        ]
        self.assertEqual(len(S.apply_intent_filters(items, intent)), 1)

    def test_filetype_operator_is_a_hard_filter(self):
        intent = S.parse_query_intent("RAG filetype:pdf")
        items = [
            {"title": "paper", "url": "https://x.com/a/report.pdf", "snippet": ""},
            {"title": "html", "url": "https://x.com/a/report.html", "snippet": ""},
        ]
        self.assertEqual([x["title"] for x in S.apply_intent_filters(items, intent)], ["paper"])

    def test_excluded_operator_drops_hits(self):
        intent = S.parse_query_intent("asyncio -tutorial")
        items = [
            {"title": "docs", "url": "https://docs.python.org/a", "snippet": "docs"},
            {"title": "tutorial", "url": "https://x.com/t", "snippet": "tutorial"},
        ]
        self.assertEqual([x["title"] for x in S.apply_intent_filters(items, intent)], ["docs"])

    def test_serp_and_bare_homepage_are_filtered(self):
        items = [
            {"title": "搜索结果", "url": "https://tv.360kan.com/s?q=python", "snippet": ""},
            {"title": "ChatGPT", "url": "https://chatgpt.com/",
             "snippet": "We couldn't load your remembered accounts. You can still log in below"},
            {"title": "真实文章", "url": "https://example.com/article/1", "snippet": "正文"},
        ]
        self.assertEqual([x["title"] for x in S.apply_intent_filters(items, None)], ["真实文章"])

    def test_merge_results_applies_hard_filters(self):
        per_engine = [("bing", [
            {"title": "github repo", "url": "https://github.com/a/b", "snippet": "asyncio"},
            {"title": "blog post", "url": "https://blog.example.com/a", "snippet": "asyncio"},
        ])]
        merged = S.merge_results(per_engine, 5, "site:github.com asyncio")
        self.assertEqual(len(merged), 1)
        self.assertIn("github.com", merged[0]["url"])

    def test_site_github_auto_injects_vertical_api(self):
        with mock.patch.object(S, "search", return_value={"results": []}), \
             mock.patch.object(S, "search_vertical", return_value=(
                 [{"title": "repo", "url": "https://github.com/a/b", "snippet": "asyncio"}], None)):
            rep = S.search_multiple("site:github.com asyncio", ["bing"], parallel=True)
        self.assertIn("github", rep["engines"])
        self.assertEqual(rep["total"], 1)
        self.assertIn("github.com", rep["results"][0]["url"])

    def test_single_engine_exposes_both_count_fields(self):
        with mock.patch.object(S, "search_with_html",
                               return_value=([{"title": "a", "url": "https://x.com/1",
                                               "snippet": "text"}], None)), \
             mock.patch.object(S, "save_to_cache"):
            rep = S.search("hello", engine="bing", use_cache=False)
        self.assertEqual(rep["total"], rep["result_count"])
        self.assertEqual(rep["total"], 1)

    def test_aggregate_exposes_both_count_fields(self):
        with mock.patch.object(S, "search", return_value={"results": [
                {"title": "a", "url": "https://x.com/1", "snippet": "text"}]}):
            rep = S.search_multiple("hello", ["bing", "baidu"], parallel=True)
        self.assertEqual(rep["total"], rep["result_count"])


class AggregateExitCodeTest(unittest.TestCase):
    """v1.4.3: aggregate must fail loudly when every engine fails."""

    def test_all_failed_has_top_level_error(self):
        with mock.patch.object(S, "search", return_value={"error": "blocked"}):
            rep = S.search_multiple("q", ["bing", "baidu"], parallel=True)
        self.assertIn("error", rep)
        self.assertEqual(rep["result_count"], 0)
        self.assertEqual(rep["total"], 0)
        self.assertEqual(len(rep["engines_failed"]), 2)

    def test_any_result_keeps_no_error(self):
        def fake(query, engine=None, **kwargs):
            if engine == "baidu":
                return {"error": "blocked"}
            return {"results": [{"title": "ok", "url": "https://bing.example.com/p",
                                 "snippet": "text"}]}

        with mock.patch.object(S, "search", side_effect=fake):
            rep = S.search_multiple("q", ["bing", "baidu"], parallel=True)
        self.assertNotIn("error", rep)
        self.assertEqual(rep["total"], 1)
        self.assertEqual(len(rep["engines_failed"]), 1)


class IntitleRankingTest(unittest.TestCase):
    """v1.4.3: intitle is parsed/scored, filetype re-ranks in single-engine mode."""

    def test_parses_intitle_without_leaking_keyword(self):
        i = S.parse_query_intent("intitle:asyncio tutorial")
        self.assertEqual(i["intitles"], ["asyncio"])
        self.assertNotIn("intitle", i["keywords"])
        self.assertIn("tutorial", i["keywords"])

    def test_intitle_boosts_title_over_snippet_only(self):
        i = S.parse_query_intent("intitle:asyncio tutorial")
        a = {"title": "asyncio official docs", "url": "https://docs.python.org/a", "snippet": "docs"}
        b = {"title": "Generic tutorial page", "url": "https://x.com/b", "snippet": "asyncio tutorial"}
        self.assertGreater(S.relevance_score(i, a), S.relevance_score(i, b))

    def test_filetype_participates_in_score(self):
        i = S.parse_query_intent("RAG filetype:pdf")
        a = {"title": "paper", "url": "https://x.com/a/report.pdf", "snippet": ""}
        b = {"title": "paper", "url": "https://x.com/a/report.html", "snippet": ""}
        self.assertGreater(S.relevance_score(i, a), S.relevance_score(i, b))

    def test_single_engine_reranks_on_filetype_or_intitle(self):
        hits = [{"title": "a", "url": "https://x.com/a/report.pdf", "snippet": ""},
                {"title": "b", "url": "https://x.com/b/report.pdf", "snippet": ""}]
        with mock.patch.object(S, "search_with_html", return_value=(hits, None)), \
             mock.patch.object(S, "rank_by_relevance", wraps=S.rank_by_relevance) as rank, \
             mock.patch.object(S, "save_to_cache"):
            S.search("RAG filetype:pdf", engine="bing", use_cache=False, auto_fallback=False)
        self.assertEqual(rank.call_count, 1)

        with mock.patch.object(S, "search_with_html", return_value=(hits, None)), \
             mock.patch.object(S, "rank_by_relevance", wraps=S.rank_by_relevance) as rank, \
             mock.patch.object(S, "save_to_cache"):
            S.search("intitle:report RAG", engine="bing", use_cache=False, auto_fallback=False)
        self.assertEqual(rank.call_count, 1)


class OutputLanguageTest(unittest.TestCase):
    """v1.4.3: md/simple labels follow EASYSEARCH_LANG, not hard-coded Chinese."""

    SAMPLE = {
        "query": "中文查询",
        "engine": "bing",
        "results": [{"title": "结果标题", "url": "https://x.com/1",
                     "snippet": "摘要", "engines": ["bing"]}],
        "search_links": {"bing": "https://www.bing.com/search?q=x"},
    }

    def test_markdown_uses_english_labels_when_en(self):
        with mock.patch.dict(os.environ, {"EASYSEARCH_LANG": "en"}):
            out = S.format_markdown(dict(self.SAMPLE))
        self.assertIn("Search Results", out)
        self.assertIn("Sources", out)
        self.assertIn("Search links", out)
        self.assertNotIn("搜索结果", out)
        self.assertNotIn("来源", out)

    def test_markdown_uses_chinese_labels_when_zh(self):
        sample = dict(self.SAMPLE, query="python asyncio")
        with mock.patch.dict(os.environ, {"EASYSEARCH_LANG": "zh"}):
            out = S.format_markdown(sample)
        self.assertIn("搜索结果", out)
        self.assertIn("来源", out)
        self.assertIn("搜索链接", out)
        self.assertNotIn("Search Results", out)

    def test_simple_uses_english_labels_when_en(self):
        with mock.patch.dict(os.environ, {"EASYSEARCH_LANG": "en"}):
            out = S.format_simple(dict(self.SAMPLE))
        self.assertIn("Search links", out)
        self.assertIn("Sources", out)
        self.assertNotIn("搜索链接", out)

    def test_error_labels_are_localized(self):
        sample = dict(self.SAMPLE, error="blocked", hint="check proxy")
        with mock.patch.dict(os.environ, {"EASYSEARCH_LANG": "en"}):
            out = S.format_markdown(sample)
        self.assertIn("**Error**", out)
        self.assertIn("**Hint**", out)


class ProxyHintTest(unittest.TestCase):
    """v1.4.3: proxy advice only for real transport failures."""

    NO_PROXY = {k: "" for k in
                ("ALL_PROXY", "HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy")}

    def test_filtered_empty_result_has_no_proxy_hint(self):
        hits = [{"title": "blog", "url": "https://blog.example.com/a", "snippet": "x"}]
        with mock.patch.dict(os.environ, self.NO_PROXY), \
             mock.patch.object(S, "search_with_html", return_value=(hits, None)), \
             mock.patch.object(S, "save_to_cache"):
            rep = S.search("site:github.com x", engine="bing", use_cache=False,
                           auto_fallback=False)
        self.assertIn("error", rep)
        self.assertNotIn("hint", rep)

    def test_parse_miss_has_no_proxy_hint(self):
        with mock.patch.dict(os.environ, self.NO_PROXY), \
             mock.patch.object(S, "search_with_html",
                               return_value=([], "未解析到结果（页面结构变化或地区重定向）")):
            rep = S.search("hello", engine="bing", use_cache=False, auto_fallback=False)
        self.assertIn("error", rep)
        self.assertNotIn("hint", rep)

    def test_timeout_keeps_proxy_hint(self):
        with mock.patch.dict(os.environ, self.NO_PROXY), \
             mock.patch.object(S, "search_with_html",
                               return_value=([], "connection timed out")):
            rep = S.search("hello", engine="bing", use_cache=False, auto_fallback=False)
        self.assertIn("hint", rep)
        self.assertIn("proxy", rep["hint"].lower())


class CLIE2ETest(unittest.TestCase):
    """CLI 端到端测试：全部 mock，不发真实网络请求；断言 stdout 是纯净 JSON。"""

    def _run_cli(self, argv, env=None):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(sys, "argv", ["search.py"] + argv), \
             mock.patch("sys.stdout", out), mock.patch("sys.stderr", err), \
             mock.patch.dict(os.environ, env or {}, clear=False):
            try:
                S.main()
                code = 0
            except SystemExit as exc:
                code = exc.code
        return code, out.getvalue(), err.getvalue()

    def test_cli_aggregate_all_failed_exits_1_with_pure_json(self):
        with mock.patch.object(S, "search", return_value={"error": "blocked"}):
            code, out, err = self._run_cli(
                ["q", "--engines", "bing,baidu", "--format", "json", "--no-cache"])
        self.assertEqual(code, 1)
        payload = json.loads(out)  # stdout 必须是纯 JSON，诊断不混入
        self.assertIn("error", payload)
        self.assertEqual(payload["result_count"], 0)
        self.assertEqual(len(payload["engines_failed"]), 2)

    def test_cli_aggregate_partial_success_exits_0(self):
        def fake(query, engine=None, **kwargs):
            if engine == "baidu":
                return {"error": "blocked"}
            return {"results": [{"title": "ok", "url": "https://bing.example.com/p",
                                 "snippet": "text"}]}

        with mock.patch.object(S, "search", side_effect=fake):
            code, out, _ = self._run_cli(
                ["q", "--engines", "bing,baidu", "--format", "json", "--no-cache"])
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertNotIn("error", payload)
        self.assertEqual(payload["result_count"], 1)

    def test_cli_markdown_language_follows_env(self):
        sample = {"query": "中文查询", "engine": "bing", "results": [
            {"title": "标题", "url": "https://x.com/1", "snippet": "摘要"}]}
        with mock.patch.object(S, "search", return_value=dict(sample)):
            code_en, out_en, _ = self._run_cli(
                ["中文查询", "--engine", "bing", "--format", "md", "--no-cache"],
                env={"EASYSEARCH_LANG": "en"})
            code_zh, out_zh, _ = self._run_cli(
                ["python asyncio", "--engine", "bing", "--format", "md", "--no-cache"],
                env={"EASYSEARCH_LANG": "zh"})
        self.assertEqual((code_en, code_zh), (0, 0))
        self.assertIn("Search Results", out_en)
        self.assertNotIn("搜索结果", out_en)
        self.assertIn("搜索结果", out_zh)
        self.assertNotIn("Search Results", out_zh)

    def test_cli_intitle_reranks(self):
        hits = [
            {"title": "Generic tutorial page", "url": "https://a.example.com/1",
             "snippet": "asyncio tutorial"},
            {"title": "asyncio official docs", "url": "https://b.example.com/2",
             "snippet": "reference"},
        ]
        with mock.patch.object(S, "search_with_html", return_value=(hits, None)), \
             mock.patch.object(S, "save_to_cache"):
            code, out, _ = self._run_cli(
                ["intitle:asyncio tutorial", "--engine", "bing",
                 "--format", "json", "--no-cache"])
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertIn("asyncio", payload["results"][0]["title"])


if __name__ == "__main__":
    unittest.main()
