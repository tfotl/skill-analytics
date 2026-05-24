const API = '';

async function fetchJSON(url) {
    const res = await fetch(API + url);
    return res.json();
}

async function init() {
    try {
        const [overview, skills, timeline, projects] = await Promise.all([
            fetchJSON('/api/overview'),
            fetchJSON('/api/skills'),
            fetchJSON('/api/timeline'),
            fetchJSON('/api/projects'),
        ]);

        renderOverview(overview);
        renderTimeline(timeline);
        renderSkills(skills);
        renderProjects(projects);
    } catch (err) {
        document.body.innerHTML += `<p class="loading">加载失败: ${err.message}</p>`;
    }
}

function renderOverview(o) {
    document.getElementById('total-events').textContent = o.total_events;
    document.getElementById('skills-used').textContent = o.unique_skills_used;
    document.getElementById('skills-installed').textContent = o.unique_skills_installed;
    document.getElementById('skills-unused').textContent = o.unused_skills_count;
    document.getElementById('total-projects').textContent = o.total_projects;
}

function renderTimeline(data) {
    const ctx = document.getElementById('timeline-chart').getContext('2d');
    const labels = Object.keys(data);
    const values = Object.values(data);
    if (window._timelineChart) window._timelineChart.destroy();
    window._timelineChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels,
            datasets: [{
                label: 'Skill 调用次数',
                data: values,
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

function renderSkills(skills) {
    const tbody = document.getElementById('skills-body');
    const verdicts = loadVerdicts();
    tbody.innerHTML = skills.map(s => {
        const sourceBadges = Object.entries(s.sources || {})
            .map(([k, v]) => `<span class="badge ${k}">${k} (${v})</span>`).join('');
        const verdict = verdicts[s.name] || '';
        const verdictTag = verdict === 'keep' ? '<span class="tag-keep">保留</span>'
                         : verdict === 'remove' ? '<span class="tag-remove">删除</span>' : '';
        const rowClass = s.total_calls === 0 ? 'class="unused"' : '';
        return `<tr ${rowClass}>
            <td>${s.name}${verdictTag}</td>
            <td>${s.total_calls}</td>
            <td>${s.first_used ? s.first_used.slice(0, 10) : '-'}</td>
            <td>${s.last_used ? s.last_used.slice(0, 10) : '-'}</td>
            <td>${sourceBadges || '-'}</td>
            <td>
                <button class="btn btn-keep" onclick="setVerdict('${s.name}','keep')">保留</button>
                <button class="btn btn-remove" onclick="setVerdict('${s.name}','remove')">删除</button>
            </td>
        </tr>`;
    }).join('');
}

function renderProjects(projects) {
    const tbody = document.getElementById('projects-body');
    const entries = Object.entries(projects);
    tbody.innerHTML = entries.map(([name, count]) =>
        `<tr><td>${name}</td><td>${count}</td></tr>`
    ).join('');
}

function loadVerdicts() {
    try { return JSON.parse(localStorage.getItem('skill-verdicts') || '{}'); } catch { return {}; }
}

function setVerdict(name, verdict) {
    const v = loadVerdicts();
    v[name] = verdict;
    localStorage.setItem('skill-verdicts', JSON.stringify(v));
    init();
}

async function refresh() {
    document.getElementById('skills-body').innerHTML = '<tr><td colspan="6" class="loading">正在刷新...</td></tr>';
    await fetchJSON('/api/refresh');
    init();
}

init();
