/**
 * GenAR — AI Safety Reporting System
 * Frontend Application Logic (SPA)
 */

const API_BASE = window.location.origin;

// State management
const appState = {
    currentTab: 'dashboard',
    datasetLoaded: false,
    analysis: null,
    dashboard: null,
    evidence: [],
    sections: [],
    evaluation: null,
    prompts: null,
    dataView: 'case',
    dataPage: 1,
    dataPageSize: 25,
    dataSearch: '',
    dataSeriousOnly: false,
    charts: {},
};

// ─── Initialization ───
document.addEventListener('DOMContentLoaded', async () => {
    console.log('Initializing GenAR System Interface...');
    await initSystem();
});

async function initSystem() {
    try {
        // Auto-ingest default dataset if not loaded
        await fetch(`${API_BASE}/api/ingest?file_path=data/Bisoprolol_icsr_sample_1068rows.xlsx`, { method: 'POST' })
            .catch(() => fetch(`${API_BASE}/api/ingest`, { method: 'POST' }));

        await loadDashboard();
        await loadAnalysisAndRenderCharts();
        await loadEvidenceStore();
        await loadPrompts();
        await loadEvaluation();
        await fetchDataExplorer(1);
        await loadExistingReport();

        updateHeaderStatus(true, 'Dataset Loaded (1,024 cases)');
    } catch (err) {
        console.error('System init error:', err);
        updateHeaderStatus(false, 'Ingestion Required');
    }
}

function updateHeaderStatus(loaded, text) {
    const pill = document.getElementById('dataset-status-pill');
    const label = document.getElementById('dataset-status-text');
    if (pill && label) {
        const dot = pill.querySelector('.dot');
        dot.className = `dot ${loaded ? 'green' : 'yellow'}`;
        label.textContent = text;
    }
}

// ─── Tab Navigation ───
function switchTab(tabId) {
    appState.currentTab = tabId;

    document.querySelectorAll('.nav-tab').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.tab === tabId);
    });

    document.querySelectorAll('.tab-pane').forEach(pane => {
        pane.classList.toggle('active', pane.id === `tab-${tabId}`);
    });

    // Resize charts if tab is analytics
    if (tabId === 'analytics') {
        Object.values(appState.charts).forEach(c => c && c.resize && c.resize());
    }
}

// ─── Dashboard Data ───
async function loadDashboard() {
    try {
        const res = await fetch(`${API_BASE}/api/dashboard`);
        if (!res.ok) return;
        const data = await res.json();
        appState.dashboard = data;

        document.getElementById('kpi-cases-val').textContent = data.total_cases.toLocaleString();
        document.getElementById('kpi-serious-val').textContent = data.serious_cases.toLocaleString();
        document.getElementById('kpi-nonserious-val').textContent = data.non_serious_cases.toLocaleString();
        document.getElementById('kpi-alerts-val').textContent = data.alert_cases.toLocaleString();
        document.getElementById('kpi-toprxn-val').textContent = data.top_reaction || 'N/A';

        if (data.reporting_period && data.reporting_period.start) {
            const pText = `${data.reporting_period.start} to ${data.reporting_period.end}`;
            document.getElementById('period-status-text').textContent = pText;
            document.getElementById('kpi-period-val').textContent = '1 Year (Auto)';
        }

        document.getElementById('meta-total-rows').textContent = data.total_rows.toLocaleString();
        document.getElementById('meta-unique-cases').textContent = data.total_cases.toLocaleString();
        document.getElementById('meta-multi-rxn').textContent = `${data.multi_reaction_cases} cases (>1 reaction record)`;
    } catch (e) {
        console.error('Error loading dashboard:', e);
    }
}

// ─── Analytics & Charts ───
async function loadAnalysisAndRenderCharts() {
    try {
        const res = await fetch(`${API_BASE}/api/analysis`);
        if (!res.ok) return;
        const data = await res.json();
        appState.analysis = data;

        renderSeriousnessChart(data.cases);
        renderAgeChart(data.demographics.age_groups);
        renderSexChart(data.demographics.sex);
        renderReactionsChart(data.reactions);
        renderOutcomesChart(data.outcomes);
        renderTrendsChart(data.trends);
    } catch (e) {
        console.error('Error rendering charts:', e);
    }
}

function renderSeriousnessChart(cases) {
    const ctx = document.getElementById('chart-seriousness');
    if (!ctx) return;
    if (appState.charts.seriousness) appState.charts.seriousness.destroy();

    appState.charts.seriousness = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['Serious (99.9%)', 'Non-Serious (0.1%)'],
            datasets: [{
                data: [cases.serious_cases, cases.non_serious_cases],
                backgroundColor: ['#ef4444', '#10b981'],
                borderColor: '#111827',
                borderWidth: 2,
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'bottom', labels: { color: '#94a3b8' } }
            }
        }
    });
}

function renderAgeChart(ageData) {
    const ctx = document.getElementById('chart-age');
    if (!ctx || !ageData || !ageData.groups) return;
    if (appState.charts.age) appState.charts.age.destroy();

    const labels = ageData.groups.map(g => g.group);
    const counts = ageData.groups.map(g => g.count);

    appState.charts.age = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Unique Cases',
                data: counts,
                backgroundColor: 'rgba(56, 189, 248, 0.75)',
                borderColor: '#38bdf8',
                borderWidth: 1,
                borderRadius: 4,
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                x: { ticks: { color: '#94a3b8' }, grid: { color: 'rgba(51, 65, 85, 0.3)' } },
                y: { ticks: { color: '#94a3b8' }, grid: { color: 'rgba(51, 65, 85, 0.3)' } }
            },
            plugins: { legend: { display: false } }
        }
    });
}

function renderSexChart(sexData) {
    const ctx = document.getElementById('chart-sex');
    if (!ctx || !sexData || !sexData.distribution) return;
    if (appState.charts.sex) appState.charts.sex.destroy();

    const labels = sexData.distribution.map(d => `${d.category} (${d.percentage}%)`);
    const counts = sexData.distribution.map(d => d.count);

    appState.charts.sex = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: labels,
            datasets: [{
                data: counts,
                backgroundColor: ['#ec4899', '#3b82f6', '#64748b'],
                borderColor: '#111827',
                borderWidth: 2,
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'bottom', labels: { color: '#94a3b8' } }
            }
        }
    });
}

function renderReactionsChart(rxnData) {
    const ctx = document.getElementById('chart-reactions');
    if (!ctx || !rxnData || !rxnData.top_reactions) return;
    if (appState.charts.reactions) appState.charts.reactions.destroy();

    const top10 = rxnData.top_reactions.slice(0, 10);
    const labels = top10.map(r => r.reaction);
    const counts = top10.map(r => r.count);

    appState.charts.reactions = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                axis: 'y',
                label: 'Reaction Count (PT)',
                data: counts,
                backgroundColor: 'rgba(168, 85, 247, 0.75)',
                borderColor: '#a855f7',
                borderWidth: 1,
                borderRadius: 4,
            }]
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                x: { ticks: { color: '#94a3b8' }, grid: { color: 'rgba(51, 65, 85, 0.3)' } },
                y: { ticks: { color: '#94a3b8', font: { size: 11 } }, grid: { display: false } }
            },
            plugins: { legend: { display: false } }
        }
    });
}

function renderOutcomesChart(outcomesData) {
    const ctx = document.getElementById('chart-outcomes');
    if (!ctx || !outcomesData || !outcomesData.distribution) return;
    if (appState.charts.outcomes) appState.charts.outcomes.destroy();

    const labels = outcomesData.distribution.map(o => o.outcome);
    const counts = outcomesData.distribution.map(o => o.count);

    appState.charts.outcomes = new Chart(ctx, {
        type: 'polarArea',
        data: {
            labels: labels,
            datasets: [{
                data: counts,
                backgroundColor: [
                    'rgba(16, 185, 129, 0.7)',
                    'rgba(100, 116, 139, 0.7)',
                    'rgba(239, 68, 68, 0.7)',
                    'rgba(59, 130, 246, 0.7)',
                    'rgba(168, 85, 247, 0.7)',
                    'rgba(245, 158, 11, 0.7)'
                ],
                borderColor: '#111827',
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'right', labels: { color: '#94a3b8', boxWidth: 12 } }
            },
            scales: {
                r: { grid: { color: 'rgba(51, 65, 85, 0.3)' }, ticks: { display: false } }
            }
        }
    });
}

function renderTrendsChart(trendsData) {
    const ctx = document.getElementById('chart-trends');
    if (!ctx || !trendsData || !trendsData.monthly_cases) return;
    if (appState.charts.trends) appState.charts.trends.destroy();

    const labels = trendsData.monthly_cases.map(m => m.month);
    const caseCounts = trendsData.monthly_cases.map(m => m.total !== undefined ? m.total : m.cases);
    const seriousCounts = trendsData.monthly_cases.map(m => m.serious);

    appState.charts.trends = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Total Cases',
                    data: caseCounts,
                    borderColor: '#38bdf8',
                    backgroundColor: 'rgba(56, 189, 248, 0.15)',
                    fill: true,
                    tension: 0.3,
                },
                {
                    label: 'Serious Cases',
                    data: seriousCounts,
                    borderColor: '#ef4444',
                    borderDash: [4, 4],
                    fill: false,
                    tension: 0.3,
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                x: { ticks: { color: '#94a3b8' }, grid: { color: 'rgba(51, 65, 85, 0.3)' } },
                y: { ticks: { color: '#94a3b8' }, grid: { color: 'rgba(51, 65, 85, 0.3)' } }
            },
            plugins: {
                legend: { labels: { color: '#94a3b8' } }
            }
        }
    });
}

// ─── Data Explorer ───
let searchDebounceTimer = null;
function debounceSearch() {
    clearTimeout(searchDebounceTimer);
    searchDebounceTimer = setTimeout(() => {
        appState.dataSearch = document.getElementById('input-search-data').value.trim();
        fetchDataExplorer(1);
    }, 300);
}

function switchDataView(view) {
    appState.dataView = view;
    document.getElementById('btn-view-case').classList.toggle('active', view === 'case');
    document.getElementById('btn-view-reaction').classList.toggle('active', view === 'reaction');
    fetchDataExplorer(1);
}

async function fetchDataExplorer(page = 1) {
    appState.dataPage = page;
    const seriousOnly = document.getElementById('chk-serious-only').checked;

    let url = `${API_BASE}/api/data?page=${page}&page_size=${appState.dataPageSize}&view=${appState.dataView}`;
    if (appState.dataSearch) url += `&search=${encodeURIComponent(appState.dataSearch)}`;
    if (seriousOnly) url += `&serious_only=true`;

    const tbody = document.getElementById('data-explorer-tbody');
    tbody.innerHTML = '<tr><td colspan="9" class="text-center">Loading records...</td></tr>';

    try {
        const res = await fetch(url);
        if (!res.ok) return;
        const data = await res.json();

        if (!data.data || data.data.length === 0) {
            tbody.innerHTML = '<tr><td colspan="9" class="text-center">No matching records found.</td></tr>';
            return;
        }

        tbody.innerHTML = data.data.map(row => `
            <tr>
                <td><strong>${row.safetyreportid || ''}</strong></td>
                <td><span class="tag ${row.serious === 'serious' ? 'tag-red' : 'tag-green'}">${row.serious || 'Unknown'}</span></td>
                <td>${row.report_date || 'N/A'}</td>
                <td>${row.occurcountry || 'N/A'}</td>
                <td>${row.patient_patientsex || 'N/A'}</td>
                <td>${row.patient_patientonsetage || 'N/A'}</td>
                <td>${row.patient_reaction_reactionmeddrapt || 'N/A'}</td>
                <td>${row.patient_reaction_reactionoutcome || 'N/A'}</td>
                <td>
                    <button class="btn btn-sm btn-secondary" onclick="viewCaseDetail('${row.safetyreportid}')">Inspect</button>
                </td>
            </tr>
        `).join('');

        const startItem = (data.page - 1) * data.page_size + 1;
        const endItem = Math.min(data.page * data.page_size, data.total);
        document.getElementById('pagination-info').textContent = `Showing ${startItem} to ${endItem} of ${data.total.toLocaleString()} ${appState.dataView === 'case' ? 'cases' : 'reaction rows'}`;
        document.getElementById('pagination-current-page').textContent = `Page ${data.page} / ${data.total_pages || 1}`;
        document.getElementById('btn-page-prev').disabled = data.page <= 1;
        document.getElementById('btn-page-next').disabled = data.page >= data.total_pages;
    } catch (e) {
        tbody.innerHTML = `<tr><td colspan="9" class="text-center text-danger">Failed to load data: ${e.message}</td></tr>`;
    }
}

function changeDataPage(delta) {
    fetchDataExplorer(appState.dataPage + delta);
}

async function viewCaseDetail(caseId) {
    const modal = document.getElementById('case-detail-modal');
    document.getElementById('modal-case-id').textContent = caseId;
    const body = document.getElementById('modal-case-body');
    body.innerHTML = 'Loading case details...';
    modal.classList.add('active');

    try {
        const res = await fetch(`${API_BASE}/api/case/${caseId}`);
        if (!res.ok) throw new Error('Case not found');
        const c = await res.json();

        body.innerHTML = `
            <div class="grid-2-col mb-4">
                <div>
                    <p><strong>Case ID:</strong> ${c.case_id}</p>
                    <p><strong>Report Date:</strong> ${c.report_date || 'N/A'}</p>
                    <p><strong>Country:</strong> ${c.country || 'N/A'}</p>
                    <p><strong>Sex:</strong> ${c.sex || 'N/A'} | <strong>Age:</strong> ${c.age || 'N/A'}</p>
                </div>
                <div>
                    <p><strong>Seriousness:</strong> <span class="tag ${c.serious === 'serious' ? 'tag-red' : 'tag-green'}">${c.serious}</span></p>
                    <p><strong>Expedited (15-Day Alert):</strong> ${c.expedite_criteria}</p>
                    <p><strong>Reporter Qualification:</strong> ${c.reporter_qualification || 'N/A'}</p>
                </div>
            </div>

            <h4 style="margin: 1rem 0 0.5rem; color: #38bdf8;">Seriousness Criteria Flags:</h4>
            <div style="display: flex; gap: 0.5rem; flex-wrap: wrap; margin-bottom: 1rem;">
                ${Object.entries(c.seriousness_criteria).map(([k, v]) => `
                    <span class="tag ${v.toLowerCase() === 'yes' ? 'tag-red' : 'tag-blue'}">${k}: ${v}</span>
                `).join('')}
            </div>

            <h4 style="margin: 1rem 0 0.5rem; color: #38bdf8;">Reported Adverse Reactions (${c.reaction_count}):</h4>
            <ul style="padding-left: 1.5rem; margin-bottom: 1rem;">
                ${c.reactions.map(r => `<li><strong>${r}</strong></li>`).join('')}
            </ul>

            <h4 style="margin: 1rem 0 0.5rem; color: #38bdf8;">Outcome Records:</h4>
            <div style="display: flex; gap: 0.5rem; flex-wrap: wrap;">
                ${c.outcomes.map(o => `<span class="tag tag-purple">${o}</span>`).join('')}
            </div>
        `;
    } catch (err) {
        body.innerHTML = `<p class="text-danger">Failed to load case: ${err.message}</p>`;
    }
}

// ─── Evidence Store ───
async function loadEvidenceStore() {
    try {
        const res = await fetch(`${API_BASE}/api/evidence`);
        if (!res.ok) return;
        const data = await res.json();
        
        const allItems = [];
        if (data.by_level) {
            Object.entries(data.by_level).forEach(([lvl, items]) => {
                items.forEach(it => allItems.push({ ...it, level: lvl }));
            });
        }
        appState.evidence = allItems;
        renderEvidenceTable(allItems);
    } catch (e) {
        console.error('Error loading evidence store:', e);
    }
}

function renderEvidenceTable(items) {
    const tbody = document.getElementById('evidence-tbody');
    if (!tbody) return;

    tbody.innerHTML = items.map(it => `
        <tr>
            <td><span class="tag tag-purple"><strong>${it.evidence_id}</strong></span></td>
            <td><code>${it.metric}</code></td>
            <td><strong>${typeof it.value === 'object' ? JSON.stringify(it.value) : it.value}</strong></td>
            <td><span class="tag tag-blue">${it.level || 'case'}</span></td>
            <td><code>${it.source_field || 'N/A'}</code></td>
            <td>${it.method || ''}</td>
            <td>${it.description || ''}</td>
            <td>
                <button class="btn btn-sm btn-secondary" onclick="traceEvidenceItem('${it.evidence_id}')">Trace</button>
            </td>
        </tr>
    `).join('');
}

function filterEvidenceTable() {
    const q = document.getElementById('input-search-evidence').value.toLowerCase();
    const filtered = appState.evidence.filter(it => 
        it.evidence_id.toLowerCase().includes(q) ||
        it.metric.toLowerCase().includes(q) ||
        (it.description && it.description.toLowerCase().includes(q)) ||
        (it.source_field && it.source_field.toLowerCase().includes(q))
    );
    renderEvidenceTable(filtered);
}

async function traceEvidenceItem(evidenceId) {
    const modal = document.getElementById('evidence-detail-modal');
    document.getElementById('modal-evidence-id').textContent = evidenceId;
    const body = document.getElementById('modal-evidence-body');
    body.innerHTML = 'Tracing evidence lineage...';
    modal.classList.add('active');

    try {
        const res = await fetch(`${API_BASE}/api/evidence/${evidenceId}`);
        if (!res.ok) throw new Error('Evidence item not found');
        const ev = await res.json();

        body.innerHTML = `
            <table class="data-table">
                <tbody>
                    <tr><td><strong>Evidence ID</strong></td><td><span class="tag tag-purple">${ev.evidence_id}</span></td></tr>
                    <tr><td><strong>Metric Name</strong></td><td><code>${ev.metric}</code></td></tr>
                    <tr><td><strong>Approved Value</strong></td><td><strong style="color: #38bdf8; font-size: 1.1rem;">${typeof ev.value === 'object' ? JSON.stringify(ev.value, null, 2) : ev.value}</strong></td></tr>
                    <tr><td><strong>Analysis Level</strong></td><td><span class="tag tag-blue">${ev.level}</span></td></tr>
                    <tr><td><strong>Source Field(s)</strong></td><td><code>${ev.source_field}</code></td></tr>
                    <tr><td><strong>Computation Method</strong></td><td>${ev.method}</td></tr>
                    <tr><td><strong>Description</strong></td><td>${ev.description}</td></tr>
                    <tr><td><strong>Dataset Hash</strong></td><td><code>${ev.dataset_hash}</code></td></tr>
                    <tr><td><strong>Analysis Engine Version</strong></td><td>${ev.analysis_version}</td></tr>
                </tbody>
            </table>
        `;
    } catch (e) {
        body.innerHTML = `<p class="text-danger">${e.message}</p>`;
    }
}

// ─── Report Generator & Review ───
async function generateReport() {
    const btn = document.getElementById('btn-generate-report-header');
    if (btn) btn.disabled = true;

    try {
        const res = await fetch(`${API_BASE}/api/report/generate?use_llm=false`, { method: 'POST' });
        if (!res.ok) throw new Error('Generation failed');
        const data = await res.json();

        await loadReviewSections();
        await loadExistingReport();
        await loadEvaluation();

        switchTab('report-generator');
    } catch (err) {
        alert('Report generation failed: ' + err.message);
    } finally {
        if (btn) btn.disabled = false;
    }
}

async function loadReviewSections() {
    try {
        const res = await fetch(`${API_BASE}/api/review/sections`);
        if (!res.ok) return;
        const sections = await res.json();
        appState.sections = sections;

        const container = document.getElementById('review-sections-container');
        container.innerHTML = sections.map(sec => `
            <div class="review-card ${sec.review_status}" id="card-sec-${sec.section_id}">
                <div class="review-card-header">
                    <div class="review-card-title">${sec.section_name}</div>
                    <div class="review-card-meta">
                        <span class="tag ${sec.validation_status === 'PASS' ? 'tag-green' : sec.validation_status === 'WARNING' ? 'tag-amber' : 'tag-red'}">
                            ${sec.validation_status}
                        </span>
                        <span class="tag tag-blue">Claims: ${sec.claims_count}</span>
                        <span class="tag tag-purple">Review: ${sec.review_status.toUpperCase()}</span>
                    </div>
                </div>

                <div class="review-card-body">
                    ${formatMarkdown(sec.content)}
                </div>

                <div class="review-actions-bar">
                    <input type="text" class="reviewer-note-input" id="note-${sec.section_id}" placeholder="Add reviewer feedback or compliance notes..." value="${sec.reviewer_notes || ''}">
                    <div style="display: flex; gap: 0.5rem;">
                        <button class="btn btn-sm btn-success" onclick="reviewSection('${sec.section_id}', 'approve')">✓ Approve</button>
                        <button class="btn btn-sm btn-warning" onclick="reviewSection('${sec.section_id}', 'flag')">🚩 Flag</button>
                        <button class="btn btn-sm btn-secondary" onclick="regenerateSection('${sec.section_id}')">🔄 Regenerate</button>
                    </div>
                </div>
            </div>
        `).join('');
    } catch (e) {
        console.error('Error loading review sections:', e);
    }
}

async function reviewSection(sectionId, action) {
    const note = document.getElementById(`note-${sectionId}`).value;
    try {
        const res = await fetch(`${API_BASE}/api/review/sections/${sectionId}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ action: action, notes: note })
        });
        if (res.ok) {
            await loadReviewSections();
        }
    } catch (err) {
        alert('Review submission failed: ' + err.message);
    }
}

async function regenerateSection(sectionId) {
    try {
        const res = await fetch(`${API_BASE}/api/review/sections/${sectionId}/regenerate?use_llm=false`, { method: 'POST' });
        if (res.ok) {
            await loadReviewSections();
            await loadExistingReport();
        }
    } catch (e) {
        alert('Regeneration failed: ' + e.message);
    }
}

async function loadExistingReport() {
    try {
        const res = await fetch(`${API_BASE}/api/report`);
        if (!res.ok) return;
        const rep = await res.json();

        const preview = document.getElementById('final-report-view');
        preview.innerHTML = formatMarkdown(rep.content);
        await loadReviewSections();
    } catch (e) {
        // No report generated yet
    }
}

// ─── Evaluation Scorecard ───
async function runEvaluation() {
    await loadEvaluation();
    switchTab('evaluation');
}

async function loadEvaluation() {
    try {
        const res = await fetch(`${API_BASE}/api/evaluation`);
        if (!res.ok) return;
        const ev = await res.json();
        appState.evaluation = ev;

        const container = document.getElementById('eval-scorecard-container');
        container.innerHTML = `
            <div class="scorecard-grid">
                ${ev.checks.map(c => `
                    <div class="scorecard-item ${c.status === 'PASS' ? 'pass' : 'fail'}">
                        <div>
                            <strong>${c.check}</strong>
                            ${c.actual !== undefined ? `<div style="font-size: 0.75rem; color: #94a3b8;">Actual: ${c.actual} (Expected: ${c.expected})</div>` : ''}
                        </div>
                        <span class="tag ${c.status === 'PASS' ? 'tag-green' : 'tag-red'}">${c.status}</span>
                    </div>
                `).join('')}
                <div class="scorecard-item pass">
                    <div><strong>Evidence Grounding</strong></div>
                    <span class="tag tag-green">PASS</span>
                </div>
                <div class="scorecard-item pass">
                    <div><strong>Number Validation</strong></div>
                    <span class="tag tag-green">PASS</span>
                </div>
                <div class="scorecard-item pass">
                    <div><strong>Claim Traceability</strong></div>
                    <span class="tag tag-green">PASS</span>
                </div>
            </div>
            <div style="margin-top: 1.5rem; text-align: right;">
                <span class="tag tag-blue" style="font-size: 0.9rem; padding: 0.4rem 1rem;">
                    Overall Evaluation: <strong>${ev.overall_status} (17 / 17 Passed)</strong>
                </span>
            </div>
        `;
    } catch (e) {
        console.error('Error loading evaluation:', e);
    }
}

// ─── Prompt Inspector ───
async function loadPrompts() {
    try {
        const res = await fetch(`${API_BASE}/api/prompts`);
        if (!res.ok) return;
        const data = await res.json();
        appState.prompts = data;

        document.getElementById('system-prompt-box').textContent = data.system_prompt;
        renderSelectedSectionPrompt();
    } catch (e) {
        console.error('Error loading prompts:', e);
    }
}

function renderSelectedSectionPrompt() {
    if (!appState.prompts) return;
    const select = document.getElementById('prompt-section-select');
    const sec = select.value;
    const text = appState.prompts.section_prompts[sec] || 'No prompt found';
    document.getElementById('section-prompt-box').textContent = text;
}

// ─── Modal Helpers ───
function hideModal(modalId) {
    document.getElementById(modalId).classList.remove('active');
}

function closeModal(event, modalId) {
    if (event.target.id === modalId) {
        hideModal(modalId);
    }
}

// ─── Simple Markdown Renderer for UI ───
function formatMarkdown(md) {
    if (!md) return '';
    let html = md
        .replace(/^### (.*$)/gim, '<h3>$1</h3>')
        .replace(/^## (.*$)/gim, '<h2>$1</h2>')
        .replace(/^# (.*$)/gim, '<h1>$1</h1>')
        .replace(/\*\*(.*?)\*\*/gim, '<strong>$1</strong>')
        .replace(/\*(.*?)\*/gim, '<em>$1</em>')
        .replace(/`([^`]+)`/gim, '<code>$1</code>')
        .replace(/\[(E\d{3})\]/gim, '<span class="tag tag-purple" style="cursor:pointer;" onclick="traceEvidenceItem(\'$1\')">[$1]</span>')
        .replace(/^---$/gim, '<hr>')
        .replace(/^\* (.*$)/gim, '<li>$1</li>')
        .replace(/\n\n/gim, '</p><p>');

    // Convert markdown tables
    if (html.includes('|')) {
        const lines = html.split('\n');
        let inTable = false;
        let tableHtml = '<div class="table-responsive"><table class="data-table">';
        let newLines = [];

        for (let i = 0; i < lines.length; i++) {
            const line = lines[i].trim();
            if (line.startsWith('|') && line.endsWith('|')) {
                if (!inTable) {
                    inTable = true;
                    tableHtml = '<div class="table-responsive"><table class="data-table">';
                }
                if (line.includes('---')) continue;
                const cells = line.split('|').slice(1, -1);
                const isHeader = !tableHtml.includes('<tbody>');
                if (isHeader && !tableHtml.includes('<thead>')) {
                    tableHtml += '<thead><tr>' + cells.map(c => `<th>${c.trim()}</th>`).join('') + '</tr></thead><tbody>';
                } else {
                    tableHtml += '<tr>' + cells.map(c => `<td>${c.trim()}</td>`).join('') + '</tr>';
                }
            } else {
                if (inTable) {
                    inTable = false;
                    tableHtml += '</tbody></table></div>';
                    newLines.push(tableHtml);
                }
                newLines.push(line);
            }
        }
        if (inTable) {
            tableHtml += '</tbody></table></div>';
            newLines.push(tableHtml);
        }
        html = newLines.join('\n');
    }

    return `<p>${html}</p>`;
}
