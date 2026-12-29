# 扫描有序的节点、关系清单。只在内存保留 id 索引和当前文档，正文分流到临时文件。
BEGIN {
  root = ENVIRON["VIEW_TMP"]
  nodes = root "/nodes.jsonl"
  edges = root "/edges.jsonl"
  nodecontent = root "/node-content.jsonl"
  edgecontent = root "/edge-content.jsonl"
  stats = root "/stats"
  for (i = 1; i < 32; i++) escapes[sprintf("%c", i)] = sprintf("\\u%04x", i)
  escapes["\177"] = "\\u007f"
  escapes["\""] = "\\\""
  escapes["\\"] = "\\\\"
  escapes["\b"] = "\\b"
  escapes["\t"] = "\\t"
  escapes["\n"] = "\\n"
  escapes["\f"] = "\\f"
  escapes["\r"] = "\\r"
}

function fail(message) {
  print "错误: " message > "/dev/stderr"
  failed = 1
  exit 1
}

function escape(s, out) {
  while (match(s, /["\\\001-\037\177]/)) {
    out = out substr(s, 1, RSTART - 1) escapes[substr(s, RSTART, 1)]
    s = substr(s, RSTART + 1)
  }
  return out s
}

function quote(s) { return "\"" escape(s) "\"" }

function scalar(s, first, last) {
  sub(/^[^:]*:[ \t]*/, "", s)
  sub(/[ \t\r]+$/, "", s)
  first = substr(s, 1, 1)
  last = substr(s, length(s), 1)
  if (length(s) >= 2 && first == last && (first == "\"" || first == "'")) return substr(s, 2, length(s) - 2)
  return s
}

function scan(file, isnode, status, raw, line, lineno, id, label, type, src, dst, valid, body, key, output) {
  # 仅在 frontmatter 内提取字段；不把正文中的同名字段当作图数据。
  while ((status = (getline raw < file)) > 0) {
    body = body raw "\n"
    line = raw
    sub(/\r$/, "", line)
    if (++lineno == 1) {
      if (line != "---") break
      continue
    }
    if (line == "---") break
    if (line ~ /^id:/) id = scalar(line)
    else if (line ~ /^label:/) label = scalar(line)
    else if (line ~ /^type:/) type = scalar(line)
    else if (line ~ /^from:/) src = scalar(line)
    else if (line ~ /^to:/) dst = scalar(line)
    else if (line ~ /^valid_until:/) valid = scalar(line)
  }
  if (status < 0) fail("cannot read file: " quote(file))

  if (isnode) {
    nscan++
    if (id ~ /^[ \t\r]*$/) fail("empty node id: " quote(file))
    key = quote(id)
    if (key in included) fail("重复 node id: " key)
    included[key] = (nscan <= maxnodes)
    if (!included[key]) { close(file); return }
    nrender++
    if (label == "") label = id
    print "{\"id\":" key ",\"label\":" quote(label) ",\"group\":" quote(type) ",\"title\":" quote(label) "}" > nodes
    output = nodecontent
  } else {
    escan++
    src = quote(src)
    dst = quote(dst)
    if (!(src in included) || !(dst in included)) { dangling++; close(file); return }
    if (!included[src] || !included[dst] || erender >= maxedges) { limited++; close(file); return }
    erender++
    key = quote(file)
    if (valid != "" && valid != "null") type = type " (superseded)"
    print "{\"id\":" key ",\"from\":" src ",\"to\":" dst ",\"label\":" quote(type) "}" > edges
    output = edgecontent
  }

  # 跳过的文档不再读取正文；逐行转义，避免对长文档反复复制整串。
  printf "%s:\"%s", key, escape(body) > output
  while ((status = (getline raw < file)) > 0) {
    printf "%s\\n", escape(raw) > output
  }
  close(file)
  if (status < 0) fail("cannot read file: " key)
  print "\"" > output
}

{
  gsub(/%0A/, "\n")
  gsub(/%25/, "%")
  scan($0, FILENAME == ARGV[1])
}

function emit(file, row, status, separator) {
  close(file)
  while ((status = (getline row < file)) > 0) {
    printf "%s%s", separator, row
    separator = ","
  }
  close(file)
  if (status < 0) fail("cannot read payload: " file)
}

END {
  if (failed) exit 1
  nskip = nscan - nrender
  eskip = escan - erender
  partial = (nskip || limited) ? "true" : "false"
  printf "扫描统计: nodes scanned=%d rendered=%d skipped=%d; edges scanned=%d rendered=%d skipped=%d dangling=%d limited=%d; partial=%s\n", nscan, nrender, nskip, escan, erender, eskip, dangling, limited, partial > stats
  printf "{\"version\":1,\"meta\":{\"branch\":%s,\"badge\":%s,", quote(ENVIRON["VIEW_BRANCH"]), quote(ENVIRON["VIEW_BADGE"])
  printf "\"partial\":%s,\"limits\":{\"nodes\":%d,\"edges\":%d},", partial, maxnodes, maxedges
  printf "\"nodes\":{\"scanned\":%d,\"rendered\":%d,\"skipped\":%d},", nscan, nrender, nskip
  printf "\"edges\":{\"scanned\":%d,\"rendered\":%d,\"skipped\":%d,\"dangling\":%d,\"limited\":%d}},", escan, erender, eskip, dangling, limited
  printf "\"nodes\":["
  emit(nodes)
  printf "],\"edges\":["
  emit(edges)
  printf "],\"contents\":{\"nodes\":{"
  emit(nodecontent)
  printf "},\"edges\":{"
  emit(edgecontent)
  printf "}}}"
}
