---
name: design-ax-daily-news
description: Run the multi-section Design AX daily news pipeline — collect, curate, write, illustrate, and publish 3–5 fresh AI×domain cards per section (Design, Music, Movies, Games, Books, Gadgets, Science, Politics) into the Design AX Brief page.
---

Generate today's Design AX Brief by running the pipeline **once per section** from the
repo root `/Users/simonksy/Projects/design-ax-brief`. Determine `now_iso` = current UTC
time; `date` = its calendar date.

**Sections** come from `pipeline/sources.json` → `sections` (each maps to one or more
source categories): `design` (AI×design tools/work culture), `music` (AI×Music),
`movies` (AI×Film), `games` (AI×Video Games), `books` (AI×Books/Publishing), `gadgets`
(AI×devices/hardware — AI wearables, on-device AI, smart glasses, robots, NPU PCs),
`science` (AI×research — psychology, life/materials science, physics, quantum, astronomy),
`medicine` (AI×의학 — 환자·임상의·규제기관에 닿은 것만: 임상 시험, FDA/CE 승인, 병원 배치,
진단·영상 판독, 임상 단계 신약, 의료기기 소프트웨어, EHR·진료 문서화, 원격의료, 보험 심사,
환자 안전·편향·책임), `politics` (AI×politics on three axes: **policy/regulation**, **AI in
elections & public opinion**, **AI geopolitics**), `marketing` (AI×marketing on four axes:
**creative production**, **targeting & measurement**, **search/discovery shift**, **customer
operations**), `develop` (AI×소프트웨어 개발 — 코드를 쓰고·고치고·테스트하고·배포하고·운영하는
일이 AI로 바뀌는 자리: 코딩 에이전트·AI IDE, 코드 리뷰·테스트·디버깅, DevOps·SRE, AI 생성 코드의
보안, API·SDK·MCP 같은 개발자 플랫폼, 개발 조직 생산성 조사, 오픈소스와 AI). AI is the
constant axis; each section pairs AI with its domain.

**Develop와 design의 경계.** 디자인 도구 안의 기능은 design, 개발자 도구·코드 생성이 주인공이면
develop. 디자인→코드 도구는 쓰는 사람이 개발자면 develop, 디자이너면 design. 벤치마크만
겨루는 모델 출시는 개발 방식이 어떻게 바뀌는지가 없으면 뺀다. 전문 규칙은 `sources.json` →
`categories[develop]._note`.

**Medicine와 science의 경계.** 'AI가 생물학을 더 잘 알게 됐다'는 science, '그 결과가 환자·
임상의·규제기관에 닿았다'는 medicine이다. 단백질 구조 예측 자체는 science, 그 모델로 만든
후보물질이 임상에 들어가면 medicine. 같은 기사를 두 섹션에 싣지 않는다 — 카드 id와
`pipeline/media/` 파일이 충돌한다. 전문 규칙은 `sources.json` → `categories[medicine]._note`.
의학 섹션에서는 병원체 기능획득·생물무기로 읽힐 수 있는 기사를 고르지 않는다. 표현을
다듬지 말고 다른 기사로 바꾼다 — 치료·진단·백신 개발은 해당 없다.

**Marketing is scoped like politics.** Take only stories where AI is what makes the story
happen — if deleting AI from the headline leaves it standing, it is general marketing news
and does not belong. Drop funding rounds, agency M&A, exec hires, award shows, and generic
"AI will change marketing" opinion with no concrete product, ruling, or number. Prefer the
primary source (product changelog, platform blog, filing) over commentary about it.
Full rules live in `sources.json` → `categories[marketing]._note`.

**Politics is scoped and non-partisan.** Take only stories where AI is what makes the
story happen — if deleting AI from the headline leaves it standing, it is general
political news and does not belong. Report what was decided, filed or published and what
it changes for people who build with AI: no partisan framing, no endorsement or criticism
of parties or candidates, no horse-race or polling commentary; attribute contested claims
to the named party rather than asserting them, and prefer the primary document (bill text,
ruling, agency release) over commentary about it. Full rules live in `sources.json` →
`categories[politics]._note`.

**Per-section quota: fill 5 (floor 3).** Target **5** candidates/cards per section, with
3 as the floor. To hit the count, ax-librarian must EXPAND the search when a section's
fresh+deduped pool is short (see "Fill the count" below) — do not stop at the first
keyword pass. Only publish fewer than the target if the section genuinely has no more
fresh, non-duplicate, on-topic items after expansion — and then note the shortfall.
Never pad with stale or off-topic items.

**Freshness window is per-section** (`pipeline/freshness.py <pub_iso> <now_iso> <section>`):
`design` / `politics` / `marketing` / `develop` = **72h** — these beats move fast and are dense, and a two-week-old
ruling or export-control decision is already stale. `music` / `movies` / `games` / `books`
/ `gadgets` / `science` / `medicine` = **14 days (336h)** — those domains publish AI news less
often, so a wider window is needed to fill 5. (medicine은 의도적으로 느린 쪽이다: 임상 결과와
승인은 매일 나오지 않고, 2주 지난 FDA 승인도 여전히 뉴스다.)

**Fill the count (keyword expansion).** If, after the first keyword pass + freshness +
dedup, a section has fewer than 5 candidates, ax-librarian EXPANDS: add related/sibling
keywords (synonyms, named products/vendors, adjacent sub-topics, Korean equivalents) and
widen to more of that section's `allowed_domains`, re-search, and keep going until the
section reaches 5 fresh non-duplicate candidates or the topic is genuinely exhausted.
Report what was added when expansion was used.

**Recovery-pass cap (runtime guard).** After curation, sections still under floor may get
a RECOVERY collection pass — but at most **2 recovery passes per run**, spent on the most
deficient sections first. A recovery pass must NOT repeat already-used keywords: expand
into related/adjacent terms (synonyms, parent/child topics, adjacent tools, people, event
names). Sections still under floor after the cap ship as-is, flagged in the final report.

Run STRICTLY in order within each section, and after each agent verify its artifact
exists and is non-empty before the next. Intermediate artifacts are written per section
(e.g. `pipeline/keywords.json`, `candidates.json`, … are reused per section — archive
each section's set under `pipeline/runs/<date>/<section>/`).

**Daily operation (two phases).** A scheduled job runs every morning ~08:00 KST and
executes only the COLLECTION phase (Steps 1–3 per section, with keyword expansion to
fill 5) — it stops at the candidate list and notifies the user; it must NOT auto-select
or publish. When the user starts their session they review each section's candidates,
make the **user selection** (Step 4), and the pipeline finishes Steps 5–10 and auto-
publishes. So: **AI collects candidates overnight; the human picks; the site publishes.**
ax-curator auto-picks ONLY if the user explicitly defers a section ("알아서").

**Step 0 — keywords (ask the user once; skip in the scheduled collection run).** Ask in
Korean 존댓말 for any extra search keywords and which sections to run today (default: all
9). Defaults come from `pipeline/keyword_pool.json` (section-keyed pools). Pass user
keywords to ax-planner as extra seeds for the relevant section(s).

For EACH selected section S (order comes from `pipeline/sources.json` → `sections` — read it
each run rather than trusting a list written here, which goes stale the day a section is
added or moved):
1. **ax-planner** — "Section: S. Today is <date>. Extra seeds: <…/none>. Run your steps."
   (reads `keyword_pool.json.sections[S]` — always its `core`, rotates the rest by date.)
   → `pipeline/keywords.json`
2. **ax-librarian** — "Section: S. now_iso = <now_iso>. Run your steps." Searches ONLY
   the `allowed_domains` of S's categories (from sources.json). WIDE funnel (~16–28),
   ≤3 per outlet, freshness-gated (S's per-section window). → `pipeline/candidates.json`
3. **DEDUP PRE-FILTER** (run from `pipeline/`) —
   a. URL: `python3 dedup_candidates.py --section S --candidates candidates_S.json --out candidates_filtered_S.json`
      → drops URLs ever published in S (permanent ledger `published_urls.json` + news_data).
   b. STORY: `python3 story_dedup.py annotate --section S` (edits `candidates_filtered_S.json`
      in place) → drops near-verbatim repeats of S's last 30 days (`story_ledger.json`),
      tags look-alikes (`history_match`) and same-day same-story groups (`cluster`), and
      attaches `history_digest` (30 days) for the curator's content check.
4. **DECISION GATE** — present S's de-duplicated candidates to the user (numbered: source,
   category, date, headline, URL), state how many were dropped, and ask in Korean 존댓말
   which to publish (3–5). If the user defers ("알아서"), ax-curator picks. (You may batch
   all sections' gates together, or run section by section — keep it to one prompt per
   section at most.)
5. **ax-curator** — "Section: S. Run your steps. User selection: <…/none — you choose>."
   Re-applies URL+CONTENT dedup vs S's history (backstop, even on hand-picks).
   → `pipeline/selected.json`
6. **ax-writer** — "Run your steps." → `pipeline/cards.json` — writes card copy in the
   source article's language (+ `source_lang`).
6b. **full article + fact-check (REQUIRED for every card).** For each selected card,
   build `card.full` = the source article in its own original language (`source_lang`)
   as a structure-mirroring summary for the flip-back view — do NOT translate it here:
   `full = { "mode":"full"|"summary", "blocks":[ {"t":"p","x":"source-language text"} | {"t":"img","src":"abs-url","cap"} | {"t":"video","yt":"id"|"src":"mp4"} ] }`.
   Fetch the article, mirror its body in `source_lang` preserving order, and INTERLEAVE its
   in-body images + any embedded videos (YouTube → `yt` id; mp4 → `src`). Cap to a fixed
   box: ≤ ~1600 characters, ≤ 4 images, ≤ 1 video — if the whole mirror fits, `mode:"full"`;
   if longer, write a same-language summary that fits and set `mode:"summary"`.
   YouTube cards lead with the video block. Fact-check against the source IN THE SAME
   LANGUAGE (no translation step in between to hide a slip behind) — patch any
   headline/body that contradicts the source before rolling. Content fidelity is
   absolute (facts/numbers/quotes/names unchanged).
6c. **translate (no API — subagents)** —
   `python3 pipeline/translate.py jobs --cards pipeline/cards_S.json --out pipeline/jobs_S.json`
   → dispatch **ax-translator** with JOBS=`pipeline/jobs_S.json`, ANSWERS=`pipeline/answers_S.json`
   → `python3 pipeline/translate.py apply --jobs pipeline/jobs_S.json --answers pipeline/answers_S.json`
   Exit 10 = some answers failed the checks: dispatch ax-translator again on
   `pipeline/jobs_S.retry.json` (ANSWERS=`pipeline/answers_S.retry.json`) and apply that; at
   most 2 retry passes — whatever still fails is recorded as fallback (`i18n_status`) and
   publishes with the label. Then humanize **only `text.ko`** with the humanize-korean
   skill (facts byte-identical) and run
   `python3 pipeline/translate.py check pipeline/cards_S.json` — this re-validates every
   language against its source and syncs the top-level fields to `text.ko`.
7. **ax-media** — "Run your steps." → `pipeline/media.json` + downloaded media
8. **roll S** — `python3 pipeline/roll.py --section S --data pipeline/news_data.json --cards pipeline/cards_S.json --media pipeline/media_S.json` (moves S's previous `today` into S's deck, trims to 5, sets S's new `today`). Archive the section's JSONs to `pipeline/runs/<date>/<section>/`.
   **Story gate:** roll.py first runs `story_dedup.py verify` on `selected_S.json` (next to
   the cards file) and refuses to roll if any card is not a curated pick, a pick lacks its
   `dedup.checks` verdict, a pick repeats S's 30-day history, or two picks are one story.
   **Swapping a pick after curation** (cross-section clash, failed media, fact problem)
   goes back through ax-curator so the replacement gets its own dedup verdict — never
   edit selected/cards by hand to slip it in. `--no-story-check` is for manual repair only.
   Then **`python3 pipeline/update_ledger.py --news pipeline/news_data.json --ledger pipeline/published_urls.json`**
   — records S's URLs permanently and rebuilds `story_ledger.json` (the history the
   next day's story dedup checks against). Skipping it lets repeats through after day 5.
   **Every card keeps its full payload forever** — `roll.py` preserves `eyebrow`/`body`/`full` on deck cards, so opening ANY past card shows the same main-card layout as today (thumbnail · headline · one-line summary · Read → flip to the full article, served in the viewer's language via `text[lang]`, falling back toward `source_lang` then `en`/`ko`). A card without `full` (no Read button) is a defect: backfill it.

After ALL sections are rolled:
9. **build once** — `python3 pipeline/build_data.py --in pipeline/news_data.json --out axbrief-data.js --share-root . --base-url https://axitnow.com` → emits `window.AX_SECTIONS` (+ back-compat `AX_NEWS`/`AX_DAYS` = design) per language as `axbrief-data.{en,ko,ja,zh,es}.js` (each card flattened to that language via `i18n_text.flatten`, falling back toward `source_lang` then `en`/`ko`), AND regenerates per-card OG share pages under `s/<section>/<id>.html` (so pasted card links unfurl with the card image + headline, then redirect into the app at `/?c=<section>:<id>`). Then `python3 pipeline/build_i18n.py` — regenerates the UI-string dictionaries `i18n/{en,ko,ja,zh,es}.js` from `i18n/{lang}.json`. `node --check axbrief-data.{en,ko,ja,zh,es}.js`; restore the per-run backup on failure. Keep card thumbnails as jpg/png (not webp) so previews render on all platforms.
   Then `python3 pipeline/build_archive.py` — folds today's cards into the permanent
   `pipeline/archive.json` (append-only, teaser fields only — NEVER the premium `full`)
   and regenerates `archive-data.{en,ko,ja,zh,es}.js` + `archive-graph.js` (shared-keyword
   knowledge network) for the /archive page (list + #graph network view).
   `node --check archive-data.{en,ko,ja,zh,es}.js archive-graph.js` too.
9b. **instagram 후보** — `python3 pipeline/social_daily.py`.
    - **story 10벌은 기계가 만들어 굽는다** — 섹션마다 영상이 있고 원문이 가장
      두툼한 카드 하나를 다섯 장으로 펼친다.
    - **trend 10벌은 기계가 못 만든다.** 낱말이 겹친다고 같은 이야기가 아니다 —
      최근 3주를 키워드로 묶으면 상위 묶음이 `대신`·`으로`·`whether` 처럼 전부
      우연이다. 그래서 스크립트는 섹션별 최근 카드 목록만 `DRAFTS-<date>.md` 에
      내놓고, **그것을 읽고 한 전선으로 읽히는 것만 골라 묶는 일은 에이전트가
      직접 한다.** 첫 장의 요점 한 줄(`thread_note`)과 제목·본문은 반드시 쓴다 —
      그게 없으면 사람이 보고 고를 수가 없다.
    - 이미 쓰인 썸네일은 피한다(`pipeline/social_media_test.py` 가 막는다). **한
      회차 안에서도** 같은 장면을 반복하면 안 된다 — 스틸은 표지에만, 같은
      영상은 `start` 를 달리해 끊어 쓴다(`pipeline/social_story_variety_test.py`).
      남는 장은 `stat`(숫자)·`quote`(인용)로 세운다. **초안은 다르다** — 초안은
      모든 장에 그림이 있어야 고를 수 있으므로 같은 스틸을 깔아도 되고, 테스트는
      표시(`!`·`*`)된 회차만 본다.
    - **렌더는 순차로 돌린다.** 병렬로 띄우면 Chrome 이 서로 물고 늘어져 한 시간에
      한 벌도 못 굽는다(10-15 에 31개 동시 실행으로 20벌 중 1벌). 굽고 나서
      **out/ 파일 수가 cards.json 카드 수와 같은지** 폴더마다 확인한다 —
      cards.json 존재만으로 "완성"이라고 보고하면 안 된다.
    - 묶은 뒤 `python3 social/instagram/render.py <폴더>` 로 굽는다. 20벌에 8분쯤.

    **고르라고 만드는 것이지 그대로 올리라고 만드는 게 아니다.** 올릴 두 벌을
    정해 폴더 앞에 `!` 를 붙이면 그 두 벌만 원문을 받아 숫자를 대조하고 글을
    다시 쓴 뒤 올린다(`publish.py`). `social/` 과 `ig/` 는 배포 더티 체크에서
    빠져 있어 이 표시가 아침 발행을 막지 않는다.

    올릴 때 지킬 것 두 가지다. **회차 사이에 12분 이상 둔다** — 연달아 올리면
    `Application request limit reached`(4/2207051)에 걸린다. 그리고 **발행이
    403/400 으로 끝나도 올라간 것으로 보고 피드를 먼저 확인한다** — Meta 가
    뒤늦게 처리하는 일이 있어(10-14 에 네 번 모두 그랬다) 바로 다시 보내면
    같은 글이 두 번 올라간다. `publish.py` 가 이 확인을 스스로 하지만, 손으로
    다시 돌릴 때도 같다.

10. **verify render over HTTP** (not file://). Serve `python3 -m http.server 8765` and confirm the small app's section TABS switch the hero deck per section. Screenshot → `pipeline/runs/<date>/render.png`.
11. **commit + deploy.** Commit the run to `main` and `git push origin main`, THEN run
    **`bash pipeline/deploy.sh`**. ⚠️ Pushing `main` alone does NOT deploy: Cloudflare
    Workers Builds ships the site from the **`cloudflare/workers-autoconfig`** branch
    (it holds `wrangler.jsonc`), not `main`. `deploy.sh` merges `main` into that deploy
    branch and pushes it, which triggers the Cloudflare build. Then verify production
    reflects a today card id (`curl -s https://axitnow.com/axbrief-data.js | grep -c <id>`)
    and that a share page serves (`/s/<section>/<id>` → 200) within ~30–120s.

Korean voice (humanize-korean — REQUIRED): the humanize target is `text.ko` — the
Korean TRANSLATION produced by step 6c, never the card's original-language
`source_lang` fields. Every Korean string in `text.ko` (`headline`/`body` and every
`full` paragraph) must be run through the **humanize-korean** skill/methodology (refs
in the installed plugin: `.../humanize-korean/references/quick-rules.md` +
`rewriting-playbook.md`) to strip AI-tells (번역투·과도 피동·균일 리듬·접속사 남발·상투적
마무리·영어 직역체); then `pipeline/translate.py check` re-validates `text.ko` (and every
other language) against the source and syncs the top-level fields to `text.ko`.
Style/rhythm only — facts, numbers, dates, quotes, and product/company names stay
byte-identical (~8–25% change). The front card flips (회전문) to the `full` back via a
+ button; the back is a fixed scrollable box (text + the article's images + video
containers).

Freshness: **per-section** window via `pipeline/freshness.py <pub> <now> <section>`
(design/politics/marketing 72h; 나머지 전부 14 days). Dedup is **per
section** (URL + CONTENT): each distinct story appears on exactly one date within its
section (earliest-wins) — `roll.py` drops rolled-in URLs already earlier in that section;
`build_data.py` FAILS the build on a duplicate URL within a section (WARNS on shared
thumbnail). Drop general AI-business noise (funding, compute, layoffs, exec moves) unless
the user explicitly relaxes criteria for a thin day.

After publishing, post to chat in Korean 존댓말, short: per section "S: N장" with the
chosen headlines linked to source URLs; note any section below 3. Then give BOTH preview
URLs (small carousel now has the section tabs; large card still shows Design only until
it becomes section-aware):
- small/carousel: `http://localhost:8765/Design%20AX%20Brief.html` (or `/` · live: axitnow.com)
- large card: `http://localhost:8765/Design%20AX%20Brief%20(Large%20Card).html`
