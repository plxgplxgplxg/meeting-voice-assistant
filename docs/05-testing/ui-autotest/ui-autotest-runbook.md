# UI AUTOTEST RUNBOOK (LLM RUNNER)

Read once. Then load ONE group file from `run/` at a time and execute its rows. Product: Meeting Voice Assistant web app, Vietnamese UI (Next.js). Human guide: [README.md](README.md).

## 1. Setup (human, before the run)

```bash
scripts/dev-local.sh up
.venv/bin/python scripts/ui_autotest_seed.py     # writes /tmp/mva_ui_fixtures/fixtures.json
```

Runner reads `fixtures.json`: `web`, `api`, `password`, `sepay_key`, `users` (id, email, name), `meetings` (id, id8, title, segments, speakers, status), `share` (URLs), `files` (paths), `project`, `plan_limits`.

## 2. Tools and token rules

- Browser tool with text snapshot, click, fill, key, file upload, native dialog handling, JS eval, network log and request blocking, viewport, separate contexts (Playwright MCP or equivalent). Shell for `curl`, `unzip`, `python3`.
- Prefer text snapshot or find over screenshots; screenshot only for a FAILED row. No narration. Batch the steps of a row. Keep contexts open. Do not re-snapshot after each step.
- Files in `run/`: `id,title,steps,expect,env,note`. Run groups in this order (later groups rely on state made earlier): LGN REG SHL DSH PRJ UPL MTG PLY TRS SUM HST EXP ART AST SHR BIL PRF LIV PRG RED X API. Skip `env` rows your stack cannot run (BLOCKED).

## 3. Columns

`env`: `any`; `real` real Gladia and LLM; `mock` mock engine; `mic` needs `mic fake|deny` stub; `heavy` slow or costly; `ops` operator must change the stack; `prod` needs production-like config (non-default bank account, security headers).
`note`: `KD:DEF-nn` known open defect (still report the real result); `dep:ID` run after ID; `LLM` answer is non-deterministic, judge by meaning; `needs-ops: ...` what the operator must do.

## 4. Variables

`$WEB $API $PW $SEPAY $RUN` (run id) `$EPOCH` (current epoch ms, new each use); `$U.K.email|id|name`, K in FREE PRO VIEW PEDIT OTHER LOWQ; `$M.K.id|id8|title|segments|speakers[i]|status`, K in M_VIEW M_EDIT M_AGENT M_SHARE M_PROJ M_FREE M_FAIL M_DRAFT M_REAL; `$SH.K` (URL) and `$SH.K.token` (value of the `share` query parameter), K in SH_V SH_E SH_REVOKED SH_WRONG_MEETING SH_BAD; `$F.K` file path, K in A_VI (real 64 s speech) A_SHORT (3 s wav) A_NOAUDIO (mp4 without audio) A_FAKE (text named mp3) A_TXT; `$PROJ.id|name`; `$PLAN.FREE.limit_minutes`; `$NEW` a fresh email `uat.new.<epoch>@e2e-mail.com`, new for each row; `$T0 $L0 $C0 ...` values stored by `rec`; `$last.json...`, `$last.cookie.NAME` (value set by `Set-Cookie`) and `$last.status` of the last API call. Filter `|upper` upper-cases a value. Value `{c*n}` is character c repeated n times (`{ *3}` is three spaces).

Seeded facts: `PRO` is on Pro, `FREE` on Free, `LOWQ` (Free) has no minutes left, `VIEW` is viewer and `PEDIT` editor of `$PROJ`, which contains `M_PROJ` (speakers SPEAKER_00 and SPEAKER_01, stale summary). Other ready meetings are pristine, single speaker. `M_FAIL` failed (no audio stream), `M_DRAFT` has no audio, `M_REAL` is the 530 s test recording (long transcript, two speakers, off-the-record passages) processed by the real providers. All passwords are `$PW`.

## 5. Step verbs

| Verb | Meaning |
|---|---|
| `open K` / `open K@U` | as PRO (or user U) go to `/meetings/$M.K.id` and wait for the text "Xuất Bản Ghi" |
| `as K` | switch to the persistent logged-in context of user K (login on first use); `as guest` fresh anonymous context; `as K#2` second context of K; `as $NEW` user with email `$NEW` |
| `go P` | navigate; `P` path (prefixed with `$WEB`) or full URL |
| `click "N"` / `click "N"@i` | click the visible control named N (accessible name, `aria-label`, `title` or visible text) among buttons, links, tabs, radios; never a plain badge; `@i` is the i-th match, 1-based |
| `pick "desc"` / `dbl "desc"` | click / double-click the element described in words |
| `fill "L"=V` / `fill "L"@i=V` | set the input found by label text above it, placeholder or `aria-label` (labels are not bound to inputs in this app); `"textarea"` is the visible textarea; V runs to the next `;` |
| `type V` / `key K` | type into the focused element / press a key (Enter, Escape, Tab) |
| `up "L"=$F.K` | choose a file in the file input of the open dialog |
| `wait "T" [s]` / `gone "T" [s]` | wait until text T is visible / absent (default 10 s), fail when exceeded; `~"RE"` is a regex |
| `dlg ok` / `dlg no` | answer the next native confirm dialog (set before the click that opens it) |
| `rec V "what"` | store the visible text (or API value) of `what` as variable V |
| `api[@K] M P [json] [H:Name=Value] [xN]` | HTTP call; K is the identity (none for anonymous, default current); path `/...` is relative to `$API/api/v1` (paths starting `/health` are relative to `$API`); `H:` adds a header; `xN` repeats N times; sets `$last` |
| `apiup[@K] POST P file=$F.K field=value...` | multipart upload |
| `sh CMD` | run a shell command; its stdout is `out` |
| `js E` | evaluate JS in the page (macros in section 7) |
| `block P` / `unblock` | abort browser requests whose URL contains P / remove blocks |
| `net off` / `net on` | browser offline / online |
| `vp WxH` | viewport (restore 1440x900 after the row) |
| `mic deny` / `mic fake` / `mic file` / `mic silent` | stub the microphone: reject NotAllowedError / generated tone / the recording named by `MVA_TEST_AUDIO` (start Chrome with `--use-fake-device-for-media-stream --use-file-for-fake-audio-capture=<wav>`; make the wav with `ffmpeg -i <mp3> -ar 48000 -ac 1 file.wav`) / silence |
| `sleep s`, `reload`, `back` | wait, reload, history back |

## 6. Expectation verbs

An expectation list is evaluated in order. `after S1; S2: A1; A2` runs steps S1, S2 and then evaluates the assertions that follow it. A fragment `api ...: A1` runs the call, then asserts.

| Verb | Holds when |
|---|---|
| `see "T"` / `see ~"RE"` | text, placeholder, title or `aria-label` T (or regex) is visible |
| `no "T"` / `gone "T"` | T is not visible and not in the DOM |
| `wait "T" [s]` | T becomes visible in time |
| `url P` / `url ~"RE"` | current URL path equals P / matches RE |
| `val "L"=V` / `val "L"~"RE"` | input L has value V / matches RE |
| `on "N"` / `off "N"` | control N enabled / disabled |
| `n "T"=k` | exactly k visible elements with text T |
| `st C` / `st ~"RE"` | last API status is C / matches RE |
| `json PATH=V` / `json PATH~"RE"` / `json has PATH` / `json length=N` | JSON path of `$last.json` equals / matches / exists / array length (PATH like `error.code`, `[0].title`) |
| `js E` | E is truthy |
| `file EXT has "T"` / `has ~"RE"` / `parses` / `named ~"RE"` | a file with extension EXT was downloaded (use `unzip -p` for docx, `python3 -m json.tool` for json) and contains T / matches / is valid JSON / has that name; `no file downloaded` means no new file |
| `out V` / `out ~"RE"` / `out has ~"RE"` | stdout of `sh` equals / matches / contains |
| `noapi P` / `sawapi P` | no request / at least one request whose URL contains P happened during the row |
| `same $A` / `same $A as $B` | the checked element text equals `$A` / `$A` equals `$B` |
| `judge "C"` | by your own reading the page or response satisfies criterion C |

## 7. JS macros

| Macro | JS |
|---|---|
| `$AUDIO` | `document.querySelector('audio')` |
| `$SLOWFETCH` | `window.fetch=(f=>(...a)=>new Promise(r=>setTimeout(()=>r(f(...a)),1500)))(window.fetch)` |
| `$NONAME` | `[...document.querySelectorAll('button')].filter(b=>!b.innerText.trim()&&!b.getAttribute('aria-label')&&!b.title).length===0` |
| `$NOHSCROLL` | `document.documentElement.scrollWidth<=window.innerWidth` |
| `$VIETERR` | `/[ăâđêôơưáàảãạéèẻẽẹíìỉĩịóòỏõọúùủũụýỳỷỹỵ]/i.test([...document.querySelectorAll('[role=alert]')].map(e=>e.innerText).join(' '))` |
| `$EDITBTNS` | `document.querySelectorAll('button[title="Chỉnh sửa nội dung"]').length` |
| `$SEEKMID` | `(()=>{const el=document.querySelector('[data-seek-track]');const r=el.getBoundingClientRect();el.dispatchEvent(new MouseEvent('click',{bubbles:true,clientX:r.left+r.width/2,clientY:r.top+2}));return true})()` |
| `$ZOOM2` | `(()=>{const s=document.querySelector('input[type=range]');Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(s,2);s.dispatchEvent(new Event('input',{bubbles:true}))})()` |
| `$DIALOGINVIEW` | `(()=>{const r=document.querySelector('[role=dialog]').getBoundingClientRect();return r.top>=0&&r.bottom<=window.innerHeight})()` |
| `$BACKDROP` | `document.querySelector('[data-overlay]').click()` |
| `$BADACCESS` | `localStorage.setItem('access_token','x.y.z')` |
| `$BADTOKENS` | `fetch($API+'/api/v1/auth/logout',{method:'POST',credentials:'include'}).then(()=>localStorage.setItem('access_token','x'))` (the refresh cookie is HttpOnly, only the server can end it) |

Login shortcut for `as K`: sign in with the UI form once, or run in the page `fetch($API+'/api/v1/auth/login',{credentials:'include',...})` and store `access_token` in `localStorage` (the refresh token arrives as an HttpOnly cookie), then reload. Group LGN, REG and SHL always use the real form.

## 8. Status and results

- PASSED all assertions hold. FAILED any assertion fails. BLOCKED fixture, tool, `env` or a `dep` row is unavailable (state which). NOT RUN skipped.
- A row with `KD:DEF-nn` that fails is FAILED with `bug=DEF-nn`; the app is the subject under test, never edit a row. If the app differs from the row, report FAILED and describe the difference.
- Write `results.csv`, header `id,status,actual,evidence,bug`, one line per row, appended after each group. `actual` is at most 200 characters (empty for PASSED); `evidence` is a screenshot or file path only for FAILED; `bug` is `DEF-nn` or empty.
- Do not delete fixtures. Rows that need clean state use `$NEW` or the dedicated meeting named in `open`. Respect `dep`.
