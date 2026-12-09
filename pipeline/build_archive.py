#!/usr/bin/env python3
"""Maintain the append-only card archive and emit archive-data.js.

news_data.json only carries today + the last 5 deck days per section, so the
site forgets everything older. This script keeps `pipeline/archive.json` — a
permanent, teaser-level record of every card ever published (date, headline,
body, source, url, accent, image; NEVER the premium `full` payload) — and
emits `archive-data.js` (window.AX_ARCHIVE) for the /archive.html page.

Usage:
    python3 pipeline/build_archive.py                # fold current news_data in, emit JS
    python3 pipeline/build_archive.py --backfill     # also replay the full git
                                                     # history of news_data.json first

Idempotent, append-only, earliest-wins: a (section, id) or (section, url)
already in the archive keeps its original date and copy on re-runs.
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

from i18n_text import LANGS, flatten

SECTION_ORDER = ["design", "marketing", "develop", "music", "movies", "games",
                 "books", "gadgets", "science", "medicine", "politics"]
SECTION_LABELS = {"design": "Design", "marketing": "Marketing", "develop": "Develop", "music": "Music",
                  "movies": "Movies", "games": "Games", "books": "Books",
                  "gadgets": "Gadgets", "science": "Science",
                  "medicine": "Medicine", "politics": "Politics"}

KEEP = ("id", "headline", "body", "tool", "source", "url", "accent", "motif",
        "image", "source_lang")


def iter_day_cards(data):
    """Yield (date, section, card) for every dated card in a news_data dict.
    Accepts both the sectioned schema and the old design-only {today, days}."""
    sections = data.get("sections")
    if sections is None:
        sections = {"design": {"today": data.get("today") or {},
                    "days": data.get("days", [])}}
    for sec, s in sections.items():
        today = s.get("today") or {}
        entries = list(s.get("days", []))
        if today.get("date"):
            entries.append(today)
        for day in entries:
            date = day.get("date")
            if not date:
                continue
            for card in day.get("cards", []):
                yield date, sec, card


def teaser(card):
    """Strip a card to archive fields — the premium `full` payload must never
    reach the public archive (in any language)."""
    rec = {k: card.get(k) for k in KEEP if card.get(k) is not None}
    if card.get("text"):
        rec["text"] = {l: {k: t[k] for k in ("headline", "body") if t.get(k)}
                       for l, t in card["text"].items() if l != "_src"}
    return rec


def fold(archive, data, fulls=None):
    """Merge one news_data dict into the archive index. Earliest-wins on
    (section, id) and (section, url). Returns number of new cards.
    When `fulls` (dict) is given, also collect each card's premium `full`
    blocks keyed "section/id" — replays newest-last, so the newest version
    of a full wins."""
    by_id = {(c["section"], c["id"]): c for c in archive}
    by_url = {(c["section"], c.get("url")): c for c in archive if c.get("url")}
    added = 0
    for date, sec, card in iter_day_cards(data):
        cid, url = card.get("id"), card.get("url")
        if not cid:
            continue
        if fulls is not None:
            blocks = (card.get("full") or {}).get("blocks")
            if blocks:
                fulls[f"{sec}/{cid}"] = {"blocks": blocks}
        old = by_id.get((sec, cid)) or (url and by_url.get((sec, url)))
        if old:
            if date < old["date"]:  # earliest-wins if history replays out of order
                old["date"] = date
            fresh = teaser(card)
            for k in ("text", "source_lang"):
                if fresh.get(k) and not old.get(k):
                    old[k] = fresh[k]
            continue
        rec = teaser(card)
        rec["date"], rec["section"] = date, sec
        archive.append(rec)
        by_id[(sec, cid)] = rec
        if url:
            by_url[(sec, url)] = rec
        added += 1
    return added


def backfill(archive, fulls=None):
    """Replay every committed revision of news_data.json, oldest first."""
    rel = "pipeline/news_data.json"
    shas = subprocess.run(
        ["git", "log", "--reverse", "--format=%H", "--", rel],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout.split()
    total = 0
    for sha in shas:
        blob = subprocess.run(["git", "show", f"{sha}:{rel}"], cwd=ROOT,
                              capture_output=True, text=True)
        if blob.returncode != 0:
            continue
        try:
            data = json.loads(blob.stdout)
        except json.JSONDecodeError:
            continue
        total += fold(archive, data, fulls)
    return total, len(shas)


def merge_premium_fulls(fulls, prem_path):
    """Fold history-recovered fulls into the cumulative premium/full.json —
    setdefault only: an entry build_data.py already stashed (the current,
    authoritative version) is never overwritten. Returns the merged key set."""
    merged = {}
    if os.path.exists(prem_path):
        try:
            with open(prem_path, encoding="utf-8") as f:
                old = json.load(f)
            merged = dict(old.get("cards", old) or {})
        except (json.JSONDecodeError, OSError):
            merged = {}
    for k, v in fulls.items():
        merged.setdefault(k, v)
    os.makedirs(os.path.dirname(prem_path), exist_ok=True)
    with open(prem_path, "w", encoding="utf-8") as f:
        json.dump({"cards": merged}, f, ensure_ascii=False, indent=2)
    return set(merged.keys())


def prune_missing_images(archive):
    """An image path that no longer exists in the tree renders a broken tile —
    null it so the page falls back to the accent placeholder."""
    for c in archive:
        img = c.get("image")
        if img and not os.path.exists(os.path.join(ROOT, img)):
            c["image"] = None


def to_js(archive, lang="ko"):
    cards = sorted(archive, key=lambda c: (c["date"], c["section"], c["id"]),
                   reverse=True)
    cards = [flatten(c, lang) for c in cards]
    dump = lambda o: json.dumps(o, ensure_ascii=False, indent=1)
    return ("// GENERATED by pipeline/build_archive.py — do not edit.\n"
            "(function () {\n"
            "  window.AX_ARCHIVE = " + dump(cards) + ";\n" +
            "  window.AX_ARCHIVE_SECTIONS = " + dump(
                [{"key": s, "label": SECTION_LABELS[s]} for s in SECTION_ORDER]) + ";\n"
            "})();\n").replace("</", "<\\/")


# --- knowledge graph ---------------------------------------------------------
# Edges = shared rare keywords. A term only creates edges when its document
# frequency sits in [DF_MIN, DF_MAX]: below, it links nothing; above, it is a
# stopword in disguise ("디자인", "생성형") and would wire the whole graph
# into one hairball.
DF_MIN, DF_MAX = 2, 25
TOP_EDGES_PER_NODE = 6

STOP_EN = {
    "ai", "the", "and", "for", "with", "from", "that", "this", "its", "new",
    "how", "why", "what", "when", "who", "are", "was", "has", "have", "had",
    "can", "will", "not", "but", "into", "over", "more", "all", "one", "two",
    "out", "their", "your", "you", "our", "now", "gets", "get", "use", "uses",
}
STOP_KO = {
    "인공지능", "공개", "발표", "출시", "지원", "기능", "모델", "도구", "사용",
    "적용", "시작", "이제", "위해", "통해", "대한", "함께", "지금", "오늘",
    "이번", "새로운", "처음", "가장", "직접", "방법", "이유", "결과", "공식",
}
JOSA = ("으로부터", "에서는", "으로는", "이라는", "라는", "에서", "에게", "으로",
        "까지", "부터", "라고", "이란", "와의", "과의", "은", "는", "이", "가",
        "을", "를", "에", "의", "도", "로", "와", "과", "만")

_TOKEN_RE = None


def _tokens(text):
    """English words kept lowercase, Korean tokens with a trailing particle
    stripped; predicates (…다) and stopwords dropped."""
    global _TOKEN_RE
    import re
    if _TOKEN_RE is None:
        _TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9&.+\-]+|[가-힣]{2,}")
    out = set()
    for tok in _TOKEN_RE.findall(text):
        if tok[0].isascii():
            t = tok.lower().strip(".-+&")
            if len(t) >= 2 and t not in STOP_EN and not t.isdigit():
                out.add(t)
            continue
        t = tok
        for j in JOSA:  # longest josa first (tuple is ordered that way)
            if t.endswith(j) and len(t) - len(j) >= 2:
                t = t[: len(t) - len(j)]
                break
        if len(t) >= 2 and not t.endswith("다") and t not in STOP_KO:
            out.add(t)
    return out


def _terms(card):
    """Keyword candidates from the card's own text UNION its English translation.

    Taking the English text alone when it exists split the graph in two: cards
    that had been translated shared English terms with each other, cards that
    had not shared Korean terms with each other, and the two vocabularies barely
    overlap — only 2.2% of edges crossed between the groups, against the ~34%
    expected if language did not matter. The force layout then pushed them into
    two visibly separate lumps. Reading both texts restores the bridge (26.5%)
    and, more importantly, makes the graph's shape independent of how far the
    translation backfill happens to have progressed."""
    def body(src):
        return (src.get("headline") or "").replace("\n", " ") + " " + (src.get("body") or "")
    out = _tokens(body(card))
    en = (card.get("text") or {}).get("en")
    if en:
        out |= _tokens(body(en))
    return out


def build_graph(archive):
    """Nodes = every archived card; links = shared-keyword pairs, trimmed to
    each node's strongest TOP_EDGES_PER_NODE."""
    key = lambda c: c["section"] + "/" + c["id"]
    term_docs = {}
    for c in archive:
        for t in _terms(c):
            term_docs.setdefault(t, []).append(key(c))

    weights = {}   # (a,b) sorted pair -> weight
    reasons = {}   # (a,b) -> [terms]
    for t, docs in term_docs.items():
        df = len(docs)
        if not (DF_MIN <= df <= DF_MAX):
            continue
        idf = 1.0 / df
        for i in range(df):
            for j in range(i + 1, df):
                pair = (docs[i], docs[j]) if docs[i] < docs[j] else (docs[j], docs[i])
                weights[pair] = weights.get(pair, 0.0) + idf
                r = reasons.setdefault(pair, [])
                if len(r) < 4:
                    r.append(t)

    # keep an edge only if it ranks in the top-N of either endpoint
    per_node = {}
    for pair, w in weights.items():
        for end in pair:
            per_node.setdefault(end, []).append((w, pair))
    keep = set()
    for end, lst in per_node.items():
        lst.sort(reverse=True)
        for w, pair in lst[:TOP_EDGES_PER_NODE]:
            keep.add(pair)

    degree = {}
    links = []
    for pair in keep:
        a, b = pair
        degree[a] = degree.get(a, 0) + 1
        degree[b] = degree.get(b, 0) + 1
        links.append({"source": a, "target": b,
                      "w": round(weights[pair], 3), "kw": reasons[pair]})
    links.sort(key=lambda l: (l["source"], l["target"]))

    nodes = [{
        "id": key(c),
        "label": (c.get("headline") or "").split("\n")[0],
        "section": c["section"], "accent": c.get("accent"),
        "date": c["date"], "url": c.get("url"),
        "val": 1 + degree.get(key(c), 0),
    } for c in sorted(archive, key=lambda c: (c["date"], c["section"], c["id"]))]
    return {"nodes": nodes, "links": links}


LAYOUT_TICKS = 150   # 3d-force-graph의 warmupTicks(60) + cooldownTicks(90) — 예전 화면이 멈추던 자리와 같은 모양


def _node_bin():
    """cron(launchd)은 PATH가 짧다. nvm 아래 node까지 찾아 본다."""
    import glob
    import shutil
    found = shutil.which("node")
    if found:
        return found
    cands = sorted(glob.glob(os.path.expanduser("~/.nvm/versions/node/*/bin/node")))
    return cands[-1] if cands else None


def layout_graph(graph, ticks=LAYOUT_TICKS):
    """노드마다 x·y·z를 붙인다(pipeline/graph_layout.mjs, d3-force-3d). 실패하면 좌표 없이
    두고 False — 앱은 좌표가 없으면 예전처럼 브라우저에서 시뮬레이션을 돌린다."""
    node = _node_bin()
    if not node:
        print("graph layout: node 없음 — 좌표 없이 낸다", file=sys.stderr)
        return False
    payload = json.dumps({"ids": [n["id"] for n in graph["nodes"]],
                          "links": [[l["source"], l["target"]] for l in graph["links"]],
                          "ticks": ticks})
    env = {k: v for k, v in os.environ.items() if k != "NODE_OPTIONS"}
    try:
        r = subprocess.run([node, os.path.join(HERE, "graph_layout.mjs")], input=payload,
                           capture_output=True, text=True, timeout=300, env=env)
        pos = json.loads(r.stdout) if r.returncode == 0 else None
    except (subprocess.TimeoutExpired, ValueError, OSError) as e:
        pos = None
        r = None
        print(f"graph layout 실패: {e}", file=sys.stderr)
    if not pos or len(pos) != len(graph["nodes"]):
        if r is not None:
            print(f"graph layout 실패 rc={r.returncode}: {r.stderr[-400:]}", file=sys.stderr)
        return False
    for n in graph["nodes"]:
        n["x"], n["y"], n["z"] = pos[n["id"]]
    return True


def graph_to_js(graph):
    dump = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    return ("// GENERATED by pipeline/build_archive.py — do not edit.\n"
            "(function () {\n"
            "  window.AX_GRAPH = " + dump(graph) + ";\n"
            "})();\n").replace("</", "<\\/")


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--backfill", action="store_true",
                    help="replay the git history of news_data.json first")
    ap.add_argument("--archive", default=os.path.join(HERE, "archive.json"))
    ap.add_argument("--news", default=os.path.join(HERE, "news_data.json"))
    ap.add_argument("--out", default=os.path.join(ROOT, "archive-data.js"))
    ap.add_argument("--graph-out", default=os.path.join(ROOT, "archive-graph.js"))
    ap.add_argument("--premium", default=os.path.join(ROOT, "premium", "full.json"))
    a = ap.parse_args(argv)

    archive = []
    if os.path.exists(a.archive):
        archive = json.load(open(a.archive, encoding="utf-8"))["cards"]

    picked_up = 0
    fulls = {}
    if a.backfill:
        picked_up, revs = backfill(archive, fulls)
        print(f"backfill: {revs} revisions replayed, +{picked_up} cards, "
              f"{len(fulls)} fulls recovered")

    with open(a.news, encoding="utf-8") as f:
        added = fold(archive, json.load(f), fulls)

    # cumulative premium map + per-card has_full flag (boolean only — the blocks
    # themselves stay behind the /premium gate)
    full_keys = merge_premium_fulls(fulls, a.premium)
    for c in archive:
        c["has_full"] = (c["section"] + "/" + c["id"]) in full_keys

    prune_missing_images(archive)
    archive.sort(key=lambda c: (c["date"], c["section"], c["id"]))
    with open(a.archive, "w", encoding="utf-8") as f:
        json.dump({"cards": archive}, f, ensure_ascii=False, indent=1)
    out_dir = os.path.dirname(a.out) or ROOT
    for lang in LANGS:
        js = to_js(archive, lang)
        open(os.path.join(out_dir, f"archive-data.{lang}.js"), "w", encoding="utf-8").write(js)
        if lang == "ko":
            open(a.out, "w", encoding="utf-8").write(js)  # legacy path, exact
    graph = build_graph(archive)
    laid = layout_graph(graph)
    with open(a.graph_out, "w", encoding="utf-8") as f:
        f.write(graph_to_js(graph))
    print(f"graph: {len(graph['nodes'])} nodes, {len(graph['links'])} links"
          f"{'' if laid else ' (좌표 없음 — 브라우저가 배치)'}")

    per = {}
    for c in archive:
        per[c["section"]] = per.get(c["section"], 0) + 1
    print(f"archive: {len(archive)} cards (+{added} today)  {per}")


if __name__ == "__main__":
    main(sys.argv[1:])
