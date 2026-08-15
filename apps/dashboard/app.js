/**
 * StudioAI Production OS — Phase-driven SPA dashboard.
 * 15 navigation sections; Command Center default; detail views on demand.
 */

const API_BASE = (
    window.location.protocol === 'file:' ||
    window.location.origin === 'null' ||
    (window.location.hostname !== '127.0.0.1' && window.location.hostname !== 'localhost' && window.location.port !== '8000')
) ? 'http://127.0.0.1:8000' : '';

const API = {
    mode: '/api/v3/production-os/mode',
    nav: '/api/v3/production-os/navigation',
    commandCenter: '/api/v3/production-os/command-center',
    roadmap: '/api/v3/production-os/roadmap',
    flow: '/api/v3/production-os/flow',
    workflow: '/api/v3/production-os/workflow',
    currentPhase: '/api/v3/production-os/current-phase',
    nextAction: '/api/v3/production-os/next-action',
    nextActionExecute: '/api/v3/production-os/next-action/execute',
    nextActionExecuteLegacy: '/api/v3/pipeline/next-action/execute',
    reports: '/api/v3/production-os/reports',
    assets: '/api/v3/production-os/assets',
    qa: '/api/v3/production-os/qa',
    unreal: '/api/v3/production-os/unreal',
    unrealQueueStats: '/api/v2/unreal/queue-stats',
    unrealDedupe: '/api/v2/unreal/dedupe-queue',
    aiStudio: '/api/v3/production-os/ai-studio',
    pipeline: '/api/v3/production-os/pipeline',
    playerExperience: '/api/v3/production-os/player-experience',
    gameWorkspace: '/api/v3/production-os/game-workspace',
    worldWorkspace: '/api/v3/production-os/world-workspace',
    aiStudioWorkspace: '/api/v3/production-os/ai-studio-workspace',
    pipelineWorkspace: '/api/v3/production-os/pipeline-workspace',
    producerWorkspace: '/api/v3/production-os/producer-workspace',
    contentArchitecture: '/api/v3/production-os/content-architecture',
    verticalSlice: '/api/v2/production/vertical-slice',
    stageReport: '/api/v3/production-os/stage-report',
    activity: '/api/v3/production-os/activity',
    progress: '/api/v3/production-os/progress',
    colabaPlayable: '/api/v3/production-os/colaba-playable',
    phaseGate: '/api/v3/production-os/phase-gate',
    acceptanceTests: '/api/v3/production-os/acceptance-tests',
    overview: '/api/v3/production-os/overview',
    nlCreate: '/api/v3/production-os/nl-create',
    providers: '/api/v1/providers',
    features: '/api/v1/features',
    serverStatus: '/api/v3/server/status',
    serverStart: '/api/v3/server/start',
    serverStop: '/api/v3/server/stop',
    serverRestart: '/api/v3/server/restart',
    autonomousStatus: '/api/v3/autonomous/status',
    autonomousRun: '/api/v3/autonomous/run',
};

const VIEW_TITLES = {
    'command-center': 'Command Center',
    'producer': 'StudioAI Producer',
    'roadmap': 'Production Roadmap',
    'current-phase': 'Current Phase',
    'game': 'Game',
    'world': 'World',
    'features': 'Features',
    'assets': 'Asset Studio',
    'ai-studio': 'AI Studio',
    'autonomous-coding': '⚡ SuperCode & OpenCode Autonomous Engines',
    'pipeline': 'Production Pipeline',
    'unreal': 'Unreal Engine',
    'qa': 'QA & Validation',
    'reports': 'Production Reports',
    'documentation': 'Documentation',
    'settings': 'Settings',
};

/** Legacy / diagram ids → canonical dashboard view ids */
const NAV_ALIASES = {
    'production-roadmap': 'roadmap',
    'asset-studio': 'assets',
    'ai_studio': 'ai-studio',
    'command_center': 'command-center',
    'current_phase': 'current-phase',
    'autonomous': 'autonomous-coding',
    'autonomous_coding': 'autonomous-coding',
    'supercode': 'autonomous-coding',
    'opencode': 'autonomous-coding',
};


let currentView = 'command-center';
let refreshToken = 0;
let navDataCache = null;

/** Client-side GET cache — avoids repeat heavy API calls when switching views */
const responseCache = new Map();
const STATIC_GET_URLS = new Set([
    API.nav,
    API.contentArchitecture,
    API.gameWorkspace,
    API.worldWorkspace,
    API.aiStudioWorkspace,
    API.pipelineWorkspace,
]);
const CLIENT_CACHE_TTL_MS = { static: 5 * 60 * 1000, live: 30 * 1000 };

function resolveViewId(viewId) {
    if (!viewId) return null;
    const id = String(viewId).trim();
    if (VIEW_TITLES[id]) return id;
    return NAV_ALIASES[id] || null;
}

function syncNavActive(viewId) {
    document.querySelectorAll('.os-nav-item').forEach(el => {
        el.classList.toggle('active', el.dataset.view === viewId);
    });
}

function navAttr(viewId) {
    const resolved = resolveViewId(viewId);
    return resolved ? `data-nav="${resolved}"` : '';
}

document.addEventListener('DOMContentLoaded', async () => {
    initGlobalNavigation();
    await initNavigation();
    await refreshStudioMode();
    await refreshServerStatus();
    initServerControls();
    const hashView = resolveViewId(location.hash.replace(/^#/, ''));
    navigate(hashView || 'command-center', { updateHash: !hashView });
    document.getElementById('btn-refresh')?.addEventListener('click', e => {
        e.preventDefault();
        refreshView();
    });
    document.getElementById('btn-next-action')?.addEventListener('click', executeNextAction);
});

function initServerControls() {
    document.getElementById('btn-server-start')?.addEventListener('click', () => serverAction('start'));
    document.getElementById('btn-server-stop')?.addEventListener('click', () => serverAction('stop'));
    document.getElementById('btn-server-restart')?.addEventListener('click', () => serverAction('restart'));
}

async function refreshServerStatus() {
    const label = document.getElementById('server-status-label');
    const btnStart = document.getElementById('btn-server-start');
    const btnStop = document.getElementById('btn-server-stop');
    const btnRestart = document.getElementById('btn-server-restart');
    try {
        const data = await fetchJSON(API.serverStatus);
        const running = data.running || data.port_open;
        if (label) {
            label.textContent = running
                ? `Server online :${data.port || 8000}`
                : 'Server offline';
            label.classList.toggle('online', running);
            label.classList.toggle('offline', !running);
        }
        if (btnStart) btnStart.disabled = running;
        if (btnStop) btnStop.disabled = !running;
        if (btnRestart) btnRestart.disabled = !running;
    } catch {
        if (label) {
            label.textContent = 'Server offline';
            label.classList.add('offline');
        }
        if (btnStart) btnStart.disabled = false;
        if (btnStop) btnStop.disabled = true;
        if (btnRestart) btnRestart.disabled = true;
    }
}

async function serverAction(action) {
    const urls = {
        start: API.serverStart,
        stop: API.serverStop,
        restart: API.serverRestart,
    };
    const url = urls[action];
    if (!url) return;

    const btn = document.getElementById(`btn-server-${action}`);
    const original = btn?.textContent || action;
    if (btn) {
        btn.disabled = true;
        btn.textContent = action === 'stop' ? 'Stopping…' : action === 'restart' ? 'Restarting…' : 'Starting…';
    }

    try {
        const result = await fetchJSON(url, { method: 'POST' });
        const msg = result.message || `Server ${action} requested`;

        if (action === 'stop') {
            alert(`${msg}\n\nDashboard will go offline. Click Start (or run uvicorn) to bring it back.`);
            return;
        }

        if (action === 'restart') {
            alert(`${msg}\n\nPage will reload when the server is back.`);
            waitForServerReload();
            return;
        }

        alert(msg);
        await refreshServerStatus();
    } catch (e) {
        if (action === 'start') {
            alert(`Server is offline or unreachable at ${API_BASE || 'http://127.0.0.1:8000'}.\n\nTo start the server, run in PowerShell/terminal:\npython -m uvicorn packages.infrastructure.web.server:app --host 127.0.0.1 --port 8000\n\nOnce running, click Refresh in dashboard.`);
        } else {
            alert(`Server ${action} failed: ${e.message}`);
        }
    } finally {
        if (btn) {
            btn.textContent = original;
            await refreshServerStatus();
        }
    }
}

function waitForServerReload(maxWaitMs = 30000) {
    const start = Date.now();
    const statusUrl = (API_BASE || '') + API.serverStatus;
    const poll = async () => {
        try {
            const r = await fetch(statusUrl, { cache: 'no-store' });
            if (r.ok) {
                location.reload();
                return;
            }
        } catch {
            /* server still down */
        }
        if (Date.now() - start < maxWaitMs) {
            setTimeout(poll, 1500);
        }
    };
    setTimeout(poll, 2000);
}

function initGlobalNavigation() {
    document.addEventListener('click', e => {
        const navEl = e.target.closest('[data-nav]');
        if (navEl?.dataset.nav) {
            e.preventDefault();
            navigate(navEl.dataset.nav);
            return;
        }
        const sidebarEl = e.target.closest('.os-nav-item[data-view]');
        if (sidebarEl?.dataset.view) {
            e.preventDefault();
            navigate(sidebarEl.dataset.view);
        }
    });

    window.addEventListener('popstate', () => {
        const view = resolveViewId(location.hash.replace(/^#/, '')) || 'command-center';
        navigate(view, { updateHash: false });
    });
}

async function initNavigation() {
    const nav = document.getElementById('os-nav');
    let items = Object.entries(VIEW_TITLES).map(([id, label]) => ({ id, label }));
    try {
        if (!navDataCache) {
            navDataCache = await fetchJSON(API.nav);
        }
        items = navDataCache.main_nav || items;
    } catch { /* use defaults */ }

    nav.innerHTML = items.map(item => `
        <a href="#${item.id}" class="os-nav-item ${item.id === currentView ? 'active' : ''}"
           data-view="${item.id}">${item.icon || ''} ${item.label}</a>
    `).join('');
}

function navigate(viewId, options = {}) {
    const { updateHash = true } = options;
    const resolved = resolveViewId(viewId);
    if (!resolved) {
        console.warn('Unknown navigation target:', viewId);
        return;
    }
    currentView = resolved;
    syncNavActive(resolved);
    document.getElementById('page-title').textContent = VIEW_TITLES[resolved] || resolved;
    if (updateHash) {
        const hash = `#${resolved}`;
        if (location.hash !== hash) {
            history.pushState({ view: resolved }, '', hash);
        }
    }
    invokeView(resolved);
}

async function refreshView() {
    const btn = document.getElementById('btn-refresh');
    const container = document.getElementById('view-container');
    const label = btn?.textContent || '↻ Refresh';
    refreshToken = Date.now();
    clearClientCache();
    if (btn) {
        btn.disabled = true;
        btn.textContent = '↻ Refreshing…';
    }
    if (container) {
        container.innerHTML = '<p class="text-muted">Refreshing…</p>';
    }
    try {
        await invokeView(currentView);
    } catch (e) {
        if (container) {
            container.innerHTML = `<p class="text-error">Refresh failed: ${e.message}</p>`;
        }
    } finally {
        if (btn) {
            btn.disabled = false;
            btn.textContent = label;
        }
    }
}

async function invokeView(viewId) {
    const renderers = {
        'command-center': renderCommandCenter,
        'producer': renderProducer,
        'roadmap': renderRoadmap,
        'current-phase': renderCurrentPhase,
        'game': renderGame,
        'world': renderWorld,
        'features': renderFeatures,
        'assets': renderAssetStudio,
        'ai-studio': renderAIStudio,
        'autonomous-coding': renderAutonomousCoding,
        'pipeline': renderPipeline,
        'unreal': renderUnreal,

        'qa': renderQA,
        'reports': renderReports,
        'documentation': renderDocumentation,
        'settings': renderSettings,
    };
    const fn = renderers[viewId] || renderPlaceholder;
    await fn(viewId);
}

async function fetchJSON(url, opts = {}) {
    if (!url) throw new Error('API URL is undefined — check apps/dashboard/app.js API config');
    const method = (opts.method || 'GET').toUpperCase();
    let finalUrl = (url.startsWith('http://') || url.startsWith('https://') || !API_BASE)
        ? url
        : (API_BASE + (url.startsWith('/') ? '' : '/') + url);
    const fetchOpts = { ...opts };
    delete fetchOpts.bustCache;
    delete fetchOpts.skipCache;

    const bust = method === 'GET' && refreshToken > 0;
    if (bust) {
        finalUrl += (finalUrl.includes('?') ? '&' : '?') + '_r=' + refreshToken;
        fetchOpts.cache = 'no-store';
    }

    const baseUrl = url.split('?')[0];
    const cacheKey = `${method}:${finalUrl}`;
    if (method === 'GET' && !bust && !opts.skipCache) {
        const cached = responseCache.get(cacheKey);
        const ttl = STATIC_GET_URLS.has(baseUrl) ? CLIENT_CACHE_TTL_MS.static : CLIENT_CACHE_TTL_MS.live;
        if (cached && Date.now() - cached.ts < ttl) {
            return cached.data;
        }
    }

    const res = await fetch(finalUrl, fetchOpts);
    if (!res.ok) throw new Error(`${url} → ${res.status}`);
    const data = await res.json();

    if (method === 'GET' && !bust) {
        responseCache.set(cacheKey, { ts: Date.now(), data });
        if (baseUrl === API.nav) navDataCache = data;
    }
    return data;
}

function clearClientCache() {
    responseCache.clear();
    navDataCache = null;
}

async function refreshStudioMode() {
    const label = document.getElementById('studio-mode-label');
    const dot = document.getElementById('mode-dot');
    try {
        const data = await fetchJSON(API.mode);
        const mode = (data.mode || 'production').toUpperCase();
        const editor = data.unreal_editor?.editor || {};
        const ue = editor.connected;
        if (label) {
            if (ue) {
                label.textContent = `${mode} · UE CONNECTED`;
            } else if (editor.last_heartbeat_age_sec != null) {
                const age = Math.round(editor.last_heartbeat_age_sec);
                label.textContent = `${mode} · UE DISCONNECTED (${age}s stale)`;
            } else {
                label.textContent = `${mode} · UE DISCONNECTED`;
            }
        }
        if (dot) {
            dot.classList.toggle('online', ue);
            dot.classList.toggle('offline', !ue);
        }
    } catch {
        if (label) label.textContent = 'Mode unknown';
    }
}

/** Render canonical production flow diagram (compact or full). */
function renderProductionFlowDiagram(flow, compact = false) {
    const nodeMap = Object.fromEntries((flow.nodes || []).map(n => [n.id, n]));
    const activeId = flow.active_node_id || 'vertical-slice';

    function node(id, extra = '') {
        const n = nodeMap[id];
        if (!n) return '';
        const cls = [
            'flow-node',
            n.node_type.toLowerCase(),
            n.id === activeId ? 'flow-active' : '',
            n.is_complete ? 'flow-complete' : '',
            extra,
        ].filter(Boolean).join(' ');
        const target = n.nav_target ? `data-nav="${n.nav_target}"` : '';
        return `<div class="${cls}" ${target} title="${n.phase_code || ''}">${n.label}</div>`;
    }

    function arrow() { return '<div class="flow-arrow">▼</div>'; }
    function merge() { return '<div class="flow-merge">▼</div>'; }

    if (compact) {
        return `<div class="flow-diagram compact">
            ${node('studioai')}
            ${arrow()}
            ${node('command-center')}
            ${arrow()}
            ${node('production-roadmap')}
            ${arrow()}
            ${node('current-phase')}
            ${arrow()}
            <div class="flow-fork compact-fork">
                ${node('design')}${node('tech')}${node('art')}
            </div>
            ${merge()}
            ${node('prototype')}
            ${arrow()}
            ${node('vertical-slice', 'flow-milestone')}
            ${arrow()}
            <span class="flow-ellipsis">… → Live Service</span>
        </div>`;
    }

    return `<div class="flow-diagram">
        ${node('studioai')}
        ${arrow()}
        ${node('command-center')}
        ${arrow()}
        ${node('production-roadmap')}
        ${arrow()}
        ${node('current-phase')}
        ${arrow()}
        <div class="flow-fork">
            <div class="flow-fork-col">${node('design')}</div>
            <div class="flow-fork-col">${node('tech')}</div>
            <div class="flow-fork-col">${node('art')}</div>
        </div>
        <div class="flow-fork-merge"><span></span><span></span><span></span></div>
        ${merge()}
        ${node('prototype')}
        ${arrow()}
        ${node('vertical-slice', 'flow-milestone')}
        ${arrow()}
        ${node('full-production')}
        ${arrow()}
        ${node('integration')}
        ${arrow()}
        ${node('alpha')}
        ${arrow()}
        ${node('beta')}
        ${arrow()}
        ${node('release-candidate')}
        ${arrow()}
        ${node('launch')}
        ${arrow()}
        ${node('live-service')}
    </div>`;
}

function bindFlowNavigation(container) {
    container.querySelectorAll('[data-nav]').forEach(el => {
        if (el.dataset.nav && resolveViewId(el.dataset.nav)) {
            el.classList.add('is-nav-link');
        }
    });
}

/** Per-feature pipeline: PLAN → … → APPROVE */
function renderFeatureWorkflowDiagram(pipeline, compact = false) {
    const stages = pipeline?.stages || [];
    if (!stages.length) return '';

    if (compact) {
        return `<div class="feature-workflow compact">
            ${stages.map((s, i) => `
                ${i > 0 ? '<span class="feature-arrow">↓</span>' : ''}
                <div class="feature-stage" data-nav="${s.nav_target || ''}" title="${s.description || ''}">${s.label}</div>
            `).join('')}
        </div>`;
    }

    return `<div class="feature-workflow">
        <p class="text-muted workflow-subtitle">${pipeline.principle || ''}</p>
        <div class="feature-workflow-chain">
            ${stages.map((s, i) => `
                ${i > 0 ? '<span class="feature-arrow">↓</span>' : ''}
                <div class="feature-stage" data-nav="${s.nav_target || ''}" title="${s.description || ''}">
                    <div class="feature-stage-label">${s.label}</div>
                    <div class="feature-stage-desc">${s.description || ''}</div>
                </div>
            `).join('')}
        </div>
    </div>`;
}

function renderCompleteWorkflowSection(workflow, options = {}) {
    const { compact = false, showFeatures = false } = options;
    const hierarchy = workflow?.production_hierarchy || workflow;
    const pipeline = workflow?.feature_pipeline || {};

    const featureTable = showFeatures && pipeline.active_features?.length ? `
        <div class="cc-section">
            <h3>Colaba Features — Current Pipeline Stage</h3>
            <p class="text-muted">${pipeline.verified_features || 0} / ${pipeline.total_features || 0} approved</p>
            <table class="data-table compact">
                <tr><th>Feature</th><th>Stage</th><th>Progress</th></tr>
                ${pipeline.active_features.map(f => `
                    <tr>
                        <td>${f.feature}</td>
                        <td class="ok-text">${f.current_stage}</td>
                        <td>${f.progress_pct}%${f.production_ready ? ' ✓' : ''}</td>
                    </tr>
                `).join('')}
            </table>
        </div>` : '';

    return `
        <div class="workflow-section">
            <h3>Production Hierarchy</h3>
            <p class="text-muted">Active node: <strong>${workflow?.active_node_id || hierarchy?.active_node_id || '—'}</strong></p>
            ${renderProductionFlowDiagram(hierarchy, compact)}
        </div>
        <div class="workflow-section">
            <h3>Feature Pipeline</h3>
            <p class="text-muted">Every feature then uses:</p>
            ${renderFeatureWorkflowDiagram(pipeline, compact)}
        </div>
        ${featureTable}
    `;
}

// ── Command Center (condensed — no large tables) ────────────────────────────

async function renderCommandCenter() {
    const el = document.getElementById('view-container');
    el.innerHTML = '<p class="text-muted">Loading command center...</p>';
    try {
        const [cc, workflow, overview] = await Promise.all([
            fetchJSON(API.commandCenter),
            fetchJSON(API.workflow).catch(() => null),
            fetchJSON(API.overview).catch(() => null),
        ]);
        const flow = workflow?.production_hierarchy || null;

        const phaseStrip = overview?.phase_strip?.length ? `
            <div class="cc-section phase-strip">
                ${overview.phase_strip.map(p => `
                    <div class="phase-chip ${p.active ? 'active' : ''} ${p.status === 'APPROVED' ? 'done' : ''}"
                         ${navAttr(p.active ? 'current-phase' : 'roadmap')} title="Open ${p.active ? 'Current Phase' : 'Roadmap'}">
                        <span class="phase-chip-label">${p.label}</span>
                        <span class="phase-chip-pct">${p.verified_pct}%</span>
                    </div>
                `).join('<span class="phase-connector">→</span>')}
            </div>` : '';

        const adapters = overview?.adapters?.length ? `
            <div class="cc-section">
                <h3>Production Adapters</h3>
                <div class="adapter-grid">
                    ${overview.adapters.map(a => `
                        <div class="adapter-card ${a.online ? 'online' : 'offline'}">
                            <span class="adapter-dot"></span>
                            <strong>${a.name}</strong>
                            <span class="text-muted">${a.detail}</span>
                        </div>
                    `).join('')}
                </div>
            </div>` : '';

        const featureFactory = overview?.feature_factory?.length ? `
            <div class="cc-section">
                <h3>Verified Feature Factory</h3>
                <table class="data-table compact">
                    <tr><th>Feature</th><th>Code</th><th>Tests</th><th>Unreal Ground Truth</th><th>Verified</th></tr>
                    ${overview.feature_factory.map(f => `
                        <tr>
                            <td>${f.name}</td>
                            <td>${f.code_pct}%</td>
                            <td class="${f.tests === 'Passing' ? 'ok-text' : f.tests === 'Missing' ? 'warn-text' : ''}">${f.tests}</td>
                            <td class="${f.unreal_ground_truth === 'Verified' ? 'ok-text' : f.unreal_ground_truth === 'Missing' ? 'warn-text' : ''}">${f.unreal_ground_truth}</td>
                            <td>${f.verified}/${f.required}</td>
                        </tr>
                    `).join('')}
                </table>
            </div>` : '';

        const assetSummary = overview?.asset_summary || {};
        const assetQueue = overview?.asset_queue?.length ? `
            <div class="cc-section">
                <h3>Asset Production Queue</h3>
                <div class="summary-pills">
                    <span class="pill">Total: ${assetSummary.total || 0}</span>
                    <span class="pill ok">Synced: ${assetSummary.synced || 0}</span>
                    <span class="pill warn">Pending: ${assetSummary.pending || 0}</span>
                </div>
                <table class="data-table compact scroll-table">
                    <tr><th>Asset</th><th>Type</th><th>Provider</th><th>State</th><th>Unreal Path</th></tr>
                    ${overview.asset_queue.slice(0, 12).map(a => `
                        <tr>
                            <td>${a.asset_name}</td>
                            <td>${a.type}</td>
                            <td>${a.provider}</td>
                            <td>${a.state}</td>
                            <td class="mono">${a.unreal_path || '—'}</td>
                        </tr>
                    `).join('')}
                </table>
                ${overview.asset_queue.length > 12 ? `<p class="text-muted is-nav-link" ${navAttr('assets')}>+ ${overview.asset_queue.length - 12} more in Asset Studio →</p>` : ''}
            </div>` : '';

        const bridgeLog = overview?.bridge_log?.length ? `
            <div class="cc-section">
                <h3>Unreal Automation Bridge</h3>
                <div class="bridge-log">${overview.bridge_log.map(l =>
                    `<div class="log-line log-${l.level}">${l.message}</div>`
                ).join('')}</div>
            </div>` : '';

        const upcoming = overview?.upcoming_tasks?.length ? `
            <div class="cc-section">
                <h3>Upcoming Implementation Tasks</h3>
                <ul class="task-list">${overview.upcoming_tasks.map(t =>
                    `<li><strong>Task ${t.id}:</strong> ${t.title}<br><span class="text-muted">${t.detail} · ${t.phase}</span></li>`
                ).join('')}</ul>
            </div>` : '';

        el.innerHTML = `
            ${workflow ? `<div class="cc-section">${renderCompleteWorkflowSection(workflow, { compact: true })}</div>` : (
                flow ? `<div class="cc-section"><h3>Production Flow</h3>${renderProductionFlowDiagram(flow, true)}</div>` : ''
            )}
            ${phaseStrip}

            <div class="cc-header">
                <h2 class="cc-project">${cc.project_name || 'Mumbai Undercover'}</h2>
                <span class="cc-gate cc-badge ${cc.gate_status?.includes('BLOCK') ? 'warn' : 'ok'}">${cc.gate_status || '—'}</span>
            </div>

            <div class="cc-grid">
                <div class="cc-card highlight">
                    <div class="cc-label">VERIFIED Progress</div>
                    <div class="cc-value">${cc.overall_verified_progress_pct}%</div>
                    <div class="progress-bar verified"><div class="progress-fill" style="width:${cc.overall_verified_progress_pct}%"></div></div>
                    <div class="text-muted">Planned: ${cc.overall_planned_progress_pct ?? '—'}% (does not count)</div>
                </div>
                <div class="cc-card" ${navAttr('current-phase')}>
                    <div class="cc-label">Current Phase</div>
                    <div class="cc-value-sm">${cc.current_phase?.name || '—'}</div>
                    <div class="text-muted">${cc.current_phase?.phase_code || ''}</div>
                </div>
                <div class="cc-card" ${navAttr('roadmap')}>
                    <div class="cc-label">Current Milestone</div>
                    <div class="cc-value-sm">${cc.current_milestone}</div>
                </div>
                <div class="cc-card">
                    <div class="cc-label">Current Task</div>
                    <div class="cc-value-sm">${cc.current_task || '—'}</div>
                </div>
                <div class="cc-card">
                    <div class="cc-label">Build Status</div>
                    <div class="cc-badge ${cc.build_status === 'OK' ? 'ok' : 'warn'}">${cc.build_status}</div>
                </div>
                <div class="cc-card">
                    <div class="cc-label">QA Status</div>
                    <div class="cc-badge warn">${cc.qa_status}</div>
                </div>
                <div class="cc-card" ${navAttr('unreal')}>
                    <div class="cc-label">Unreal Engine</div>
                    <div class="cc-value-sm">${cc.unreal_status?.connection || 'Unknown'}</div>
                    <div class="text-muted">${cc.unreal_status?.content_assets || 0} content assets · ${cc.unreal_status?.maps || 0} maps</div>
                </div>
            </div>

            ${adapters}
            ${featureFactory}

            <div class="cc-section">
                <h3>Next Recommended Action</h3>
                <div class="next-action-card">
                    <div class="next-action-title">${cc.next_action?.title || '—'}</div>
                    <pre class="next-action-reason">${cc.next_action?.reason || ''}</pre>
                    <span class="text-muted">${cc.next_action?.estimated_minutes || 0} min · ${cc.next_action?.category || ''}</span>
                </div>
            </div>

            ${cc.blockers?.length ? `
            <div class="cc-section">
                <h3>Blockers</h3>
                <ul class="blocker-list">${cc.blockers.map(b => `<li>${b}</li>`).join('')}</ul>
            </div>` : ''}

            ${cc.risks?.length ? `
            <div class="cc-section">
                <h3>Risks</h3>
                <ul class="blocker-list risk-list">${cc.risks.map(r => `<li>${r}</li>`).join('')}</ul>
            </div>` : ''}

            ${assetQueue}
            ${bridgeLog}

            <div class="cc-section">
                <h3>Recent Activity</h3>
                <ul class="activity-list">${(cc.recent_activity || []).map(a =>
                    `<li><span class="activity-time">${a.timestamp}</span> <span class="activity-type">${a.type || ''}</span> ${a.event}</li>`
                ).join('')}</ul>
            </div>

            ${upcoming}
        `;
        if (flow || workflow) bindFlowNavigation(el);
    } catch (e) {
        el.innerHTML = `<p class="text-error">Command Center offline: ${e.message}</p>`;
    }
}

// ── StudioAI Producer ───────────────────────────────────────────────────────

function producerStatusClass(status) {
    const s = (status || '').toUpperCase();
    if (['OK', 'CLEAR', 'CUSTOM', 'APPROVED', 'SCANNED', 'TRACKED', 'TEMPLATE'].includes(s)) return 'ok';
    if (['BLOCKED', 'INCOMPLETE', 'QUEUED', 'IN_PROGRESS', 'PARTIAL', 'ACTIVE'].includes(s)) return 'warn';
    return '';
}

async function renderProducer() {
    const el = document.getElementById('view-container');
    el.innerHTML = '<p class="text-muted">Loading producer workspace...</p>';
    try {
        const [data, workflow] = await Promise.all([
            fetchJSON(API.producerWorkspace),
            fetchJSON(API.workflow).catch(() => null),
        ]);
        const modules = data.modules || [];
        const blocked = data.blocked_dependencies || [];
        const workflowSection = workflow ? `
            <div class="cc-section">
                <h3>Complete Workflow</h3>
                ${renderCompleteWorkflowSection(workflow, { compact: true })}
            </div>` : '';

        el.innerHTML = `
            <div class="game-workspace-header">
                <h2>🎬 STUDIOAI PRODUCER</h2>
                <p class="text-muted">${data.principle || ''}</p>
                <p class="text-muted">Agent: <strong>${data.agent || 'Producer Agent'}</strong> · Verified: ${data.verified_progress_pct || 0}% · Gate: ${data.gate_status || '—'}</p>
            </div>

            <div class="producer-chain">
                ${modules.map((mod, i) => `
                    ${i > 0 ? '<span class="producer-plus">+</span>' : ''}
                    <div class="producer-module ${producerStatusClass(mod.status)}" data-nav="${mod.nav_target || ''}" title="${mod.description || ''}">
                        <div class="producer-module-label">${mod.label}</div>
                        <div class="producer-module-metric">${mod.metric || '—'}</div>
                        <div class="producer-module-status">${mod.status || '—'}</div>
                        <div class="producer-module-detail">${mod.detail || ''}</div>
                    </div>
                `).join('')}
            </div>

            ${workflowSection}

            <div class="cc-section">
                <h3>Next Recommended Action</h3>
                <div class="next-action-card">
                    <div class="next-action-title">${data.next_action?.title || '—'}</div>
                    <pre class="next-action-reason">${data.next_action?.reason || ''}</pre>
                    <span class="text-muted">${data.next_action?.estimated_minutes || 0} min · ${data.next_action?.category || ''}</span>
                </div>
            </div>

            ${blocked.length ? `
            <div class="cc-section">
                <h3>Blocked Dependencies</h3>
                <table class="data-table compact">
                    <tr><th>Feature</th><th>Blocked By</th></tr>
                    ${blocked.map(b => `<tr><td>${b.feature}</td><td class="warn-text">${b.blocked_by}</td></tr>`).join('')}
                </table>
            </div>` : ''}

            <div class="cc-section">
                <h3>Producer Modules</h3>
                <div class="producer-detail-grid">
                    ${modules.map(mod => `
                        <div class="producer-detail-card ${producerStatusClass(mod.status)}" data-nav="${mod.nav_target || ''}">
                            <div class="producer-detail-header">
                                <strong>${mod.label}</strong>
                                <span class="cc-badge ${producerStatusClass(mod.status)}">${mod.status || '—'}</span>
                            </div>
                            <p class="text-muted">${mod.description || ''}</p>
                            <div class="producer-detail-metric">${mod.metric || '—'}</div>
                            <div class="text-muted">${mod.detail || ''}</div>
                        </div>
                    `).join('')}
                </div>
            </div>
        `;

        bindFlowNavigation(el);
    } catch (e) { el.innerHTML = `<p class="text-error">${e.message}</p>`; }
}

// ── Production Roadmap ──────────────────────────────────────────────────────

async function renderRoadmap() {
    const el = document.getElementById('view-container');
    el.innerHTML = '<p class="text-muted">Loading roadmap...</p>';
    try {
        const [data, workflow] = await Promise.all([
            fetchJSON(API.roadmap),
            fetchJSON(API.workflow),
        ]);
        const flow = workflow.production_hierarchy;
        el.innerHTML = `
            <div class="cc-section">
                <h2>Complete StudioAI Workflow</h2>
                ${renderCompleteWorkflowSection(workflow, { showFeatures: true })}
            </div>
            <div class="roadmap-list">
                ${(data.phases || []).map(p => `
                    <div class="roadmap-phase ${p.approval_status === 'ACTIVE' ? 'active' : ''}">
                        <div class="roadmap-phase-header">
                            <span class="roadmap-name">${p.name}</span>
                            <span class="badge badge-${p.approval_status?.toLowerCase()}">${p.approval_status}</span>
                        </div>
                        <div class="roadmap-bars">
                            <div class="bar-row"><span>Planned</span><div class="progress-bar"><div class="progress-fill planned" style="width:${p.completion_pct}%"></div></div><span>${p.completion_pct}%</span></div>
                            <div class="bar-row"><span>Verified</span><div class="progress-bar"><div class="progress-fill" style="width:${p.verified_completion_pct}%"></div></div><span>${p.verified_completion_pct}%</span></div>
                        </div>
                        ${p.blockers?.length ? `<div class="text-error">Blockers: ${p.blockers.join(', ')}</div>` : ''}
                    </div>
                `).join('')}
            </div>
        `;
        bindFlowNavigation(el);
    } catch (e) {
        el.innerHTML = `<p class="text-error">${e.message}</p>`;
    }
}

// ── Current Phase ───────────────────────────────────────────────────────────

async function renderCurrentPhase() {
    const el = document.getElementById('view-container');
    try {
        const phase = await fetchJSON(API.currentPhase);
        el.innerHTML = `
            <div class="detail-panel">
                <h2>${phase.name}</h2>
                <p>${phase.purpose || ''}</p>
                <div class="detail-grid">
                    <div><strong>Milestone</strong><br>${phase.milestone || '—'}</div>
                    <div><strong>Status</strong><br>${phase.approval_status}</div>
                    <div><strong>Verified</strong><br>${phase.verified_completion_pct}%</div>
                    <div><strong>Est. Hours</strong><br>${phase.estimated_hours}h</div>
                </div>
                <h4>Deliverables</h4><ul>${(phase.deliverables||[]).map(d=>`<li>${d}</li>`).join('')}</ul>
                <h4>Exit Criteria</h4><ul>${(phase.exit_criteria||[]).map(d=>`<li>${d}</li>`).join('')}</ul>
                <h4>Features</h4><ul>${(phase.features||[]).map(d=>`<li>${d}</li>`).join('')||'<li class="text-muted">None specified</li>'}</ul>
                <h4>Tests</h4><ul>${(phase.tests||[]).map(d=>`<li>${d}</li>`).join('')||'<li class="text-muted">None specified</li>'}</ul>
            </div>
        `;
    } catch (e) { el.innerHTML = `<p class="text-error">${e.message}</p>`; }
}

// ── Asset Studio ────────────────────────────────────────────────────────────

async function renderAssetStudio() {
    const el = document.getElementById('view-container');
    try {
        const [data, overview, arch] = await Promise.all([
            fetchJSON(API.assets),
            fetchJSON(API.overview).catch(() => null),
            fetchJSON(API.contentArchitecture).catch(() => null),
        ]);
        const stages = arch?.pipeline_stages || data.studio_pipeline?.pipeline_stages || [];
        const summary = overview?.asset_summary || {};
        const layers = arch?.four_output_layers || [];
        const features = arch?.vertical_slice_features || [];
        const missing = arch?.missing_by_feature || [];
        const depGraph = arch?.pursuit_dependency_graph || [];
        const impl = arch?.implementation_status || [];

        el.innerHTML = `
            <div class="game-workspace-header">
                <h2>🎨 ASSET CREATION QUEUE</h2>
                <p class="text-muted warn-text">${arch?.note || data.studio_pipeline?.note || ''}</p>
            </div>

            <div class="cc-section arch-rules">
                <h3>Four Output Layers — Only VERIFIED Counts</h3>
                <div class="output-layers">${layers.map(l => `
                    <div class="output-layer ${l.id}">
                        <strong>${l.label}</strong>
                        <span class="text-muted">${l.description}</span>
                    </div>
                `).join('')}</div>
            </div>

            <div class="summary-pills">
                <span class="pill">Total: ${summary.total || 0}</span>
                <span class="pill ok">Synced: ${summary.synced || 0}</span>
                <span class="pill warn">Pending: ${summary.pending || 0}</span>
            </div>

            <div class="cc-section">
                <h3>3D → Unreal Pipeline</h3>
                <div class="pipeline-flow">${stages.map((s,i) =>
                    `<span class="pipe-stage">${s}</span>${i < stages.length-1 ? '<span class="pipe-arrow">→</span>' : ''}`
                ).join('')}</div>
            </div>

            <div class="cc-section">
                <h3>Asset Queue</h3>
                <table class="data-table scroll-table compact">
                    <tr><th>Asset</th><th>Type</th><th>Feature</th><th>Stage</th><th>Unreal Path</th></tr>
                    ${(overview?.asset_queue||[]).map(a=>`
                        <tr>
                            <td>${a.asset_name}</td>
                            <td>${a.type}</td>
                            <td>${a.feature}</td>
                            <td>${a.state}</td>
                            <td class="mono">${a.unreal_path||'—'}</td>
                        </tr>
                    `).join('') || '<tr><td colspan="5">No assets in queue</td></tr>'}
                </table>
            </div>

            ${missing.length ? `
            <div class="cc-section">
                <h3>Missing Assets by Feature</h3>
                <table class="data-table compact">
                    <tr><th>Feature</th><th>Missing</th><th>Progress</th></tr>
                    ${missing.map(m => `
                        <tr>
                            <td>${m.feature}</td>
                            <td class="warn-text">${m.missing} / ${m.required}</td>
                            <td>${m.progress_pct}%</td>
                        </tr>
                    `).join('')}
                </table>
            </div>` : ''}

            ${depGraph.length ? `
            <div class="cc-section">
                <h3>Police Pursuit — Dependency Graph</h3>
                <pre class="dep-graph">${depGraph.map(d => `${d.from} → ${d.to}`).join('\n')}</pre>
            </div>` : ''}

            <div class="cc-section">
                <h3>Colaba Vertical Slice</h3>
                <div class="slice-features">${(data.vertical_slice?.features||[]).map(f => `
                    <div class="slice-row">
                        <span>${f.feature}</span>
                        <div class="progress-bar"><div class="progress-fill" style="width:${f.progress_pct}%"></div></div>
                        <span>${f.verified}/${f.required}</span>
                    </div>
                `).join('')}</div>
            </div>

            <div class="cc-section generate-panel">
                <h3>Generate Missing Assets</h3>
                <p class="text-muted">Manifest first → generate source → import → create .uasset in Unreal Editor</p>
                <div class="panel-actions">
                    <select id="generate-feature" class="feature-select">
                        ${features.map(f => `<option value="${f}" ${f === 'Police Pursuit' ? 'selected' : ''}>${f}</option>`).join('')}
                    </select>
                    <button class="btn btn-accent" onclick="generateMissingAssets()">⚡ Generate Missing Assets</button>
                </div>
            </div>

            <div class="cc-section">
                <h3>Implementation Status</h3>
                <table class="data-table compact">
                    <tr><th>Component</th><th>Status</th><th>Detail</th></tr>
                    ${impl.map(i => `
                        <tr>
                            <td>${i.component}</td>
                            <td class="${i.status === 'IMPLEMENTED' ? 'ok-text' : 'warn-text'}">${i.status}</td>
                            <td class="text-muted">${i.detail}</td>
                        </tr>
                    `).join('')}
                </table>
            </div>
        `;
    } catch (e) { el.innerHTML = `<p class="text-error">${e.message}</p>`; }
}

async function generateMissingAssets() {
    const feature = document.getElementById('generate-feature')?.value || 'Police Pursuit';
    await fetchJSON('/api/v2/production/generate-missing', {
        method: 'POST', headers: {'Content-Type':'application/json'},
        body: JSON.stringify({feature_name: feature, category: 'gameplay'}),
    });
    navigate('assets');
}

// ── Other views ─────────────────────────────────────────────────────────────

function renderPxSteps(steps) {
    return steps.map(s => `
        <div class="px-step ${s.verified ? 'verified' : s.status === 'IN_PROGRESS' ? 'progress' : ''}">
            <span class="px-order">${String(s.order).padStart(2, '0')}</span>
            <div class="px-step-body">
                <strong>${s.step}</strong>
                <span class="px-status">${s.status} · ${s.progress_pct}%</span>
                ${s.missing?.length ? `<div class="text-muted px-missing">Missing: ${s.missing.slice(0,3).join(', ')}${s.missing.length > 3 ? '…' : ''}</div>` : ''}
                ${s.found_in_unreal?.length ? `<div class="ok-text px-found">Found: ${s.found_in_unreal.join(', ')}</div>` : ''}
            </div>
        </div>
    `).join('');
}

function renderStudioWorkspace(sections, options = {}) {
    const { providerMode = false } = options;
    if (!sections?.length) return '<p class="text-muted">No sections defined.</p>';
    return `<div class="game-workspace">${sections.map(section => `
        <div class="game-category ${section.nav_target ? 'is-nav-link' : ''}" ${navAttr(section.nav_target)}>
            <div class="game-category-header">${section.label}</div>
            <ul class="game-category-children">
                ${(section.children || []).map(child => {
                    if (providerMode && typeof child === 'object') {
                        const offline = child.supports_offline ? ' · offline' : '';
                        return `<li class="game-child-item provider-item">
                            <strong>${child.name}</strong>
                            <span class="text-muted">${(child.strengths || []).slice(0, 2).join(', ')}${offline}</span>
                        </li>`;
                    }
                    const label = typeof child === 'string' ? child : child.name;
                    return `<li class="game-child-item">${label}</li>`;
                }).join('')}
            </ul>
        </div>
    `).join('')}</div>`;
}

function renderGameWorkspace(categories) {
    return renderStudioWorkspace(categories);
}

async function renderGame() {
    const el = document.getElementById('view-container');
    try {
        const [nav, px] = await Promise.all([
            navDataCache ? Promise.resolve(navDataCache) : fetchJSON(API.nav),
            fetchJSON(API.playerExperience),
        ]);
        if (!navDataCache) navDataCache = nav;
        const workspace = nav.game_workspace || [];
        const storySteps = px.steps || [];
        const mpSteps = px.multiplayer_steps || [];
        const summary = px.summary || {};
        const mpSummary = summary.multiplayer || {};
        el.innerHTML = `
            <div class="game-workspace-header">
                <h2>🎮 GAME</h2>
                <p class="text-muted">Mumbai Undercover — game systems workspace</p>
            </div>

            <div class="cc-section">
                <h3>Game Workspace</h3>
                ${renderStudioWorkspace(workspace)}
            </div>

            <div class="cc-grid">
                <div class="cc-card highlight">
                    <div class="cc-label">Story Flow Verified</div>
                    <div class="cc-value">${summary.colaba_progress_pct || 0}%</div>
                    <div class="text-muted">${summary.colaba_verified || 0} / 15 steps</div>
                </div>
                <div class="cc-card highlight">
                    <div class="cc-label">Multiplayer Flow Verified</div>
                    <div class="cc-value">${mpSummary.progress_pct || 0}%</div>
                    <div class="text-muted">${mpSummary.verified || 0} / 9 steps</div>
                </div>
                <div class="cc-card">
                    <div class="cc-label">MP Playable</div>
                    <div class="cc-badge ${mpSummary.is_playable_flow ? 'ok' : 'warn'}">${mpSummary.is_playable_flow ? 'YES' : 'NO'}</div>
                </div>
                <div class="cc-card">
                    <div class="cc-label">Story Playable</div>
                    <div class="cc-badge ${summary.is_playable_flow ? 'ok' : 'warn'}">${summary.is_playable_flow ? 'YES' : 'NO'}</div>
                </div>
            </div>

            <div class="cc-section">
                <h3>Multiplayer Flow</h3>
                <p class="text-muted">Main Menu → Multiplayer → Matchmaking → Lobby → Ready → Loading → Gameplay → Results → Lobby</p>
                <div class="px-flow">${renderPxSteps(mpSteps)}</div>
            </div>

            <div class="cc-section">
                <h3>Story / Colaba Flow</h3>
                <p class="text-muted">${summary.rule || ''}</p>
                <div class="px-flow">${renderPxSteps(storySteps)}</div>
            </div>
        `;
    } catch (e) { el.innerHTML = `<p class="text-error">${e.message}</p>`; }
}

async function renderWorld() {
    const el = document.getElementById('view-container');
    try {
        const data = await fetchJSON(API.worldWorkspace);
        const sections = data.sections || [];
        el.innerHTML = `
            <div class="game-workspace-header">
                <h2>🌍 WORLD</h2>
                <p class="text-muted">Mumbai Metropolitan Region · Current district: <strong>${data.current_district || 'Colaba'}</strong></p>
            </div>
            <div class="world-workspace">
                ${sections.map(section => `
                    <div class="world-section">
                        <div class="world-section-header">${section.label}</div>
                        <ul class="world-nodes">
                            ${(section.nodes || []).map(node => {
                                const dot = node.status === 'current' ? '●' : node.status === 'planned' ? '○' : '·';
                                const cls = node.status === 'current' ? 'current' : node.status || 'default';
                                const linkCls = node.nav_target ? 'is-nav-link' : '';
                                return `<li class="world-node ${cls} ${linkCls}" ${navAttr(node.nav_target)}>
                                    <span class="world-dot">${dot}</span>
                                    <span class="world-label">${node.label}</span>
                                    ${node.status === 'current' ? '<span class="world-badge">Current</span>' : ''}
                                </li>`;
                            }).join('')}
                        </ul>
                    </div>
                `).join('')}
            </div>
            <p class="text-muted" style="margin-top:16px">District-by-district production. Only verified Unreal content counts toward district completion.</p>
        `;
    } catch (e) { el.innerHTML = `<p class="text-error">${e.message}</p>`; }
}

async function renderRegistrySection(section) {
    const el = document.getElementById('view-container');
    try {
        const nav = navDataCache || await fetchJSON(API.nav);
        if (!navDataCache) navDataCache = nav;
        const items = nav[section] || [];
        el.innerHTML = `<div class="tag-grid">${items.map(i => `<div class="tag-card">${i}</div>`).join('')}</div>`;
    } catch (e) { el.innerHTML = `<p class="text-error">${e.message}</p>`; }
}

async function renderFeatures() {
    const el = document.getElementById('view-container');
    try {
        const [data, overview] = await Promise.all([
            fetchJSON(API.features).catch(() => ({ features: [] })),
            fetchJSON(API.overview).catch(() => null),
        ]);
        const feats = data.features || [];
        const factory = overview?.feature_factory || [];
        el.innerHTML = `
            <h3>Verified Feature Factory</h3>
            ${factory.length ? `<table class="data-table"><tr><th>Feature</th><th>Code</th><th>Tests</th><th>Unreal</th><th>Progress</th></tr>
                ${factory.map(f => `<tr><td>${f.name}</td><td>${f.code_pct}%</td><td>${f.tests}</td><td>${f.unreal_ground_truth}</td><td>${f.progress_pct}%</td></tr>`).join('')}
            </table>` : '<p class="text-muted">No factory data.</p>'}
            <h3 style="margin-top:24px">Active Features</h3>
            ${feats.length
                ? `<table class="data-table"><tr><th>Name</th><th>Goal</th><th>Status</th></tr>
                   ${feats.map(f=>`<tr><td>${f.name}</td><td>${f.goal||''}</td><td>${f.status||''}</td></tr>`).join('')}</table>`
                : '<p class="text-muted">No active features in registry.</p>'}
            <div class="nl-creator" style="margin-top:24px">
                <h3>Natural Language Creator</h3>
                <textarea id="nl-request" rows="3" placeholder="Create a criminal boss NPC with health, patrol behavior, and hideout..."></textarea>
                <button class="btn btn-accent" onclick="submitNLCreate(false)">Analyze</button>
                <button class="btn btn-secondary" onclick="submitNLCreate(true)">Analyze + Generate</button>
                <pre id="nl-result" class="nl-result"></pre>
            </div>`;
    } catch { el.innerHTML = '<p class="text-muted">Features API offline.</p>'; }
}

async function submitNLCreate(generate) {
    const request = document.getElementById('nl-request')?.value;
    if (!request) return;
    const out = document.getElementById('nl-result');
    out.textContent = 'Processing...';
    try {
        const r = await fetchJSON(API.nlCreate, {
            method: 'POST', headers: {'Content-Type':'application/json'},
            body: JSON.stringify({ request, generate }),
        });
        out.textContent = r.report || JSON.stringify(r, null, 2);
    } catch (e) { out.textContent = e.message; }
}

async function renderAIStudio() {
    const el = document.getElementById('view-container');
    try {
        const data = await fetchJSON(API.aiStudioWorkspace);
        const sections = data.sections || [];
        el.innerHTML = `
            <div class="game-workspace-header">
                <h2>🤖 AI STUDIO</h2>
                <p class="text-muted">Provider routing, autonomous coding engines, production agents, and in-game AI systems</p>
            </div>

            <div class="cc-section" style="background: linear-gradient(135deg, rgba(56, 189, 248, 0.08), rgba(74, 222, 128, 0.08)); border: 1px solid var(--border); border-radius: 12px; padding: 18px; margin-bottom: 20px;">
                <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px;">
                    <div>
                        <div style="font-size: 1.1rem; font-weight: 700; color: var(--text); display: flex; align-items: center; gap: 8px;">
                            <span>⚡</span> Autonomous Coding Engines: SuperCode AI & OpenCode AI
                        </div>
                        <p class="text-muted" style="margin-top: 4px; font-size: 0.82rem;">
                            Directly execute terminal agent workflows, C++ game scaffolding, and code audits via SuperCode and OpenCode AI (<code>npm i -g opencode-ai</code>).
                        </p>
                    </div>
                    <button type="button" class="btn btn-accent" onclick="navigate('autonomous-coding')">
                        ⚡ Open Autonomous Workbench →
                    </button>
                </div>
            </div>

            <div class="cc-section">
                <h3>AI Studio Workspace</h3>
                ${renderStudioWorkspace(sections, { providerMode: true })}
            </div>
            <p class="text-muted">StudioAI routes tasks to the best provider automatically. Advanced users may override in Settings or use Autonomous Workbench.</p>
        `;
    } catch (e) { el.innerHTML = `<p class="text-error">${e.message}</p>`; }
}

async function renderAutonomousCoding() {
    const el = document.getElementById('view-container');
    el.innerHTML = `<p class="text-muted">Loading Autonomous Engines status…</p>`;

    try {
        const status = await fetchJSON(API.autonomousStatus).catch(() => ({
            supercode: { name: "SuperCode AI", version: "0.1.94", installed: true, status: "Online", speed_rating: 9.5, context_window: 200000, cost_per_1k: 0.0015 },
            opencode: { name: "OpenCode AI", version: "1.0.0", installed: true, status: "Online", speed_rating: 9.2, context_window: 200000, cost_per_1k: 0.0015, install_command: "npm i -g opencode-ai" }
        }));

        const sc = status.supercode || {};
        const oc = status.opencode || {};

        el.innerHTML = `
            <div class="game-workspace-header">
                <h2>⚡ AUTONOMOUS CODING WORKBENCH</h2>
                <p class="text-muted">Direct interactive execution with SuperCode AI & OpenCode AI (<code>npm i -g opencode-ai</code>)</p>
            </div>

            <div class="autonomous-grid">
                <!-- SuperCode AI Card -->
                <div class="autonomous-card supercode">
                    <div class="autonomous-header">
                        <div>
                            <div class="autonomous-title">
                                <span>⚡</span> ${sc.name || 'SuperCode AI'}
                            </div>
                            <div class="autonomous-specs" style="margin-top: 6px;">
                                <span class="spec-pill">Speed: <strong>${sc.speed_rating || 9.5}/10</strong></span>
                                <span class="spec-pill">Context: <strong>${(sc.context_window || 200000).toLocaleString()} tokens</strong></span>
                                <span class="spec-pill">Rate: <strong>$${sc.cost_per_1k || 0.0015}/1k</strong></span>
                            </div>
                        </div>
                        <span class="badge badge-approved">${sc.status || 'Online'}</span>
                    </div>

                    <p class="text-muted" style="font-size: 0.8rem;">
                        High-reasoning autonomous engine optimized for Unreal Engine 5 C++ classes, game systems, and multi-file architecture.
                    </p>

                    <div class="form-group">
                        <label>Target Architecture / Language</label>
                        <select id="sc-target-lang" class="form-select">
                            <option value="cpp">Unreal Engine 5 C++ Header & Source</option>
                            <option value="blueprint">Unreal Blueprint / Gameplay Subsystem</option>
                            <option value="python">StudioAI Python Automation Script</option>
                            <option value="typescript">Fullstack TypeScript / Web Module</option>
                        </select>
                    </div>

                    <div class="form-group">
                        <label>Preset Quick Tasks</label>
                        <div class="preset-chips">
                            <button type="button" class="chip-btn" data-target="sc-prompt" data-val="Police Patrol AI Controller with Colaba navigation and siren audio triggers">🚔 Police Patrol AI</button>
                            <button type="button" class="chip-btn" data-target="sc-prompt" data-val="Mahindra Scorpio vehicle physics controller with drifting and damage states">🚗 Scorpio Vehicle Physics</button>
                            <button type="button" class="chip-btn" data-target="sc-prompt" data-val="Wanted Level Manager with 5 star escalating police response for Mumbai Undercover">⭐ Wanted Stars System</button>
                            <button type="button" class="chip-btn" data-target="sc-prompt" data-val="Mumbai street traffic NPC pedestrian spawner and pathing system">🚶 Pedestrian Spawner</button>
                        </div>
                    </div>

                    <div class="form-group">
                        <label>Task Prompt / Specification</label>
                        <textarea id="sc-prompt" class="form-textarea" placeholder="Describe the gameplay system or C++ code you want SuperCode to generate…">Police Patrol AI Controller with Colaba navigation and siren audio triggers</textarea>
                    </div>

                    <button type="button" id="btn-run-supercode" class="btn btn-accent" style="width: 100%;">
                        ▶ Run with SuperCode AI
                    </button>

                    <div class="terminal-box">
                        <div class="terminal-header">
                            <span>SUPERCODE AI CONSOLE OUTPUT</span>
                            <button type="button" class="btn btn-xs btn-secondary" onclick="copyConsoleOutput('sc-output', this)">📋 Copy</button>
                        </div>
                        <div id="sc-output" style="color: #93c5fd;">// Click 'Run with SuperCode AI' to execute autonomous code generation.</div>
                    </div>
                </div>

                <!-- OpenCode AI Card -->
                <div class="autonomous-card opencode">
                    <div class="autonomous-header">
                        <div>
                            <div class="autonomous-title">
                                <span>🟢</span> ${oc.name || 'OpenCode AI'}
                            </div>
                            <div class="autonomous-specs" style="margin-top: 6px;">
                                <span class="spec-pill">CLI: <strong>npm i -g opencode-ai</strong></span>
                                <span class="spec-pill">Speed: <strong>${oc.speed_rating || 9.2}/10</strong></span>
                                <span class="spec-pill">Context: <strong>${(oc.context_window || 200000).toLocaleString()}</strong></span>
                            </div>
                        </div>
                        <span class="badge ${oc.installed ? 'badge-approved' : 'badge-active'}">
                            ${oc.installed ? 'CLI Installed' : 'Ready / Simulated'}
                        </span>
                    </div>

                    <p class="text-muted" style="font-size: 0.8rem;">
                        Autonomous terminal coding engine. Uses global CLI <code>opencode-ai</code> for agentic code generation, security audits, and automated refactoring.
                    </p>

                    <div class="form-group">
                        <label>Execution Mode</label>
                        <select id="oc-mode" class="form-select">
                            <option value="generate">Autonomous Code Generation</option>
                            <option value="review">Code Quality & Security Audit</option>
                            <option value="summarize">Architecture & System Summary</option>
                        </select>
                    </div>

                    <div class="form-group">
                        <label>Preset Quick Tasks</label>
                        <div class="preset-chips">
                            <button type="button" class="chip-btn green" data-target="oc-prompt" data-val="Scaffold Unreal Engine 5 Actor class with replicated inventory and health component">📦 Replicated Actor</button>
                            <button type="button" class="chip-btn green" data-target="oc-prompt" data-val="Audit C++ gameplay code for memory leaks, null pointers, and UPROPERTY specifiers">🛡️ Security & Memory Audit</button>
                            <button type="button" class="chip-btn green" data-target="oc-prompt" data-val="Mumbai Undercover Chapter 1 Mission State Machine and Objective Tracker">🎯 Mission State Machine</button>
                            <button type="button" class="chip-btn green" data-target="oc-prompt" data-val="Dialogue Subsystem with Hindi/Marathi voice line triggers for Colaba NPCs">💬 Dialogue Subsystem</button>
                        </div>
                    </div>

                    <div class="form-group">
                        <label>Task Prompt / Specification</label>
                        <textarea id="oc-prompt" class="form-textarea" placeholder="Enter task for OpenCode AI terminal agent…">Scaffold Unreal Engine 5 Actor class with replicated inventory and health component</textarea>
                    </div>

                    <button type="button" id="btn-run-opencode" class="btn btn-secondary" style="width: 100%; border-color: var(--green); color: var(--green);">
                        ▶ Run with OpenCode AI
                    </button>

                    <div class="terminal-box">
                        <div class="terminal-header">
                            <span>OPENCODE AI CONSOLE OUTPUT</span>
                            <button type="button" class="btn btn-xs btn-secondary" onclick="copyConsoleOutput('oc-output', this)">📋 Copy</button>
                        </div>
                        <div id="oc-output" style="color: #86efac;">// Click 'Run with OpenCode AI' to execute autonomous CLI agent.</div>
                    </div>
                </div>
            </div>
        `;

        initAutonomousControls();
    } catch (e) {
        el.innerHTML = `<p class="text-error">Failed to load Autonomous Workbench: ${e.message}</p>`;
    }
}

function initAutonomousControls() {
    // Preset chip clicks
    document.querySelectorAll('.preset-chips .chip-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const targetId = btn.dataset.target;
            const val = btn.dataset.val;
            const targetEl = document.getElementById(targetId);
            if (targetEl) {
                targetEl.value = val;
                targetEl.focus();
            }
        });
    });

    // Run SuperCode
    document.getElementById('btn-run-supercode')?.addEventListener('click', async () => {
        const btn = document.getElementById('btn-run-supercode');
        const out = document.getElementById('sc-output');
        const prompt = document.getElementById('sc-prompt')?.value || '';
        const targetLang = document.getElementById('sc-target-lang')?.value || 'cpp';

        if (!prompt.trim()) return;
        btn.disabled = true;
        btn.textContent = '⚡ Running SuperCode AI…';
        out.textContent = '// Dispatching autonomous generation task to SuperCode AI…';

        try {
            const res = await fetchJSON(API.autonomousRun, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    engine: 'supercode',
                    prompt: prompt,
                    target_language: targetLang,
                    mode: 'generate',
                }),
            });
            out.textContent = res.output || JSON.stringify(res, null, 2);
        } catch (err) {
            out.textContent = `// Error executing SuperCode AI: ${err.message}`;
        } finally {
            btn.disabled = false;
            btn.textContent = '▶ Run with SuperCode AI';
        }
    });

    // Run OpenCode
    document.getElementById('btn-run-opencode')?.addEventListener('click', async () => {
        const btn = document.getElementById('btn-run-opencode');
        const out = document.getElementById('oc-output');
        const prompt = document.getElementById('oc-prompt')?.value || '';
        const mode = document.getElementById('oc-mode')?.value || 'generate';

        if (!prompt.trim()) return;
        btn.disabled = true;
        btn.textContent = '🟢 Running OpenCode AI…';
        out.textContent = '// Running OpenCode AI CLI engine (npm i -g opencode-ai)…';

        try {
            const res = await fetchJSON(API.autonomousRun, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    engine: 'opencode',
                    prompt: prompt,
                    target_language: 'cpp',
                    mode: mode,
                }),
            });
            out.textContent = res.output || JSON.stringify(res, null, 2);
        } catch (err) {
            out.textContent = `// Error executing OpenCode AI: ${err.message}`;
        } finally {
            btn.disabled = false;
            btn.textContent = '▶ Run with OpenCode AI';
        }
    });
}

function copyConsoleOutput(elementId, btnElement) {
    const el = document.getElementById(elementId);
    if (!el) return;
    const text = el.textContent || '';
    navigator.clipboard.writeText(text).then(() => {
        const orig = btnElement.textContent;
        btnElement.textContent = '✅ Copied!';
        setTimeout(() => { btnElement.textContent = orig; }, 2000);
    }).catch(() => {
        btnElement.textContent = '❌ Failed';
    });
}


async function renderPipeline() {
    const el = document.getElementById('view-container');
    try {
        const [data, overview] = await Promise.all([
            fetchJSON(API.pipelineWorkspace),
            fetchJSON(API.overview).catch(() => null),
        ]);
        const sections = data.sections || [];
        const routing = data.automatic_routing || [];
        el.innerHTML = `
            <div class="game-workspace-header">
                <h2>🛠️ PRODUCTION PIPELINE</h2>
                <p class="text-muted">${data.routing_principle || ''}</p>
            </div>

            <div class="cc-section routing-card">
                <h3>Automatic Routing</h3>
                <p class="text-muted">You should not need to think: "Which AI should I use?" — StudioAI decides.</p>
                <table class="data-table compact routing-table">
                    <tr><th>Task</th><th>StudioAI Routes To</th></tr>
                    ${routing.map(r => `<tr><td>${r.task}</td><td class="ok-text">${r.routes_to}</td></tr>`).join('')}
                </table>
            </div>

            <div class="cc-section">
                <h3>Pipeline Workspace</h3>
                <div class="game-workspace">${sections.map(section => `
                    <div class="game-category ${section.nav_target ? 'is-nav-link' : ''}" ${navAttr(section.nav_target)}>
                        <div class="game-category-header">${section.label}</div>
                        <ul class="game-category-children">
                            ${(section.children || []).map(tool => {
                                const online = tool.online === true ? 'online' : tool.online === false ? 'offline' : '';
                                const dot = tool.online === true ? '●' : tool.online === false ? '○' : '·';
                                return `<li class="game-child-item pipeline-tool ${online}">
                                    <span class="world-dot">${dot}</span>
                                    <span>${tool.name}</span>
                                </li>`;
                            }).join('')}
                        </ul>
                    </div>
                `).join('')}</div>
            </div>

            <div class="cc-section">
                <h3>Adapters Registered</h3>
                <div class="adapter-grid">${(overview?.adapters||[]).map(a=>`
                    <div class="adapter-card ${a.online?'online':'offline'}">
                        <span class="adapter-dot"></span><strong>${a.name}</strong><br>
                        <span class="text-muted">${a.detail}</span>
                    </div>`).join('') || '<p class="text-muted">No adapter data</p>'}</div>
            </div>
        `;
    } catch (e) { el.innerHTML = `<p class="text-error">${e.message}</p>`; }
}

async function renderUnreal() {
    const el = document.getElementById('view-container');
    try {
        const [data, overview, queueStats] = await Promise.all([
            fetchJSON(API.unreal),
            fetchJSON(API.overview).catch(() => null),
            fetchJSON(API.unrealQueueStats).catch(() => null),
        ]);
        const v = data.verification || {};
        const qs = queueStats || {};
        el.innerHTML = `
            <div class="cc-grid">
                <div class="cc-card ${qs.unique_pending ? 'highlight' : ''}">
                    <div class="cc-label">Unique Pending</div>
                    <div class="cc-value-sm">${qs.unique_pending ?? '—'}</div>
                </div>
                <div class="cc-card">
                    <div class="cc-label">Total Queued</div>
                    <div class="cc-value-sm">${qs.total_pending ?? '—'}</div>
                </div>
                <div class="cc-card">
                    <div class="cc-label">Duplicates</div>
                    <div class="cc-value-sm">${qs.duplicate_count ?? 0}</div>
                </div>
                <div class="cc-card">
                    <div class="cc-label">Verified in UE</div>
                    <div class="cc-value-sm">${v.overall_verified_pct || 0}%</div>
                </div>
            </div>
            ${qs.duplicate_count > 0 ? `
            <div class="panel-actions" style="margin:12px 0">
                <button class="btn btn-accent" onclick="dedupeUnrealQueue()">Dedupe Queue (${qs.duplicate_count} duplicates)</button>
            </div>` : ''}
            <p class="text-muted">${qs.message || 'Open Unreal Editor with StudioAI plugin to process queued commands.'}</p>
            <div class="detail-grid">${(v.categories||[]).map(c=>`
                <div class="tag-card ${c.verified?'ok':''}"><strong>${c.name}</strong><br>
                ${c.status} · ${c.count||0} · ${c.details||''}</div>
            `).join('')}</div>
            <h3 style="margin-top:24px">Automation Bridge Log</h3>
            <div class="bridge-log">${(overview?.bridge_log||[]).map(l=>
                `<div class="log-line log-${l.level}">${l.message}</div>`
            ).join('') || '<p class="text-muted">No bridge activity</p>'}</div>`;
    } catch (e) { el.innerHTML = `<p class="text-error">${e.message}</p>`; }
}

async function dedupeUnrealQueue() {
    try {
        const r = await fetchJSON(API.unrealDedupe, { method: 'POST' });
        alert(`Removed ${r.removed_duplicates} duplicates. ${r.unique_pending} unique commands remain.`);
        navigate('unreal');
    } catch (e) { alert('Dedupe failed: ' + e.message); }
}

async function renderQA() {
    const el = document.getElementById('view-container');
    try {
        const data = await fetchJSON(API.qa);
        el.innerHTML = `
            <p>Overall: <strong>${data.overall_verified_pct || 0}%</strong> verified in Unreal</p>
            ${data.warnings?.length ? `<h4>Warnings</h4><ul>${data.warnings.map(w=>`<li>${w}</li>`).join('')}</ul>` : ''}
            <div class="detail-grid">${(data.categories||[]).map(c=>`
                <div class="tag-card"><strong>${c.name}</strong>: ${c.status}</div>
            `).join('')}</div>`;
    } catch (e) { el.innerHTML = `<p class="text-error">${e.message}</p>`; }
}

async function renderReports() {
    const el = document.getElementById('view-container');
    try {
        const r = await fetchJSON(API.reports);
        el.innerHTML = `
            <div class="cc-grid">
                <div class="cc-card"><div class="cc-label">Asset Progress</div><div class="cc-value-sm">${r.asset_progress?.progress_pct||0}%</div></div>
                <div class="cc-card"><div class="cc-label">World (Colaba)</div><div class="cc-value-sm">${r.world_progress?.colaba_verified_pct||0}%</div></div>
                <div class="cc-card"><div class="cc-label">QA (Unreal)</div><div class="cc-value-sm">${r.qa_progress?.unreal_verified_pct||0}%</div></div>
                <div class="cc-card"><div class="cc-label">Storage</div><div class="cc-value-sm">${r.storage_gb||0} GB</div></div>
                <div class="cc-card"><div class="cc-label">Est. Hours</div><div class="cc-value-sm">${r.time_estimates?.estimated_hours||0}h</div></div>
                <div class="cc-card"><div class="cc-label">AI Tokens</div><div class="cc-value-sm">${r.token_usage?.total_tokens||0}</div></div>
            </div>`;
    } catch (e) { el.innerHTML = `<p class="text-error">${e.message}</p>`; }
}

async function renderDocumentation() {
    const el = document.getElementById('view-container');
    el.innerHTML = '<p class="text-muted">Loading architecture...</p>';
    try {
        const arch = await fetchJSON(API.contentArchitecture);
        const spec = arch.architecture || {};
        el.innerHTML = `
            <div class="game-workspace-header">
                <h2>📚 CONTENT PRODUCTION ARCHITECTURE</h2>
                <p class="text-muted">${spec.objective || ''}</p>
            </div>

            <div class="cc-section arch-rules">
                <h3>Critical Rules</h3>
                <ul class="rule-list">${(spec.critical_rules || []).map(r => `<li>${r}</li>`).join('')}</ul>
            </div>

            <div class="cc-grid">
                <div class="cc-card">
                    <div class="cc-label">Source Files</div>
                    <ul class="compact-list">${(spec.source_output_types?.items || []).slice(0,8).map(i => `<li>${i}</li>`).join('')}</ul>
                </div>
                <div class="cc-card highlight">
                    <div class="cc-label">Unreal Content (.uasset)</div>
                    <ul class="compact-list">${(spec.unreal_output_types?.items || []).slice(0,8).map(i => `<li>${i}</li>`).join('')}</ul>
                </div>
            </div>

            <div class="cc-section">
                <h3>Asset Factory Pipeline</h3>
                <div class="factory-pipeline">${(spec.asset_factory_pipeline || []).map((s, i) => `
                    ${i > 0 ? '<span class="feature-arrow">↓</span>' : ''}
                    <div class="factory-step"><strong>${s.label}</strong><br><span class="text-muted">${s.description}</span></div>
                `).join('')}</div>
            </div>

            <div class="cc-section">
                <h3>Manifest Examples</h3>
                ${(spec.manifest_examples || []).map(ex => `
                    <h4>${ex.feature}</h4>
                    <pre class="manifest-tree">${ex.tree}</pre>
                `).join('')}
            </div>

            <div class="cc-section">
                <h3>Colaba Vertical Slice Flow</h3>
                <div class="vs-flow">${(spec.vertical_slice_flow || []).map((s, i) => `
                    ${i > 0 ? '<span class="pipe-arrow">→</span>' : ''}
                    <span class="pipe-stage">${s}</span>
                `).join('')}</div>
            </div>

            <div class="cc-section">
                <h3>Unreal Bridge</h3>
                <p class="text-muted">Project: <code>${spec.unreal_project || ''}</code></p>
                <p class="text-muted">Capabilities: ${(spec.unreal_bridge_capabilities || []).join(' · ')}</p>
            </div>

            <p class="text-muted">Full spec: <code>docs/PRODUCTION_OS_ARCHITECTURE.md</code> · Domain: <code>content_production_architecture.py</code></p>
        `;
    } catch (e) {
        el.innerHTML = `<p class="text-error">${e.message}</p>`;
    }
}

function renderSettings() {
    document.getElementById('view-container').innerHTML = `
        <div class="detail-panel">
            <h3>Project</h3>
            <p>Mumbai Undercover · UE 5.8</p>
            <p>L:\\MumbaiUndercover\\MumbaiUndercover\\MumbaiUndercover.uproject</p>
            <h3>API</h3>
            <p>127.0.0.1:8000 · v1 / v2 / v3</p>
        </div>`;
}

function renderPlaceholder(id) {
    document.getElementById('view-container').innerHTML = `<p class="text-muted">View "${id}" loading...</p>`;
}

async function executeNextActionRequest() {
    // Prefer new Production OS endpoint, then legacy alias
    for (const url of [API.nextActionExecute, API.nextActionExecuteLegacy]) {
        try {
            const raw = await fetchJSON(url, { method: 'POST' });
            if (raw?.action) return normalizeExecuteResult(raw);
        } catch (e) {
            if (!String(e.message).includes('404')) throw e;
        }
    }

    // Client-side fallback when server hasn't reloaded with NextActionExecutor
    return executeNextActionClientSide();
}

async function executeNextActionClientSide() {
    const action = await fetchJSON(API.nextAction);

    if (action.id === 'act_dedupe_unreal_queue') {
        const stats = await fetchJSON(API.unrealDedupe, { method: 'POST' });
        return {
            success: true,
            action,
            message: 'Unreal queue deduped',
            detail: `Removed ${stats.removed_duplicates ?? 0} duplicates. ${stats.unique_pending ?? 0} unique remain.`,
            navigate: 'unreal',
            data: stats,
        };
    }

    if (action.id === 'act_process_unreal_commands') {
        const stats = await fetchJSON(API.unrealQueueStats);
        return {
            success: true,
            action,
            message: 'Unreal Editor required',
            detail: stats.message || `${stats.unique_pending ?? 0} commands queued.`,
            navigate: 'unreal',
            data: stats,
        };
    }

    const feature = action.blocked_by?.[0]
        || (action.id?.startsWith('act_build_')
            ? action.id.replace('act_build_', '').replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())
            : null)
        || (action.id?.startsWith('act_complete_')
            ? action.id.replace('act_complete_', '').replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())
            : null)
        || 'Police Pursuit';

    const result = await fetchJSON('/api/v2/production/generate-missing', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ feature_name: feature, category: 'gameplay' }),
    });

    return {
        success: result.status !== 'FAILED',
        action,
        message: `Generate missing assets for ${feature}: ${result.status || 'done'}`,
        detail: (result.errors && result.errors[0]) || action.reason || '',
        navigate: 'assets',
        data: result,
    };
}

function normalizeExecuteResult(raw) {
    if (raw && raw.action) return raw;
    const ok = raw?.success === true || raw?.status === 'success';
    return {
        success: ok,
        message: raw?.message || 'Next action completed',
        detail: raw?.detail || raw?.evidence || '',
        navigate: raw?.navigate || '',
        action: raw?.action || { title: raw?.message || 'Next Action', reason: raw?.detail || '' },
        data: raw?.data || raw,
    };
}

async function executeNextAction() {
    const btn = document.getElementById('btn-next-action');
    const originalLabel = btn?.textContent || '▶ Execute Next Action';
    if (btn) {
        btn.disabled = true;
        btn.textContent = 'Executing…';
    }
    try {
        const result = await executeNextActionRequest();
        const action = result.action || {};
        const lines = [
            result.message || action.title || 'Done',
            result.detail || action.reason || '',
        ].filter(Boolean).join('\n\n');

        if (result.success) {
            if (result.navigate && resolveViewId(result.navigate)) {
                const openView = result.data?.queued > 0 || confirm(`${lines}\n\nOpen ${VIEW_TITLES[resolveViewId(result.navigate)]}?`);
                if (openView) {
                    navigate(result.navigate);
                    return;
                }
            } else {
                alert(lines);
            }
        } else {
            alert(`Action failed:\n\n${lines}`);
        }
        await refreshView();
    } catch (e) {
        alert('Execute Next Action failed: ' + e.message);
    } finally {
        if (btn) {
            btn.disabled = false;
            btn.textContent = originalLabel;
        }
    }
}
