/* MeetingVoice clickable prototype. Vanilla JS, no build step; hash routing. */

const ICONS = {
  home: '<path d="M3 10.5 12 3l9 7.5"/><path d="M5 9v11h5v-6h4v6h5V9"/>',
  calendar: '<rect x="3" y="4.5" width="18" height="16.5" rx="2"/><path d="M16 2.5v4M8 2.5v4M3 10h18"/>',
  folder: '<path d="M3 7a2 2 0 0 1 2-2h4l2 2.5h8a2 2 0 0 1 2 2V17a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
  check: '<path d="M20 6 9 17l-5-5"/>',
  checksq: '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="m8.5 12 2.5 2.5 4.5-5"/>',
  search: '<circle cx="11" cy="11" r="7"/><path d="m20.5 20.5-4.2-4.2"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  mic: '<rect x="9" y="2.5" width="6" height="12" rx="3"/><path d="M18.5 11a6.5 6.5 0 0 1-13 0M12 17.5v4"/>',
  stop: '<rect x="6.5" y="6.5" width="11" height="11" rx="2" fill="currentColor"/>',
  x: '<path d="M18 6 6 18M6 6l12 12"/>',
  back: '<path d="m15 18-6-6 6-6"/>',
  right: '<path d="m9 18 6-6-6-6"/>',
  down: '<path d="m6 9 6 6 6-6"/>',
  users: '<path d="M16 20v-1.5a4 4 0 0 0-4-4H7a4 4 0 0 0-4 4V20"/><circle cx="9.5" cy="7.5" r="3.5"/><path d="M21 20v-1.5a4 4 0 0 0-3-3.85M15.5 4.2a3.5 3.5 0 0 1 0 6.6"/>',
  msg: '<path d="M20 14.5a2 2 0 0 1-2 2H8l-4 3.5V6a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2z"/>',
  spark: '<path d="M12 3.5 13.6 9a1.5 1.5 0 0 0 1 1l5.4 1.6-5.4 1.6a1.5 1.5 0 0 0-1 1L12 19.5l-1.6-5.4a1.5 1.5 0 0 0-1-1L4 11.5l5.4-1.6a1.5 1.5 0 0 0 1-1z"/>',
  link: '<path d="M10 13.5a4.5 4.5 0 0 0 6.8.5l2.7-2.7a4.5 4.5 0 0 0-6.4-6.4L11.6 6.4"/><path d="M14 10.5a4.5 4.5 0 0 0-6.8-.5l-2.7 2.7a4.5 4.5 0 0 0 6.4 6.4l1.5-1.5"/>',
  mail: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3.5 6.5 8.5 6 8.5-6"/>',
  star: '<path d="m12 3 2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z"/>',
  quote: '<path d="M7 7h4v4c0 3-1.5 5-4 6M14 7h4v4c0 3-1.5 5-4 6"/>',
  note: '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h4"/>',
  play: '<path d="M7 4.5v15l12.5-7.5z" fill="currentColor"/>',
  share: '<path d="M12 15V3.5M8 7.5l4-4 4 4"/><path d="M5 12v7a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-7"/>',
  download: '<path d="M12 3.5V15M8 11l4 4 4-4"/><path d="M5 17v2a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-2"/>',
  send: '<path d="M21 3 10.5 13.5M21 3l-6.5 18-4-7.5-7.5-4z"/>',
  hand: '<path d="M18 11.5V6.5a1.5 1.5 0 0 0-3 0V11M15 10.5V4.5a1.5 1.5 0 0 0-3 0v6M12 10.5V5.5a1.5 1.5 0 0 0-3 0v8.5"/><path d="M18 9.5a1.5 1.5 0 0 1 3 0v3.5a8 8 0 0 1-8 8h-.5a7 7 0 0 1-5.6-2.8L4 15.2a1.6 1.6 0 0 1 2.4-2l2.6 2.3"/>',
  clock: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
  alert: '<circle cx="12" cy="12" r="8.5"/><path d="M12 8v4.5M12 16h.01"/>',
  pass: '<path d="M5 12h13M13 6l6 6-6 6"/>',
  more: '<circle cx="5" cy="12" r="1.2" fill="currentColor"/><circle cx="12" cy="12" r="1.2" fill="currentColor"/><circle cx="19" cy="12" r="1.2" fill="currentColor"/>',
  upload: '<path d="M12 15V3.5M8 7.5l4-4 4 4"/><path d="M5 15v4a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-4"/>'
};
const ic = (name, cls = "") => `<svg class="svg ${cls}" viewBox="0 0 24 24" aria-hidden="true">${ICONS[name] || ""}</svg>`;

const $ = (s, r = document) => r.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const clone = (o) => JSON.parse(JSON.stringify(o));
const TODAY = "2026-12-16";
const WEEK_END = "2026-12-22";

const S = {
  lang: localStorage.getItem("mv-lang") || "vi",
  meetingsFilter: "all",
  tagFilter: null,
  projectTab: "meetings",
  taskTab: "mine",
  taskPanel: null,
  detail: { tab: "summary", mTab: "summary", turn: "all", asks: [], scope: "meeting" },
  tasks: clone(TASKS),
  rooms: {},
  overlay: null,
  search: { q: "", mode: "search", sel: 0, scope: null, answer: null },
  create: null,
  review: null,
  agendas: {},
  brief: null,
  asst: { scope: "all", msgs: [], weekly: false }
};

const L = (v) => (v && typeof v === "object" && "vi" in v ? v[S.lang] : v ?? "");
const t = (k, vars) => {
  let s = I18N[S.lang][k] ?? k;
  if (vars) Object.keys(vars).forEach((n) => { s = s.replace(`{${n}}`, vars[n]); });
  return s;
};
const person = (id) => PEOPLE[id] || { name: id, role: "", bg: "#ebe8e4" };
const pname = (id) => (id === ME ? t("you") : person(id).name);
const meeting = (id) => MEETINGS.find((m) => m.id === id);
const project = (id) => PROJECTS.find((p) => p.id === id);
const tagLabel = (k) => L(TAG_LABEL[k]) || k;
const av = (id, size = "") => `<span class="av ${size}" style="background:${person(id).bg}" title="${esc(person(id).full || person(id).name)}">${esc(person(id).name[0])}</span>`;
const avStack = (ids, max = 4) => `<span class="stack-av">${ids.slice(0, max).map((i) => av(i)).join("")}${ids.length > max ? `<span class="av" style="background:var(--surface)">+${ids.length - max}</span>` : ""}</span>`;
const badge = (status) => {
  const map = { live: ["live", "st_live"], proc: ["proc", "st_proc"], done: ["done", "st_done"], sched: ["sched", "st_sched"] };
  const [cls, key] = map[status];
  return `<span class="badge ${cls}"><span class="d"></span>${t(key)}</span>`;
};
const wave = (idle = false) => `<span class="wave ${idle ? "idle" : ""}"><i></i><i></i><i></i><i></i><i></i></span>`;
const fmtDur = (m) => `${m} ${t("min")}`;
const pad = (n) => String(n).padStart(2, "0");

/* ---------- Toasts ---------- */
function toast(msg, actionLabel, action) {
  const el = document.createElement("div");
  el.className = "toast";
  el.innerHTML = `<span>${esc(msg)}</span>${actionLabel ? `<button>${esc(actionLabel)}</button>` : ""}`;
  if (action) el.querySelector("button").onclick = () => { action(); el.remove(); };
  $("#toasts").appendChild(el);
  setTimeout(() => el.remove(), 3600);
}

/* ---------- Shell ---------- */
function route() {
  const h = location.hash.replace(/^#\/?/, "") || "home";
  const [path, query] = h.split("?");
  const parts = path.split("/");
  const params = Object.fromEntries(new URLSearchParams(query || ""));
  return { name: parts[0], id: parts[1], params };
}

function navItems() {
  const open = S.tasks.filter((k) => k.who === ME && k.state !== "done").length;
  return [
    { key: "home", icon: "home", label: t("nav_home"), href: "#/home" },
    { key: "meetings", icon: "calendar", label: t("nav_meetings"), href: "#/meetings" },
    { key: "projects", icon: "folder", label: t("nav_projects"), href: "#/projects" },
    { key: "tasks", icon: "checksq", label: t("nav_tasks"), href: "#/tasks", count: open },
    { key: "assistant", icon: "spark", label: t("nav_assistant"), href: "#/assistant" }
  ];
}

function renderShell(r) {
  const activeKey = { home: "home", meetings: "meetings", room: "meetings", m: "meetings", projects: "projects", tasks: "tasks", assistant: "assistant" }[r.name] || "home";
  $("#sidebar").innerHTML = `
    <div class="brand"><span class="brand-mark"><div><span style="height:5px"></span><span style="height:11px"></span><span style="height:7px"></span></div></span><span class="label">MeetingVoice</span></div>
    <button class="btn btn-primary new-btn" data-act="create" title="${esc(t("new_meeting"))}">${ic("plus")}<span class="label">${t("new_meeting")}</span></button>
    ${navItems().map((n) => `<a class="nav-item ${n.key === activeKey ? "active" : ""}" href="${n.href}" title="${esc(n.label)}">${ic(n.icon)}<span class="label">${n.label}</span>${n.count ? `<span class="count">${n.count}</span>` : ""}</a>`).join("")}
    <div class="nav-label">${t("projects")}</div>
    <div class="projects">${PROJECTS.map((p) => `<a class="nav-item ${r.name === "projects" && r.id === p.id ? "active" : ""}" href="#/projects/${p.id}"><span class="nav-dot" style="background:${p.color}"></span><span class="label truncate">${esc(L(p.name))}</span></a>`).join("")}</div>
    <div class="sidebar-foot">
      ${langToggle()}
      <div class="me-row">${av(ME, "md")}<div class="me-name"><div class="small semibold">${esc(person(ME).full)}</div><div class="xs muted">ha@congty.vn</div></div></div>
    </div>`;
  $("#tabbar").innerHTML = `
    <a href="#/home" class="${activeKey === "home" ? "on" : ""}">${ic("home", "lg")}${t("nav_home")}</a>
    <a href="#/meetings" class="${activeKey === "meetings" ? "on" : ""}">${ic("calendar", "lg")}${t("nav_meetings")}</a>
    <button class="fab" data-act="create" aria-label="${esc(t("new_meeting"))}">${ic("plus", "lg")}</button>
    <a href="#/tasks" class="${activeKey === "tasks" ? "on" : ""}">${ic("checksq", "lg")}${t("tasks")}</a>
    <a href="#/projects" class="${activeKey === "projects" ? "on" : ""}">${ic("folder", "lg")}${t("nav_projects")}</a>`;
  $("#app").classList.toggle("immersive", r.name === "room");
}

const langToggle = () => `<div class="lang" role="group" aria-label="${esc(t("lang"))}"><button class="${S.lang === "vi" ? "on" : ""}" data-act="lang" data-v="vi">VI</button><button class="${S.lang === "en" ? "on" : ""}" data-act="lang" data-v="en">EN</button></div>`;

const pageHead = (title, extra = "") => `
  <div class="page-head">
    <h1>${esc(title)}</h1>
    ${extra}
    <button class="searchbar desktop-only" data-act="search">${ic("search")}<span class="grow truncate">${t("search_ph")}</span><span class="kbd">Ctrl K</span></button>
    <span class="mobile-only" style="margin-left:auto;gap:4px;align-items:center">${langToggle()}<a class="icon-btn" href="#/assistant" aria-label="${esc(t("nav_assistant"))}">${ic("spark", "lg")}</a><button class="icon-btn" data-act="search" aria-label="${esc(t("search_ph"))}">${ic("search", "lg")}</button></span>
  </div>`;

/* ---------- Home ---------- */
function meetingRow(m, opts = {}) {
  const href = m.status === "live" ? `#/room/${m.id}` : m.status === "sched" ? "" : `#/m/${m.id}`;
  const p = project(m.project);
  const left = opts.time ? `<div class="when tnum">${esc(L(m.when))}</div>` : "";
  const meta = [
    p ? `<span>${esc(L(p.name))}</span>` : "",
    m.date && !opts.time ? `<span class="sep-dot"></span><span>${esc(L(m.date))}</span>` : "",
    m.dur ? `<span class="sep-dot"></span><span class="tnum">${fmtDur(m.dur)}</span>` : "",
    `<span class="sep-dot"></span><span>${m.people.length} ${t("people")}</span>`
  ].join("");
  const right = m.status === "sched"
    ? `<span class="hide-sm">${avStack(m.people, 3)}</span><button class="btn btn-sm btn-ghost" data-act="brief" data-id="${m.id}">${ic("spark", "sm")}<span class="hide-sm">${t("prep")}</span></button>${opts.startable ? `<button class="btn btn-sm" data-act="start-sched" data-id="${m.id}">${t("start")}</button>` : ""}`
    : `<span class="hide-sm chips">${m.tags.map((g) => `<span class="tag">${esc(tagLabel(g))}</span>`).join("")}</span>${m.status !== "done" ? badge(m.status) : ""}`;
  const inner = `${left}<div class="grow"><div class="title truncate">${esc(L(m.title))}</div><div class="meta">${meta}</div></div>${right}`;
  return href ? `<a class="row" href="${href}">${inner}</a>` : `<div class="row">${inner}</div>`;
}

function myOpenTasks() {
  return S.tasks.filter((k) => k.who === ME && k.state !== "done").sort((a, b) => (a.due || "9") < (b.due || "9") ? -1 : 1);
}

function taskLine(k, compact = false) {
  const late = k.due && k.due < TODAY && k.state !== "done";
  const m = meeting(k.meeting);
  return `<div class="task-row ${k.state === "done" ? "done" : ""}">
    <button class="check round ${k.state === "done" ? "on" : ""}" data-act="toggle-task" data-id="${k.id}" aria-label="${esc(t("mark_done"))}">${k.state === "done" ? ic("check", "sm") : ""}</button>
    <button class="grow" style="text-align:left" data-act="open-task" data-id="${k.id}">
      <div class="title">${esc(L(k.title))}</div>
      <div class="xs muted hstack" style="gap:6px;flex-wrap:wrap">${k.dueLabel ? `<span class="${late ? "due-late" : ""}">${esc(L(k.dueLabel))}</span>` : `<span>${t("no_due")}</span>`}${!compact && m ? `<span class="sep-dot"></span><span class="truncate">${esc(L(m.title))}</span>` : ""}</div>
    </button>
  </div>`;
}

function viewHome() {
  const live = MEETINGS.filter((m) => m.status === "live");
  const today = MEETINGS.filter((m) => m.status === "sched" && m.dayLabel === "today");
  const tomorrow = MEETINGS.filter((m) => m.status === "sched" && m.dayLabel === "tomorrow");
  const recent = MEETINGS.filter((m) => m.status === "done" || m.status === "proc").slice(0, 4);
  const tasks = myOpenTasks().slice(0, 4);
  const liveCards = live.map((m) => {
    const room = S.rooms[m.id] || (m.id === "m1" ? { recorder: "minh", turns: ROOM.turns.map((x, i) => (i === 1 ? { ...x } : { ...x, end: x.end || "x" })) } : { recorder: null, turns: [] });
    const turnLabel = room.recorder ? L(openTurn(room)?.label) : "";
    return `<div class="live-card">
      ${badge("live")}
      <div class="grow"><div class="title truncate">${esc(L(m.title))}</div>
      <div class="small muted">${room.recorder ? `${esc(pname(room.recorder))} ${t("is_recording")}${turnLabel ? ` · ${esc(turnLabel)}` : ""}` : t("nobody")}</div></div>
      ${avStack(m.people, 4)}
      <a class="btn btn-rec" href="#/room/${m.id}">${t("join")}</a>
    </div>`;
  }).join("");
  return `<div class="page">
    ${pageHead(t("nav_home"))}
    ${liveCards}
    <div class="home-grid">
      <div>
        <div class="section">
          <div class="section-head"><h2>${t("coming_up")}</h2><a class="link" href="#/meetings?f=upcoming">${t("see_all")}</a></div>
          <div class="xs muted" style="padding:0 8px 4px">${t("f_today")}</div>
          <div class="list">${today.map((m) => meetingRow(m, { time: true, startable: true })).join("")}</div>
          <div class="xs muted" style="padding:12px 8px 4px">${S.lang === "vi" ? "Ngày mai" : "Tomorrow"}</div>
          <div class="list">${tomorrow.map((m) => meetingRow(m, { time: true })).join("")}</div>
        </div>
        <div class="section">
          <div class="section-head"><h2>${t("recent")}</h2><a class="link" href="#/meetings">${t("see_all")}</a></div>
          <div class="list">${recent.map((m) => meetingRow(m)).join("")}</div>
        </div>
      </div>
      <div>
        <div class="section">
          <button class="ask-box" data-act="search" data-mode="ask">${ic("spark")}<span class="grow">${t("ask_ph")}</span><span class="kbd">Ctrl K</span></button>
          <div class="suggest">
            <button data-act="search" data-mode="ask" data-q="${esc(t("sample_q2"))}">${esc(t("sample_q2"))}</button>
            <button data-act="search" data-q="${esc(t("sample_q1"))}">${esc(t("sample_q1"))}</button>
          </div>
        </div>
        <div class="section">
          <div class="section-head"><h2>${t("due_soon")}</h2><a class="link" href="#/tasks">${t("see_all")}</a></div>
          <div>${tasks.length ? tasks.map((k) => taskLine(k)).join("") : `<div class="empty small">${t("no_tasks")}</div>`}</div>
        </div>
      </div>
    </div>
  </div>`;
}

/* ---------- Meetings list ---------- */
function viewMeetings(r) {
  if (r.params.f) { S.meetingsFilter = r.params.f; history.replaceState(null, "", "#/meetings"); }
  const f = S.meetingsFilter;
  let list = MEETINGS.filter((m) => f === "all" || (f === "upcoming" ? ["sched", "live"].includes(m.status) : ["done", "proc"].includes(m.status)));
  if (S.tagFilter) list = list.filter((m) => m.tags.includes(S.tagFilter));
  const tags = Object.keys(TAG_LABEL);
  return `<div class="page">
    ${pageHead(t("nav_meetings"))}
    <div class="hstack" style="flex-wrap:wrap;gap:10px;margin-bottom:14px">
      <div class="seg">${["all", "upcoming", "done"].map((k) => `<button class="${f === k ? "on" : ""}" data-act="mfilter" data-v="${k}">${t("f_" + k)}</button>`).join("")}</div>
      <div class="chips">${tags.map((g) => `<button class="chip ${S.tagFilter === g ? "on" : ""}" data-act="tagfilter" data-v="${g}">#${esc(tagLabel(g))}</button>`).join("")}</div>
    </div>
    <div class="list">${list.map((m) => meetingRow(m, { time: m.status === "sched" || m.status === "live", startable: m.status === "sched" })).join("") || `<div class="empty">-</div>`}</div>
  </div>`;
}

/* ---------- Projects ---------- */
function viewProjects() {
  return `<div class="page">
    ${pageHead(t("nav_projects"))}
    <div class="list">${PROJECTS.map((p) => {
      const ms = MEETINGS.filter((m) => m.project === p.id);
      const open = S.tasks.filter((k) => meeting(k.meeting)?.project === p.id && k.state !== "done").length;
      return `<a class="row" href="#/projects/${p.id}"><span class="nav-dot" style="background:${p.color};width:10px;height:10px"></span>
        <div class="grow"><div class="title">${esc(L(p.name))}</div><div class="meta">${ms.length} ${t("meetings_n")}<span class="sep-dot"></span>${open} ${t("open_tasks")}</div></div>${avStack(p.members, 4)}</a>`;
    }).join("")}</div>
  </div>`;
}

function viewProject(id) {
  const p = project(id) || PROJECTS[0];
  const ms = MEETINGS.filter((m) => m.project === p.id && (!S.tagFilter || m.tags.includes(S.tagFilter)));
  const groups = [
    [t("this_week"), ms.filter((m) => m.day >= "2026-12-16")],
    [t("last_week"), ms.filter((m) => m.day >= "2026-12-09" && m.day < "2026-12-16")],
    [t("earlier"), ms.filter((m) => m.day < "2026-12-09")]
  ].filter((g) => g[1].length);
  const ptasks = S.tasks.filter((k) => meeting(k.meeting)?.project === p.id);
  const tags = [...new Set(MEETINGS.filter((m) => m.project === p.id).flatMap((m) => m.tags))];
  const tab = S.projectTab;
  let body = "";
  if (tab === "meetings") {
    body = `<div class="chips" style="margin-bottom:10px">${tags.map((g) => `<button class="chip ${S.tagFilter === g ? "on" : ""}" data-act="tagfilter" data-v="${g}">#${esc(tagLabel(g))}</button>`).join("")}</div>
      ${groups.map(([label, list]) => `<div class="xs muted" style="padding:12px 8px 4px">${label}</div><div class="list">${list.map((m) => meetingRow(m, { time: m.status === "sched" || m.status === "live", startable: m.status === "sched" })).join("")}</div>`).join("")}`;
  } else if (tab === "tasks") {
    body = ptasks.map((k) => taskLine(k)).join("");
  } else {
    body = `<div class="list">${p.members.map((u) => `<div class="row">${av(u, "md")}<div class="grow"><div class="title">${esc(person(u).full)}</div><div class="meta">${esc(L(person(u).role))}</div></div></div>`).join("")}</div>`;
  }
  return `<div class="page">
    <div class="crumbs"><a href="#/projects">${t("nav_projects")}</a>${ic("right", "sm")}</div>
    ${pageHead(L(p.name), `<span class="desktop-only">${avStack(p.members)}</span>`)}
    <div class="hstack" style="margin:-6px 0 16px;flex-wrap:wrap">
      <span class="small muted">${MEETINGS.filter((m) => m.project === p.id).length} ${t("meetings_n")} · ${ptasks.filter((k) => k.state !== "done").length} ${t("open_tasks")}</span>
      <span class="grow"></span>
      <button class="btn" data-act="search" data-mode="ask" data-scope="${p.id}">${ic("spark")}${t("ask_project")}</button>
      <button class="btn btn-primary" data-act="create" data-project="${p.id}">${ic("plus")}${t("new_meeting")}</button>
    </div>
    <div class="tabs" style="padding:0;margin-bottom:12px">${["meetings", "tasks", "members"].map((k) => `<button class="${tab === k ? "on" : ""}" data-act="ptab" data-v="${k}">${t(k === "meetings" ? "nav_meetings" : k === "tasks" ? "tasks" : "members")}</button>`).join("")}</div>
    ${body}
  </div>`;
}

/* ---------- Tasks ---------- */
function viewTasks() {
  const mine = S.taskTab === "mine";
  const list = S.tasks.filter((k) => (mine ? k.who === ME : k.by === ME && k.who !== ME));
  const open = list.filter((k) => k.state !== "done");
  const groups = [
    ["overdue", open.filter((k) => k.due && k.due < TODAY)],
    ["this_week", open.filter((k) => k.due && k.due >= TODAY && k.due <= WEEK_END)],
    ["later", open.filter((k) => !k.due || k.due > WEEK_END)],
    ["done", list.filter((k) => k.state === "done")]
  ].filter((g) => g[1].length);
  return `<div class="page" style="max-width:760px">
    ${pageHead(t("nav_tasks"))}
    <div class="seg" style="margin-bottom:12px"><button class="${mine ? "on" : ""}" data-act="ttab" data-v="mine">${t("assigned_me")}</button><button class="${!mine ? "on" : ""}" data-act="ttab" data-v="byme">${t("assigned_by_me")}</button></div>
    ${groups.map(([k, items]) => `<div class="section" style="margin-bottom:18px"><div class="section-head"><h2 class="${k === "overdue" ? "due-late" : ""}">${t(k)}</h2><span class="xs muted">${items.length}</span></div>
      <div class="list" style="border-top:0">${items.map((x) => {
        const sync = x.sync === "sent" ? `<span class="sync">${ic("calendar", "sm")}${ic("mail", "sm")}</span>` : x.sync === "failed" ? `<span class="badge fail">${t("sync_failed")}</span>` : `<span class="badge proc">${t("sync_pending")}</span>`;
        return `<div class="hstack" style="border-bottom:1px solid var(--line)"><div class="grow">${taskLine(x).replace('class="task-row', 'style="border:0" class="task-row')}</div>${mine ? "" : `<span class="hstack small muted">${av(x.who)}<span class="hide-sm">${esc(pname(x.who))}</span></span>`}${sync}</div>`;
      }).join("")}</div></div>`).join("") || `<div class="empty">${t("no_tasks")}</div>`}
  </div>`;
}

function taskPanel() {
  const k = S.tasks.find((x) => x.id === S.taskPanel);
  if (!k) return "";
  const m = meeting(k.meeting);
  const line = k.ref ? (DETAIL.m5.lines.find((l) => l.id === k.ref)) : null;
  return `<div class="scrim" data-act="close-overlay" style="background:rgba(15,15,16,.18)"></div>
  <aside class="sheet-panel" role="dialog" aria-label="${esc(L(k.title))}">
    <div class="dialog-head"><span class="grow"></span><button class="icon-btn" data-act="close-overlay" aria-label="close">${ic("x")}</button></div>
    <div class="dialog-body" style="padding-top:0">
      <h2 style="font-size:17px;font-weight:600;line-height:1.4">${esc(L(k.title))}</h2>
      <label class="field-label">${t("status")}</label>
      <div class="seg">${["todo", "doing", "done"].map((s) => `<button class="${k.state === s ? "on" : ""}" data-act="task-state" data-id="${k.id}" data-v="${s}">${t(s)}</button>`).join("")}</div>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px">
        <div><label class="field-label">${t("due")}</label><input class="input" type="date" value="${k.due}" data-act="task-due" data-id="${k.id}"></div>
        <div><label class="field-label">${t("assignee")}</label><div class="input hstack">${av(k.who)}${esc(person(k.who).full)}</div></div>
      </div>
      <label class="field-label">${t("from_meeting")}</label>
      <div class="panel panel-pad">
        <a class="semibold" href="#/m/${m.id}${k.ref ? `?line=${k.ref}` : ""}">${esc(L(m.title))}</a>
        <div class="xs muted">${esc(L(m.date || m.when))} · ${t("assigned_by")} ${esc(pname(k.by))}</div>
        ${line ? `<div class="small" style="margin-top:10px;border-left:2px solid var(--line-strong);padding-left:10px">${esc(L(line.text))}</div>
        <a class="btn btn-sm" style="margin-top:10px" href="#/m/${m.id}?line=${k.ref}">${ic("play", "sm")}${t("play_clip")} · ${line.t}</a>` : ""}
      </div>
      <div class="hstack small muted" style="margin-top:14px">${k.sync === "sent" ? `${ic("calendar", "sm")}${ic("mail", "sm")}${t("synced")}` : k.sync === "failed" ? `<span class="badge fail">${ic("alert", "sm")}${t("sync_failed")}</span><button class="btn btn-sm" data-act="retry" data-id="${k.id}">${S.lang === "vi" ? "Thử lại" : "Retry"}</button>` : `<span class="badge proc">${t("sync_pending")}</span>`}</div>
    </div>
  </aside>`;
}

/* ---------- Live room ---------- */
function roomState(id) {
  if (!S.rooms[id]) {
    const m = meeting(id);
    const seeded = id === "m1";
    S.rooms[id] = {
      id, host: ME, recorder: seeded ? "minh" : null, requested: false, panel: "chat", mTab: "transcript",
      seconds: seeded ? 23 * 60 + 41 : 0, startClock: seeded ? [9, 2] : [new Date().getHours(), new Date().getMinutes()],
      turns: seeded ? clone(ROOM.turns) : [], chat: seeded ? clone(ROOM.chat) : [], tasks: seeded ? clone(ROOM.tasks) : [],
      agenda: seeded ? clone(ROOM.agenda) : clone(S.agendas[id] || []), qOther: 0, qMe: 0, follow: true, myTurnSec: 0, notes: seeded ? clone(ROOM.notes) : { vi: "", en: "" },
      aiQA: [], quote: null, menu: false, people: m.people,
      aiOn: true, aiBadge: false, lastSeen: seeded ? "09:08" : null, firedMem: seeded ? ["mem-token"] : [],
      cards: seeded ? [{ id: "c-t1", kind: "turn", ti: 0, at: 1 }, { id: "c-mem", kind: "memory", mem: "mem-token", at: 2 }] : []
    };
  }
  return S.rooms[id];
}
const clockAt = (R) => {
  const total = R.startClock[0] * 60 + R.startClock[1] + Math.floor(R.seconds / 60);
  return `${pad(Math.floor(total / 60) % 24)}:${pad(total % 60)}`;
};
const timer = (sec) => `${sec >= 3600 ? Math.floor(sec / 3600) + ":" : ""}${pad(Math.floor(sec / 60) % 60)}:${pad(sec % 60)}`;
const openTurn = (R) => R.turns.find((x) => !x.end);

function viewRoom(id) {
  const m = meeting(id);
  if (!m || m.status !== "live") { location.hash = m ? `#/m/${id}` : "#/home"; return ""; }
  const R = roomState(id);
  const isHost = R.host === ME;
  const mPanel = R.mTab !== "transcript";
  return `<div class="room ${mPanel ? "m-panel" : ""}">
    <header class="room-head">
      <a class="icon-btn" href="#/home" aria-label="back">${ic("back")}</a>
      <div class="grow"><h1 class="truncate">${esc(L(m.title))}</h1><div class="xs muted desktop-only">${esc(L(project(m.project)?.name))}${m.tags.map((g) => ` · #${esc(tagLabel(g))}`).join("")}</div></div>
      <span class="badge live"><span class="d"></span><span id="live-timer" class="tnum">${timer(R.seconds)}</span></span>
      <span class="desktop-only">${avStack(R.people, 5)}</span>
      <button class="btn btn-sm desktop-only" data-act="invite">${ic("link", "sm")}${t("invite")} · K7Q-2MX</button>
      <button class="icon-btn mobile-only" data-act="invite" aria-label="${esc(t("invite"))}">${ic("link")}</button>
      ${isHost ? `<button class="btn btn-sm btn-danger" data-act="end-meeting">${t("end_meeting")}</button>` : ""}
    </header>
    <nav class="room-tabs-m">${["transcript", "chat", "tasks", "notes", "ai"].map((k) => `<button class="${R.mTab === k ? "on" : ""}" data-act="room-mtab" data-v="${k}">${t(k)}${k === "chat" && R.chat.length ? `<span class="n xs muted">${R.chat.length}</span>` : ""}${k === "tasks" && R.tasks.length ? `<span class="n xs muted">${R.tasks.length}</span>` : ""}${k === "ai" && R.aiBadge && R.mTab !== "ai" ? '<span class="dot-new"></span>' : ""}</button>`).join("")}</nav>
    <div class="room-body">
      <aside class="room-col room-left" id="room-left">${roomLeft(R)}</aside>
      <section class="room-center">
        <div id="recorder" style="position:relative">${recorderStrip(R)}</div>
        <div class="transcript" id="transcript">${transcriptHTML(R)}</div>
        <button class="btn btn-sm jump" id="jump" data-act="jump" style="display:none">${ic("down", "sm")}${t("jump_live")}</button>
      </section>
      <aside class="room-right" id="room-right">${roomRight(R)}</aside>
    </div>
    <div class="recbar ${R.recorder === ME ? "me" : ""}" id="recbar">${recBar(R)}</div>
  </div>`;
}

function roomLeft(R) {
  const state = (u) => {
    if (R.recorder === u) return `<span class="state rec">${t("recording_now")}</span>`;
    if (u === "tuan" && R.id === "m1") return `<span class="state">${t("typing")}</span>`;
    return `<span class="state">${esc(L(person(u).role))}</span>`;
  };
  return `<div class="col-title"><span>${t("participants")}</span><span>${R.people.length}</span></div>
    ${R.people.map((u) => `<div class="person"><span class="av md" style="background:${person(u).bg}">${esc(person(u).name[0])}<span class="presence ${R.recorder === u ? "rec" : ""}"></span></span>
      <div class="grow"><div class="small semibold truncate">${esc(person(u).name)}${u === ME ? ` <span class="muted medium">(${t("you")})</span>` : ""}${u === R.host ? ` <span class="xs muted medium">· ${t("host")}</span>` : ""}</div>${state(u)}</div></div>`).join("")}
    ${R.agenda.length ? `<div class="col-title" style="margin-top:18px"><span>${t("agenda")}</span></div>
    ${R.agenda.map((a, i) => `<div class="agenda-item ${a.state}"><span class="num">${a.state === "done" ? ic("check", "sm") : i + 1}</span><div class="txt grow">${esc(L(a))}<div class="xs muted">${esc(person(a.who).name)}</div></div></div>`).join("")}` : ""}`;
}

function recorderStrip(R) {
  const turn = openTurn(R);
  if (R.recorder && R.recorder !== ME) {
    return `<div class="recorder other">${av(R.recorder, "md")}
      <div class="grow"><div><span class="who">${esc(person(R.recorder).name)}</span> <span class="muted">${t("is_recording")}</span></div><div class="xs muted">${t("turn")} ${R.turns.length} · ${esc(L(turn?.label))}</div></div>
      ${wave()}
      ${R.requested ? `<span class="xs muted desktop-only">${t("waiting_turn", { name: person(R.recorder).name })}</span><button class="btn btn-sm btn-ghost" data-act="cancel-request">${t("cancel")}</button>` : `<button class="btn" data-act="request-turn">${ic("hand")}${t("request_turn")}</button>`}
    </div>`;
  }
  if (R.recorder === ME) {
    return `<div class="recorder me">${wave()}
      <div class="grow"><div class="semibold">${t("you_recording")} · ${esc(L(turn?.label))}</div><div class="xs muted tnum" id="turn-timer">${timer(R.myTurnSec)}</div></div>
      <div style="position:relative"><button class="btn" data-act="pass-menu">${ic("pass")}${t("pass_turn")}</button>${R.menu ? passMenu(R) : ""}</div>
      <button class="btn btn-rec" data-act="stop-turn">${ic("stop", "sm")}${t("stop")}</button>
    </div>`;
  }
  return `<div class="recorder">${wave(true)}
    <input class="input grow" id="part-label" placeholder="${esc(t("part_ph"))}" value="${esc(t("part_default"))}" style="height:32px">
    <button class="btn btn-rec" data-act="start-turn">${ic("mic", "sm")}${t("record_my_part")}</button>
  </div>`;
}

const passMenu = (R) => `<div class="menu">${R.people.filter((u) => u !== ME).map((u) => `<button data-act="pass-to" data-v="${u}">${av(u)}<span class="grow">${esc(person(u).name)}</span><span class="xs muted">${esc(L(person(u).role))}</span></button>`).join("")}</div>`;

function recBar(R) {
  const turn = openTurn(R);
  if (R.recorder && R.recorder !== ME) {
    return R.requested
      ? `<button class="rec-btn wait" data-act="cancel-request" aria-label="${esc(t("cancel"))}">${ic("x", "lg")}</button><div class="grow"><div class="small semibold">${t("requested")}</div><div class="xs muted">${t("waiting_turn", { name: person(R.recorder).name })}</div></div>`
      : `${av(R.recorder, "lg")}<div class="grow"><div class="small hstack" style="gap:6px"><b>${esc(person(R.recorder).name)}</b> ${t("is_recording")} ${wave()}</div><div class="xs muted">${esc(L(turn?.label))}</div></div><button class="btn" data-act="request-turn">${ic("hand")}${t("request_turn")}</button>`;
  }
  if (R.recorder === ME) {
    return `<button class="rec-btn" data-act="stop-turn" aria-label="${esc(t("stop"))}">${ic("stop", "lg")}</button><div class="grow"><div class="small semibold">${t("you_recording")}</div><div class="xs muted tnum" id="turn-timer-m">${esc(L(turn?.label))} · ${timer(R.myTurnSec)}</div></div><div style="position:relative"><button class="btn btn-sm" data-act="pass-menu">${t("pass_turn")}</button>${R.menu ? passMenu(R).replace('class="menu"', 'class="menu up"') : ""}</div>`;
  }
  return `<button class="rec-btn" data-act="start-turn" aria-label="${esc(t("record_my_part"))}">${ic("mic", "lg")}</button><div class="grow"><div class="small semibold">${t("record_my_part")}</div><div class="xs muted">${t("nobody")}</div></div>`;
}

function transcriptHTML(R) {
  if (!R.turns.length) return `<div class="empty">${ic("mic", "lg")}<div style="margin-top:8px">${t("nobody")}</div></div>`;
  return R.turns.map((turn, ti) => `
    <div class="turn-head">${turn.end ? "" : '<span class="rec-dot"></span>'}<span>${esc(L(turn.label))} · ${esc(person(turn.who).name)}</span><span class="faint medium tnum">${turn.start}${turn.end ? `–${turn.end}` : ""}</span><span class="line"></span></div>
    ${turn.lines.map((l, li) => `
      <div class="utt ${l.draft ? "draft" : ""} ${l.hl ? "hl" : ""}" id="rl-${ti}-${li}">
        <div class="spk">${esc(person(l.who).name)}<span class="ts">${l.t}</span></div>
        <div class="txt">${esc(L(l.text))}</div>
        ${l.taskNote ? `<div class="utt-note">${ic("check", "sm")}${t("task_created")}</div>` : ""}
        ${l.draft ? "" : `<div class="utt-actions"><button data-act="hl" data-t="${ti}" data-l="${li}">${ic("star", "sm")}${t("highlight")}</button><button data-act="mk-task" data-t="${ti}" data-l="${li}">${ic("checksq", "sm")}${t("make_task")}</button><button data-act="quote" data-t="${ti}" data-l="${li}">${ic("quote", "sm")}${t("quote")}</button></div>`}
      </div>`).join("")}`).join("");
}

function roomRight(R) {
  const tabs = ["chat", "tasks", "notes", "ai"];
  const panel = R.mTab !== "transcript" ? R.mTab : R.panel;
  let body = "";
  let composer = "";
  if (panel === "chat") {
    body = R.chat.map((c) => c.who === "ai" ? `<div class="msg ai"><span class="av md ai-av">${ic("spark", "sm")}</span><div class="body"><div class="name">${esc(t("ai_author", { name: pname(c.asker) }))}<span class="time">${c.t}</span></div><div class="pre">${esc(L(c.text))}</div></div></div>` : `<div class="msg">${av(c.who, "md")}<div class="body"><div class="name">${esc(pname(c.who))}<span class="time">${c.t}</span></div>${c.quote ? `<div class="quote">${esc(L(c.quote))}</div>` : ""}<div>${esc(L(c.text))}</div></div></div>`).join("");
    composer = `${R.quote ? `<div class="quote" style="margin:8px 12px 0;display:flex;gap:8px"><span class="grow">${esc(L(R.quote))}</span><button data-act="clear-quote" aria-label="x">${ic("x", "sm")}</button></div>` : ""}
      <form class="composer" data-form="chat"><input class="input" name="v" placeholder="${esc(t("msg_ph"))}" autocomplete="off"><button class="icon-btn" aria-label="send">${ic("send")}</button></form>`;
  } else if (panel === "tasks") {
    body = R.tasks.map((k) => `<div class="task-row"><span class="check round"></span><div class="grow"><div class="title">${esc(L(k.title))}</div><div class="xs muted">${k.who ? esc(pname(k.who)) : t("pick")}${k.due ? ` · ${esc(L(k.due))}` : ""}</div></div></div>`).join("") || `<div class="empty small">-</div>`;
    composer = `<form class="composer" data-form="task"><input class="input" name="v" placeholder="${esc(t("add_task"))}" autocomplete="off"><button class="icon-btn" aria-label="add">${ic("plus")}</button></form>`;
  } else if (panel === "notes") {
    body = `<textarea class="notes-area" data-act="notes">${esc(L(R.notes))}</textarea>`;
  } else {
    ({ body, composer } = aiPanelHTML(R));
  }
  return `<div class="tabs">${tabs.map((k) => `<button class="${panel === k ? "on" : ""}" data-act="room-tab" data-v="${k}">${t(k)}${k === "tasks" && R.tasks.length ? `<span class="n">${R.tasks.length}</span>` : ""}${k === "ai" && R.aiBadge && panel !== "ai" ? '<span class="dot-new"></span>' : ""}</button>`).join("")}</div>
    <div class="tab-body" id="panel-body">${body}</div>${composer}`;
}

function refreshRoom(parts = ["recorder", "transcript", "right", "left", "recbar"]) {
  const r = route();
  if (r.name !== "room") return;
  const R = S.rooms[r.id];
  if (!R) return;
  if (parts.includes("recorder")) $("#recorder").innerHTML = recorderStrip(R);
  if (parts.includes("transcript")) {
    const el = $("#transcript");
    el.innerHTML = transcriptHTML(R);
    if (R.follow) el.scrollTop = el.scrollHeight;
  }
  if (parts.includes("right")) {
    const focused = document.activeElement && document.activeElement.closest("#room-right form");
    const val = focused ? document.activeElement.value : null;
    $("#room-right").innerHTML = roomRight(R);
    const pb = $("#panel-body");
    if (pb) pb.scrollTop = pb.scrollHeight;
    if (focused) { const inp = $("#room-right form input"); if (inp) { inp.focus(); inp.value = val; } }
  }
  if (parts.includes("left")) $("#room-left").innerHTML = roomLeft(R);
  if (parts.includes("recbar")) { const rb = $("#recbar"); rb.className = `recbar ${R.recorder === ME ? "me" : ""}`; rb.innerHTML = recBar(R); }
}

function pushLine(R, who, text) {
  const turn = openTurn(R);
  if (!turn) return;
  const line = { who, t: clockAt(R), text, draft: true };
  turn.lines.push(line);
  refreshRoom(["transcript"]);
  setTimeout(() => { line.draft = false; refreshRoom(agentOnLine(R, line) ? ["transcript", "right"] : ["transcript"]); }, 1300);
}

function startTurn(R, who, label) {
  const cur = openTurn(R);
  if (cur) { cur.end = clockAt(R); agentOnTurnEnd(R, R.turns.indexOf(cur)); }
  R.turns.push({ id: "t" + (R.turns.length + 1), label, who, start: clockAt(R), lines: [] });
  R.recorder = who;
  R.requested = false;
  R.menu = false;
  if (who === ME) R.myTurnSec = 0;
  R.agenda.forEach((a) => { if (a.state === "now") a.state = "done"; });
  const next = R.agenda.find((a) => a.who === who && a.state !== "done");
  if (next) next.state = "now";
}

function stopTurn(R) {
  const cur = openTurn(R);
  if (cur) { cur.end = clockAt(R); agentOnTurnEnd(R, R.turns.indexOf(cur)); }
  R.recorder = null;
  R.menu = false;
}

let streamTick = 0;
setInterval(() => {
  Object.values(S.rooms).forEach((R) => {
    if (meeting(R.id)?.status !== "live") return;
    R.seconds += 1;
    if (R.recorder === ME) R.myTurnSec += 1;
  });
  const r = route();
  if (r.name === "room" && S.rooms[r.id]) {
    const R = S.rooms[r.id];
    const lt = $("#live-timer"); if (lt) lt.textContent = timer(R.seconds);
    const tt = $("#turn-timer"); if (tt) tt.textContent = timer(R.myTurnSec);
    const tm = $("#turn-timer-m"); if (tm) tm.textContent = `${L(openTurn(R)?.label)} · ${timer(R.myTurnSec)}`;
  }
  streamTick += 1;
  if (streamTick % 4 !== 0) return;
  Object.values(S.rooms).forEach((R) => {
    if (meeting(R.id)?.status !== "live" || !R.recorder) return;
    if (R.recorder === ME) {
      const q = ROOM.queueMe[R.qMe];
      if (q) { R.qMe += 1; pushLine(R, q.who, q.text); }
    } else if (R.id === "m1") {
      const q = ROOM.queueOther[R.qOther];
      if (q) { R.qOther += 1; pushLine(R, q.who, q.text); }
    }
  });
}, 1000);

/* ---------- Meeting detail ---------- */
function viewDetail(id, params) {
  const m = meeting(id);
  if (!m) return viewHome();
  if (m.status === "live") { location.hash = `#/room/${id}`; return ""; }
  const D = DETAIL[id] || DETAIL.m5;
  const p = project(m.project);
  const mtasks = S.tasks.filter((k) => k.meeting === id || (!DETAIL[id] && false));
  const pending = mtasks.filter((k) => k.sync === "pending").length;
  const st = S.detail;
  const turnName = (tid) => D.turns.find((x) => x.id === tid);
  const lines = D.lines.filter((l) => st.turn === "all" || l.turn === st.turn);
  let grouped = ""; let lastTurn = null;
  lines.forEach((l) => {
    if (l.turn !== lastTurn) { const tu = turnName(l.turn); grouped += `<div class="turn-head"><span>${esc(L(tu.label))} · ${esc(person(tu.who).name)}</span><span class="line"></span></div>`; lastTurn = l.turn; }
    grouped += `<div class="utt" id="line-${l.id}"><div class="spk">${esc(person(l.who).name)}<span class="ts">${l.t}</span></div><div class="txt">${esc(L(l.text))}</div></div>`;
  });
  const ts = (ref) => { const l = D.lines.find((x) => x.id === ref); return l ? `<button class="ts-btn" data-act="seek" data-ref="${ref}">${l.t}</button>` : ""; };
  const syncBadge = (k) => k.sync === "sent" ? `<span class="sync" title="${esc(t("sync_sent"))}">${ic("calendar", "sm")}${ic("mail", "sm")}</span>` : k.sync === "failed" ? `<button class="badge fail" data-act="retry" data-id="${k.id}">${t("sync_failed")}</button>` : `<span class="badge proc">${t("sync_pending")}</span>`;
  const leftTab = st.mTab === "ask" ? "ask" : st.tab;
  const summaryHTML = `
    <div class="d-section"><h3>${t("summary")}</h3><ul class="bullets">${D.summary.map((s) => `<li><span>${esc(L(s.text))}${ts(s.ref)}</span></li>`).join("")}</ul></div>
    <div class="d-section"><h3>${t("decisions")}</h3><ul class="bullets">${D.decisions.map((s) => `<li><span>${esc(L(s.text))}${ts(s.ref)}</span></li>`).join("")}</ul></div>
    <div class="d-section"><h3>${t("action_items")}</h3>${mtasks.map((k) => `<div class="task-row" style="align-items:center">${av(k.who)}<div class="grow"><div class="title">${esc(L(k.title))}</div><div class="xs muted">${esc(pname(k.who))} · ${k.dueLabel ? esc(L(k.dueLabel)) : t("no_due")}${k.ref ? ` ${ts(k.ref)}` : ""}</div></div>${syncBadge(k)}</div>`).join("")}</div>
    <div class="d-section"><h3>${t("chapters")}</h3>${D.chapters.map((c) => `<button class="row" style="min-height:40px;padding:6px 4px" data-act="seek" data-ref="${c.ref}"><span class="tnum xs muted" style="width:44px">${c.t}</span><span class="grow">${esc(L(c.text))}</span></button>`).join("")}</div>
    <div class="d-section"><h3>${t("related")}</h3>${D.related.map((x) => { const rm = meeting(x.id); return `<a class="row" style="min-height:44px;padding:8px 4px" href="${rm.status === "done" ? `#/m/${rm.id}` : "#/meetings"}"><div class="grow"><div class="title truncate">${esc(L(rm.title))}</div><div class="xs muted">${esc(L(rm.date || rm.when))}</div></div><span class="chip">${t(x.why)}</span></a>`; }).join("")}</div>`;
  const askHTML = detailAskHTML(m, D);
  return `<div class="detail">
    <header class="detail-head">
      <div class="crumbs">${p ? `<a href="#/projects/${p.id}">${esc(L(p.name))}</a>${ic("right", "sm")}` : ""}<a href="#/meetings">${t("nav_meetings")}</a></div>
      <div class="hstack" style="align-items:flex-start;gap:12px">
        <a class="icon-btn mobile-only" href="#/meetings" aria-label="back" style="margin-left:-8px">${ic("back")}</a>
        <h1 class="grow">${esc(L(m.title))}</h1>
        <div class="hstack actions">
          <button class="btn btn-sm" data-act="invite">${ic("share", "sm")}${t("share")}</button>
          <button class="btn btn-sm">${ic("download", "sm")}${t("export")}</button>
          ${pending ? `<button class="btn btn-sm btn-primary" data-act="review" data-id="${id}">${t("review_tasks")} · ${pending}</button>` : ""}
        </div>
      </div>
      <div class="detail-meta">${m.status === "proc" ? badge("proc") : ""}<span>${esc(L(m.date))}</span><span class="sep-dot"></span><span class="tnum">${fmtDur(m.dur)}</span><span class="sep-dot"></span><span>${D.turns.length} ${t("turns")}</span><span class="sep-dot"></span>${avStack(m.people)}${m.tags.map((g) => `<span class="tag">${esc(tagLabel(g))}</span>`).join("")}<button class="chip" style="height:22px" data-act="add-tag">${ic("plus", "sm")}${t("tags")}</button></div>
    </header>
    <nav class="tabs d-tabs-m">${["summary", "transcript", "ask"].map((k) => `<button class="${st.mTab === k ? "on" : ""}" data-act="d-mtab" data-v="${k}">${t(k === "ask" ? "ask" : k)}</button>`).join("")}</nav>
    <div class="detail-body ${st.mTab === "transcript" ? "show-transcript" : ""}">
      <div class="detail-left">
        <div class="tabs left-tabs" style="padding:12px 0 0">${["summary", "ask"].map((k) => `<button class="${leftTab === k ? "on" : ""}" data-act="d-tab" data-v="${k}">${k === "ask" ? ic("spark", "sm") : ""}${t(k === "ask" ? "ask" : k)}</button>`).join("")}</div>
        ${leftTab === "ask" ? askHTML : summaryHTML}
      </div>
      <div class="detail-right">
        <div class="chips" style="padding:12px 16px 4px">${[["all", t("all")], ...D.turns.map((x) => [x.id, `${L(x.label)} · ${person(x.who).name}`])].map(([k, label]) => `<button class="chip ${st.turn === k ? "on" : ""}" data-act="d-turn" data-v="${k}">${esc(label)}</button>`).join("")}</div>
        <div class="transcript" id="d-transcript">${grouped}</div>
        <div class="player"><button class="icon-btn" aria-label="play">${ic("play")}</button><span class="xs tnum muted">13:04 / ${pad(m.dur)}:00</span><div class="progress"><i></i>${D.chapters.map((c) => `<span class="mark" style="left:${(parseInt(c.t) / m.dur) * 100}%"></span>`).join("")}</div><button class="btn btn-sm btn-ghost">1x</button></div>
      </div>
    </div>
  </div>`;
}

function seek(ref) {
  const st = S.detail;
  const narrow = window.matchMedia("(max-width: 1023px)").matches;
  st.turn = "all";
  if (narrow) st.mTab = "transcript";
  render();
  requestAnimationFrame(() => {
    const el = document.getElementById(`line-${ref}`);
    if (!el) return;
    el.scrollIntoView({ block: "center" });
    el.classList.remove("flash"); void el.offsetWidth; el.classList.add("flash");
  });
}

function detailAnswer(q) {
  const D = DETAIL.m5;
  const hits = scoreItems(q, D.lines.map((l) => ({ text: L(l.text), ref: l.id, t: l.t, who: l.who }))).slice(0, 3);
  const use = hits.length ? hits.map((h) => h.item) : [D.lines[7], D.lines[6]].map((l) => ({ text: L(l.text), ref: l.id, t: l.t, who: l.who }));
  return `<ol style="padding-left:18px;margin:0">${use.map((u) => `<li>${esc(person(u.who).name)}: ${esc(u.text)}<button class="ts-btn" data-act="seek" data-ref="${u.ref}">${u.t}</button></li>`).join("")}</ol>`;
}

/* ---------- Search ---------- */
const norm = (s) => String(s).normalize("NFC").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/đ/g, "d").replace(/Đ/g, "D").toLowerCase();
const STOP = new Set(["hop", "cuoc", "ve", "meeting", "meetings", "about", "the", "a", "an", "in", "on", "of", "noi", "cac", "nhung", "gi", "what", "did", "i", "toi", "da", "lam", "la", "co", "khong", "nao", "va", "and", "for", "voi", "trong", "my", "to", "we", "do"]);
/* Optimal string alignment distance: catches typos and swapped letters ("desgin"). */
function osa(a, b) {
  const d = Array.from({ length: a.length + 1 }, (_, i) => [i, ...Array(b.length).fill(0)]);
  for (let j = 1; j <= b.length; j++) d[0][j] = j;
  for (let i = 1; i <= a.length; i++) for (let j = 1; j <= b.length; j++) {
    const c = a[i - 1] === b[j - 1] ? 0 : 1;
    d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + c);
    if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) d[i][j] = Math.min(d[i][j], d[i - 2][j - 2] + 1);
  }
  return d[a.length][b.length];
}
const fuzzy = (w, tk) => w.length >= 4 && tk.length >= 4 && Math.abs(w.length - tk.length) <= 2 && osa(w, tk) <= (tk.length >= 7 ? 2 : 1);
const hasTerm = (n, words, term) => (term.length <= 3 ? words.includes(term) : n.includes(term));
function bigrams(s) { const out = []; for (let i = 0; i < s.length - 1; i++) out.push(s.slice(i, i + 2)); return out; }
function dice(a, b) {
  if (a === b) return 1;
  const A = bigrams(a); const B = bigrams(b);
  if (!A.length || !B.length) return 0;
  let hit = 0; const pool = [...B];
  A.forEach((g) => { const i = pool.indexOf(g); if (i >= 0) { hit++; pool.splice(i, 1); } });
  return (2 * hit) / (A.length + B.length);
}

function parseQuery(q) {
  let n = norm(q);
  const filters = [];
  const timeRules = [
    [/tuan truoc|last week/, { label: "f_last_week", from: "2026-12-09", to: "2026-12-15" }],
    [/hom qua|yesterday/, { label: "f_yesterday", from: "2026-12-15", to: "2026-12-15" }],
    [/hom nay|today/, { label: "f_today", from: TODAY, to: TODAY }]
  ];
  timeRules.forEach(([re, f]) => { if (re.test(n)) { filters.push({ type: "time", ...f }); n = n.replace(re, " "); } });
  const tagRe = /#([\w-]+)/g; let mt;
  while ((mt = tagRe.exec(n))) {
    const key = Object.keys(TAG_LABEL).find((k) => norm(TAG_LABEL[k].vi) === mt[1] || norm(TAG_LABEL[k].en) === mt[1]);
    if (key) filters.push({ type: "tag", tag: key });
  }
  n = n.replace(tagRe, " ");
  PROJECTS.forEach((p) => { [p.name.vi, p.name.en].forEach((nm) => { const k = norm(nm); if (n.includes(k)) { filters.push({ type: "project", id: p.id }); n = n.replace(k, " "); } }); });
  if (/tuan nay|this week/.test(n)) n = n.replace(/tuan nay|this week/, " ");
  const tokens = n.split(/[^a-z0-9-]+/).filter((w) => w.length >= 2 && !STOP.has(w));
  const semantic = new Set();
  SYNONYMS.forEach((group) => {
    const g = group.map(norm);
    const qWords = n.split(/[^a-z0-9-]+/);
    const hit = g.some((term) => hasTerm(n, qWords, term)) || tokens.some((tk) => g.some((term) => term.split(" ").some((w) => fuzzy(w, tk))));
    if (hit) g.forEach((term) => semantic.add(term));
  });
  return { tokens, semantic: [...semantic], filters, commit: /hua|cam ket|commit|promise|owe/.test(n) };
}

function scoreText(text, P) {
  const n = norm(text);
  const words = n.split(/[^a-z0-9-]+/);
  let score = 0; let lexical = false; const marks = [];
  P.tokens.forEach((tk) => {
    if (hasTerm(n, words, tk)) { score += 3; lexical = true; marks.push(tk); return; }
    const w = words.find((x) => fuzzy(x, tk));
    if (w) { score += 2; lexical = true; marks.push(w); }
  });
  P.semantic.forEach((term) => { if (!marks.includes(term) && hasTerm(n, words, term)) { score += 1.2; marks.push(term); } });
  return { score, lexical, marks };
}

function scoreItems(q, items) {
  const P = parseQuery(q);
  return items.map((item) => ({ item, ...scoreText(item.text, P) })).filter((x) => x.score > 0).sort((a, b) => b.score - a.score);
}

function highlight(text, marks) {
  const n = norm(text);
  const ranges = [];
  const isWordChar = (c) => /[a-z0-9]/.test(c || "");
  marks.forEach((mk) => {
    let i = n.indexOf(mk);
    while (i >= 0) {
      const whole = !isWordChar(n[i - 1]) && !isWordChar(n[i + mk.length]);
      if (mk.length > 3 || whole) ranges.push([i, i + mk.length]);
      i = n.indexOf(mk, i + mk.length);
    }
  });
  ranges.sort((a, b) => a[0] - b[0]);
  let out = ""; let pos = 0;
  ranges.forEach(([a, b]) => { if (a < pos) return; out += esc(text.slice(pos, a)) + `<mark>${esc(text.slice(a, b))}</mark>`; pos = b; });
  return out + esc(text.slice(pos));
}

function searchResults() {
  const s = S.search;
  const P = parseQuery(s.q);
  const scopeProject = s.scope;
  const passFilters = (m) => {
    if (!m) return false;
    if (scopeProject && m.project !== scopeProject) return false;
    return P.filters.every((f) => {
      if (f.type === "time") return m.day >= f.from && m.day <= f.to;
      if (f.type === "tag") return m.tags.includes(f.tag);
      if (f.type === "project") return m.project === f.id;
      return true;
    });
  };
  const hasTerms = P.tokens.length || P.semantic.length;
  const boost = (m) => (m.people.includes(ME) ? 0.5 : 0) + (m.day >= "2026-12-09" ? 0.3 : 0);
  const meetingItems = MEETINGS.filter(passFilters).map((m) => {
    const text = `${L(m.title)} ${m.tags.map(tagLabel).join(" ")}`;
    const sc = scoreText(`${m.title.vi} ${m.title.en} ${m.tags.map((g) => `${TAG_LABEL[g].vi} ${TAG_LABEL[g].en}`).join(" ")}`, P);
    const inner = [...(m.id === "m5" ? DETAIL.m5.lines : []), ...MOMENTS.filter((x) => x.meeting === m.id), ...(m.id === "m1" ? ROOM.turns.flatMap((x) => x.lines) : [])]
      .reduce((acc, l) => acc + scoreText(`${l.text.vi} ${l.text.en}`, P).score * 0.25, 0);
    const score = hasTerms ? sc.score + inner : 1;
    return { kind: "meeting", m, score: score + (score > 0 ? boost(m) : 0), marks: scoreText(text, P).marks, lexical: sc.lexical };
  }).filter((x) => x.score > (hasTerms ? 0.6 : 0)).sort((a, b) => b.score - a.score).slice(0, 5);
  const lines = [
    ...DETAIL.m5.lines.map((l) => ({ ...l, meeting: "m5" })),
    ...ROOM.turns.flatMap((x) => x.lines).map((l) => ({ ...l, meeting: "m1" })),
    ...MOMENTS
  ];
  const moments = hasTerms ? lines.filter((l) => passFilters(meeting(l.meeting))).map((l) => {
    const text = L(l.text);
    const sc = scoreText(text, P);
    const scAll = scoreText(`${l.text.vi} ${l.text.en}`, P);
    return { kind: "moment", l, text, score: scAll.score + boost(meeting(l.meeting)) * 0.5, marks: sc.marks, lexical: scAll.lexical };
  }).filter((x) => x.score > 1).sort((a, b) => b.score - a.score).slice(0, 5) : [];
  const tasks = (hasTerms || P.commit) ? S.tasks.filter((k) => passFilters(meeting(k.meeting)) || (P.commit && !P.filters.length)).map((k) => {
    const text = L(k.title);
    const sc = scoreText(`${k.title.vi} ${k.title.en}`, P);
    const score = sc.score + (P.commit && k.who === ME && k.state !== "done" ? 3 : 0);
    return { kind: "task", k, text, score, marks: scoreText(text, P).marks, lexical: sc.lexical };
  }).filter((x) => x.score > 0).sort((a, b) => b.score - a.score).slice(0, 4) : [];
  return { P, groups: [["g_meetings", meetingItems], ["g_moments", moments], ["g_tasks", tasks]].filter((g) => g[1].length) };
}

function searchOverlay() {
  const s = S.search;
  const t0 = performance.now();
  const { P, groups } = searchResults();
  const ms = Math.max(1, Math.round(performance.now() - t0));
  const flat = groups.flatMap((g) => g[1]);
  s.flat = flat;
  if (s.sel >= flat.length) s.sel = Math.max(0, flat.length - 1);
  let idx = -1;
  const chips = [
    ...(s.scope ? [`<button class="chip on" data-act="clear-scope">${esc(L(project(s.scope).name))}<span class="x">${ic("x", "sm")}</span></button>`] : []),
    ...P.filters.map((f) => `<span class="chip on">${f.type === "time" ? t(f.label) : f.type === "tag" ? "#" + esc(tagLabel(f.tag)) : esc(L(project(f.id).name))}</span>`)
  ];
  let body = "";
  if (s.mode === "ask") {
    body = s.answer ? `<div class="answer">${s.answer}</div>` : `<div class="answer muted small">${t("hint_ask")}</div>`;
  } else if (!s.q.trim()) {
    body = `<div class="res-group">${t("try_q")}</div>${[t("sample_q1"), t("sample_q3"), "#" + tagLabel("thiet-ke")].map((q) => `<button class="res" data-act="try" data-q="${esc(q)}"><span class="ico">${ic("search", "sm")}</span><span class="grow">${esc(q)}</span></button>`).join("")}`;
  } else if (!flat.length) {
    body = `<div class="empty small">${t("no_results")}</div>`;
  } else {
    body = groups.map(([g, items]) => `<div class="res-group">${t(g)}</div>${items.map((x) => {
      idx += 1;
      const sel = idx === s.sel ? "sel" : "";
      if (x.kind === "meeting") return `<button class="res ${sel}" data-act="open-res" data-i="${idx}"><span class="ico">${ic(x.m.status === "live" ? "mic" : "calendar", "sm")}</span><span class="grow"><span class="medium">${highlight(L(x.m.title), x.marks)}</span><span class="xs muted" style="display:block">${esc(L(project(x.m.project)?.name))} · ${esc(L(x.m.date || x.m.when))}</span></span>${x.lexical ? "" : `<span class="why">${t("related_match")}</span>`}${x.m.status === "live" ? badge("live") : ""}</button>`;
      if (x.kind === "moment") return `<button class="res ${sel}" data-act="open-res" data-i="${idx}"><span class="ico">${ic("quote", "sm")}</span><span class="grow"><span class="small">${esc(person(x.l.who).name)}: ${highlight(x.text, x.marks)}</span><span class="xs muted" style="display:block">${esc(L(meeting(x.l.meeting).title))} · ${x.l.t}</span></span>${x.lexical ? "" : `<span class="why">${t("related_match")}</span>`}</button>`;
      return `<button class="res ${sel}" data-act="open-res" data-i="${idx}"><span class="ico">${ic("checksq", "sm")}</span><span class="grow"><span class="small">${highlight(x.text, x.marks)}</span><span class="xs muted" style="display:block">${esc(pname(x.k.who))} · ${x.k.dueLabel ? esc(L(x.k.dueLabel)) : t("no_due")}</span></span></button>`;
    }).join("")}`).join("");
  }
  return `<div class="scrim top" data-act="close-overlay"><div class="dialog cmdk" role="dialog" aria-label="${esc(t("search_ph"))}" data-stop>
    <div class="cmdk-input">${ic(s.mode === "ask" ? "spark" : "search", "lg")}<input id="cmdk-q" value="${esc(s.q)}" placeholder="${esc(s.mode === "ask" ? t("ask_ph") : t("search_ph"))}" autocomplete="off" spellcheck="false">
      <div class="seg sm"><button class="${s.mode === "search" ? "on" : ""}" data-act="mode" data-v="search">${t("mode_search")}</button><button class="${s.mode === "ask" ? "on" : ""}" data-act="mode" data-v="ask">${t("mode_ask")}</button></div>
      <button class="icon-btn mobile-only" data-act="close-overlay" aria-label="close">${ic("x")}</button></div>
    ${chips.length ? `<div class="cmdk-filters">${chips.join("")}</div>` : ""}
    <div class="cmdk-results">${body}</div>
    <div class="cmdk-foot"><span class="desktop-only">${s.mode === "ask" ? t("hint_ask") : t("hint_keys")}</span><span class="tnum">${s.q ? `${ms} ms` : ""}</span></div>
  </div></div>`;
}

function askAnswer() {
  const s = S.search;
  const { P, groups } = searchResults();
  const get = (k) => (groups.find((g) => g[0] === k) || [null, []])[1];
  if (P.commit) {
    const mine = S.tasks.filter((k) => k.who === ME && k.state !== "done");
    const ms = [...new Set(mine.map((k) => k.meeting))];
    return `<div>${t("answer_intro", { n: ms.length })}</div><ol>${mine.map((k) => `<li>${esc(L(k.title))}${k.dueLabel ? `, ${esc(L(k.dueLabel))}` : ""}<span class="cite">${ms.indexOf(k.meeting) + 1}</span></li>`).join("")}</ol>
      <div class="sources">${ms.map((id, i) => `<a class="res" href="#/m/${id}" data-act="close-overlay-nav"><span class="cite">${i + 1}</span><span class="grow small">${esc(L(meeting(id).title))}</span><span class="xs muted">${esc(L(meeting(id).date))}</span></a>`).join("")}</div>`;
  }
  const moments = get("g_moments").slice(0, 3);
  if (!moments.length) return `<div class="muted">${t("no_results").split(".")[0]}.</div>`;
  const ms = [...new Set(moments.map((x) => x.l.meeting))];
  return `<div>${t("answer_intro", { n: ms.length })}</div><ol>${moments.map((x) => `<li>${esc(person(x.l.who).name)}: ${esc(x.text)}<span class="cite">${ms.indexOf(x.l.meeting) + 1}</span></li>`).join("")}</ol>
    <div class="sources">${moments.map((x) => `<a class="res" href="#/m/${x.l.meeting}${x.l.id ? `?line=${x.l.id}` : ""}" data-act="close-overlay-nav"><span class="cite">${ms.indexOf(x.l.meeting) + 1}</span><span class="grow small">${esc(L(meeting(x.l.meeting).title))}</span><span class="xs muted tnum">${x.l.t}</span></a>`).join("")}</div>`;
}

function openSearch(opts = {}) {
  S.search = { q: opts.q || "", mode: opts.mode || "search", sel: 0, scope: opts.scope || (route().name === "projects" && route().id ? route().id : null), answer: null };
  S.overlay = "search";
  if (S.search.mode === "ask" && S.search.q) S.search.answer = askAnswer();
  renderOverlay();
}

function openResult(i) {
  const x = S.search.flat[i];
  if (!x) return;
  closeOverlay();
  if (x.kind === "meeting") location.hash = x.m.status === "live" ? `#/room/${x.m.id}` : x.m.status === "sched" ? "#/meetings?f=upcoming" : `#/m/${x.m.id}`;
  else if (x.kind === "moment") location.hash = x.l.meeting === "m1" ? "#/room/m1" : `#/m/${x.l.meeting}${x.l.id ? `?line=${x.l.id}` : ""}`;
  else if (route().name === "tasks") { S.taskPanel = x.k.id; S.overlay = "task"; renderOverlay(); }
  else { S.pendingTask = x.k.id; location.hash = "#/tasks"; }
}

/* ---------- Create meeting ---------- */
function createDialog() {
  const c = S.create;
  const ppl = c.people.map((u) => `<span class="token">${PEOPLE[u] ? av(u) : `<span class="av" style="background:var(--surface-hover)">@</span>`}${esc(PEOPLE[u] ? person(u).name : u)}<button class="icon-btn" style="width:20px;height:20px" data-act="rm-person" data-v="${esc(u)}" aria-label="remove">${ic("x", "sm")}</button></span>`).join("");
  const proj = c.project ? project(c.project) : null;
  const suggest = proj ? proj.members.filter((u) => u !== ME && !c.people.includes(u)) : [];
  return `<div class="scrim" data-act="close-overlay"><form class="dialog" data-form="create" data-stop role="dialog" aria-label="${esc(t("new_meeting"))}">
    <div class="dialog-head"><h2 class="grow">${t("new_meeting")}</h2><button type="button" class="icon-btn" data-act="close-overlay" aria-label="close">${ic("x")}</button></div>
    <div class="dialog-body">
      <input class="input" name="title" placeholder="${esc(t("title_ph"))}" value="${esc(c.title)}" style="height:42px;font-size:16px;font-weight:500;border-color:transparent;padding:0;margin-top:4px" autofocus>
      <div class="seg" style="margin-top:10px"><button type="button" class="${c.mode === "now" ? "on" : ""}" data-act="c-mode" data-v="now">${t("now")}</button><button type="button" class="${c.mode === "schedule" ? "on" : ""}" data-act="c-mode" data-v="schedule">${t("schedule")}</button></div>
      ${c.mode === "schedule" ? `<div style="display:grid;grid-template-columns:1fr 1fr;gap:10px"><div><label class="field-label">${t("date")}</label><input class="input" type="date" value="2026-12-17"></div><div><label class="field-label">${t("time")}</label><input class="input" type="time" value="09:00"></div></div>` : ""}
      <label class="field-label">${t("project")}</label>
      <select class="input" data-act="c-project">${[`<option value="">${t("none")}</option>`, ...PROJECTS.map((p) => `<option value="${p.id}" ${c.project === p.id ? "selected" : ""}>${esc(L(p.name))}</option>`)].join("")}</select>
      <label class="field-label">${t("participants")}</label>
      <div class="token-input">${ppl}<span class="token" style="background:none;flex:1;padding:0"><input id="c-person" placeholder="${esc(t("add_people"))}" list="people-list"></span></div>
      <datalist id="people-list">${Object.keys(PEOPLE).filter((u) => u !== ME).map((u) => `<option value="${esc(person(u).name)}">`).join("")}</datalist>
      ${suggest.length ? `<div class="chips" style="margin-top:8px">${suggest.map((u) => `<button type="button" class="chip" data-act="add-person" data-v="${u}">${ic("plus", "sm")}${esc(person(u).name)}</button>`).join("")}</div>` : ""}
      <label class="field-label">${t("tags")}</label>
      <div class="chips">${Object.keys(TAG_LABEL).map((g) => `<button type="button" class="chip ${c.tags.includes(g) ? "on" : ""}" data-act="c-tag" data-v="${g}">#${esc(tagLabel(g))}</button>`).join("")}</div>
      <div class="option-row" style="margin-top:10px;border:0;padding-bottom:0">${ic("calendar")}<span class="grow small">${t("invite_gcal")}</span><button type="button" class="switch ${c.gcal ? "on" : ""}" data-act="c-gcal" aria-label="${esc(t("invite_gcal"))}"></button></div>
    </div>
    <div class="dialog-foot"><button type="button" class="btn btn-ghost" data-act="upload">${ic("upload", "sm")}<span class="desktop-only">${t("upload_existing")}</span></button><span class="grow"></span><button type="button" class="btn" data-act="close-overlay">${t("cancel")}</button><button class="btn btn-primary">${c.mode === "now" ? `${ic("mic", "sm")}${t("start_meeting")}` : t("schedule")}</button></div>
  </form></div>`;
}

function submitCreate(title) {
  const c = S.create;
  const id = "n" + Date.now();
  const nm = title.trim() || (S.lang === "vi" ? "Cuộc họp mới" : "New meeting");
  const m = { id, status: c.mode === "now" ? "live" : "sched", project: c.project || null, title: { vi: nm, en: nm }, when: { vi: "09:00", en: "9:00 AM" }, dayLabel: "tomorrow", day: c.mode === "now" ? TODAY : "2026-12-17", people: [ME, ...c.people.filter((u) => PEOPLE[u])], tags: c.tags };
  MEETINGS.unshift(m);
  closeOverlay();
  if (c.mode === "now") location.hash = `#/room/${id}`;
  else { toast(t("scheduled_toast")); render(); }
}

/* ---------- Review tasks ---------- */
function reviewDialog() {
  const rows = S.review.rows;
  const m = meeting(S.review.meeting);
  const on = rows.filter((x) => x.on);
  const sendable = on.filter((x) => x.who);
  const missing = on.length - sendable.length;
  return `<div class="scrim" data-act="close-overlay"><div class="dialog wide" data-stop role="dialog" aria-label="${esc(t("review_title"))}">
    <div class="dialog-head"><div class="grow"><h2>${t("review_title")}</h2><div class="small muted">${t("review_sub", { n: rows.length })}</div></div><button class="icon-btn" data-act="close-overlay" aria-label="close">${ic("x")}</button></div>
    <div class="dialog-body">
      <table class="review-table">
        <thead><tr class="xs muted"><td style="width:30px"></td><td>${t("task")}</td><td style="width:170px">${t("assignee")}</td><td style="width:160px">${t("due")}</td></tr></thead>
        <tbody>${rows.map((x, i) => `<tr class="${x.on ? "" : "off"}">
          <td><button class="check ${x.on ? "on" : ""}" data-act="rv-toggle" data-i="${i}" aria-label="toggle">${x.on ? ic("check", "sm") : ""}</button></td>
          <td><input class="cell-input medium" value="${esc(L(x.title))}" data-act="rv-title" data-i="${i}"><div class="src-quote">${ic("quote", "sm")}<span class="truncate">${esc(L(x.quote))}</span><button class="ts-btn" data-act="seek-close" data-ref="${x.ref}">${x.t}</button></div></td>
          <td class="two"><select class="cell-input ${x.on && !x.who ? "cell-warn" : ""}" data-act="rv-who" data-i="${i}"><option value="">${t("pick")}</option>${m.people.map((u) => `<option value="${u}" ${x.who === u ? "selected" : ""}>${esc(person(u).name)}</option>`).join("")}</select></td>
          <td class="two"><input class="cell-input" type="date" value="${x.due || ""}" data-act="rv-due" data-i="${i}"></td>
        </tr>`).join("")}</tbody>
      </table>
      <div class="field-label" style="margin-top:20px">${t("send_via")}</div>
      <div class="option-row">${ic("mail")}<div class="grow"><div class="small medium">${t("email")}</div><div class="xs muted">${t("always_on")}</div></div><span class="switch on locked"></span></div>
      <div class="option-row">${ic("calendar")}<div class="grow"><div class="small medium">${t("gcal")}</div><div class="xs muted">${t("gcal_sub")}</div></div><button class="switch ${S.review.gcal ? "on" : ""}" data-act="rv-gcal" aria-label="${esc(t("gcal"))}"></button></div>
      <div class="option-row">${ic("checksq")}<div class="grow"><div class="small medium">${t("jira")}</div><div class="xs muted">${t("jira_sub")}</div></div><button class="btn btn-sm">${t("connect")}</button></div>
    </div>
    <div class="dialog-foot">${missing ? `<span class="xs" style="color:var(--warning-ink)">${ic("alert", "sm")} ${t("missing_assignee", { n: missing })}</span>` : ""}<span class="grow"></span><button class="btn" data-act="close-overlay">${t("cancel")}</button><button class="btn btn-primary" data-act="rv-send" ${sendable.length ? "" : "disabled"}>${ic("send", "sm")}${t("send_n", { n: sendable.length })}</button></div>
  </div></div>`;
}

function openReview(meetingId) {
  const D = DETAIL.m5;
  const lineOf = (ref) => D.lines.find((l) => l.id === ref);
  const pending = S.tasks.filter((k) => k.meeting === meetingId && k.sync === "pending");
  const rows = pending.map((k) => ({ id: k.id, on: true, title: k.title, who: k.who, due: k.due, ref: k.ref, quote: lineOf(k.ref).text, t: lineOf(k.ref).t }));
  rows.push({ id: null, on: false, title: { vi: "Thêm khối cảm nhận khách hàng vào sprint 4", en: "Add the testimonials block to sprint 4" }, who: null, due: "", ref: "s7", quote: lineOf("s7").text, t: lineOf("s7").t });
  S.review = { meeting: meetingId, rows, gcal: true };
  S.overlay = "review";
  renderOverlay();
}

/* ---------- Overlay plumbing ---------- */
function renderOverlay() {
  const root = $("#overlay-root");
  if (!S.overlay) { root.innerHTML = ""; return; }
  if (S.overlay === "search") {
    const caret = $("#cmdk-q") ? $("#cmdk-q").selectionStart : null;
    root.innerHTML = searchOverlay();
    const inp = $("#cmdk-q"); inp.focus(); if (caret !== null) inp.setSelectionRange(caret, caret);
    const sel = root.querySelector(".res.sel"); if (sel) sel.scrollIntoView({ block: "nearest" });
  } else if (S.overlay === "create") {
    const title = $('#overlay-root [name="title"]')?.value;
    if (title !== undefined) S.create.title = title;
    root.innerHTML = createDialog();
    if (title === undefined) $('#overlay-root [name="title"]').focus();
  } else if (S.overlay === "review") root.innerHTML = reviewDialog();
  else if (S.overlay === "task") root.innerHTML = taskPanel();
  else if (S.overlay === "brief") root.innerHTML = briefDialog();
  else if (S.overlay === "end") {
    root.innerHTML = `<div class="scrim" data-act="close-overlay"><div class="dialog" data-stop role="alertdialog" style="max-width:420px"><div class="dialog-head"><h2>${t("end_title")}</h2></div><div class="dialog-body small soft">${t("end_body")}</div><div class="dialog-foot"><span class="grow"></span><button class="btn" data-act="close-overlay">${t("cancel")}</button><button class="btn btn-rec" data-act="confirm-end">${t("end_meeting")}</button></div></div></div>`;
  }
}
function closeOverlay() { S.overlay = null; S.taskPanel = null; renderOverlay(); }

/* ---------- Render ---------- */
let lastRouteKey = "";
function render() {
  document.documentElement.lang = S.lang;
  const r = route();
  renderShell(r);
  let html = "";
  if (r.name === "home") html = viewHome();
  else if (r.name === "meetings") html = viewMeetings(r);
  else if (r.name === "projects") html = r.id ? viewProject(r.id) : viewProjects();
  else if (r.name === "tasks") html = viewTasks();
  else if (r.name === "room") html = viewRoom(r.id);
  else if (r.name === "m") html = viewDetail(r.id, r.params);
  else if (r.name === "assistant") html = viewAssistant();
  else html = viewHome();
  const view = $("#view");
  const key = location.hash.split("?")[0];
  const keepScroll = key === lastRouteKey ? view.scrollTop : 0;
  view.innerHTML = html;
  view.scrollTop = keepScroll;
  lastRouteKey = key;
  if (r.name === "room" && S.rooms[r.id]) { const el = $("#transcript"); if (el) el.scrollTop = el.scrollHeight; bindTranscriptScroll(S.rooms[r.id]); }
  if (r.name === "m" && r.params.line) { const ref = r.params.line; history.replaceState(null, "", `#/m/${r.id}`); seek(ref); }
  renderOverlay();
}

function bindTranscriptScroll(R) {
  const el = $("#transcript");
  if (!el) return;
  el.addEventListener("scroll", () => {
    const near = el.scrollHeight - el.scrollTop - el.clientHeight < 60;
    R.follow = near;
    $("#jump").style.display = near ? "none" : "inline-flex";
  });
}

/* ---------- Events ---------- */
document.addEventListener("click", (e) => {
  const el = e.target.closest("[data-act]");
  if (!el) return;
  if (el.classList.contains("scrim")) return;
  const a = el.dataset.act; const v = el.dataset.v; const r = route(); const R = r.name === "room" ? S.rooms[r.id] : null;
  switch (a) {
    case "lang": S.lang = v; localStorage.setItem("mv-lang", v); render(); break;
    case "search": openSearch({ mode: el.dataset.mode, q: el.dataset.q, scope: el.dataset.scope }); break;
    case "create": S.create = { title: "", mode: "now", project: el.dataset.project || (r.name === "projects" && r.id) || "web", people: ["minh", "linh"], tags: [], gcal: true }; S.overlay = "create"; renderOverlay(); break;
    case "close-overlay": closeOverlay(); break;
    case "close-overlay-nav": S.overlay = null; renderOverlay(); break;
    case "mfilter": S.meetingsFilter = v; render(); break;
    case "tagfilter": S.tagFilter = S.tagFilter === v ? null : v; render(); break;
    case "ptab": S.projectTab = v; render(); break;
    case "ttab": S.taskTab = v; render(); break;
    case "toggle-task": { const k = S.tasks.find((x) => x.id === el.dataset.id); k.state = k.state === "done" ? "todo" : "done"; render(); break; }
    case "open-task": S.taskPanel = el.dataset.id; S.overlay = "task"; renderOverlay(); break;
    case "task-state": { const k = S.tasks.find((x) => x.id === el.dataset.id); k.state = v; render(); break; }
    case "retry": { const k = S.tasks.find((x) => x.id === el.dataset.id); k.sync = "sent"; toast(t("synced")); render(); break; }
    case "start-sched": { e.preventDefault(); const m = meeting(el.dataset.id); m.status = "live"; m.day = TODAY; location.hash = `#/room/${m.id}`; break; }
    case "invite": navigator.clipboard?.writeText("https://meetingvoice.vn/j/K7Q-2MX").catch(() => {}); toast(t("code_copied")); break;
    case "end-meeting": S.overlay = "end"; renderOverlay(); break;
    case "confirm-end": { const m = meeting(r.id); if (R) stopTurn(R); m.status = "proc"; m.date = { vi: "Hôm nay", en: "Today" }; m.dur = Math.max(1, Math.round((R?.seconds || 60) / 60)); closeOverlay(); location.hash = "#/home"; toast(t("ended_toast")); break; }
    case "request-turn": R.requested = true; refreshRoom(["recorder", "recbar"]); setTimeout(() => { if (!R.requested) return; const from = R.recorder; startTurn(R, ME, { vi: I18N.vi.part_default, en: I18N.en.part_default }); toast(t("turn_passed", { name: person(from).name })); refreshRoom(); }, 3200); break;
    case "cancel-request": R.requested = false; refreshRoom(["recorder", "recbar"]); break;
    case "start-turn": { const lbl = ($("#part-label")?.value || t("part_default")).trim(); startTurn(R, ME, { vi: lbl, en: lbl }); refreshRoom(); break; }
    case "stop-turn": stopTurn(R); refreshRoom(); break;
    case "pass-menu": R.menu = !R.menu; refreshRoom(["recorder", "recbar"]); break;
    case "pass-to": startTurn(R, v, person(v).role); refreshRoom(); break;
    case "room-tab": R.panel = v; if (v === "ai") R.aiBadge = false; refreshRoom(["right"]); break;
    case "room-mtab": R.mTab = v; if (v !== "transcript") R.panel = v; if (v === "ai") R.aiBadge = false; render(); break;
    case "jump": R.follow = true; $("#transcript").scrollTop = $("#transcript").scrollHeight; break;
    case "hl": { const l = R.turns[el.dataset.t].lines[el.dataset.l]; l.hl = !l.hl; refreshRoom(["transcript"]); if (l.hl) toast(t("highlighted")); break; }
    case "mk-task": { const l = R.turns[el.dataset.t].lines[el.dataset.l]; l.taskNote = true; R.tasks.push({ title: l.text, who: l.who, due: null }); refreshRoom(["transcript", "right"]); toast(t("task_created"), S.lang === "vi" ? "Xem" : "View", () => { R.panel = "tasks"; R.mTab = window.matchMedia("(max-width: 639px)").matches ? "tasks" : "transcript"; render(); }); break; }
    case "quote": { const l = R.turns[el.dataset.t].lines[el.dataset.l]; R.quote = l.text; R.panel = "chat"; if (window.matchMedia("(max-width: 639px)").matches) { R.mTab = "chat"; render(); } else refreshRoom(["right"]); $("#room-right form input")?.focus(); break; }
    case "clear-quote": R.quote = null; refreshRoom(["right"]); break;
    case "d-tab": S.detail.tab = v; S.detail.mTab = v; render(); break;
    case "d-mtab": S.detail.mTab = v; if (v !== "transcript") S.detail.tab = v === "ask" ? "ask" : "summary"; render(); break;
    case "d-turn": S.detail.turn = v; render(); break;
    case "seek": seek(el.dataset.ref); break;
    case "seek-close": closeOverlay(); seek(el.dataset.ref); break;
    case "detail-q": S.detail.asks.push({ q: el.dataset.q, a: detailAnswer(el.dataset.q) }); render(); break;
    case "add-tag": toast(S.lang === "vi" ? "Gõ để thêm tag" : "Type to add a tag"); break;
    case "review": openReview(el.dataset.id); break;
    case "rv-toggle": S.review.rows[el.dataset.i].on = !S.review.rows[el.dataset.i].on; renderOverlay(); break;
    case "rv-gcal": S.review.gcal = !S.review.gcal; renderOverlay(); break;
    case "rv-send": {
      const send = S.review.rows.filter((x) => x.on && x.who);
      send.forEach((x) => {
        const k = x.id && S.tasks.find((y) => y.id === x.id);
        if (k) { k.sync = "sent"; k.who = x.who; k.due = x.due; }
        else S.tasks.push({ id: "k" + Date.now(), title: x.title, who: x.who, by: ME, due: x.due, dueLabel: x.due ? { vi: x.due, en: x.due } : null, meeting: S.review.meeting, ref: x.ref, sync: "sent", state: "todo" });
      });
      closeOverlay(); render(); toast(t("sent_toast", { n: send.length })); break;
    }
    case "mode": S.search.mode = v; S.search.answer = v === "ask" && S.search.q ? askAnswer() : null; renderOverlay(); break;
    case "clear-scope": S.search.scope = null; renderOverlay(); break;
    case "try": S.search.q = el.dataset.q; S.search.sel = 0; renderOverlay(); $("#cmdk-q").setSelectionRange(S.search.q.length, S.search.q.length); break;
    case "open-res": openResult(Number(el.dataset.i)); break;
    case "c-mode": S.create.mode = v; renderOverlay(); break;
    case "c-tag": { const i = S.create.tags.indexOf(v); if (i >= 0) S.create.tags.splice(i, 1); else S.create.tags.push(v); renderOverlay(); break; }
    case "c-gcal": S.create.gcal = !S.create.gcal; renderOverlay(); break;
    case "add-person": S.create.people.push(v); renderOverlay(); break;
    case "rm-person": S.create.people = S.create.people.filter((u) => u !== v); renderOverlay(); break;
    case "recipe": runRecipe(v); break;
    case "room-cite": scrollToRoomLine(R, el.dataset.ref); break;
    case "ai-share": { const x = R.aiQA[el.dataset.i]; x.shared = true; R.chat.push({ who: "ai", asker: ME, t: clockAt(R), text: { vi: `${x.q}\n${x.plain}`, en: `${x.q}\n${x.plain}` } }); refreshRoom(["right"]); toast(t("shared_toast")); break; }
    case "ai-toggle": R.aiOn = !R.aiOn; refreshRoom(["right"]); break;
    case "card-dismiss": { const c = R.cards.find((x) => x.id === el.dataset.id); c.dismissed = true; refreshRoom(["right"]); break; }
    case "card-tasks": {
      const c = R.cards.find((x) => x.id === el.dataset.id);
      const pending = turnRecap(R, c.ti).commits.filter((x) => !x.l.taskNote);
      pending.forEach((x) => { x.l.taskNote = true; R.tasks.push({ title: x.l.text, who: x.l.who, due: null }); });
      c.dismissed = true; refreshRoom(["transcript", "right"]); toast(t("tasks_from_turn", { n: pending.length })); break;
    }
    case "p-apply": applyProposal(el.dataset.ctx, Number(el.dataset.i)); break;
    case "p-edit": { const x = proposalList(el.dataset.ctx)[el.dataset.i]; x.editing = !x.editing; render(); break; }
    case "p-discard": proposalList(el.dataset.ctx).splice(Number(el.dataset.i), 1); render(); break;
    case "d-scope": S.detail.scope = v; render(); break;
    case "brief": e.preventDefault(); openBrief(el.dataset.id); break;
    case "brief-pick": { const a = S.brief.agenda[el.dataset.i]; a.on = !a.on; renderOverlay(); break; }
    case "brief-apply": applyBrief(); closeOverlay(); break;
    case "brief-start": { applyBrief(); const m = meeting(el.dataset.id); m.status = "live"; m.day = TODAY; S.overlay = null; location.hash = `#/room/${m.id}`; break; }
    case "as-new": S.asst.msgs = []; render(); break;
    case "as-weekly": S.asst.weekly = !S.asst.weekly; render(); if (S.asst.weekly) toast(t("weekly_on")); break;
    case "upload": toast(S.lang === "vi" ? "Chọn tệp âm thanh để thêm vào cuộc họp" : "Pick an audio file to add to the meeting"); break;
    default: break;
  }
});

/* Scrim click closes only when clicking the backdrop itself. */
document.addEventListener("mousedown", (e) => {
  if (e.target.classList?.contains("scrim")) { e.preventDefault(); closeOverlay(); }
}, true);

document.addEventListener("submit", (e) => {
  const f = e.target.closest("[data-form]");
  if (!f) return;
  e.preventDefault();
  const r = route(); const R = r.name === "room" ? S.rooms[r.id] : null;
  const val = (f.querySelector('[name="v"]')?.value || "").trim();
  switch (f.dataset.form) {
    case "chat": if (!val) return; R.chat.push({ who: ME, t: clockAt(R), text: { vi: val, en: val }, quote: R.quote }); R.quote = null; refreshRoom(["right"]); $("#room-right form input").value = ""; break;
    case "task": if (!val) return; R.tasks.push({ title: { vi: val, en: val }, who: null, due: null }); refreshRoom(["right"]); $("#room-right form input").value = ""; break;
    case "ai": {
      if (!val) return;
      const rc = recipeFromText(val, ["live"]);
      if (rc) roomAsk(R, rc.id); else pushQA(R, { q: val, ...roomFreeAnswer(R, val) });
      refreshRoom(["right"]); $("#ai-q").value = ""; const pb = $("#panel-body"); if (pb) pb.scrollTop = pb.scrollHeight; break;
    }
    case "detail-ask": { if (!val) return; const rc = recipeFromText(val, ["one"]); if (rc) detailRecipe(rc.id); else { S.detail.asks.push({ q: val, a: detailAnswer(val) }); render(); } break; }
    case "asst": { if (!val) return; const rc = recipeFromText(val, ["many"]); if (rc) asstRecipe(rc.id); else asstFree(val); break; }
    case "create": submitCreate(f.querySelector('[name="title"]').value); break;
    default: break;
  }
});

document.addEventListener("input", (e) => {
  if (e.target.id === "cmdk-q") { S.search.q = e.target.value; S.search.sel = 0; S.search.answer = null; renderOverlay(); return; }
  if (e.target.dataset.slash) { onSlashInput(e.target); return; }
  if (e.target.dataset.act === "p-body") { proposalList(e.target.dataset.ctx)[e.target.dataset.i].body = e.target.value; return; }
  const a = e.target.dataset.act;
  const r = route();
  if (a === "notes") { const R = S.rooms[r.id]; R.notes[S.lang] = e.target.value; }
  if (a === "rv-title") S.review.rows[e.target.dataset.i].title = { vi: e.target.value, en: e.target.value };
});

document.addEventListener("change", (e) => {
  const a = e.target.dataset.act;
  if (a === "rv-who") { S.review.rows[e.target.dataset.i].who = e.target.value || null; renderOverlay(); }
  if (a === "rv-due") S.review.rows[e.target.dataset.i].due = e.target.value;
  if (a === "as-scope") { S.asst.scope = e.target.value; S.asst.msgs = []; render(); }
  if (a === "c-project") { S.create.title = $('#overlay-root [name="title"]').value; S.create.project = e.target.value || null; renderOverlay(); }
  if (a === "task-due") { const k = S.tasks.find((x) => x.id === e.target.dataset.id); k.due = e.target.value; const d = new Date(e.target.value + "T00:00"); k.dueLabel = { vi: d.toLocaleDateString("vi-VN", { weekday: "short", day: "numeric", month: "numeric" }), en: d.toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric" }) }; if (k.sync === "sent") toast(S.lang === "vi" ? "Đã cập nhật lịch và gửi email cho người làm" : "Calendar updated and assignee notified"); render(); }
});

document.addEventListener("keydown", (e) => {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") { e.preventDefault(); S.overlay === "search" ? closeOverlay() : openSearch(); return; }
  if (e.key === "Escape" && S.overlay) { closeOverlay(); return; }
  if (e.target.id === "c-person" && e.key === "Enter") {
    e.preventDefault();
    const v = e.target.value.trim();
    if (!v) return;
    const id = Object.keys(PEOPLE).find((u) => norm(person(u).name) === norm(v)) || v;
    if (!S.create.people.includes(id)) S.create.people.push(id);
    S.create.title = $('#overlay-root [name="title"]').value;
    renderOverlay(); $("#c-person").focus();
    return;
  }
  if (S.overlay === "search" && e.target.id === "cmdk-q") {
    const s = S.search;
    if (e.key === "Tab") { e.preventDefault(); s.mode = s.mode === "ask" ? "search" : "ask"; s.answer = s.mode === "ask" && s.q ? askAnswer() : null; renderOverlay(); }
    else if (e.key === "ArrowDown") { e.preventDefault(); s.sel = Math.min((s.flat?.length || 1) - 1, s.sel + 1); renderOverlay(); }
    else if (e.key === "ArrowUp") { e.preventDefault(); s.sel = Math.max(0, s.sel - 1); renderOverlay(); }
    else if (e.key === "Enter") { e.preventDefault(); if (s.mode === "ask") { s.answer = askAnswer(); renderOverlay(); } else openResult(s.sel); }
  }
});

window.addEventListener("hashchange", () => {
  S.overlay = null; S.taskPanel = null;
  if (S.pendingTask) { S.taskPanel = S.pendingTask; S.overlay = "task"; S.pendingTask = null; }
  render();
});
render();
