#!/usr/bin/env python3
from __future__ import annotations

import datetime as dt
import json
import os
import shlex
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse


HOST = "127.0.0.1"
PORT = 8791
JOBS_PATH = Path.home() / ".openclaw" / "cron" / "jobs.json"
TAB_BINDINGS_PATH = Path(
    os.environ.get(
        "OPENCLAW_TAB_BINDINGS_PATH",
        str(Path.home() / "Library" / "Application Support" / "Openclaw" / "shared" / "automation_tab_targets.json"),
    )
).expanduser()
LEGACY_TAB_BINDINGS_PATH = Path("/Users/johnboby/Desktop/Openclaw/opencode-platform/state/automation_tab_targets.json")
WATCHDOG_ALERTS_PATH = Path.home() / "Library" / "Application Support" / "Openclaw" / "shared" / "watchdog_alerts.jsonl"
WATCHDOG_STATE_PATH = Path.home() / "Library" / "Application Support" / "Openclaw" / "shared" / "watchdog_state.json"


HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>Cron Station</title>
  <style>
    :root{
      --bg:#f4efe4;
      --paper:#fffaf1;
      --ink:#1f2937;
      --muted:#6b7280;
      --line:#d9cfbe;
      --accent:#0f766e;
      --accent-2:#9a3412;
      --danger:#b91c1c;
      --ok:#166534;
      --warn:#92400e;
      --shadow:0 18px 50px rgba(83, 63, 28, .08);
    }
    *{box-sizing:border-box}
    body{
      margin:0;
      color:var(--ink);
      font-family:Georgia, "Iowan Old Style", "Palatino Linotype", serif;
      background:
        radial-gradient(circle at top left, rgba(15,118,110,.10), transparent 30%),
        radial-gradient(circle at top right, rgba(154,52,18,.10), transparent 30%),
        linear-gradient(180deg, #f8f4ec 0%, var(--bg) 100%);
    }
    button,input,select,textarea{font:inherit}
    .shell{max-width:1520px;margin:0 auto;padding:24px 18px 40px}
    .hero{
      display:grid;
      grid-template-columns:1.2fr .8fr;
      gap:18px;
      margin-bottom:18px;
    }
    .panel{
      background:rgba(255,250,241,.94);
      border:1px solid var(--line);
      border-radius:22px;
      box-shadow:var(--shadow);
    }
    .hero-main{padding:22px 24px}
    .eyebrow{font-size:12px;letter-spacing:.18em;text-transform:uppercase;color:var(--accent)}
    h1{margin:10px 0 8px;font-size:40px;line-height:1}
    h2{margin:8px 0 10px}
    .sub{margin:0;color:var(--muted);max-width:70ch}
    .stats{
      display:grid;
      grid-template-columns:repeat(4,minmax(0,1fr));
      gap:12px;
      padding:18px;
    }
    .stat{
      background:#fff;
      border:1px solid var(--line);
      border-radius:18px;
      padding:14px;
    }
    .stat strong{display:block;font-size:28px}
    .layout{
      display:grid;
      grid-template-columns:1.12fr .88fr;
      gap:18px;
    }
    .jobs{padding:14px}
    .toolbar{
      display:flex;
      gap:10px;
      justify-content:space-between;
      align-items:center;
      margin:2px 2px 14px;
      flex-wrap:wrap;
    }
    .toolbar-left{display:flex;gap:10px;align-items:center;flex-wrap:wrap;flex:1}
    .agent-strip{
      display:flex;
      gap:8px;
      flex-wrap:wrap;
      margin:0 2px 14px;
    }
    .agent-chip{
      border:1px solid var(--line);
      border-radius:999px;
      padding:8px 12px;
      background:#fff;
      color:var(--ink);
      cursor:pointer;
      font-weight:700;
    }
    .agent-chip.active{
      background:var(--accent);
      color:#f8fffd;
      border-color:var(--accent);
    }
    .agent-group{
      display:grid;
      gap:12px;
    }
    .agent-group-head{
      display:flex;
      justify-content:space-between;
      align-items:center;
      gap:10px;
      padding:10px 4px 0;
    }
    .agent-group-head h3{
      margin:0;
      font-size:18px;
    }
    .job-activity{
      margin-top:10px;
      border-top:1px solid var(--line);
      padding-top:10px;
      display:grid;
      gap:8px;
    }
    .activity-item{
      padding:10px 12px;
      border-radius:14px;
      background:#faf5eb;
      border:1px solid var(--line);
      font-size:12px;
      white-space:pre-wrap;
    }
    input,select,textarea{
      width:100%;
      border:1px solid var(--line);
      border-radius:14px;
      padding:11px 12px;
      background:#fffdfa;
      color:var(--ink);
    }
    textarea{min-height:120px;resize:vertical}
    button{
      border:0;
      border-radius:999px;
      padding:10px 14px;
      font-weight:700;
      background:var(--accent);
      color:#f8fffd;
      cursor:pointer;
    }
    button.secondary{background:#ebe2d4;color:var(--ink)}
    button.warn{background:var(--accent-2)}
    button.danger{background:var(--danger)}
    button:disabled{opacity:.55;cursor:wait}
    .jobs-grid{display:grid;gap:12px}
    .job{
      border:1px solid var(--line);
      border-radius:18px;
      padding:15px;
      background:#fffdf8;
    }
    .job-head{
      display:flex;
      justify-content:space-between;
      gap:12px;
      align-items:flex-start;
      margin-bottom:10px;
    }
    .job h3{margin:0 0 6px;font-size:21px}
    .meta,.muted{color:var(--muted)}
    .meta{font-size:13px}
    .badges,.row{display:flex;gap:8px;flex-wrap:wrap}
    .row{margin-top:12px}
    .row.stretch > *{flex:1 1 160px}
    .badge{
      display:inline-flex;
      align-items:center;
      gap:6px;
      padding:5px 9px;
      border-radius:999px;
      font-size:12px;
      background:#efe5d7;
      color:#5f4721;
    }
    .badge.ok{background:#dff3e3;color:var(--ok)}
    .badge.error{background:#fbe4e4;color:var(--danger)}
    .badge.warn{background:#f7ebd3;color:var(--warn)}
    details{
      margin-top:12px;
      border-top:1px solid var(--line);
      padding-top:10px;
    }
    summary{cursor:pointer;font-weight:700}
    pre{
      white-space:pre-wrap;
      word-break:break-word;
      background:#faf5eb;
      border:1px solid var(--line);
      border-radius:14px;
      padding:12px;
      max-height:300px;
      overflow:auto;
      font-family:ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size:12px;
    }
    .side{display:grid;gap:18px}
    .builder,.composer,.console{padding:16px}
    .grid-2{display:grid;grid-template-columns:1fr 1fr;gap:10px}
    .checkrow{display:flex;gap:14px;flex-wrap:wrap;align-items:center;margin-top:10px}
    .checkrow label{display:flex;gap:8px;align-items:center}
    .chat-log{
      min-height:200px;
      max-height:360px;
      overflow:auto;
      display:grid;
      gap:10px;
      margin-bottom:12px;
      padding-right:4px;
    }
    .bubble{
      border-radius:16px;
      padding:12px 14px;
      border:1px solid var(--line);
      background:#fff;
      white-space:pre-wrap;
    }
    .bubble.user{background:#d9f1ee;border-color:#a8d7d0}
    .console-log{
      min-height:160px;
      max-height:260px;
      overflow:auto;
      display:grid;
      gap:10px;
    }
    .console-item{
      padding:11px 12px;
      border-radius:14px;
      background:#fff;
      border:1px solid var(--line);
      white-space:pre-wrap;
      font-family:ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size:12px;
    }
    @media (max-width: 1200px){
      .hero,.layout{grid-template-columns:1fr}
      .stats{grid-template-columns:repeat(2,minmax(0,1fr))}
    }
    @media (max-width: 720px){
      h1{font-size:30px}
      .grid-2{grid-template-columns:1fr}
      .stats{grid-template-columns:1fr 1fr}
    }
  </style>
</head>
<body>
  <div class="shell">
    <section class="hero">
      <div class="panel hero-main">
        <div class="eyebrow">Monitoring Station</div>
        <h1>Cron Station</h1>
        <p class="sub">Inspect cron automations, read prompts, run and toggle jobs, contact agents, and now create or edit automations from the browser.</p>
      </div>
      <div class="panel stats" id="stats"></div>
    </section>

    <section class="layout">
      <div class="panel jobs">
        <div class="toolbar">
          <div class="toolbar-left">
            <input id="search" placeholder="Filter jobs, agents, prompts, status"/>
            <select id="statusFilter">
              <option value="all">All statuses</option>
              <option value="enabled">Enabled</option>
              <option value="disabled">Disabled</option>
              <option value="error">Errors</option>
              <option value="ok">Healthy</option>
            </select>
          </div>
          <button id="watchdog" class="warn">Watchdog sweep</button>
          <button class="secondary" id="viewMode">Grouped view</button>
          <button class="secondary" id="refresh">Refresh</button>
        </div>
        <div class="agent-strip" id="agentStrip"></div>
        <div class="jobs-grid" id="jobs"></div>
      </div>

      <div class="side">
        <section class="panel builder">
          <div class="eyebrow">Builder</div>
          <h2 id="builderTitle">New automation</h2>
          <div class="grid-2">
            <input id="jobName" placeholder="Job name"/>
            <input id="jobAgent" placeholder="Agent id (for agentTurn)"/>
          </div>
          <div class="grid-2" style="margin-top:10px">
            <select id="jobPayloadKind">
              <option value="agentTurn">Agent turn</option>
              <option value="systemEvent">System event</option>
            </select>
            <select id="jobScheduleKind">
              <option value="cron">Cron expression</option>
              <option value="every">Every duration</option>
              <option value="at">One-shot at</option>
            </select>
          </div>
          <div class="grid-2" style="margin-top:10px">
            <input id="jobScheduleValue" placeholder="0 8 * * 1-5 or 10m or 2026-03-10T20:00:00Z"/>
            <input id="jobTimezone" placeholder="Timezone, e.g. Europe/Prague"/>
          </div>
          <div class="grid-2" style="margin-top:10px">
            <select id="jobSession">
              <option value="isolated">Session: isolated</option>
              <option value="main">Session: main</option>
            </select>
            <select id="jobThinking">
              <option value="">Thinking: default</option>
              <option value="off">off</option>
              <option value="minimal">minimal</option>
              <option value="low">low</option>
              <option value="medium">medium</option>
              <option value="high">high</option>
            </select>
          </div>
          <div class="grid-2" style="margin-top:10px">
            <input id="jobTimeoutSeconds" placeholder="Timeout seconds"/>
            <input id="jobDescription" placeholder="Description (optional)"/>
          </div>
          <div class="grid-2" style="margin-top:10px">
            <select id="jobTabTarget">
              <option value="">Preferred attached tab: auto</option>
            </select>
            <input id="jobTabNote" placeholder="Bound tab status" disabled/>
          </div>
          <textarea id="jobMessage" placeholder="Prompt or system event text"></textarea>
          <div class="checkrow">
            <label><input id="jobEnabled" type="checkbox" checked/> Enabled</label>
            <label><input id="jobAnnounce" type="checkbox"/> Announce to chat</label>
            <label><input id="jobLightContext" type="checkbox"/> Light context</label>
          </div>
          <div class="row">
            <button id="saveJob">Create job</button>
            <button class="secondary" id="clearJob">New blank</button>
          </div>
        </section>

        <section class="panel composer">
          <div class="eyebrow">Contact Agent</div>
          <h2>Direct line</h2>
          <div class="row" style="margin-top:0">
            <select id="agentSelect"></select>
            <button class="secondary" id="newThread">New thread</button>
          </div>
          <div class="chat-log" id="chatLog"></div>
          <textarea id="message" placeholder="Ask an agent to inspect a failed cron, improve a prompt, or plan a new automation."></textarea>
          <div class="row">
            <button id="send">Send</button>
          </div>
        </section>

        <section class="panel console">
          <div class="eyebrow">Actions</div>
          <h2>Run log</h2>
          <div class="console-log" id="consoleLog"></div>
        </section>
      </div>
    </section>
  </div>
  <script>
    const defaultForm = () => ({
      id: '',
      name: '',
      agent: 'main',
      payload_kind: 'agentTurn',
      schedule_kind: 'cron',
      schedule_value: '',
      timezone: 'Europe/Prague',
      session: 'isolated',
      thinking: '',
      timeout_seconds: '',
      tab_target: '',
      description: '',
      message: '',
      enabled: true,
      announce: false,
      light_context: false
    });

    const state = {
      jobs: [],
      sessions: JSON.parse(localStorage.getItem('cron_station_sessions') || '{}'),
      activeAgent: localStorage.getItem('cron_station_active_agent') || '',
      agentFilter: localStorage.getItem('cron_station_agent_filter') || 'all',
      viewMode: localStorage.getItem('cron_station_view_mode') || 'grouped',
      logs: [],
      form: defaultForm(),
      tabs: [],
      bindings: {},
      bindingIssues: [],
      relayStatus: {},
      gatewayStatus: {},
      agents: [],
      activity: {}
    };

    const jobsEl = document.getElementById('jobs');
    const statsEl = document.getElementById('stats');
    const agentStripEl = document.getElementById('agentStrip');
    const searchEl = document.getElementById('search');
    const statusFilterEl = document.getElementById('statusFilter');
    const refreshBtn = document.getElementById('refresh');
    const watchdogBtn = document.getElementById('watchdog');
    const viewModeBtn = document.getElementById('viewMode');
    const agentSelect = document.getElementById('agentSelect');
    const chatLog = document.getElementById('chatLog');
    const messageEl = document.getElementById('message');
    const sendBtn = document.getElementById('send');
    const newThreadBtn = document.getElementById('newThread');
    const consoleLog = document.getElementById('consoleLog');
    const builderTitle = document.getElementById('builderTitle');
    const saveJobBtn = document.getElementById('saveJob');
    const clearJobBtn = document.getElementById('clearJob');
    const formEls = {
      name: document.getElementById('jobName'),
      agent: document.getElementById('jobAgent'),
      payload_kind: document.getElementById('jobPayloadKind'),
      schedule_kind: document.getElementById('jobScheduleKind'),
      schedule_value: document.getElementById('jobScheduleValue'),
      timezone: document.getElementById('jobTimezone'),
      session: document.getElementById('jobSession'),
      thinking: document.getElementById('jobThinking'),
      timeout_seconds: document.getElementById('jobTimeoutSeconds'),
      tab_target: document.getElementById('jobTabTarget'),
      tab_note: document.getElementById('jobTabNote'),
      description: document.getElementById('jobDescription'),
      message: document.getElementById('jobMessage'),
      enabled: document.getElementById('jobEnabled'),
      announce: document.getElementById('jobAnnounce'),
      light_context: document.getElementById('jobLightContext')
    };

    function agentOptions(selected){
      return state.agents.map(agent =>
        `<option value="${escapeHtml(agent)}"${agent === selected ? ' selected' : ''}>${escapeHtml(agent)}</option>`
      ).join('');
    }

    function escapeHtml(text){
      return (text || '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
    }

    function addConsole(text){
      state.logs.unshift({text, at:new Date().toLocaleTimeString()});
      state.logs = state.logs.slice(0, 18);
      renderConsole();
    }

    function renderConsole(){
      consoleLog.innerHTML = state.logs.length ? state.logs.map(item =>
        `<div class="console-item"><strong>${escapeHtml(item.at)}</strong>\\n${escapeHtml(item.text)}</div>`
      ).join('') : '<div class="muted">No actions yet.</div>';
    }

    function scheduleLabel(schedule){
      if(!schedule) return 'No schedule';
      if(schedule.kind === 'cron') return `${schedule.expr} (${schedule.tz || 'local'})`;
      if(schedule.kind === 'every') return `Every ${Math.round((schedule.everyMs || 0) / 60000)} min`;
      if(schedule.kind === 'at') return `At ${schedule.at || ''}`;
      return schedule.kind || 'Unknown';
    }

    function statusBadge(job){
      const status = (job.state?.lastStatus || job.state?.lastRunStatus || 'unknown').toLowerCase();
      if(status === 'ok') return '<span class="badge ok">ok</span>';
      if(status === 'error') return '<span class="badge error">error</span>';
      return `<span class="badge warn">${escapeHtml(status)}</span>`;
    }

    function enabledBadge(job){
      return job.enabled ? '<span class="badge ok">enabled</span>' : '<span class="badge">disabled</span>';
    }

    function fmtTime(ms){
      if(!ms) return 'never';
      return new Date(ms).toLocaleString();
    }

    function normalizeMessage(job){
      return (job.payload?.message || job.payload?.text || '').trim();
    }

    function tabLabel(targetId){
      if(!targetId) return 'auto';
      const tab = state.tabs.find(item => item.targetId === targetId);
      return tab ? `${tab.title || tab.url || targetId}` : `${targetId} (missing)`;
    }

    function bindingLabel(jobId){
      return tabLabel(state.bindings[jobId] || '');
    }

    function tabNote(targetId){
      if(!targetId) return 'Auto-select X tab';
      const tab = state.tabs.find(item => item.targetId === targetId);
      return tab ? `${tab.title || '(untitled)'} :: ${tab.url || ''}` : `${targetId} not currently attached`;
    }

    function renderTabOptions(){
      formEls.tab_target.innerHTML = ['<option value="">Preferred attached tab: auto</option>']
        .concat(state.tabs.map(tab => `<option value="${escapeHtml(tab.targetId || '')}">${escapeHtml(tab.title || tab.url || tab.targetId || '')}</option>`))
        .join('');
      formEls.tab_target.value = state.form.tab_target || '';
      formEls.tab_note.value = tabNote(formEls.tab_target.value);
    }

    function matchesFilter(job){
      const q = searchEl.value.trim().toLowerCase();
      const filter = statusFilterEl.value;
      if(state.agentFilter !== 'all' && (job.agentId || 'system') !== state.agentFilter) return false;
      const hay = [
        job.name, job.agentId, job.id,
        normalizeMessage(job),
        job.state?.lastStatus, job.state?.lastError
      ].filter(Boolean).join('\\n').toLowerCase();
      if(q && !hay.includes(q)) return false;
      if(filter === 'enabled' && !job.enabled) return false;
      if(filter === 'disabled' && job.enabled) return false;
      if(filter === 'error' && (job.state?.lastStatus || job.state?.lastRunStatus) !== 'error') return false;
      if(filter === 'ok' && (job.state?.lastStatus || job.state?.lastRunStatus) !== 'ok') return false;
      return true;
    }

    function renderStats(){
      const enabled = state.jobs.filter(j => j.enabled).length;
      const errors = state.jobs.filter(j => (j.state?.lastStatus || j.state?.lastRunStatus) === 'error').length;
      const agents = new Set(state.jobs.map(j => j.agentId).filter(Boolean)).size;
      const visible = state.jobs.filter(matchesFilter).length;
      const relay = state.relayStatus?.ok ? 'attached' : (state.relayStatus?.reason || 'unknown');
      const bindingIssues = state.bindingIssues.length;
      statsEl.innerHTML = [
        ['Jobs', state.jobs.length],
        ['Visible', visible],
        ['Enabled', enabled],
        ['Errors', errors],
        ['Agents', agents || 0],
        ['Relay', relay],
        ['Binding issues', bindingIssues]
      ].map(([label, value]) =>
        `<div class="stat"><div class="muted">${label}</div><strong>${value}</strong></div>`
      ).join('');
    }

    function currentActionLabel(job){
      if(job.state?.runningAtMs) return `running since ${fmtTime(job.state.runningAtMs)}`;
      const last = job.state?.lastStatus || job.state?.lastRunStatus || 'unknown';
      return `idle · last ${last}`;
    }

    function activityPreview(jobId){
      const data = state.activity[jobId];
      if(!data) return '<div class="muted">No activity loaded yet.</div>';
      if(data.loading) return '<div class="muted">Loading recent activity…</div>';
      if(data.error) return `<div class="meta" style="color:#991b1b">${escapeHtml(data.error)}</div>`;
      const current = data.current?.running
        ? `<div class="activity-item"><strong>Current</strong> · running since ${escapeHtml(fmtTime(data.current.runningAtMs))}</div>`
        : `<div class="activity-item"><strong>Current</strong> · idle · last ${escapeHtml(data.current?.lastStatus || 'unknown')}${data.current?.lastError ? `\\n${escapeHtml(data.current.lastError)}` : ''}</div>`;
      const entries = data.entries || [];
      const recent = entries.length ? entries.map(item => `
        <div class="activity-item"><strong>${escapeHtml(item.when || 'unknown')}</strong> · ${escapeHtml(item.action || 'unknown')} · ${escapeHtml(item.status || 'unknown')}
${escapeHtml(item.message || '')}</div>
      `).join('') : '<div class="muted">No recent actions.</div>';
      return current + recent;
    }

    function agentJobCount(agent){
      return state.jobs.filter(job => (job.agentId || 'system') === agent).length;
    }

    function renderAgentStrip(){
      const items = ['all', ...state.agents];
      if(!items.includes(state.agentFilter)) state.agentFilter = 'all';
      agentStripEl.innerHTML = items.map(agent => {
        const active = agent === state.agentFilter ? ' active' : '';
        const label = agent === 'all' ? `All agents (${state.jobs.length})` : `${agent} (${agentJobCount(agent)})`;
        return `<button class="agent-chip${active}" data-agent-filter="${escapeHtml(agent)}">${escapeHtml(label)}</button>`;
      }).join('');
    }

    function renderJobCard(job){
      const issue = state.bindingIssues.find(item => item.id === job.id);
      const issueHtml = issue ? `<div class="meta" style="color:#991b1b;margin-top:6px">Bound tab issue: ${escapeHtml(issue.reason)}${issue.targetId ? ` (${issue.targetId})` : ''}</div>` : '';
      return `
        <article class="job">
          <div class="job-head">
            <div>
              <h3>${escapeHtml(job.name || job.id)}</h3>
              <div class="meta">${escapeHtml(job.agentId || 'system')} · ${escapeHtml(scheduleLabel(job.schedule))}</div>
            </div>
            <div class="badges">
              ${enabledBadge(job)}
              ${statusBadge(job)}
              <span class="badge">${escapeHtml(job.payload?.kind || 'unknown')}</span>
            </div>
          </div>
          <div class="meta">Last run: ${escapeHtml(fmtTime(job.state?.lastRunAtMs))} · Next run: ${escapeHtml(fmtTime(job.state?.nextRunAtMs))}</div>
          <div class="meta">Current action: ${escapeHtml(currentActionLabel(job))}</div>
          <div class="meta">Duration: ${escapeHtml(String(job.state?.lastDurationMs || 0))} ms · Consecutive errors: ${escapeHtml(String(job.state?.consecutiveErrors || 0))}</div>
          <div class="meta">Preferred tab: ${escapeHtml(bindingLabel(job.id))}</div>
          ${issueHtml}
          ${job.state?.lastError ? `<div class="meta" style="color:#991b1b;margin-top:6px">Last error: ${escapeHtml(job.state.lastError)}</div>` : ''}
          <div class="row">
            <button data-action="run" data-id="${job.id}">Run now</button>
            <button class="secondary" data-action="contact" data-agent="${escapeHtml(job.agentId || 'main')}">Contact agent</button>
            <button class="secondary" data-action="edit" data-id="${job.id}">Edit</button>
            <button class="secondary" data-action="activity" data-id="${job.id}">Refresh activity</button>
            <button class="${job.enabled ? 'danger' : 'warn'}" data-action="toggle" data-id="${job.id}" data-enabled="${job.enabled ? '1' : '0'}">${job.enabled ? 'Disable' : 'Enable'}</button>
            <button class="danger" data-action="remove" data-id="${job.id}">Remove</button>
          </div>
          ${job.payload?.kind === 'agentTurn' ? `
          <div class="row stretch">
            <select data-move-agent="${job.id}">
              ${agentOptions(job.agentId || 'main')}
            </select>
            <button class="secondary" data-action="move-agent" data-id="${job.id}">Move to agent</button>
          </div>` : ''}
          <details>
            <summary>Activity log</summary>
            <div class="job-activity" data-activity-id="${job.id}">${activityPreview(job.id)}</div>
          </details>
          <details>
            <summary>Prompt</summary>
            <pre>${escapeHtml(normalizeMessage(job) || 'No prompt text')}</pre>
          </details>
          <details>
            <summary>Raw job JSON</summary>
            <pre>${escapeHtml(JSON.stringify(job, null, 2))}</pre>
          </details>
        </article>
      `;
    }

    function renderJobs(){
      const visible = state.jobs.filter(matchesFilter);
      if(!visible.length){
        jobsEl.innerHTML = '<div class="muted">No jobs match this filter.</div>';
        renderStats();
        return;
      }
      if(state.viewMode === 'grouped'){
        const groups = new Map();
        visible.forEach(job => {
          const agent = job.agentId || 'system';
          if(!groups.has(agent)) groups.set(agent, []);
          groups.get(agent).push(job);
        });
        jobsEl.innerHTML = Array.from(groups.entries()).map(([agent, jobs]) => `
          <section class="agent-group">
            <div class="agent-group-head">
              <h3>${escapeHtml(agent)}</h3>
              <div class="meta">${escapeHtml(String(jobs.length))} automations</div>
            </div>
            ${jobs.map(renderJobCard).join('')}
          </section>
        `).join('');
      } else {
        jobsEl.innerHTML = visible.map(renderJobCard).join('');
      }
      renderStats();
      visible.slice(0, 6).forEach(job => {
        if(!state.activity[job.id]) loadJobActivity(job.id).catch(() => {});
      });
    }

    function renderAgents(){
      const agents = Array.from(new Set(['main', ...state.jobs.map(j => j.agentId).filter(Boolean), 'system'])).sort();
      state.agents = agents;
      if(!agents.includes(state.activeAgent)) state.activeAgent = agents[0] || 'main';
      agentSelect.innerHTML = agents.map(agent =>
        `<option value="${escapeHtml(agent)}">${escapeHtml(agent)}</option>`
      ).join('');
      agentSelect.value = state.activeAgent;
      localStorage.setItem('cron_station_active_agent', state.activeAgent);
      renderAgentStrip();
      renderChat();
    }

    function renderChat(){
      const items = state.sessions[state.activeAgent] || [];
      chatLog.innerHTML = items.length
        ? items.map(item => `<div class="bubble ${item.role === 'user' ? 'user' : ''}">${escapeHtml(item.text)}</div>`).join('')
        : '<div class="muted">No thread yet for this agent.</div>';
      chatLog.scrollTop = chatLog.scrollHeight;
    }

    function renderForm(){
      builderTitle.textContent = state.form.id ? `Edit automation: ${state.form.name || state.form.id}` : 'New automation';
      saveJobBtn.textContent = state.form.id ? 'Save changes' : 'Create job';
      formEls.name.value = state.form.name;
      formEls.agent.value = state.form.agent;
      formEls.payload_kind.value = state.form.payload_kind;
      formEls.schedule_kind.value = state.form.schedule_kind;
      formEls.schedule_value.value = state.form.schedule_value;
      formEls.timezone.value = state.form.timezone;
      formEls.session.value = state.form.session;
      formEls.thinking.value = state.form.thinking;
      formEls.timeout_seconds.value = state.form.timeout_seconds;
      formEls.tab_target.value = state.form.tab_target || '';
      formEls.description.value = state.form.description;
      formEls.message.value = state.form.message;
      formEls.enabled.checked = !!state.form.enabled;
      formEls.announce.checked = !!state.form.announce;
      formEls.light_context.checked = !!state.form.light_context;
      formEls.agent.disabled = state.form.payload_kind !== 'agentTurn';
      formEls.session.disabled = state.form.payload_kind !== 'agentTurn';
      formEls.thinking.disabled = state.form.payload_kind !== 'agentTurn';
      formEls.timeout_seconds.disabled = state.form.payload_kind !== 'agentTurn';
      formEls.light_context.disabled = state.form.payload_kind !== 'agentTurn';
      formEls.tab_note.value = tabNote(formEls.tab_target.value);
    }

    function resetForm(seed){
      state.form = Object.assign(defaultForm(), seed || {});
      renderForm();
    }

    function jobToForm(job){
      let scheduleKind = job.schedule?.kind || 'cron';
      let scheduleValue = '';
      let timezone = job.schedule?.tz || 'Europe/Prague';
      if(scheduleKind === 'cron') scheduleValue = job.schedule?.expr || '';
      if(scheduleKind === 'every') scheduleValue = `${Math.round((job.schedule?.everyMs || 0) / 60000)}m`;
      if(scheduleKind === 'at') scheduleValue = job.schedule?.at || '';
      return {
        id: job.id,
        name: job.name || '',
        agent: job.agentId || 'main',
        payload_kind: job.payload?.kind === 'systemEvent' ? 'systemEvent' : 'agentTurn',
        schedule_kind: scheduleKind,
        schedule_value: scheduleValue,
        timezone,
        session: job.sessionTarget || 'isolated',
        thinking: job.payload?.thinking || '',
        timeout_seconds: String(job.payload?.timeoutSeconds || ''),
        tab_target: state.bindings[job.id] || '',
        description: job.description || '',
        message: normalizeMessage(job),
        enabled: !!job.enabled,
        announce: (job.delivery?.mode || 'none') === 'announce',
        light_context: !!job.payload?.lightContext
      };
    }

    async function fetchJobs(){
      const res = await fetch('/api/jobs');
      const data = await res.json();
      state.jobs = data.jobs || [];
      state.tabs = data.tabs || [];
      state.bindings = data.bindings || {};
      state.bindingIssues = data.binding_issues || [];
      state.relayStatus = data.relay_status || {};
      state.gatewayStatus = data.gateway_status || {};
      renderStats();
      renderAgents();
      renderJobs();
      renderTabOptions();
      if(!state.form.id && !state.form.name && !state.form.message){
        resetForm();
      }
    }

    async function postJson(url, payload){
      const res = await fetch(url, {
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body:JSON.stringify(payload || {})
      });
      const data = await res.json();
      if(!res.ok) throw new Error(data.error || 'Request failed');
      return data;
    }

    async function sendMessage(){
      const agent = agentSelect.value;
      const message = messageEl.value.trim();
      if(!agent || !message) return;
      const history = state.sessions[agent] || [];
      const last = history.length ? history[history.length - 1] : null;
      const sessionId = (last && last.sessionId) || '';
      history.push({role:'user', text:message, sessionId});
      state.sessions[agent] = history;
      localStorage.setItem('cron_station_sessions', JSON.stringify(state.sessions));
      renderChat();
      messageEl.value = '';
      sendBtn.disabled = true;
      try{
        const data = await postJson('/api/message', {agent_id:agent, message, session_id:sessionId});
        state.sessions[agent].push({role:'assistant', text:data.reply || '(no reply)', sessionId:data.session_id || sessionId});
        localStorage.setItem('cron_station_sessions', JSON.stringify(state.sessions));
        renderChat();
        addConsole(`Sent message to ${agent}`);
      }catch(err){
        state.sessions[agent].push({role:'assistant', text:`Error: ${err.message}`, sessionId});
        localStorage.setItem('cron_station_sessions', JSON.stringify(state.sessions));
        renderChat();
        addConsole(`Message failed for ${agent}: ${err.message}`);
      }finally{
        sendBtn.disabled = false;
      }
    }

    async function saveForm(){
      const payload = {
        id: state.form.id,
        name: formEls.name.value.trim(),
        agent: formEls.agent.value.trim(),
        payload_kind: formEls.payload_kind.value,
        schedule_kind: formEls.schedule_kind.value,
        schedule_value: formEls.schedule_value.value.trim(),
        timezone: formEls.timezone.value.trim(),
        session: formEls.session.value,
        thinking: formEls.thinking.value,
        timeout_seconds: formEls.timeout_seconds.value.trim(),
        tab_target: formEls.tab_target.value,
        description: formEls.description.value.trim(),
        message: formEls.message.value.trim(),
        enabled: formEls.enabled.checked,
        announce: formEls.announce.checked,
        light_context: formEls.light_context.checked
      };
      if(!payload.name) throw new Error('Job name is required');
      if(!payload.schedule_value) throw new Error('Schedule value is required');
      if(!payload.message) throw new Error('Message is required');
      if(payload.payload_kind === 'agentTurn' && !payload.agent) throw new Error('Agent id is required');
      if(payload.tab_target){
        const tab = state.tabs.find(item => item.targetId === payload.tab_target);
        if(!tab) throw new Error('Selected attached tab is no longer available');
        if(!((tab.url || '').includes('x.com') || (tab.url || '').includes('twitter.com') || (tab.title || '').includes('x.com'))){
          throw new Error('Selected attached tab is not an X tab');
        }
      }
      saveJobBtn.disabled = true;
      try{
        const data = await postJson('/api/save-job', payload);
        addConsole(`${payload.id ? 'Updated' : 'Created'} job\\n${data.output || ''}`);
        resetForm();
        await fetchJobs();
      }finally{
        saveJobBtn.disabled = false;
      }
    }

    async function loadJobActivity(jobId, force){
      if(!force && state.activity[jobId]?.loading) return;
      state.activity[jobId] = {loading:true, entries:(state.activity[jobId]?.entries || [])};
      const mount = jobsEl.querySelector(`[data-activity-id="${jobId}"]`);
      if(mount) mount.innerHTML = activityPreview(jobId);
      try{
        const res = await fetch(`/api/job-activity?id=${encodeURIComponent(jobId)}`);
        const data = await res.json();
        if(!res.ok) throw new Error(data.error || 'Activity fetch failed');
        state.activity[jobId] = data;
      }catch(err){
        state.activity[jobId] = {error: err.message, entries: []};
      }
      const refreshed = jobsEl.querySelector(`[data-activity-id="${jobId}"]`);
      if(refreshed) refreshed.innerHTML = activityPreview(jobId);
    }

    async function handleAction(e){
      const btn = e.target.closest('button[data-action]');
      if(!btn) return;
      const action = btn.dataset.action;
      if(action === 'contact'){
        state.activeAgent = btn.dataset.agent || 'main';
        state.agentFilter = state.activeAgent;
        localStorage.setItem('cron_station_agent_filter', state.agentFilter);
        renderAgents();
        renderStats();
        renderJobs();
        messageEl.focus();
        return;
      }
      if(action === 'edit'){
        const job = state.jobs.find(item => item.id === btn.dataset.id);
        if(job){
          resetForm(jobToForm(job));
          addConsole(`Loaded ${job.name || job.id} into builder`);
        }
        return;
      }
      btn.disabled = true;
      try{
        if(action === 'run'){
          const data = await postJson('/api/run-job', {id: btn.dataset.id});
          addConsole(`Run now: ${btn.dataset.id}\\n${data.output || ''}`);
        } else if(action === 'move-agent'){
          const select = jobsEl.querySelector(`select[data-move-agent="${btn.dataset.id}"]`);
          const agent = select ? select.value : '';
          if(!agent) throw new Error('Target agent is required');
          const data = await postJson('/api/move-job-agent', {id: btn.dataset.id, agent});
          addConsole(`Moved ${btn.dataset.id} to ${agent}\\n${data.output || ''}`);
          state.activeAgent = agent;
          state.agentFilter = agent;
          localStorage.setItem('cron_station_active_agent', state.activeAgent);
          localStorage.setItem('cron_station_agent_filter', state.agentFilter);
          await fetchJobs();
        } else if(action === 'toggle'){
          const enable = btn.dataset.enabled !== '1';
          const data = await postJson('/api/toggle-job', {id: btn.dataset.id, enable});
          addConsole(`${enable ? 'Enabled' : 'Disabled'}: ${btn.dataset.id}\\n${data.output || ''}`);
          await fetchJobs();
        } else if(action === 'remove'){
          const data = await postJson('/api/remove-job', {id: btn.dataset.id});
          addConsole(`Removed: ${btn.dataset.id}\\n${data.output || ''}`);
          if(state.form.id === btn.dataset.id) resetForm();
          await fetchJobs();
        } else if(action === 'activity'){
          await loadJobActivity(btn.dataset.id, true);
          addConsole(`Refreshed activity: ${btn.dataset.id}`);
        }
      }catch(err){
        addConsole(`${action} failed: ${err.message}`);
      }finally{
        btn.disabled = false;
      }
    }

    refreshBtn.onclick = () => fetchJobs().then(() => addConsole('Refreshed jobs'));
    watchdogBtn.onclick = async () => {
      watchdogBtn.disabled = true;
      try{
        const data = await postJson('/api/watchdog', {});
        addConsole(`Watchdog sweep\\n${data.output || ''}`);
        await fetchJobs();
      }catch(err){
        addConsole(`Watchdog failed: ${err.message}`);
      }finally{
        watchdogBtn.disabled = false;
      }
    };
    viewModeBtn.onclick = () => {
      state.viewMode = state.viewMode === 'grouped' ? 'flat' : 'grouped';
      localStorage.setItem('cron_station_view_mode', state.viewMode);
      viewModeBtn.textContent = state.viewMode === 'grouped' ? 'Switch to flat' : 'Switch to grouped';
      renderJobs();
    };
    searchEl.oninput = () => renderJobs();
    statusFilterEl.onchange = () => renderJobs();
    sendBtn.onclick = () => sendMessage().catch(err => addConsole(`Message failed: ${err.message}`));
    saveJobBtn.onclick = () => saveForm().catch(err => addConsole(`Save failed: ${err.message}`));
    clearJobBtn.onclick = () => resetForm();
    newThreadBtn.onclick = () => {
      state.sessions[state.activeAgent] = [];
      localStorage.setItem('cron_station_sessions', JSON.stringify(state.sessions));
      renderChat();
      addConsole(`Started new local thread for ${state.activeAgent}`);
    };
    agentSelect.onchange = () => {
      state.activeAgent = agentSelect.value;
      localStorage.setItem('cron_station_active_agent', state.activeAgent);
      renderChat();
    };
    agentStripEl.onclick = e => {
      const btn = e.target.closest('button[data-agent-filter]');
      if(!btn) return;
      state.agentFilter = btn.dataset.agentFilter || 'all';
      localStorage.setItem('cron_station_agent_filter', state.agentFilter);
      if(state.agentFilter !== 'all'){
        state.activeAgent = state.agentFilter;
        localStorage.setItem('cron_station_active_agent', state.activeAgent);
        renderAgents();
      }else{
        renderAgentStrip();
      }
      renderStats();
      renderJobs();
    };
    formEls.payload_kind.onchange = () => {
      state.form.payload_kind = formEls.payload_kind.value;
      renderForm();
    };
    formEls.tab_target.onchange = () => {
      formEls.tab_note.value = tabNote(formEls.tab_target.value);
    };
    jobsEl.onclick = handleAction;
    messageEl.addEventListener('keydown', e => {
      if((e.metaKey || e.ctrlKey) && e.key === 'Enter') sendMessage();
    });

    resetForm();
    viewModeBtn.textContent = state.viewMode === 'grouped' ? 'Switch to flat' : 'Switch to grouped';
    fetchJobs().then(() => addConsole('Cron Station online'));
  </script>
</body>
</html>
"""


def run(cmd: list[str], timeout_s: int = 180) -> tuple[int, str]:
    proc = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        timeout=timeout_s,
    )
    return proc.returncode, (proc.stdout or "").strip()


def parse_json_loose(text: str):
    try:
        return json.loads(text)
    except Exception:
        pass
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for line in reversed(lines):
        try:
            return json.loads(line)
        except Exception:
            continue
    for idx, ch in enumerate(text):
        if ch not in "[{":
            continue
        try:
            return json.loads(text[idx:].strip())
        except Exception:
            continue
    return None


def load_jobs() -> list[dict]:
    if not JOBS_PATH.exists():
        return []
    payload = json.loads(JOBS_PATH.read_text(encoding="utf-8"))
    jobs = payload.get("jobs") if isinstance(payload, dict) else []
    if not isinstance(jobs, list):
        return []
    return sorted(jobs, key=lambda item: ((not bool(item.get("enabled"))), item.get("name") or item.get("id") or ""))


def load_tab_bindings() -> dict[str, str]:
    for path in (TAB_BINDINGS_PATH, LEGACY_TAB_BINDINGS_PATH):
        if not path.exists():
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(payload, dict):
            return {str(k): str(v) for k, v in payload.items() if isinstance(k, str) and isinstance(v, str) and v.strip()}
    return {}


def save_tab_bindings(bindings: dict[str, str]) -> None:
    TAB_BINDINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    TAB_BINDINGS_PATH.write_text(json.dumps(bindings, indent=2) + "\n", encoding="utf-8")


def is_x_tab(tab: dict) -> bool:
    url = str(tab.get("url") or "").lower()
    title = str(tab.get("title") or "").lower()
    return "x.com" in url or "x.com" in title or "twitter.com" in url


def list_attached_tabs(profile: str = "chrome") -> list[dict]:
    code, out = run(["openclaw", "browser", "--browser-profile", profile, "tabs", "--json"], timeout_s=20)
    data = parse_json_loose(out) if code == 0 else None
    tabs = (data or {}).get("tabs") if isinstance(data, dict) else None
    return tabs if isinstance(tabs, list) else []


def gateway_health_status() -> dict:
    code, out = run(["openclaw", "gateway", "health"], timeout_s=20)
    return {"ok": code == 0 and "OK" in out, "output": out}


def x_ready_status() -> dict:
    profile = "chrome"
    code, out = run(["openclaw", "browser", "--browser-profile", profile, "tabs", "--json"], timeout_s=20)
    tabs = parse_json_loose(out) if code == 0 else None
    tab_list = (tabs or {}).get("tabs") if isinstance(tabs, dict) else None
    if not isinstance(tab_list, list) or not tab_list:
        return {"ok": False, "reason": "relay_not_attached", "profile": profile}
    x_target = None
    for tab in tab_list:
        if not isinstance(tab, dict):
            continue
        if is_x_tab(tab):
            x_target = str(tab.get("targetId") or "")
            break
    if not x_target:
        return {"ok": False, "reason": "x_tab_missing", "profile": profile}
    parsed = None
    for _ in range(3):
        code, out = run(
            [
                "openclaw",
                "browser",
                "--browser-profile",
                profile,
                "evaluate",
                "--target-id",
                x_target,
                "--fn",
                "() => ({ loggedIn: !!document.querySelector('a[href=\"/home\"], a[data-testid=\"AppTabBar_Home_Link\"]'), loginUrl: location.href.includes('/i/flow/login') || location.href.includes('/login'), href: location.href })",
            ],
            timeout_s=20,
        )
        parsed = parse_json_loose(out) if code == 0 else None
        if isinstance(parsed, dict):
            break
    if not isinstance(parsed, dict):
        return {"ok": False, "reason": "x_probe_failed"}
    if parsed.get("loggedIn"):
        return {"ok": True, "profile": profile, "targetId": x_target}
    if parsed.get("loginUrl"):
        return {"ok": False, "reason": "login_required", "profile": profile, "targetId": x_target}
    return {"ok": False, "reason": "x_not_ready", "profile": profile, "targetId": x_target, "href": parsed.get("href")}


def binding_issues(jobs: list[dict] | None = None, tabs: list[dict] | None = None, bindings: dict[str, str] | None = None) -> list[dict]:
    jobs = jobs if jobs is not None else load_jobs()
    tabs = tabs if tabs is not None else list_attached_tabs()
    bindings = bindings if bindings is not None else load_tab_bindings()
    attached = {
        str(tab.get("targetId") or ""): tab
        for tab in tabs
        if isinstance(tab, dict) and str(tab.get("targetId") or "")
    }
    issues: list[dict] = []
    for job in jobs:
        if not job.get("enabled"):
            continue
        job_id = str(job.get("id") or "")
        target_id = bindings.get(job_id, "").strip()
        if not target_id:
            continue
        tab = attached.get(target_id)
        if not tab:
            issues.append({"id": job_id, "name": job.get("name"), "reason": "preferred_target_missing", "targetId": target_id})
            continue
        if not is_x_tab(tab):
            issues.append(
                {
                    "id": job_id,
                    "name": job.get("name"),
                    "reason": "preferred_tab_not_x",
                    "targetId": target_id,
                    "url": tab.get("url"),
                    "title": tab.get("title"),
                }
            )
    return issues


def load_watchdog_state() -> dict:
    if not WATCHDOG_STATE_PATH.exists():
        return {}
    try:
        payload = json.loads(WATCHDOG_STATE_PATH.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return payload if isinstance(payload, dict) else {}


def save_watchdog_state(payload: dict) -> None:
    WATCHDOG_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    WATCHDOG_STATE_PATH.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def record_watchdog_alert(reason: str, details: dict) -> dict:
    state = load_watchdog_state()
    signature = json.dumps({"reason": reason, "details": details}, sort_keys=True, ensure_ascii=False)
    changed = signature != state.get("last_alert_signature")
    entry = {"at": dt.datetime.utcnow().isoformat() + "Z", "reason": reason, "details": details, "changed": changed}
    WATCHDOG_ALERTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with WATCHDOG_ALERTS_PATH.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
    if changed:
        save_watchdog_state({"last_alert_signature": signature, "last_alert_at": entry["at"]})
    return entry


def cron_health_status() -> dict:
    jobs = load_jobs()
    enabled = [job for job in jobs if job.get("enabled")]
    failing = []
    for job in enabled:
        state = job.get("state") or {}
        status = state.get("lastStatus") or state.get("lastRunStatus")
        if status == "error" or int(state.get("consecutiveErrors") or 0) > 0:
            failing.append(
                {
                    "id": job.get("id"),
                    "name": job.get("name"),
                    "agentId": job.get("agentId"),
                    "lastStatus": status,
                    "lastError": state.get("lastError") or state.get("lastDeliveryError"),
                    "consecutiveErrors": state.get("consecutiveErrors", 0),
                    "nextRunAtMs": state.get("nextRunAtMs"),
                }
            )
    return {
        "ok": True,
        "enabled_jobs": len(enabled),
        "failing_jobs": failing,
        "healthy": len(failing) == 0,
    }


def summarize_run_entry(entry: dict) -> dict:
    message = str(entry.get("error") or entry.get("summary") or "").strip()
    if len(message) > 420:
        message = message[:417] + "..."
    when_ms = entry.get("ts") or entry.get("runAtMs") or 0
    return {
        "when": dt.datetime.fromtimestamp((when_ms or 0) / 1000).strftime("%Y-%m-%d %H:%M:%S") if when_ms else "",
        "action": str(entry.get("action") or ""),
        "status": str(entry.get("status") or ""),
        "message": message,
        "durationMs": entry.get("durationMs"),
        "sessionId": entry.get("sessionId"),
    }


def load_job_activity(job_id: str, limit: int = 3) -> dict:
    jobs = {str(job.get("id") or ""): job for job in load_jobs()}
    job = jobs.get(job_id) or {}
    code, out = run(
        ["openclaw", "cron", "runs", "--id", job_id, "--limit", str(limit), "--timeout", "15000"],
        timeout_s=25,
    )
    payload = parse_json_loose(out) if code == 0 else None
    entries = payload.get("entries") if isinstance(payload, dict) else []
    if not isinstance(entries, list):
        entries = []
    return {
        "ok": code == 0,
        "job_id": job_id,
        "current": {
            "running": bool((job.get("state") or {}).get("runningAtMs")),
            "runningAtMs": (job.get("state") or {}).get("runningAtMs"),
            "lastStatus": (job.get("state") or {}).get("lastStatus") or (job.get("state") or {}).get("lastRunStatus"),
            "lastError": (job.get("state") or {}).get("lastError"),
        },
        "entries": [summarize_run_entry(entry) for entry in entries[:limit] if isinstance(entry, dict)],
        "raw_error": "" if code == 0 else (out or "cron runs failed"),
    }


def json_response(handler: BaseHTTPRequestHandler, status: int, payload: dict) -> None:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(data)))
    handler.end_headers()
    handler.wfile.write(data)


def require_text(payload: dict, key: str) -> str:
    value = str(payload.get(key) or "").strip()
    if not value:
        raise ValueError(f"{key} is required")
    return value


def build_save_cmd(payload: dict) -> list[str]:
    job_id = str(payload.get("id") or "").strip()
    editing = bool(job_id)
    cmd = ["openclaw", "cron", "edit" if editing else "add"]
    if editing:
        cmd.append(job_id)

    name = require_text(payload, "name")
    schedule_kind = require_text(payload, "schedule_kind")
    schedule_value = require_text(payload, "schedule_value")
    payload_kind = require_text(payload, "payload_kind")
    message = require_text(payload, "message")
    description = str(payload.get("description") or "").strip()
    timezone = str(payload.get("timezone") or "").strip()
    session = str(payload.get("session") or "").strip() or "isolated"
    announce = bool(payload.get("announce"))
    enabled = bool(payload.get("enabled"))
    light_context = bool(payload.get("light_context"))
    thinking = str(payload.get("thinking") or "").strip()
    timeout_seconds = str(payload.get("timeout_seconds") or "").strip()
    tab_target = str(payload.get("tab_target") or "").strip()

    cmd.extend(["--name", name])
    if description:
      cmd.extend(["--description", description])

    if schedule_kind == "cron":
        cmd.extend(["--cron", schedule_value])
        if timezone:
            cmd.extend(["--tz", timezone])
    elif schedule_kind == "every":
        cmd.extend(["--every", schedule_value])
    elif schedule_kind == "at":
        cmd.extend(["--at", schedule_value])
    else:
        raise ValueError("unsupported schedule_kind")

    if payload_kind == "agentTurn":
        agent = require_text(payload, "agent")
        cmd.extend(["--agent", agent, "--message", message, "--session", session])
        if thinking:
            cmd.extend(["--thinking", thinking])
        if timeout_seconds:
            cmd.extend(["--timeout-seconds", timeout_seconds])
        if light_context:
            cmd.append("--light-context")
        elif editing:
            cmd.append("--no-light-context")
    elif payload_kind == "systemEvent":
        cmd.extend(["--system-event", message])
        if editing:
            cmd.append("--clear-agent")
    else:
        raise ValueError("unsupported payload_kind")

    if announce:
        cmd.append("--announce")
    else:
        cmd.append("--no-deliver")

    if editing:
        cmd.append("--enable" if enabled else "--disable")
    elif not enabled:
        cmd.append("--disabled")

    if editing:
        bindings = load_tab_bindings()
        if tab_target:
            bindings[job_id] = tab_target
        else:
            bindings.pop(job_id, None)
        save_tab_bindings(bindings)

    return cmd


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/":
            data = HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if parsed.path == "/api/jobs":
            jobs = load_jobs()
            tabs = list_attached_tabs()
            bindings = load_tab_bindings()
            json_response(
                self,
                200,
                {
                    "jobs": jobs,
                    "tabs": tabs,
                    "bindings": bindings,
                    "binding_issues": binding_issues(jobs, tabs, bindings),
                    "relay_status": x_ready_status(),
                    "gateway_status": gateway_health_status(),
                    "generated_at": dt.datetime.utcnow().isoformat() + "Z",
                },
            )
            return
        if parsed.path == "/api/job-activity":
            query = parse_qs(parsed.query)
            job_id = str((query.get("id") or [""])[0]).strip()
            if not job_id:
                json_response(self, 400, {"error": "id is required"})
                return
            json_response(self, 200, load_job_activity(job_id))
            return
        self.send_error(404)

    def do_POST(self) -> None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length)
            payload = json.loads(raw.decode("utf-8") if raw else "{}")
            if self.path == "/api/message":
                self.handle_message(payload)
                return
            if self.path == "/api/run-job":
                self.handle_run_job(payload)
                return
            if self.path == "/api/toggle-job":
                self.handle_toggle_job(payload)
                return
            if self.path == "/api/remove-job":
                self.handle_remove_job(payload)
                return
            if self.path == "/api/move-job-agent":
                self.handle_move_job_agent(payload)
                return
            if self.path == "/api/save-job":
                self.handle_save_job(payload)
                return
            if self.path == "/api/watchdog":
                self.handle_watchdog()
                return
            raise ValueError("unknown endpoint")
        except subprocess.TimeoutExpired:
            json_response(self, 500, {"error": "command timed out"})
        except Exception as exc:
            json_response(self, 500, {"error": str(exc)})

    def handle_message(self, payload: dict) -> None:
        agent_id = require_text(payload, "agent_id")
        message = require_text(payload, "message")
        session_id = str(payload.get("session_id") or "").strip()
        cmd = ["openclaw", "agent", "--agent", agent_id, "--message", message, "--json"]
        if session_id:
            cmd.extend(["--session-id", session_id])
        code, out = run(cmd, timeout_s=600)
        if code != 0:
            raise RuntimeError(out or "openclaw agent failed")
        result = json.loads(out)
        payloads = ((result.get("result") or {}).get("payloads") or [])
        reply = "\n\n".join((item.get("text") or "").strip() for item in payloads if (item.get("text") or "").strip())
        meta = ((result.get("result") or {}).get("meta") or {})
        session_out = (((meta.get("agentMeta") or {}).get("sessionId")) or session_id)
        json_response(self, 200, {"ok": True, "reply": reply, "session_id": session_out})

    def handle_run_job(self, payload: dict) -> None:
        job_id = require_text(payload, "id")
        code, out = run(["openclaw", "cron", "run", job_id, "--timeout", "30000"], timeout_s=90)
        if code != 0:
            raise RuntimeError(out or "openclaw cron run failed")
        json_response(self, 200, {"ok": True, "output": out})

    def handle_toggle_job(self, payload: dict) -> None:
        job_id = require_text(payload, "id")
        enable = bool(payload.get("enable"))
        cmd = ["openclaw", "cron", "enable" if enable else "disable", job_id]
        code, out = run(cmd, timeout_s=60)
        if code != 0:
            raise RuntimeError(out or "openclaw cron toggle failed")
        json_response(self, 200, {"ok": True, "output": out, "enabled": enable})

    def handle_remove_job(self, payload: dict) -> None:
        job_id = require_text(payload, "id")
        code, out = run(["openclaw", "cron", "rm", job_id], timeout_s=60)
        if code != 0:
            raise RuntimeError(out or "openclaw cron rm failed")
        bindings = load_tab_bindings()
        if job_id in bindings:
            bindings.pop(job_id, None)
            save_tab_bindings(bindings)
        json_response(self, 200, {"ok": True, "output": out})

    def handle_move_job_agent(self, payload: dict) -> None:
        job_id = require_text(payload, "id")
        agent = require_text(payload, "agent")
        jobs = {str(job.get("id") or ""): job for job in load_jobs()}
        job = jobs.get(job_id)
        if not job:
            raise ValueError("job not found")
        if str((job.get("payload") or {}).get("kind") or "") != "agentTurn":
            raise ValueError("only agentTurn jobs can be moved between agents")
        code, out = run(["openclaw", "cron", "edit", job_id, "--agent", agent], timeout_s=60)
        if code != 0:
            raise RuntimeError(out or "openclaw cron edit failed")
        json_response(self, 200, {"ok": True, "output": out, "agent": agent})

    def handle_save_job(self, payload: dict) -> None:
        editing = bool(str(payload.get("id") or "").strip())
        tab_target = str(payload.get("tab_target") or "").strip()
        cmd = build_save_cmd(payload)
        code, out = run(cmd, timeout_s=90)
        if code != 0:
            raise RuntimeError(out or "openclaw cron save failed")
        if not editing and tab_target:
            parsed = parse_json_loose(out)
            new_job_id = str(parsed.get("id") or "") if isinstance(parsed, dict) else ""
            if new_job_id:
                bindings = load_tab_bindings()
                bindings[new_job_id] = tab_target
                save_tab_bindings(bindings)
        json_response(self, 200, {"ok": True, "output": "$ " + shlex.join(cmd) + "\n" + out})

    def handle_watchdog(self) -> None:
        lines: list[str] = []
        gateway = gateway_health_status()
        lines.append("gateway-health:")
        lines.append(json.dumps(gateway, ensure_ascii=False))
        if not gateway.get("ok"):
            restart_code, restart_out = run(["openclaw", "gateway", "restart"], timeout_s=60)
            lines.append("gateway-restart:")
            lines.append(restart_out)
            gateway = gateway_health_status()
            lines.append("gateway-health-after-restart:")
            lines.append(json.dumps(gateway, ensure_ascii=False))
        x_status = x_ready_status()
        x_out = json.dumps(x_status, ensure_ascii=False)
        lines.append("x-ready:")
        lines.append(x_out)

        jobs = load_jobs()
        tabs = list_attached_tabs()
        bindings = load_tab_bindings()
        issues = binding_issues(jobs, tabs, bindings)
        lines.append("binding-health:")
        lines.append(json.dumps({"ok": len(issues) == 0, "issues": issues}, ensure_ascii=False))

        health = cron_health_status()
        health_out = json.dumps(health, ensure_ascii=False)
        lines.append("cron-health:")
        lines.append(health_out)

        x_ready = x_status
        failing = health.get("failing_jobs") or []
        if not x_ready.get("ok"):
            alert = record_watchdog_alert(str(x_ready.get("reason") or "x_not_ready"), x_ready)
            lines.append("watchdog-action:")
            lines.append(json.dumps({"skipped": True, "reason": "x_not_ready", "alert": alert}, ensure_ascii=False))
            json_response(self, 200, {"ok": True, "output": "\n".join(lines)})
            return
        if issues:
            alert = record_watchdog_alert("binding_issue", {"issues": issues})
            lines.append("watchdog-action:")
            lines.append(json.dumps({"skipped": True, "reason": "binding_issue", "alert": alert}, ensure_ascii=False))
            json_response(self, 200, {"ok": True, "output": "\n".join(lines)})
            return

        reruns = []
        for job in failing[:3]:
            job_id = str(job.get("id") or "").strip()
            if not job_id:
                continue
            run_code, run_out = run(["openclaw", "cron", "run", job_id, "--timeout", "30000"], timeout_s=90)
            reruns.append(
                {
                    "id": job_id,
                    "ok": run_code == 0,
                    "output": run_out,
                }
            )
        lines.append("watchdog-action:")
        lines.append(json.dumps({"reruns": reruns}, ensure_ascii=False))
        json_response(self, 200, {"ok": True, "output": "\n".join(lines)})

    def log_message(self, fmt: str, *args) -> None:
        return


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"Cron Station running at http://{HOST}:{PORT}")
    server.serve_forever()


if __name__ == "__main__":
    main()
