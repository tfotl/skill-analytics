const API = '';
let _allSkills = [];
let _sortKey = 'total_calls';
let _sortDesc = true;
let _refreshing = false;

function esc(str) {
    const d = document.createElement('div');
    d.textContent = str;
    return d.innerHTML;
}

async function fetchJSON(url) {
    const res = await fetch(API + url);
    return res.json();
}

function getGroup(name) {
    if (name.includes(':')) return name.split(':')[0];
    if (name.startsWith('gitnexus')) return 'gitnexus';
    if (name.startsWith('vercel')) return 'vercel';
    if (name.startsWith('rtk')) return 'rtk';
    return 'other';
}

async function init() {
    try {
        const [overview, skills, timeline, projects, dedup] = await Promise.all([
            fetchJSON('/api/overview'),
            fetchJSON('/api/skills'),
            fetchJSON('/api/timeline'),
            fetchJSON('/api/projects'),
            fetchJSON('/api/dedup'),
        ]);
        _allSkills = skills;
        populateGroups(skills);
        renderOverview(overview);
        renderTimeline(timeline);
        renderSourceChart(skills);
        renderStatusChart(overview);
        renderDedup(dedup);
        filterSkills();
        renderProjects(projects);
    } catch (err) {
        const el = document.getElementById('skills-body');
        if (el) el.innerHTML = `<tr><td colspan="5" class="loading">加载失败: ${esc(err.message)}</td></tr>`;
    }
}

function populateGroups(skills) {
    const groups = new Set(skills.map(s => getGroup(s.name)));
    const sel = document.getElementById('filter-group');
    sel.innerHTML = '<option value="all">所有分组</option>';
    [...groups].sort().forEach(g => {
        sel.innerHTML += `<option value="${esc(g)}">${esc(g)}</option>`;
    });
}

function renderOverview(o) {
    document.getElementById('total-events').textContent = o.total_events || 0;
    document.getElementById('skills-used').textContent = o.unique_skills_used || 0;
    document.getElementById('skills-installed').textContent = o.unique_skills_installed || 0;
    document.getElementById('skills-unused').textContent = o.unused_skills_count || 0;
    document.getElementById('total-projects').textContent = o.total_projects || 0;
    document.getElementById('adoption-rate').textContent = (o.adoption_rate || 0) + '%';
    if (o.last_scan_time) {
        document.getElementById('last-scan').textContent = '上次扫描: ' + o.last_scan_time.slice(0, 19).replace('T', ' ');
    }
}

function renderTimeline(data) {
    const ctx = document.getElementById('timeline-chart').getContext('2d');
    if (window._timelineChart) window._timelineChart.destroy();
    window._timelineChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: Object.keys(data),
            datasets: [{
                label: 'Skill 调用次数',
                data: Object.values(data),
                borderColor: '#6f9fcf',
                backgroundColor: 'rgba(111,159,207,0.1)',
                fill: true,
                tension: 0.3,
            }]
        },
        options: {
            responsive: true,
            plugins: { legend: { labels: { color: '#888' } } },
            scales: {
                x: { ticks: { color: '#666' }, grid: { color: '#2a2d37' } },
                y: { ticks: { color: '#666' }, grid: { color: '#2a2d37' }, beginAtZero: true },
            }
        }
    });
}

function renderSourceChart(skills) {
    const sourceTotals = {};
    skills.forEach(s => {
        Object.entries(s.sources || {}).forEach(([k, v]) => {
            sourceTotals[k] = (sourceTotals[k] || 0) + v;
        });
    });
    const labels = Object.keys(sourceTotals);
    const values = Object.values(sourceTotals);
    const colors = {
        claude_code: '#6fcf6f', cursor: '#6f9fcf', codex: '#cf6f6f',
        trae: '#cf9f3f', gemini: '#3fcfcf', windsurf: '#9f6fcf',
    };
    const ctx = document.getElementById('source-chart').getContext('2d');
    if (window._sourceChart) window._sourceChart.destroy();
    if (labels.length === 0) return;
    window._sourceChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels,
            datasets: [{
                data: values,
                backgroundColor: labels.map(l => colors[l] || '#888'),
                borderColor: '#1a1d27',
                borderWidth: 2,
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: { position: 'bottom', labels: { color: '#888', padding: 12 } },
            },
        }
    });
}

function renderStatusChart(overview) {
    const used = overview.unique_skills_used || 0;
    const unused = overview.unused_skills_count || 0;
    const ctx = document.getElementById('status-chart').getContext('2d');
    if (window._statusChart) window._statusChart.destroy();
    window._statusChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['已使用', '未使用'],
            datasets: [{
                data: [used, unused],
                backgroundColor: ['#6fcf6f', '#cf6f6f'],
                borderColor: '#1a1d27',
                borderWidth: 2,
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: { position: 'bottom', labels: { color: '#888', padding: 12 } },
            },
        }
    });
}

function renderDedup(dedup) {
    const tbody = document.getElementById('dedup-body');
    document.getElementById('dedup-count').textContent = dedup.length > 0 ? `(${dedup.length} 个重复)` : '';
    if (dedup.length === 0) {
        tbody.innerHTML = '<tr><td colspan="3" class="loading">无重复安装</td></tr>';
        return;
    }
    tbody.innerHTML = dedup.map(d => {
        const badges = d.sources.map(s => `<span class="badge ${esc(s)}">${esc(s)}</span>`).join(' ');
        return `<tr><td>${esc(d.name)}</td><td>${d.count}</td><td>${badges}</td></tr>`;
    }).join('');
}

function getFilteredSkills() {
    const search = document.getElementById('search-input').value.toLowerCase();
    const status = document.getElementById('filter-status').value;
    const source = document.getElementById('filter-source').value;
    const group = document.getElementById('filter-group').value;

    return _allSkills.filter(s => {
        if (search && !s.name.toLowerCase().includes(search)) return false;
        if (status === 'used' && s.total_calls === 0) return false;
        if (status === 'unused' && s.total_calls > 0) return false;
        if (source !== 'all' && !Object.keys(s.sources || {}).includes(source)) return false;
        if (group !== 'all' && getGroup(s.name) !== group) return false;
        return true;
    }).sort((a, b) => {
        let va = a[_sortKey], vb = b[_sortKey];
        if (typeof va === 'string') va = va || '';
        if (typeof vb === 'string') vb = vb || '';
        if (_sortDesc) return va < vb ? 1 : va > vb ? -1 : 0;
        return va > vb ? 1 : va < vb ? -1 : 0;
    });
}

function filterSkills() {
    const filtered = getFilteredSkills();
    document.getElementById('skills-count').textContent = `(${filtered.length}/${_allSkills.length})`;
    renderSkillsTable(filtered);
}

function renderSkillsTable(skills) {
    const tbody = document.getElementById('skills-body');
    const verdicts = loadVerdicts();
    if (skills.length === 0) {
        tbody.innerHTML = '<tr><td colspan="5" class="loading">无匹配结果</td></tr>';
        return;
    }
    tbody.innerHTML = skills.map(s => {
        const sourceBadges = Object.entries(s.sources || {})
            .map(([k, v]) => `<span class="badge ${esc(k)}">${esc(k)}(${v})</span>`).join('');
        const verdict = verdicts[s.name] || '';
        const verdictTag = verdict === 'keep' ? '<span class="tag-keep">保留</span>'
                         : verdict === 'remove' ? '<span class="tag-remove">删除</span>' : '';
        const rowClass = s.total_calls === 0 ? 'class="unused"' : '';
        const clickable = s.total_calls > 0 ? `class="skill-link"` : '';
        return `<tr ${rowClass}>
            <td ${clickable} onclick="showDetail('${esc(s.name)}')">${esc(s.name)}${verdictTag}</td>
            <td>${s.total_calls}</td>
            <td>${s.last_used ? esc(s.last_used.slice(0, 10)) : '-'}</td>
            <td>${sourceBadges || '-'}</td>
            <td>
                <button class="btn btn-keep" onclick="setVerdict('${esc(s.name)}','keep')">保留</button>
                <button class="btn btn-remove" onclick="setVerdict('${esc(s.name)}','remove')">删除</button>
            </td>
        </tr>`;
    }).join('');
}

function renderProjects(projects) {
    const tbody = document.getElementById('projects-body');
    const entries = Object.entries(projects);
    if (entries.length === 0) {
        tbody.innerHTML = '<tr><td colspan="2" class="loading">暂无数据</td></tr>';
        return;
    }
    tbody.innerHTML = entries.map(([name, count]) =>
        `<tr><td>${esc(name)}</td><td>${count}</td></tr>`
    ).join('');
}

// --- Skill 详情弹窗 ---
async function showDetail(name) {
    const modal = document.getElementById('detail-modal');
    document.getElementById('modal-title').textContent = name;
    document.getElementById('modal-stats').innerHTML = '<span class="loading">加载中...</span>';
    modal.style.display = 'flex';

    try {
        const data = await fetchJSON(`/api/skills/${encodeURIComponent(name)}`);
        // 统计卡片
        const statsHtml = `
            <div class="overview" style="margin-bottom:0">
                <div class="card"><div class="label">总调用</div><div class="value">${data.total_calls}</div></div>
                <div class="card"><div class="label">首次使用</div><div class="value" style="font-size:1rem">${data.first_used ? data.first_used.slice(0, 10) : '-'}</div></div>
                <div class="card"><div class="label">最后使用</div><div class="value" style="font-size:1rem">${data.last_used ? data.last_used.slice(0, 10) : '-'}</div></div>
                <div class="card"><div class="label">会话数</div><div class="value">${data.sessions || 0}</div></div>
            </div>`;
        document.getElementById('modal-stats').innerHTML = statsHtml;

        // 趋势图
        const ctx = document.getElementById('detail-chart').getContext('2d');
        if (window._detailChart) window._detailChart.destroy();
        const tl = data.timeline || {};
        window._detailChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: Object.keys(tl),
                datasets: [{
                    label: '调用次数',
                    data: Object.values(tl),
                    backgroundColor: 'rgba(111,159,207,0.6)',
                    borderRadius: 4,
                }]
            },
            options: {
                responsive: true,
                plugins: { legend: { labels: { color: '#888' } } },
                scales: {
                    x: { ticks: { color: '#666', maxRotation: 45 }, grid: { color: '#2a2d37' } },
                    y: { ticks: { color: '#666' }, grid: { color: '#2a2d37' }, beginAtZero: true },
                }
            }
        });

        // 项目分布
        const projects = data.projects || {};
        const projHtml = Object.entries(projects).length > 0
            ? '<h3 style="color:#c0c0c0;font-size:0.95rem;margin-bottom:8px">项目分布</h3>' +
              Object.entries(projects).map(([p, c]) => `<div class="project-bar"><span>${esc(p)}</span><span>${c} 次</span></div>`).join('')
            : '';
        document.getElementById('modal-projects').innerHTML = projHtml;
    } catch (err) {
        document.getElementById('modal-stats').innerHTML = `<p class="loading">加载失败: ${esc(err.message)}</p>`;
    }
}

function closeModal() {
    document.getElementById('detail-modal').style.display = 'none';
    if (window._detailChart) { window._detailChart.destroy(); window._detailChart = null; }
}

// --- 工具函数 ---
function loadVerdicts() {
    try { return JSON.parse(localStorage.getItem('skill-verdicts') || '{}'); } catch { return {}; }
}

function setVerdict(name, verdict) {
    const v = loadVerdicts();
    v[name] = verdict;
    localStorage.setItem('skill-verdicts', JSON.stringify(v));
    filterSkills();
}

function sortBy(key) {
    if (_sortKey === key) _sortDesc = !_sortDesc;
    else { _sortKey = key; _sortDesc = true; }
    filterSkills();
}

async function refresh() {
    if (_refreshing) return;
    _refreshing = true;
    const btn = document.getElementById('btn-refresh');
    btn.disabled = true;
    btn.textContent = '扫描中...';
    document.getElementById('skills-body').innerHTML = '<tr><td colspan="5" class="loading">正在扫描日志...</td></tr>';
    try {
        await fetch('/api/refresh', { method: 'POST' });
        await init();
    } finally {
        _refreshing = false;
        btn.disabled = false;
        btn.textContent = '刷新数据';
    }
}

function exportData(format) {
    window.open(`/api/export?format=${format}`, '_blank');
}

// 键盘关闭弹窗
document.addEventListener('keydown', e => { if (e.key === 'Escape') closeModal(); });

// --- 批量操作 ---
function batchMark(verdict) {
    const v = loadVerdicts();
    _allSkills.forEach(s => {
        if (verdict === 'remove' && s.total_calls === 0) v[s.name] = 'remove';
        if (verdict === 'keep' && s.total_calls > 0) v[s.name] = 'keep';
    });
    localStorage.setItem('skill-verdicts', JSON.stringify(v));
    filterSkills();
}

function clearVerdicts() {
    localStorage.removeItem('skill-verdicts');
    filterSkills();
}

init();
