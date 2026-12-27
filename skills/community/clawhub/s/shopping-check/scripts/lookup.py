"""Prepare public shopping lookups, without sending input or resolving short links."""
import argparse
import json
import re
from urllib.parse import parse_qsl, quote, urlsplit


def numeric(pairs, field, optional=False):
    keys = {"skuid", "sku_id"} if field == "skuId" else {field.lower()}
    values = [value for key, value in pairs if key.lower() in keys]
    if optional and not values:
        return None
    if len(values) != 1 or not re.fullmatch("[0-9]+", values[0]):
        raise ValueError(f"{field} 缺失、重复或格式异常")
    return values[0]


def prepare(value):
    value = value.strip()
    if not value or any(ord(c) < 32 for c in value):
        raise ValueError("请输入单行名称或商品直链")
    parsed = urlsplit(value)
    if not parsed.scheme and not parsed.netloc:
        if re.search(r"://|[/?&=#]|(?:^|\s)[a-z0-9.-]+\.(com|cn)\b", value, re.I):
            raise ValueError("请先分开分享文案和商品直链，勿搜索私有参数")
        query = quote(value, safe="")
        return dict(status="search_only", query=value, public_search=[
            "https://search.jd.com/Search?keyword=" + query,
            "https://s.taobao.com/search?q=" + query])
    if parsed.scheme not in ("http", "https") or parsed.netloc.lower() != parsed.hostname:
        raise ValueError("只处理商城标准商品链接")
    host = parsed.hostname
    jd = re.fullmatch(r"/([0-9]+)\.html|/product/([a-zA-Z0-9_-]+)\.html", parsed.path)
    if host == "item.jd.com" and jd:
        pairs = parse_qsl(parsed.query, keep_blank_values=True, max_num_fields=100)
        if any(k.lower() in {"id","skuid","sku_id"} for k, _ in pairs):
            raise ValueError("京东链接含额外商品编号，请确认目标 SKU")
        return dict(status="link_only", platform="京东", url="https://item.jd.com" + parsed.path,
                    sku_id=jd[1], public_id=jd[2])
    if host in ("item.taobao.com", "detail.tmall.com") and parsed.path == "/item.htm":
        pairs = parse_qsl(parsed.query, keep_blank_values=True, max_num_fields=100)
        item = numeric(pairs, "id")
        sku = numeric(pairs, "skuId", optional=True)
        url = f"https://{host}/item.htm?id={item}"
        if sku:
            url += "&skuId=" + sku
        return dict(status="link_only", platform="淘宝" if host == "item.taobao.com" else "天猫",
                    url=url, item_id=item, sku_id=sku)
    raise ValueError("未识别直链，请改用公开型号或已展开的京东、淘宝、天猫商品详情链接")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("item")
    try:
        print(json.dumps(prepare(parser.parse_args().item), ensure_ascii=False, indent=2))
    except ValueError as e:
        parser.error(str(e))
