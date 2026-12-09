import build_archive as ba

card = {"id": "n", "headline": "한\n헤드", "body": "본문", "url": "https://n", "source_lang": "en",
        "full": {"blocks": [{"t": "p", "x": "secret"}]},
        "text": {"en": {"headline": "Figma ships\nMotion", "body": "Figma Motion adds shaders",
                        "full": {"blocks": [{"t": "p", "x": "secret"}]}},
                 "ko": {"headline": "한\n헤드", "body": "본문"}}}
t = ba.teaser(card)
assert "full" not in t and "full" not in t["text"]["en"] and t["source_lang"] == "en"
rec = dict(t, date="2026-10-02", section="design")
js_en = ba.to_js([rec], "en")
assert "Figma ships" in js_en and "secret" not in js_en and '"text"' not in js_en
assert "한\\n헤드" in ba.to_js([rec], "ko")
assert {"figma", "본문"} <= ba._terms(rec)   # 그래프 키워드는 원문 ∪ 영문 (한 덩어리 유지)
old = {"id": "o", "headline": "옛 카드", "body": "피그마 모션", "date": "2026-09-01", "section": "design"}
assert '"untranslated": true' in ba.to_js([old], "ja")
# 지식 그래프 좌표는 빌드 때 계산해 싣는다 — 브라우저가 5천 노드 시뮬레이션을 돌리지 않게.
g = {"nodes": [{"id": "a/1"}, {"id": "a/2"}, {"id": "b/1"}],
     "links": [{"source": "a/1", "target": "a/2"}, {"source": "a/2", "target": "b/1"}]}
assert ba.layout_graph(g, ticks=20) is True
assert all(isinstance(n.get("x"), (int, float)) and "y" in n and "z" in n for n in g["nodes"])
assert len({(n["x"], n["y"], n["z"]) for n in g["nodes"]}) == 3   # 서로 다른 자리
print("build_archive OK")
