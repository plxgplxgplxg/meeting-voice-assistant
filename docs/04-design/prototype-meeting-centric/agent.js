/* Agent features of the prototype: room assistant, proactive cards, recipes, confirm-first proposals,
   pre-meeting brief and the assistant page. Loaded before app.js; only reads app.js globals at call time. */

const COMMIT_RE = /\b(se|gui|fix|test|xac nhan|deploy|chuan bi|i'll|i will|please)\b/;
const DECIDE_RE = /\b(chot|vay thu|let's|then let's)\b/;
const isQuestion = (l) => L(l.text).trim().endsWith("?");

function roomLines(R) {
  return R.turns.flatMap((turn, ti) => turn.lines.map((l, li) => ({ ti, li, l, turn }))).filter((x) => !x.l.draft);
}
const roomCite = (x) => `<button class="ts-btn" data-act="room-cite" data-ref="${x.ti}-${x.li}">${x.l.t}</button>`;
const sayLine = (x) => `<b>${esc(person(x.l.who).name)}</b>: ${esc(L(x.l.text))}${roomCite(x)}`;
const plainLine = (x) => `${person(x.l.who).name}: ${L(x.l.text)}`;

function openQuestions(lines) {
  return lines.filter((x, i) => isQuestion(x.l) && !lines.slice(i + 1, i + 3).some((y) => y.l.who !== x.l.who));
}
const commits = (lines) => lines.filter((x) => !isQuestion(x.l) && COMMIT_RE.test(norm(L(x.l.text))));
const decisions = (lines) => lines.filter((x) => DECIDE_RE.test(norm(L(x.l.text))));

function turnRecap(R, ti) {
  const lines = roomLines(R).filter((x) => x.ti === ti);
  return { lines, first: lines[0], commits: commits(lines), asks: openQuestions(lines) };
}

/* ---------- Room: one-tap answers ---------- */
function roomAnswer(R, id) {
  const lines = roomLines(R);
  const list = (xs) => `<ul class="ans">${xs.map((x) => `<li>${sayLine(x)}</li>`).join("")}</ul>`;
  if (id === "sofar") {
    const items = R.turns.map((turn, ti) => {
      const rc = turnRecap(R, ti);
      if (!rc.first) return "";
      const extra = rc.commits.filter((x) => x !== rc.first).map((x) => `<div class="sub">${sayLine(x)}</div>`).join("");
      return `<li><span class="semibold">${esc(L(turn.label))}</span> · ${esc(L(rc.first.l.text))}${roomCite(rc.first)}${extra}</li>`;
    }).join("");
    const plain = R.turns.map((turn, ti) => { const rc = turnRecap(R, ti); return rc.first ? `${L(turn.label)}: ${L(rc.first.l.text)}` : ""; }).filter(Boolean).join("\n");
    return { html: `<ul class="ans">${items}</ul>`, plain };
  }
  if (id === "missed") {
    const from = R.lastSeen;
    const xs = from ? lines.filter((x) => x.l.t >= from && x.l.who !== ME) : lines.slice(-4);
    const pick = xs.length > 5 ? [...commits(xs), ...openQuestions(xs)].slice(0, 5) : xs;
    const head = from ? `<div class="xs muted">${t("since", { from })}</div>` : "";
    return { html: head + list(pick.length ? pick : xs.slice(-3)), plain: pick.map(plainLine).join("\n") };
  }
  if (id === "actions") {
    const ds = decisions(lines);
    const cs = commits(lines).filter((x) => !ds.includes(x));
    const html = `${ds.length ? `<div class="ans-h">${t("decisions")}</div>${list(ds)}` : ""}<div class="ans-h">${t("commit_label")}</div>${list(cs)}`;
    return { html, plain: [...ds, ...cs].map(plainLine).join("\n") };
  }
  if (id === "open") {
    const qs = openQuestions(lines);
    return qs.length ? { html: list(qs), plain: qs.map(plainLine).join("\n") } : { html: `<div class="muted">${t("nothing_open")}</div>`, plain: t("nothing_open") };
  }
  if (id === "mention") {
    const me = norm(person(ME).name);
    const hits = lines.filter((x) => x.l.who !== ME && norm(L(x.l.text)).split(/[^a-z0-9]+/).includes(me));
    const mine = commits(lines).filter((x) => x.l.who === ME);
    const html = `${hits.length ? list(hits) : `<div>${t("no_mention")}</div>`}${mine.length ? `<div class="ans-h">${t("your_items")}</div>${list(mine)}` : ""}`;
    return { html, plain: [...hits, ...mine].map(plainLine).join("\n") || t("no_mention") };
  }
  return null;
}

function roomFreeAnswer(R, q) {
  const lines = roomLines(R);
  const hits = scoreItems(q, lines.map((x) => ({ text: L(x.l.text), x }))).slice(0, 3).map((h) => h.item.x);
  if (!hits.length) return { html: `<span class="muted">${t("no_results").split(".")[0]}.</span>`, plain: "" };
  return { html: `<ul class="ans">${hits.map((x) => `<li>${sayLine(x)}</li>`).join("")}</ul>`, plain: hits.map(plainLine).join("\n") };
}

let feedSeq = 10;
function pushQA(R, qa) {
  R.aiQA.push({ ...qa, at: ++feedSeq });
}

function roomAsk(R, id, label) {
  const a = roomAnswer(R, id);
  if (!a) return;
  pushQA(R, { q: label || L(RECIPES.find((r) => r.id === id).label), ...a });
  R.panel = "ai";
}

/* ---------- Room: proactive cards ---------- */
function addCard(R, card) {
  R.cards.push({ id: "c" + Date.now() + Math.random().toString(16).slice(2, 6), at: ++feedSeq, ...card });
  const viewing = (R.mTab === "transcript" ? R.panel : R.mTab) === "ai";
  if (!viewing) {
    R.aiBadge = true;
    const title = card.kind === "turn" ? t("card_turn") : t("card_memory");
    toast(`${t("ai")}: ${title}`, S.lang === "vi" ? "Xem" : "View", () => { R.panel = "ai"; R.aiBadge = false; if (window.matchMedia("(max-width: 639px)").matches) R.mTab = "ai"; render(); });
  }
}

function agentOnTurnEnd(R, ti) {
  if (!R.aiOn) return;
  const rc = turnRecap(R, ti);
  if (rc.lines.length) addCard(R, { kind: "turn", ti });
}

function agentOnLine(R, line) {
  if (!R.aiOn) return false;
  const n = norm(L(line.text));
  const mem = MEMORY.find((m) => !R.firedMem.includes(m.id) && m.terms.some((term) => n.includes(term)));
  if (!mem) return false;
  R.firedMem.push(mem.id);
  addCard(R, { kind: "memory", mem: mem.id });
  return true;
}

function cardHTML(R, c) {
  if (c.kind === "turn") {
    const turn = R.turns[c.ti];
    const rc = turnRecap(R, c.ti);
    const pending = rc.commits.filter((x) => !x.l.taskNote);
    return `<div class="ai-card">
      <div class="ai-card-head">${ic("spark", "sm")}<span class="grow">${t("card_turn")} · ${esc(L(turn.label))} · ${esc(person(turn.who).name)}</span><span class="xs faint tnum">${turn.start}–${turn.end || ""}</span></div>
      ${rc.first ? `<div class="small"><span class="muted">${t("done_label")}:</span> ${esc(L(rc.first.l.text))}${roomCite(rc.first)}</div>` : ""}
      ${rc.commits.length ? `<div class="ans-h">${t("commit_label")}</div><ul class="ans">${rc.commits.map((x) => `<li>${sayLine(x)}</li>`).join("")}</ul>` : ""}
      ${rc.asks.length ? `<div class="ans-h">${t("ask_label")}</div><ul class="ans">${rc.asks.map((x) => `<li>${sayLine(x)}</li>`).join("")}</ul>` : ""}
      <div class="ai-actions">${pending.length ? `<button class="btn btn-sm" data-act="card-tasks" data-id="${c.id}">${ic("checksq", "sm")}${t("make_n_tasks", { n: pending.length })}</button>` : ""}<button class="btn btn-sm btn-ghost" data-act="card-dismiss" data-id="${c.id}">${t("dismiss")}</button></div>
    </div>`;
  }
  const mem = MEMORY.find((m) => m.id === c.mem);
  const m = meeting(mem.meeting);
  const href = mem.ref ? `#/m/${m.id}?line=${mem.ref}` : null;
  const open = href ? `<a class="btn btn-sm" href="${href}">${t("open_in_search")}</a>` : `<button class="btn btn-sm" data-act="search" data-q="${esc(mem.q)}">${t("open_in_search")}</button>`;
  return `<div class="ai-card memory">
    <div class="ai-card-head">${ic("clock", "sm")}<span class="grow">${t("card_memory")}</span></div>
    <div class="small">${esc(L(mem.text))}</div>
    <div class="xs muted" style="margin-top:4px">${esc(L(m.title))} · ${esc(L(m.date))} · <span class="tnum">${mem.t}</span></div>
    <div class="ai-actions">${open}<button class="btn btn-sm btn-ghost" data-act="card-dismiss" data-id="${c.id}">${t("dismiss")}</button></div>
  </div>`;
}

/* ---------- Slash recipes ---------- */
const GROUP_LABEL = { before: "grp_before", during: "grp_during", after: "grp_after", across: "grp_across" };

function recipesFor(scopes, filter = "") {
  const f = norm(filter);
  return RECIPES.filter((r) => scopes.includes(r.scope) && (!f || norm(L(r.label)).includes(f)));
}

function slashMenuHTML(scopes, filter) {
  const rs = recipesFor(scopes, filter);
  if (!rs.length) return "";
  const groups = [...new Set(rs.map((r) => r.group))];
  return `<div class="menu up slash">${groups.map((g) => `<div class="menu-label">${t(GROUP_LABEL[g])}</div>${rs.filter((r) => r.group === g).map((r) => `<button data-act="recipe" data-v="${r.id}">${ic("spark", "sm")}<span class="grow">${esc(L(r.label))}</span></button>`).join("")}`).join("")}</div>`;
}

function composerHTML(form, inputId, scopes, ph) {
  return `<div class="slash-wrap"><div class="slash-slot" id="slash-${inputId}" data-scopes="${scopes.join(",")}"></div>
    <form class="composer" data-form="${form}"><input class="input" id="${inputId}" name="v" data-slash="1" placeholder="${esc(ph)}" autocomplete="off"><button class="icon-btn" aria-label="send">${ic("send")}</button></form></div>`;
}

function onSlashInput(input) {
  const slot = document.getElementById(`slash-${input.id}`);
  if (!slot) return;
  const v = input.value;
  slot.innerHTML = v.startsWith("/") ? slashMenuHTML(slot.dataset.scopes.split(","), v.slice(1)) : "";
}

function recipeFromText(val, scopes) {
  if (!val.startsWith("/")) return null;
  return recipesFor(scopes, val.slice(1))[0] || null;
}

/* ---------- Room AI panel ---------- */
function aiPanelHTML(R) {
  const isHost = R.host === ME;
  const toggle = isHost ? `<span class="hstack xs muted" style="gap:6px;margin-left:auto">${t("ai_on")}<button class="switch ${R.aiOn ? "on" : ""}" data-act="ai-toggle" aria-label="${esc(t("ai_on"))}"></button></span>` : "";
  const head = `<div class="private-note">${ic("alert", "sm")}<span>${t("ai_private")}</span>${toggle}</div>`;
  if (!R.aiOn) return { body: head + `<div class="empty small">${S.lang === "vi" ? "AI đang tắt cho phòng này." : "AI is off for this room."}</div>`, composer: "" };
  const chips = `<div class="qchips">${["sofar", "missed", "actions", "open", "mention"].map((id) => `<button class="chip" data-act="recipe" data-v="${id}">${esc(t("q_" + id))}</button>`).join("")}</div>`;
  const qaHTML = (x, i) => `<div class="qa"><div class="q">${esc(x.q)}</div><div class="a">${x.html}</div>
    <div class="ai-actions">${x.shared ? `<span class="xs muted">${ic("check", "sm")} ${t("share_chat")}</span>` : `<button class="btn btn-sm btn-ghost" data-act="ai-share" data-i="${i}">${ic("msg", "sm")}${t("share_chat")}</button>`}</div></div>`;
  const feed = [
    ...R.cards.filter((c) => !c.dismissed).map((c) => ({ at: c.at, html: cardHTML(R, c) })),
    ...R.aiQA.map((x, i) => ({ at: x.at, html: qaHTML(x, i) }))
  ].sort((a, b) => a.at - b.at).map((x) => x.html).join("");
  return { body: head + chips + feed, composer: composerHTML("ai", "ai-q", ["live"], t("ai_compose_ph")) };
}

function scrollToRoomLine(R, ref) {
  if (window.matchMedia("(max-width: 639px)").matches && R.mTab !== "transcript") { R.mTab = "transcript"; render(); }
  R.follow = false;
  requestAnimationFrame(() => {
    const el = document.getElementById(`rl-${ref}`);
    if (!el) return;
    el.scrollIntoView({ block: "center" });
    el.classList.remove("flash"); void el.offsetWidth; el.classList.add("flash");
  });
}

/* ---------- Proposals (confirm before acting) ---------- */
function followUpProposal(m, D) {
  const tasks = S.tasks.filter((k) => k.meeting === m.id);
  const vi = S.lang === "vi";
  const body = [
    vi ? "Chào mọi người," : "Hi all,",
    vi ? `Tóm tắt "${L(m.title)}" (${L(m.date)}):` : `Recap of "${L(m.title)}" (${L(m.date)}):`,
    "",
    t("decisions"),
    ...D.decisions.map((d) => `- ${L(d.text)}`),
    "",
    t("action_items"),
    ...tasks.map((k) => `- ${person(k.who).name}: ${L(k.title)}${k.dueLabel ? ` (${L(k.dueLabel)})` : ""}`),
    "",
    `meetingvoice.vn/m/${m.id}`
  ].join("\n");
  return { kind: "email", state: "draft", to: m.people.filter((u) => u !== ME), subject: (vi ? "Follow-up: " : "Follow-up: ") + L(m.title), body };
}

function nextMeetingProposal(m, D) {
  const open = S.tasks.filter((k) => k.meeting === m.id && k.state !== "done").map((k) => ({ vi: `${L(k.title)} (${person(k.who).name})`, en: `${k.title.en} (${person(k.who).name})` }));
  const deferred = D.summary.filter((s) => /sprint sau|next sprint/.test(norm(L(s.text)))).map(() => ({ vi: "Xem lại: khối cảm nhận khách hàng", en: "Revisit: testimonials block" }));
  return {
    kind: "meet", state: "draft", from: m.id, project: m.project, people: m.people, tags: m.tags,
    title: { vi: `${m.title.vi} · lần 2`, en: `${m.title.en}, part 2` },
    when: { vi: "Th 5, 19/12 · 10:00", en: "Thu, Dec 19 · 10:00 AM" },
    agenda: [...deferred, ...open].slice(0, 4)
  };
}

function remindProposal(rows) {
  const who = [...new Set(rows.map((k) => k.who))];
  const vi = S.lang === "vi";
  const body = who.map((u) => `${person(u).name}: ${rows.filter((k) => k.who === u).map((k) => L(k.title)).join("; ")}`).join("\n");
  return { kind: "remind", state: "draft", to: who, subject: vi ? "Nhắc việc từ các cuộc họp" : "Reminder from our meetings", body };
}

function proposalHTML(p, ctx, i) {
  const btns = (applyLabel) => p.state !== "draft"
    ? `<span class="badge done">${ic("check", "sm")}${p.state === "sent" ? t("sent") : t("created")}</span>${p.kind === "meet" && p.newId ? `<a class="btn btn-sm btn-ghost" href="#/meetings?f=upcoming">${t("open_in_search")}</a>` : ""}`
    : `<button class="btn btn-sm btn-primary" data-act="p-apply" data-ctx="${ctx}" data-i="${i}">${applyLabel}</button>${p.kind !== "meet" ? `<button class="btn btn-sm" data-act="p-edit" data-ctx="${ctx}" data-i="${i}">${t("edit")}</button>` : ""}<button class="btn btn-sm btn-ghost" data-act="p-discard" data-ctx="${ctx}" data-i="${i}">${t("discard")}</button>`;
  const flag = p.state === "draft" ? `<span class="confirm-flag">${t("needs_confirm")}</span>` : "";
  if (p.kind === "meet") {
    return `<div class="proposal">
      <div class="proposal-head">${ic("calendar", "sm")}<span class="grow semibold small">${t("create_meeting")}</span>${flag}</div>
      <div class="kv"><span>${t("title_ph")}</span><span>${esc(L(p.title))}</span></div>
      <div class="kv"><span>${t("time")}</span><span>${esc(L(p.when))} <span class="xs muted">· ${t("free_slot")}</span></span></div>
      <div class="kv"><span>${t("participants")}</span><span>${avStack(p.people, 5)}</span></div>
      <div class="kv"><span>${t("agenda")}</span><ol class="ans">${p.agenda.map((a) => `<li>${esc(L(a))}</li>`).join("")}</ol></div>
      <div class="ai-actions">${btns(t("create_meeting"))}</div>
    </div>`;
  }
  const names = p.to.map((u) => person(u).name).join(", ");
  return `<div class="proposal">
    <div class="proposal-head">${ic("mail", "sm")}<span class="grow semibold small">${p.kind === "remind" ? t("remind") : L(RECIPES.find((r) => r.id === "followup").label)}</span>${flag}</div>
    <div class="kv"><span>${t("to")}</span><span class="hstack" style="gap:6px">${avStack(p.to, 4)}<span class="small">${esc(names)}</span></span></div>
    <div class="kv"><span>${t("subject")}</span><span>${esc(p.subject)}</span></div>
    ${p.editing ? `<textarea class="input email-edit" rows="9" data-act="p-body" data-ctx="${ctx}" data-i="${i}">${esc(p.body)}</textarea>` : `<div class="email-preview">${esc(p.body)}</div>`}
    <div class="ai-actions">${btns(t("send"))}</div>
  </div>`;
}

const proposalList = (ctx) => (ctx === "d" ? S.detail.asks : S.asst.msgs);

function applyProposal(ctx, i) {
  const p = proposalList(ctx)[i];
  if (!p || p.state !== "draft") return;
  if (p.kind === "meet") {
    const id = "m" + (MEETINGS.length + 10);
    MEETINGS.push({ id, status: "sched", project: p.project, title: p.title, when: { vi: "10:00", en: "10:00 AM" }, dayLabel: "later", day: "2026-12-19", people: p.people, tags: p.tags, from: p.from });
    S.agendas[id] = p.agenda.map((a) => ({ ...a, who: ME, state: "next" }));
    p.state = "created"; p.newId = id;
    toast(t("meeting_created"));
  } else {
    p.state = "sent"; p.editing = false;
    toast(p.kind === "remind" ? t("reminded", { n: p.to.length }) : t("email_sent", { n: p.to.length }));
  }
  render();
}

/* ---------- Detail page: Ask tab ---------- */
function detailAskHTML(m, D) {
  const st = S.detail;
  const p = project(m.project);
  const pill = st.scope === "project" && p
    ? `<span class="pill">${ic("folder", "sm")}${esc(L(p.name))}<button data-act="d-scope" data-v="meeting" aria-label="x">${ic("x", "sm")}</button></span>`
    : `<span class="pill">@ ${t("scope_this")}<button data-act="d-scope" data-v="project" aria-label="x">${ic("x", "sm")}</button></span>`;
  const chips = [
    ...recipesFor(["one"]).map((r) => `<button class="chip" data-act="recipe" data-v="${r.id}">${ic("spark", "sm")}${esc(L(r.label))}</button>`),
    ...[S.lang === "vi" ? "Ai cần làm gì trước thứ sáu?" : "Who owes what before Friday?", S.lang === "vi" ? "Vì sao lùi khối cảm nhận khách hàng?" : "Why was the testimonials block postponed?"].map((q) => `<button class="chip" data-act="detail-q" data-q="${esc(q)}">${esc(q)}</button>`)
  ].join("");
  const feed = st.asks.map((x, i) => x.kind ? proposalHTML(x, "d", i) : `<div class="qa"><div class="q">${esc(x.q)}</div><div class="a">${x.a}</div></div>`).join("");
  return `<div class="ask-top">${pill}<span class="xs muted">${ic("alert", "sm")} ${t("ai_private")}</span></div>
    <div class="qchips">${chips}</div>
    <div class="ask-feed">${feed}</div>
    <div class="ask-compose">${composerHTML("detail-ask", "d-ask-q", ["one"], t("ai_compose_ph"))}</div>`;
}

function detailRecipe(id) {
  const m = meeting(route().id);
  const D = DETAIL[m.id] || DETAIL.m5;
  if (id === "followup") S.detail.asks.push(followUpProposal(m, D));
  else if (id === "nextmeet") S.detail.asks.push(nextMeetingProposal(m, D));
  render();
}

/* ---------- Pre-meeting brief ---------- */
function buildBrief(mid) {
  const m = meeting(mid);
  const last = MEETINGS.filter((x) => x.project === m.project && x.status === "done").sort((a, b) => (a.day < b.day ? 1 : -1))[0];
  const D = last && DETAIL[last.id];
  const lastItems = D ? D.summary.slice(0, 2).map((s) => ({ text: s.text, href: `#/m/${last.id}?line=${s.ref}`, t: D.lines.find((l) => l.id === s.ref)?.t }))
    : MOMENTS.filter((x) => last && x.meeting === last.id).slice(0, 2).map((x) => ({ text: x.text, t: x.t }));
  const open = S.tasks.filter((k) => meeting(k.meeting)?.project === m.project && k.state !== "done" && m.people.includes(k.who));
  const pending = D ? D.summary.filter((s) => /sprint sau|next sprint/.test(norm(L(s.text)))) : [];
  const agenda = [
    ...pending.map((s) => ({ text: { vi: "Xem lại: khối cảm nhận khách hàng", en: "Revisit: testimonials block" }, who: ME, on: true })),
    ...open.slice(0, 3).map((k) => ({ text: { vi: `Cập nhật: ${k.title.vi}`, en: `Update: ${k.title.en}` }, who: k.who, on: true }))
  ];
  return { id: mid, last, lastItems, open, pending, agenda };
}

function briefDialog() {
  const B = S.brief;
  const m = meeting(B.id);
  const n = B.agenda.filter((a) => a.on).length;
  const sec = (title, inner) => inner ? `<div class="brief-sec"><div class="ans-h">${title}</div>${inner}</div>` : "";
  return `<div class="scrim" data-act="close-overlay"><div class="dialog" data-stop role="dialog" style="max-width:560px">
    <div class="dialog-head"><div class="grow"><h2>${t("brief_title")}</h2><div class="xs muted">${esc(L(m.title))} · ${esc(L(m.when))}</div></div><button class="icon-btn" data-act="close-overlay" aria-label="close">${ic("x")}</button></div>
    <div class="dialog-body">
      ${sec(`${t("brief_last")}${B.last ? ` · ${esc(L(B.last.title))}, ${esc(L(B.last.date))}` : ""}`, B.lastItems.length ? `<ul class="ans">${B.lastItems.map((x) => `<li>${esc(L(x.text))}${x.href ? `<a class="ts-btn" href="${x.href}">${x.t}</a>` : `<span class="ts-btn">${x.t}</span>`}</li>`).join("")}</ul>` : "")}
      ${sec(t("brief_open"), B.open.length ? B.open.map((k) => `<div class="hstack small" style="gap:8px;padding:3px 0">${av(k.who)}<span class="grow">${esc(L(k.title))}</span><span class="xs ${k.due && k.due < TODAY ? "due-late" : "muted"}">${k.dueLabel ? esc(L(k.dueLabel)) : t("no_due")}</span></div>`).join("") : "")}
      ${sec(t("brief_pending"), B.pending.length ? `<ul class="ans">${B.pending.map((s) => `<li>${esc(L(s.text))}</li>`).join("")}</ul>` : "")}
      ${sec(t("brief_agenda"), B.agenda.map((a, i) => `<button class="hstack agenda-pick" data-act="brief-pick" data-i="${i}"><span class="check ${a.on ? "on" : ""}">${a.on ? ic("check", "sm") : ""}</span><span class="grow small" style="text-align:left">${esc(L(a.text))}</span>${av(a.who)}</button>`).join(""))}
    </div>
    <div class="dialog-foot"><span class="xs muted grow">${ic("spark", "sm")} ${t("source")}: ${t("same_project")}</span>
      <button class="btn" data-act="brief-apply" ${n ? "" : "disabled"}>${t("add_agenda")} · ${n}</button>
      ${m.dayLabel === "today" ? `<button class="btn btn-rec" data-act="brief-start" data-id="${m.id}">${t("start")}</button>` : ""}
    </div>
  </div></div>`;
}

function openBrief(mid) {
  S.brief = buildBrief(mid);
  S.overlay = "brief";
  renderOverlay();
}

function applyBrief() {
  const B = S.brief;
  const items = B.agenda.filter((a) => a.on);
  S.agendas[B.id] = items.map((a) => ({ ...a.text, who: a.who, state: "next" }));
  toast(t("agenda_added", { n: items.length }));
}

/* ---------- Assistant page ---------- */
function inScope(mid) {
  return S.asst.scope === "all" || meeting(mid)?.project === S.asst.scope;
}

const mLink = (id, extra = "") => `<a class="cite-link" href="#/m/${id}${extra}">${esc(L(meeting(id).title))}</a>`;

function asstRecipe(id) {
  const label = L(RECIPES.find((r) => r.id === id).label);
  const msgs = S.asst.msgs;
  msgs.push({ role: "user", text: label });
  if (id === "owes_me") {
    const rows = S.tasks.filter((k) => k.by === ME && k.who !== ME && k.state !== "done" && inScope(k.meeting));
    const who = [...new Set(rows.map((k) => k.who))];
    const html = rows.length ? who.map((u) => `<div class="ans-h">${esc(person(u).name)}</div><ul class="ans">${rows.filter((k) => k.who === u).map((k) => `<li>${esc(L(k.title))} · <span class="muted">${k.dueLabel ? esc(L(k.dueLabel)) : t("no_due")}</span> · ${mLink(k.meeting, k.ref ? `?line=${k.ref}` : "")}</li>`).join("")}</ul>`).join("") : `<div class="muted">${t("no_tasks")}</div>`;
    msgs.push({ role: "ai", html });
    if (rows.length) msgs.push(remindProposal(rows));
  } else if (id === "weekly") {
    const ms = MEETINGS.filter((m) => m.day >= "2026-12-09" && m.day <= "2026-12-15" && m.status !== "sched" && inScope(m.id));
    const line = (m) => {
      const D = DETAIL[m.id];
      const mo = MOMENTS.find((x) => x.meeting === m.id);
      return D ? L(D.summary[0].text) : mo ? L(mo.text) : "";
    };
    msgs.push({ role: "ai", html: `<ul class="ans">${ms.map((m) => `<li>${mLink(m.id)} <span class="xs muted">${esc(L(m.date))}</span><div class="sub">${esc(line(m))}</div></li>`).join("")}</ul>` });
  } else if (id === "decisions") {
    const items = [];
    if (inScope("m5")) DETAIL.m5.decisions.forEach((d) => items.push({ text: d.text, id: "m5", ref: d.ref }));
    MOMENTS.filter((x) => /uu tien|can them|prioritiz|should require/.test(norm(L(x.text))) && inScope(x.meeting)).forEach((x) => items.push({ text: x.text, id: x.meeting }));
    msgs.push({ role: "ai", html: `<ul class="ans">${items.map((x) => `<li>${esc(L(x.text))} · ${mLink(x.id, x.ref ? `?line=${x.ref}` : "")}</li>`).join("")}</ul>` });
  } else if (id === "mine") {
    const rows = S.tasks.filter((k) => k.who === ME && k.state !== "done" && inScope(k.meeting));
    msgs.push({ role: "ai", html: `<ul class="ans">${rows.map((k) => `<li>${esc(L(k.title))} · <span class="muted">${k.dueLabel ? esc(L(k.dueLabel)) : t("no_due")}</span> · ${mLink(k.meeting)}</li>`).join("")}</ul>` });
  } else if (id === "prep") {
    const next = MEETINGS.filter((m) => m.status === "sched" && inScope(m.id)).sort((a, b) => (a.day + L(a.when) < b.day + L(b.when) ? -1 : 1))[0];
    if (!next) msgs.push({ role: "ai", html: `<div class="muted">-</div>` });
    else {
      const B = buildBrief(next.id);
      msgs.push({ role: "ai", html: `<div class="semibold">${esc(L(next.title))} <span class="xs muted">${esc(L(next.when))}</span></div>
        <ul class="ans">${B.lastItems.map((x) => `<li>${esc(L(x.text))}</li>`).join("")}${B.open.slice(0, 3).map((k) => `<li>${esc(person(k.who).name)}: ${esc(L(k.title))}</li>`).join("")}</ul>
        <div class="ai-actions"><button class="btn btn-sm" data-act="brief" data-id="${next.id}">${ic("spark", "sm")}${t("brief_agenda")}</button></div>` });
    }
  }
  render();
  requestAnimationFrame(() => { const f = $("#asst-feed"); if (f) f.scrollTop = f.scrollHeight; });
}

function asstFree(q) {
  const saved = S.search;
  S.search = { q, mode: "ask", sel: 0, scope: S.asst.scope === "all" ? null : S.asst.scope, answer: null };
  const html = askAnswer();
  S.search = saved;
  S.asst.msgs.push({ role: "user", text: q }, { role: "ai", html });
  render();
  requestAnimationFrame(() => { const f = $("#asst-feed"); if (f) f.scrollTop = f.scrollHeight; });
}

function viewAssistant() {
  const A = S.asst;
  const scopeSel = `<label class="pill pill-select">${ic("folder", "sm")}<select data-act="as-scope" aria-label="scope">
      <option value="all" ${A.scope === "all" ? "selected" : ""}>${esc(t("scope_all"))}</option>
      ${PROJECTS.map((p) => `<option value="${p.id}" ${A.scope === p.id ? "selected" : ""}>${esc(L(p.name))}</option>`).join("")}
    </select>${ic("down", "sm")}</label>`;
  const groups = ["before", "across"].map((g) => `<div class="recipe-group"><div class="ans-h">${t(GROUP_LABEL[g])}</div>
      <div class="recipe-grid">${RECIPES.filter((r) => r.group === g).map((r) => `<button class="recipe" data-act="recipe" data-v="${r.id}">${ic("spark", "sm")}<span>${esc(L(r.label))}</span></button>`).join("")}</div></div>`).join("");
  const empty = `<div class="asst-empty"><h1>${t("assistant_hi")}</h1><div class="xs muted hstack" style="gap:6px;justify-content:center">${ic("alert", "sm")}${t("ai_private")}</div>${groups}
    <div class="option-row" style="margin-top:20px">${ic("mail")}<div class="grow"><div class="small medium">${t("weekly_report")}</div><div class="xs muted">${t("weekly_sub")}</div></div><button class="switch ${A.weekly ? "on" : ""}" data-act="as-weekly" aria-label="${esc(t("weekly_report"))}"></button></div></div>`;
  const feed = A.msgs.map((x, i) => x.kind ? proposalHTML(x, "a", i)
    : x.role === "user" ? `<div class="bubble-me">${esc(x.text)}</div>`
    : `<div class="bubble-ai"><span class="ai-mark">${ic("spark", "sm")}</span><div class="grow">${x.html}</div></div>`).join("");
  return `<div class="asst">
    <aside class="asst-side">
      <button class="btn btn-sm" data-act="as-new" style="width:100%">${ic("plus", "sm")}${t("new_chat")}</button>
      <div class="nav-label">${t("history")}</div>
      ${HISTORY.map((h) => `<button class="asst-h truncate">${esc(L(h))}</button>`).join("")}
    </aside>
    <section class="asst-main">
      <div class="asst-top"><a class="icon-btn mobile-only" href="#/home" aria-label="back">${ic("back")}</a>${scopeSel}<span class="grow"></span>${A.msgs.length ? `<button class="btn btn-sm btn-ghost" data-act="as-new">${ic("plus", "sm")}<span class="hide-sm">${t("new_chat")}</span></button>` : ""}</div>
      <div class="asst-feed" id="asst-feed">${A.msgs.length ? `<div class="asst-col">${feed}</div>` : empty}</div>
      <div class="asst-compose"><div class="asst-col">${composerHTML("asst", "as-q", ["many"], t("ai_compose_ph"))}</div></div>
    </section>
  </div>`;
}

/* Routes a recipe tap to the surface it was invoked from. */
function runRecipe(id) {
  const r = route();
  if (r.name === "room") {
    const R = S.rooms[r.id];
    roomAsk(R, id);
    R.aiBadge = false;
    refreshRoom(["right"]);
    const pb = $("#panel-body"); if (pb) pb.scrollTop = pb.scrollHeight;
  } else if (r.name === "m") detailRecipe(id);
  else if (r.name === "assistant") asstRecipe(id);
}
