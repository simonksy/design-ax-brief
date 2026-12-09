// pipeline/graph_layout.mjs — 지식 그래프 노드 좌표를 빌드 때 미리 계산한다.
//
// 브라우저에서 노드 5천여 개·링크 2만여 개의 힘 시뮬레이션을 돌리면, 그래프를 열 때
// 3초 가까이 화면이 멈추고 이어서 몇 초간 끊기며 자리를 잡는다(윈도우 PC에서 특히 심하다).
// 3d-force-graph가 쓰는 엔진(d3-force-3d)과 기본값(link·charge·center, 3차원)을 그대로
// 여기서 같은 틱 수만큼 돌려 좌표를 archive-graph.js에 싣는다. 앱은 좌표가 있으면
// 시뮬레이션 없이 바로 그린다 — 보이는 모양은 예전 '5초 뒤' 모습과 같다.
//
// stdin:  {"ids": [...], "links": [[source, target], ...], "ticks": 150}
// stdout: {"<id>": [x, y, z], ...}
import { forceSimulation, forceLink, forceManyBody, forceCenter } from "./vendor/d3-force-3d.mjs";

let raw = "";
for await (const chunk of process.stdin) raw += chunk;
const { ids, links, ticks = 150 } = JSON.parse(raw);

const nodes = ids.map((id) => ({ id }));
const sim = forceSimulation(nodes, 3)
  .force("link", forceLink(links.map(([s, t]) => ({ source: s, target: t }))).id((n) => n.id))
  .force("charge", forceManyBody())
  .force("center", forceCenter())
  .alphaDecay(0.0228)
  .velocityDecay(0.4)
  .stop();
for (let i = 0; i < ticks; i++) sim.tick();

const r = (v) => Math.round(v * 10) / 10;
const out = {};
for (const n of nodes) out[n.id] = [r(n.x), r(n.y), r(n.z)];
process.stdout.write(JSON.stringify(out));
