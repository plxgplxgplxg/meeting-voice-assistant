"""Execute deterministic read-only rows of the UI suite in Chromium.

Unsupported DSL and scenarios that change application state are recorded as NOT_RUN rather than
being guessed. The complete suite still requires the runner described in its runbook.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import time
import uuid
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from playwright.sync_api import Browser, Locator, Page, sync_playwright

ROOT = Path(__file__).resolve().parents[2]
CASES = ROOT / 'docs/05-testing/ui-autotest/ui-autotest-cases.csv'
SAFE_CLICKS = {'Trợ Lý', 'Tài Liệu', 'Tóm Tắt', 'Phiên Âm', 'Lịch Sử', 'Cài đặt tài khoản',
               'Thu Âm Trực Tiếp', 'Bản Ghi & Dự Án', 'Quay lại danh sách', 'Đã Xong',
               'Đang Xử Lý', 'Tất Cả'}
SAFE_INPUTS = {'Tìm theo tiêu đề', 'Tìm kiếm nội dung hoặc người nói...'}
GROUPS = {'LGN', 'REG', 'SHL', 'DSH', 'PRJ', 'MTG', 'PLY', 'TRS', 'SUM', 'AST', 'EXP', 'ART', 'SHR', 'BIL', 'PRF'}
STEP = re.compile(r'^(?:as (?:PRO|FREE|VIEW|PEDIT|OTHER|LOWQ|guest)|go \S+|open M_\w+(?:@(?:PRO|FREE|VIEW|PEDIT|OTHER|LOWQ))?|click "[^"]+"|fill "[^"]+"=.*|wait ~?"[^"]+"|vp \d+x\d+)$')
CHECK = re.compile(r'^(?:(?:see|no|gone|on|off|wait) ~?"[^"]+"|url (?:/\S*|~"[^"]+")|noapi /\S+|js .+)$')
SAFE_JS = {
    '$NOHSCROLL': 'document.documentElement.scrollWidth <= window.innerWidth',
    '$NONAME': '[...document.querySelectorAll("button")].every(b => b.innerText.trim() || b.getAttribute("aria-label") || b.title)',
    "document.querySelector('input[type=email]').required && document.querySelector('input[type=password]').required":
        "document.querySelector('input[type=email]').required && document.querySelector('input[type=password]').required",
    "document.querySelector('input[type=password]').minLength===6":
        "document.querySelector('input[type=password]').minLength===6",
    "!!localStorage.getItem('access_token') && !localStorage.getItem('refresh_token')":
        "!!localStorage.getItem('access_token') && !localStorage.getItem('refresh_token')",
    "document.querySelector('input[type=email]').validity.valueMissing":
        "document.querySelector('input[type=email]').validity.valueMissing",
    "document.querySelector('input[type=email]').validity.typeMismatch":
        "document.querySelector('input[type=email]').validity.typeMismatch",
    "document.querySelector('input[type=password]').validity.tooShort":
        "document.querySelector('input[type=password]').validity.tooShort",
    'location.hostname!=="evil.example.com"': 'location.hostname!=="evil.example.com"',
}
TOKENS: dict[str, dict[str, str]] = {}


def expand(text: str, fixtures: dict, new_email: str) -> str:
    """Expand known fixture values in one step or assertion.

    Args:
        text: DSL fragment to expand.
        fixtures: Seeded users and recordings.
        new_email: Unique email for this test row.

    Returns:
        Fragment with supported variables substituted.
    """
    values = {'$PW': fixtures['password'], '$NEW': new_email, '$WEB': fixtures['web'], '$API': fixtures['api']}
    for key, user in fixtures['users'].items():
        for field in ('id', 'email', 'name'):
            if field in user:
                values[f'$U.{key}.{field}'] = str(user[field])
    for key, meeting in fixtures['meetings'].items():
        for field in ('id', 'id8', 'title', 'status', 'segments'):
            if field in meeting:
                values[f'$M.{key}.{field}'] = str(meeting[field])
    for key in sorted(values, key=len, reverse=True):
        text = text.replace(key, values[key])
    return text


def prepare(page: Page, fixtures: dict, identity: str) -> None:
    """Authenticate a fixture user through the public login endpoint when required."""
    if identity == 'guest':
        return
    if identity not in TOKENS:
        response = httpx.post(fixtures['api'] + '/api/v1/auth/login', json={
            'email': fixtures['users'][identity]['email'], 'password': fixtures['password'],
        }, timeout=20)
        response.raise_for_status()
        TOKENS[identity] = {**response.json(), 'refresh_token': response.cookies['refresh_token']}
    tokens = TOKENS[identity]
    page.goto(fixtures['web'] + '/login', wait_until='domcontentloaded')
    page.evaluate('(token) => localStorage.setItem("access_token", token)', tokens['access_token'])
    page.context.add_cookies([{
        'name': 'refresh_token', 'value': tokens['refresh_token'], 'domain': urlsplit(fixtures['api']).hostname,
        'path': '/api/v1/auth', 'httpOnly': True, 'sameSite': 'Strict',
    }])


def element(page: Page, label: str, regex: bool = False, visible: bool = True) -> Locator:
    """Locate visible text, an accessible name, placeholder or title."""
    value = re.compile(label.replace('(?i)', ''), re.IGNORECASE if '(?i)' in label else 0) if regex else label
    if regex:
        locator = page.get_by_text(value)
    else:
        locator = page.get_by_text(value, exact=True).or_(page.get_by_role('button', name=value, exact=True)).or_(
            page.get_by_role('link', name=value, exact=True)).or_(page.get_by_placeholder(value, exact=True)).or_(
            page.get_by_title(value, exact=True))
    return (locator.filter(visible=True) if visible else locator).first


def execute(browser: Browser, fixtures: dict, row: dict) -> tuple[str, str]:
    """Run a supported, side-effect-free row; return status and diagnostic."""
    if row['grp'] not in GROUPS or row['env'] != 'any':
        return 'NOT_RUN', 'Requires a different environment, mutable fixture, or an LLM/browser-runner feature.'
    steps = [s.strip() for s in row['steps'].split(';')]
    fragments = [s.strip() for s in row['expect'].split(';')]
    program: list[tuple[str, str]] = []
    for fragment in fragments:
        if fragment.startswith('after '):
            match = re.fullmatch(r'after (click "[^"]+"|fill "[^"]+"=.*?|go \S+): (.+)', fragment)
            if not match:
                return 'NOT_RUN', 'Multi-step after clause is not implemented.'
            program.append(('step', match.group(1)))
            fragment = match.group(2)
        program.append(('assert', fragment))
    assertions = [value for kind, value in program if kind == 'assert']
    after_steps = [value for kind, value in program if kind == 'step']
    if any(not STEP.fullmatch(s) for s in steps + after_steps) or any(not CHECK.fullmatch(s) for s in assertions):
        return 'NOT_RUN', 'DSL step/assertion is not implemented by the read-only runner.'
    new_email = f'ui.{uuid.uuid4().hex}@e2e-mail.com'
    steps = [expand(s, fixtures, new_email) for s in steps]
    program = [(kind, expand(value, fixtures, new_email)) for kind, value in program]
    assertions = [value for kind, value in program if kind == 'assert']
    after_steps = [value for kind, value in program if kind == 'step']
    if any('$' in assertion and not (assertion.startswith('js ') and assertion[3:] in SAFE_JS) for assertion in assertions):
        return 'NOT_RUN', 'Expectation variable substitution is not implemented.'
    if any(assertion.startswith('js ') and assertion[3:] not in SAFE_JS for assertion in assertions):
        return 'NOT_RUN', 'JavaScript assertion is not in the read-only allowlist.'
    clicks = [s[7:-1] for s in steps + after_steps if s.startswith('click "')]
    auth_case = row['grp'] in ('LGN', 'REG') and any(s == 'as guest' for s in steps)
    if any(c not in SAFE_CLICKS for c in clicks) and not auth_case:
        return 'NOT_RUN', 'Click is outside the explicitly read-only navigation set.'
    for step in steps + after_steps:
        match = re.match(r'fill "([^"]+)"=', step)
        if match and not auth_case and match.group(1) not in SAFE_INPUTS:
            return 'NOT_RUN', 'Input is outside the authentication and read-only search suite.'
    identity = 'PRO'
    for s in steps:
        if s.startswith('as '): identity = s[3:]
        if s.startswith('open ') and '@' in s: identity = s.rsplit('@', 1)[1]
    context = browser.new_context(viewport={'width': 1440, 'height': 900})
    page = context.new_page()
    requests: list[str] = []
    page.on('request', lambda request: requests.append(request.url))
    try:
        prepare(page, fixtures, identity)
        for step in steps:
            if step.startswith('as '): continue
            if step.startswith('vp '):
                width, height = map(int, step[3:].split('x'))
                page.set_viewport_size({'width': width, 'height': height})
            elif step.startswith('go '):
                target = step[3:]
                if '$' in target: return 'NOT_RUN', 'Variable substitution is not implemented.'
                page.goto(target if target.startswith('http') else fixtures['web'] + target, wait_until='domcontentloaded')
                page.wait_for_timeout(800)
            elif step.startswith('open '):
                key = step[5:].split('@', 1)[0]
                page.goto(fixtures['web'] + '/meetings/' + fixtures['meetings'][key]['id'], wait_until='domcontentloaded')
                element(page, 'Xuất Bản Ghi').wait_for(timeout=10000)
            elif step.startswith('click '):
                label = step[7:-1]
                control = page.get_by_role('button', name=label, exact=True).or_(
                    page.get_by_role('link', name=label, exact=True)
                ).filter(visible=True)
                (control.first if control.count() else element(page, label)).click(timeout=5000)
            elif step.startswith('fill '):
                match = re.fullmatch(r'fill "([^"]+)"=(.*)', step)
                if not match:
                    return 'NOT_RUN', 'Unsupported fill syntax.'
                label, value = match.groups()
                value = value.replace('$PW', fixtures['password']).replace('$NEW', new_email)
                for name, user in fixtures['users'].items():
                    value = value.replace(f'$U.{name}.email', user['email'])
                if value.endswith('|upper'):
                    value = value[:-6].upper()
                repeat = re.fullmatch(r'\{(.)\*(\d+)\}', value)
                if repeat:
                    value = repeat.group(1) * int(repeat.group(2))
                if '$' in value:
                    return 'NOT_RUN', 'Unknown input fixture variable.'
                target = page.get_by_label(label, exact=True).or_(page.get_by_placeholder(label, exact=True))
                if target.count() == 0:
                    target = page.locator('label').filter(has_text=label).locator('..').locator('input, textarea')
                target.first.fill(value, timeout=5000)
            elif step.startswith('wait '):
                text = step[5:]; regex = text.startswith('~')
                element(page, text[2:-1] if regex else text[1:-1], regex).wait_for(timeout=10000)
        for kind, assertion in program:
            if kind == 'step':
                if assertion.startswith('click '):
                    label = assertion[7:-1]
                    control = page.get_by_role('button', name=label, exact=True).or_(
                        page.get_by_role('link', name=label, exact=True)
                    ).filter(visible=True)
                    (control.first if control.count() else element(page, label)).click(timeout=5000)
                elif assertion.startswith('fill '):
                    match = re.fullmatch(r'fill "([^"]+)"=(.*)', assertion)
                    if not match or '$' in match.group(2):
                        return 'NOT_RUN', 'Unsupported follow-up input.'
                    page.get_by_placeholder(match.group(1), exact=True).first.fill(match.group(2), timeout=5000)
                else:
                    target = assertion[3:]
                    if '$' in target:
                        return 'NOT_RUN', 'Unknown follow-up URL variable.'
                    page.goto(target if target.startswith('http') else fixtures['web'] + target,
                              wait_until='domcontentloaded')
                continue
            verb, label = assertion.split(' ', 1)
            if verb == 'url':
                deadline = time.monotonic() + 5
                matches = False
                while time.monotonic() < deadline:
                    current = urlsplit(page.url)
                    path = current.path + (f'?{current.query}' if current.query else '')
                    matches = bool(re.search(label[2:-1], path)) if label.startswith('~"') else path.rstrip('/') == label.rstrip('/')
                    if matches:
                        break
                    page.wait_for_timeout(100)
                if not matches:
                    raise AssertionError(f'Unexpected URL: {page.url}')
                continue
            if verb == 'noapi':
                if any(label in request for request in requests):
                    raise AssertionError(f'Unexpected request to {label}')
                continue
            if verb == 'js':
                if not page.evaluate(SAFE_JS[label]): raise AssertionError(f'{label} was false')
                continue
            regex = label.startswith('~')
            target = element(page, label[2:-1] if regex else label[1:-1], regex, visible=verb not in ('no', 'gone'))
            if verb in ('see', 'wait'): target.wait_for(state='visible', timeout=5000)
            elif verb in ('no', 'gone'):
                if target.count(): raise AssertionError(f'{label} is present')
            elif verb == 'on':
                if not target.is_enabled(): raise AssertionError(f'{label} is disabled')
            elif verb == 'off' and not target.is_disabled():
                raise AssertionError(f'{label} is enabled')
        return 'PASS', ''
    except Exception as exc:  # noqa: BLE001 - report browser and fixture failures per test case
        body = page.locator('body').inner_text(timeout=3000)[:300]
        if isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code == 429:
            return 'BLOCKED', 'Authentication rate limit prevented fixture setup (HTTP 429).'
        if any(phrase in body.lower() for phrase in ('quá nhiều yêu cầu', 'quá nhiều lần thử', 'too many requests')):
            return 'BLOCKED', f'Authentication rate limit prevented the test: {body}'
        return 'FAIL', f'{type(exc).__name__}: {str(exc)[:300]} | page={body}'
    finally:
        context.close()


def main() -> None:
    """Load the suite and write one truthful status per row."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fixtures', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    fixtures = json.loads(args.fixtures.read_text(encoding='utf-8'))
    with CASES.open(encoding='utf-8', newline='') as handle:
        cases = list(csv.DictReader(handle))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright, args.out.open('w', encoding='utf-8', newline='') as handle:
        browser = playwright.chromium.launch(headless=True, executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
        writer = csv.writer(handle); writer.writerow(['id', 'status', 'actual'])
        outcomes: dict[str, str] = {}
        for case in cases:
            dependency = re.search(r'\bdep:([A-Z]+-\d+)\b', case['note'])
            if dependency and outcomes.get(dependency.group(1)) != 'PASS':
                status, detail = 'BLOCKED', f"Prerequisite {dependency.group(1)} did not pass in this run."
            else:
                status, detail = execute(browser, fixtures, case)
            outcomes[case['id']] = status
            writer.writerow([case['id'], status, detail]); handle.flush()
            if status not in ('NOT_RUN', 'BLOCKED'): print(case['id'], status, detail[:100], flush=True)
        browser.close()


if __name__ == '__main__':
    main()
