#!/usr/bin/env python3
"""
TrueCoach local viewer.

Usage:
    python viewer.py

Opens http://localhost:8765 in your browser.
"""

import glob
import json
import os
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer

from cryptography.fernet import Fernet
from dotenv import load_dotenv

load_dotenv()
_fernet = Fernet(os.environ["DATA_ENCRYPTION_KEY"].encode())

PORT = 8765

HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>TrueCoach Viewer</title>
<style>
  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: system-ui, sans-serif; font-size: 14px; background: #f5f5f5; color: #222; }
  header { background: #1a1a2e; color: #fff; padding: 14px 20px; }
  header h1 { font-size: 18px; font-weight: 600; }
  .controls { background: #fff; border-bottom: 1px solid #ddd; padding: 10px 20px; display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }
  .controls input { border: 1px solid #ccc; border-radius: 4px; padding: 6px 10px; font-size: 13px; }
  .controls input[type=search] { flex: 1; min-width: 200px; }
  .controls label { font-size: 12px; color: #666; white-space: nowrap; }
  .date-group { display: flex; gap: 6px; align-items: center; }
  .tabs { display: flex; gap: 0; background: #fff; border-bottom: 1px solid #ddd; padding: 0 20px; }
  .tab-btn { padding: 10px 18px; border: none; background: none; cursor: pointer; font-size: 14px; color: #555; border-bottom: 3px solid transparent; }
  .tab-btn.active { color: #1a1a2e; border-bottom-color: #1a1a2e; font-weight: 600; }
  .content { padding: 16px 20px; max-width: 900px; margin: 0 auto; }
  .pagination { display: flex; align-items: center; gap: 10px; margin-bottom: 14px; }
  .pagination button { padding: 5px 12px; border: 1px solid #ccc; border-radius: 4px; background: #fff; cursor: pointer; font-size: 13px; }
  .pagination button:disabled { opacity: 0.4; cursor: default; }
  .pagination span { font-size: 13px; color: #555; }
  .card { background: #fff; border: 1px solid #ddd; border-radius: 6px; margin-bottom: 12px; padding: 14px; }
  .card-header { display: flex; gap: 10px; align-items: baseline; margin-bottom: 8px; }
  .card-header .title { font-weight: 600; font-size: 15px; }
  .card-header .date { font-size: 12px; color: #888; }
  .badge { font-size: 11px; padding: 2px 7px; border-radius: 10px; font-weight: 600; text-transform: uppercase; }
  .badge-completed { background: #d4edda; color: #155724; }
  .badge-missed { background: #f8d7da; color: #721c24; }
  .badge-pending { background: #fff3cd; color: #856404; }
  .item { border-top: 1px solid #eee; padding-top: 8px; margin-top: 8px; }
  .item-name { font-weight: 600; font-size: 13px; color: #333; margin-bottom: 4px; }
  .item-info { white-space: pre-wrap; font-size: 12px; color: #555; line-height: 1.5; margin-bottom: 4px; }
  .item-result { background: #eef6ff; border-left: 3px solid #4a90d9; padding: 4px 8px; font-size: 12px; color: #1a4a7a; margin-bottom: 4px; white-space: pre-wrap; }
  .comments-section { margin-top: 10px; }
  .comment { border-top: 1px solid #eee; padding-top: 6px; margin-top: 6px; font-size: 12px; }
  .comment-meta { color: #888; font-size: 11px; margin-bottom: 2px; }
  .comment-body { white-space: pre-wrap; line-height: 1.5; }
  .ex-name { font-weight: 600; font-size: 15px; }
  .ex-link { font-size: 12px; margin-left: 8px; color: #4a90d9; text-decoration: none; }
  .ex-link:hover { text-decoration: underline; }
  table { width: 100%; border-collapse: collapse; margin-top: 8px; font-size: 12px; }
  th { background: #f0f0f0; padding: 5px 8px; text-align: left; font-weight: 600; border: 1px solid #ddd; }
  td { padding: 5px 8px; border: 1px solid #eee; vertical-align: top; }
  td.td-info { white-space: pre-wrap; max-width: 280px; }
  td.td-result { background: #eef6ff; max-width: 180px; white-space: pre-wrap; }
  .empty { color: #999; font-style: italic; padding: 20px 0; }
  .loading { color: #888; padding: 30px 0; text-align: center; }
  #date-group { display: flex; gap: 6px; align-items: center; }
</style>
</head>
<body>
<header><h1>TrueCoach Viewer</h1></header>

<div class="controls">
  <input type="search" id="search" placeholder="Search…" autocomplete="off">
  <div id="date-group" class="date-group">
    <label>From</label>
    <input type="date" id="date-from">
    <label>To</label>
    <input type="date" id="date-to">
  </div>
</div>

<div class="tabs">
  <button class="tab-btn active" data-tab="workouts">Workouts</button>
  <button class="tab-btn" data-tab="exercises">Exercises</button>
</div>

<div class="content">
  <div id="workouts-panel">
    <div id="workouts-loading" class="loading">Loading…</div>
    <div id="workouts-pager" class="pagination" style="display:none">
      <button id="w-prev">← Prev</button>
      <span id="w-page-info"></span>
      <button id="w-next">Next →</button>
      <span id="w-count"></span>
    </div>
    <div id="workouts-list"></div>
  </div>
  <div id="exercises-panel" style="display:none">
    <div id="exercises-loading" class="loading">Loading…</div>
    <div id="exercises-pager" class="pagination" style="display:none">
      <button id="e-prev">← Prev</button>
      <span id="e-page-info"></span>
      <button id="e-next">Next →</button>
      <span id="e-count"></span>
    </div>
    <div id="exercises-list"></div>
  </div>
</div>

<script>
const PER_PAGE = 20;
let allWorkouts = [], allExercises = [];
let wPage = 1, ePage = 1;
let activeTab = 'workouts';

// ---- Fetch data ----
fetch('/data').then(r => r.json()).then(data => {
  allWorkouts = data.workouts || [];
  allExercises = data.exercise_history || [];
  document.getElementById('workouts-loading').style.display = 'none';
  document.getElementById('exercises-loading').style.display = 'none';
  renderWorkouts();
  renderExercises();
});

// ---- Tab switching ----
document.querySelectorAll('.tab-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    activeTab = btn.dataset.tab;
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById('workouts-panel').style.display = activeTab === 'workouts' ? '' : 'none';
    document.getElementById('exercises-panel').style.display = activeTab === 'exercises' ? '' : 'none';
    document.getElementById('date-group').style.display = activeTab === 'workouts' ? '' : 'none';
  });
});

// ---- Filters ----
document.getElementById('search').addEventListener('input', () => { wPage = 1; ePage = 1; renderWorkouts(); renderExercises(); });
document.getElementById('date-from').addEventListener('change', () => { wPage = 1; renderWorkouts(); });
document.getElementById('date-to').addEventListener('change', () => { wPage = 1; renderWorkouts(); });

// ---- Pagination buttons ----
document.getElementById('w-prev').addEventListener('click', () => { wPage--; renderWorkouts(); });
document.getElementById('w-next').addEventListener('click', () => { wPage++; renderWorkouts(); });
document.getElementById('e-prev').addEventListener('click', () => { ePage--; renderExercises(); });
document.getElementById('e-next').addEventListener('click', () => { ePage++; renderExercises(); });

// ---- Filter helpers ----
function getQuery() { return document.getElementById('search').value.toLowerCase().trim(); }
function getDateFrom() { return document.getElementById('date-from').value; }
function getDateTo() { return document.getElementById('date-to').value; }

function matchesWorkout(w) {
  const q = getQuery();
  const df = getDateFrom(), dt = getDateTo();
  if (df && (!w.due || w.due < df)) return false;
  if (dt && (!w.due || w.due > dt)) return false;
  if (!q) return true;
  if (w.title && w.title.toLowerCase().includes(q)) return true;
  for (const item of (w.workout_items || [])) {
    if ((item.name || '').toLowerCase().includes(q)) return true;
    if ((item.info || '').toLowerCase().includes(q)) return true;
    if ((item.result || '').toLowerCase().includes(q)) return true;
  }
  for (const c of (w.comments || [])) {
    if ((c.body || '').toLowerCase().includes(q)) return true;
  }
  return false;
}

function matchesExercise(ex) {
  const q = getQuery();
  if (!q) return true;
  if ((ex.name || '').toLowerCase().includes(q)) return true;
  for (const o of (ex.occurrences || [])) {
    if ((o.info || '').toLowerCase().includes(q)) return true;
    if ((o.result || '').toLowerCase().includes(q)) return true;
    if ((o.workout_title || '').toLowerCase().includes(q)) return true;
  }
  return false;
}

// ---- Renderers ----
function renderWorkouts() {
  const filtered = allWorkouts.filter(matchesWorkout);
  const total = filtered.length;
  const pages = Math.max(1, Math.ceil(total / PER_PAGE));
  wPage = Math.min(wPage, pages);
  const slice = filtered.slice((wPage - 1) * PER_PAGE, wPage * PER_PAGE);

  const pager = document.getElementById('workouts-pager');
  pager.style.display = total > 0 ? '' : 'none';
  document.getElementById('w-page-info').textContent = `Page ${wPage} of ${pages}`;
  document.getElementById('w-count').textContent = `(${total} workout${total !== 1 ? 's' : ''})`;
  document.getElementById('w-prev').disabled = wPage <= 1;
  document.getElementById('w-next').disabled = wPage >= pages;

  const list = document.getElementById('workouts-list');
  if (total === 0) { list.innerHTML = '<div class="empty">No workouts match.</div>'; return; }
  list.innerHTML = slice.map(workoutCard).join('');
}

function renderExercises() {
  const filtered = allExercises.filter(matchesExercise);
  const total = filtered.length;
  const pages = Math.max(1, Math.ceil(total / PER_PAGE));
  ePage = Math.min(ePage, pages);
  const slice = filtered.slice((ePage - 1) * PER_PAGE, ePage * PER_PAGE);

  const pager = document.getElementById('exercises-pager');
  pager.style.display = total > 0 ? '' : 'none';
  document.getElementById('e-page-info').textContent = `Page ${ePage} of ${pages}`;
  document.getElementById('e-count').textContent = `(${total} exercise${total !== 1 ? 's' : ''})`;
  document.getElementById('e-prev').disabled = ePage <= 1;
  document.getElementById('e-next').disabled = ePage >= pages;

  const list = document.getElementById('exercises-list');
  if (total === 0) { list.innerHTML = '<div class="empty">No exercises match.</div>'; return; }
  list.innerHTML = slice.map(exerciseCard).join('');
}

function esc(s) {
  if (!s) return '';
  return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

function badgeClass(state) {
  if (state === 'completed') return 'badge-completed';
  if (state === 'missed') return 'badge-missed';
  return 'badge-pending';
}

function workoutCard(w) {
  let itemsHtml = '';
  for (const item of (w.workout_items || [])) {
    const nameStyle = item.is_circuit ? ' style="color:#666;font-style:italic"' : '';
    itemsHtml += `<div class="item">
      <div class="item-name"${nameStyle}>${esc(item.name)}</div>
      ${item.info ? `<div class="item-info">${esc(item.info)}</div>` : ''}
      ${item.result ? `<div class="item-result">${esc(item.result)}</div>` : ''}
    </div>`;
  }

  let commentsHtml = '';
  if (w.comments && w.comments.length) {
    commentsHtml = '<div class="comments-section">' +
      w.comments.map(c => `<div class="comment">
        <div class="comment-meta">${esc(c.commenter_type)} · ${c.created_at ? c.created_at.slice(0, 10) : ''}</div>
        <div class="comment-body">${esc(c.body)}</div>
      </div>`).join('') + '</div>';
  }

  return `<div class="card">
    <div class="card-header">
      <span class="title">${esc(w.title || '(untitled)')}</span>
      <span class="date">${w.due || ''}</span>
      <span class="badge ${badgeClass(w.state)}">${esc(w.state)}</span>
    </div>
    ${w.warmup ? `<details style="margin-bottom:6px;font-size:12px;"><summary style="cursor:pointer;color:#888">Warmup</summary><div style="padding:4px 0;white-space:pre-wrap">${esc(w.warmup)}</div></details>` : ''}
    ${itemsHtml}
    ${commentsHtml}
  </div>`;
}

function exerciseCard(ex) {
  const nameHtml = `<span class="ex-name">${esc(ex.name)}</span>` +
    (ex.video_url ? `<a class="ex-link" href="${esc(ex.video_url)}" target="_blank">▶ video</a>` : '');

  const occs = ex.occurrences || [];
  if (!occs.length) return `<div class="card"><div class="card-header">${nameHtml}</div><div class="empty" style="padding:8px 0">No occurrences.</div></div>`;

  const rows = occs.map(o => `<tr>
    <td style="white-space:nowrap">${o.due || ''}</td>
    <td>${esc(o.workout_title || '')}</td>
    <td class="td-info">${esc(o.info || '')}</td>
    <td class="td-result">${esc(o.result || '')}</td>
  </tr>`).join('');

  return `<div class="card">
    <div class="card-header">${nameHtml}<span class="date" style="margin-left:auto">${occs.length} occurrence${occs.length !== 1 ? 's' : ''}</span></div>
    <table><thead><tr><th>Date</th><th>Workout</th><th>Instructions</th><th>Result</th></tr></thead>
    <tbody>${rows}</tbody></table>
  </div>`;
}
</script>
</body>
</html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass  # suppress request logs

    def do_GET(self):
        if self.path == "/":
            body = HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        elif self.path == "/data":
            data = _load_data()
            body = json.dumps(data, ensure_ascii=False, default=str).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        else:
            self.send_response(404)
            self.end_headers()


def _load_data():
    workouts = []
    output_dir = os.path.join(os.path.dirname(__file__), "output")
    for path in sorted(glob.glob(os.path.join(output_dir, "*.json"))):
        if os.path.basename(path) == "exercise_history.json":
            continue
        with open(path, "rb") as f:
            workouts.extend(json.loads(_fernet.decrypt(f.read())))

    workouts.sort(key=lambda w: (w.get("due") or w.get("created_at") or ""), reverse=True)

    exercise_history = []
    hist_path = os.path.join(output_dir, "exercise_history.json")
    if os.path.exists(hist_path):
        with open(hist_path, "rb") as f:
            exercise_history = json.loads(_fernet.decrypt(f.read()))
        for ex in exercise_history:
            ex["occurrences"] = list(reversed(ex.get("occurrences") or []))

    return {"workouts": workouts, "exercise_history": exercise_history}


if __name__ == "__main__":
    url = f"http://localhost:{PORT}"
    print(f"Serving on {url}  (Ctrl-C to quit)")
    webbrowser.open(url)
    server = HTTPServer(("localhost", PORT), Handler)
    server.serve_forever()
