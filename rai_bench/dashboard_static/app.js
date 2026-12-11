const envStatus = document.getElementById('envStatus');
const envChecks = document.getElementById('envChecks');
const runsEl = document.getElementById('runs');
const resultsEl = document.getElementById('results');
const formMessage = document.getElementById('formMessage');
const modelListEl = document.getElementById('modelList');
const modelSummaryEl = document.getElementById('modelSummary');
const batchMessage = document.getElementById('batchMessage');
const sdkListEl = document.getElementById('sdkList');
const activeSdkLabel = document.getElementById('activeSdkLabel');
const vlmInputs = document.getElementById('vlmInputs');
const uploadMessage = document.getElementById('uploadMessage');
const batchSummaryEl = document.getElementById('batchSummary');
const flowLogsEl = document.getElementById('flowLogs');
const exportMessage = document.getElementById('exportMessage');
const resultCountEl = document.getElementById('resultCount');
const HIDDEN_RESULTS_KEY = 'rai-bench-hidden-attempts';
const DISMISSED_RUNS_KEY = 'rai-bench-dismissed-runs';
let modelCatalog = { testable_npu_models: [], groups: {} };
let resultRows = [];
let sdkInitialized = false;
let modelPage = 1;
let runPage = 1;
let resultPage = 1;
const selectedModelIds = new Set();
let latestRuns = [];
const ACTIVE_RUN_STATUSES = ['queued', 'checking', 'running', 'cancelling'];

function loadDismissedRunIds() {
  try {
    return new Set(JSON.parse(localStorage.getItem(DISMISSED_RUNS_KEY) || '[]'));
  } catch {
    return new Set();
  }
}

function saveDismissedRunIds(ids) {
  localStorage.setItem(DISMISSED_RUNS_KEY, JSON.stringify([...ids]));
}

const dismissedRunIds = loadDismissedRunIds();
const AUTO_RUNNERS = {
  auto_functional: ['vlm_run', 'model_chat'],
  auto_performance: ['vlm_benchmark', 'model_benchmark', 'model_chat'],
};
const TEST_PROFILES = {
  debug: { promptTokens: 1024, outputTokens: 128, repeats: 1, warmups: 1 },
  standard: { promptTokens: 1024, outputTokens: 128, repeats: 5, warmups: 1 },
  'long-context': { promptTokens: 16000, outputTokens: 128, repeats: 3, warmups: 1 },
};
/** @type {{label: string, prompt_tokens: number, output_tokens: number, repeats: number, warmups: number}[]} */
let customTokenGroups = [];
let serverSupportsMultiTokenGroups = false;
let serverApiVersion = '';

async function fetchJson(url, options) {
  const response = await fetch(url, options);
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || response.statusText);
  }
  return data;
}

function logUiEvent(action, detail = {}) {
  fetch('/api/events', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action, detail }),
  }).catch(() => {
    // Logging must never block the dashboard workflow.
  });
}

function renderEnvironment(data) {
  envStatus.textContent = data.ready ? 'Environment is ready. You can start testing.' : `Environment blocked: ${data.blockers.join(', ')}`;
  envStatus.className = `status ${data.ready ? 'ready' : 'blocked'}`;
  envChecks.innerHTML = data.checks.map((check) => `
    <div class="check">
      <strong class="${check.status}">${check.status.toUpperCase()}</strong>
      ${check.name}
      <div class="muted">${check.message}</div>
    </div>
  `).join('');
}

async function refreshEnvironment() {
  try {
    const runner = resolveCurrentRunner();
    const sdkVersion = document.getElementById('sdkVersion').value;
    renderEnvironment(await fetchJson(`/api/environment?sdk_version=${encodeURIComponent(sdkVersion)}&runner=${encodeURIComponent(runner)}`));
  } catch (error) {
    envStatus.textContent = error.message;
    envStatus.className = 'status failed';
  }
}

function renderSdks(sdks) {
  sdkListEl.innerHTML = sdks.map((sdk) => {
    const runners = Object.entries(sdk.runners || {})
      .map(([name, status]) => `<span class="tag">${name}: ${status}</span>`)
      .join(' ');
    const installers = (sdk.installers || []).map((item) => item.split(/[\\/]/).pop()).join(', ');
    return `
      <div class="run">
        <div><strong>RyzenAI ${sdk.sdk_version}</strong> <span class="${sdk.status}">${sdk.status}</span></div>
        <div class="muted">OGA ${sdk.oga_version} | ${sdk.install_path || 'not installed'}</div>
        <div>${runners}</div>
        ${installers ? `<div class="muted">Local installers: ${installers}</div>` : ''}
        ${(sdk.blockers || []).length ? `<div class="failed">Blockers: ${sdk.blockers.join(', ')}</div>` : ''}
      </div>
    `;
  }).join('') || '<p class="muted">No SDK configuration found.</p>';
}

async function refreshSdks() {
  try {
    const data = await fetchJson('/api/sdks');
    const sdks = data.sdks || [];
    renderSdks(sdks);
    if (!sdkInitialized && sdks.length) {
      const readySdks = sdks.filter((sdk) => sdk.status === 'ready');
      const selected = (readySdks.length ? readySdks : sdks)
        .sort((left, right) => String(right.sdk_version).localeCompare(String(left.sdk_version), undefined, { numeric: true }))[0];
      document.getElementById('sdkVersion').value = selected.sdk_version;
      sdkInitialized = true;
      applySdkDefaults();
      await refreshEnvironment();
      await refreshModels();
    }
  } catch (error) {
    sdkListEl.innerHTML = `<p class="failed">${error.message}</p>`;
  }
}

function visibleRuns(runs) {
  return (runs || []).filter((run) => run.job_id && !dismissedRunIds.has(run.job_id));
}

function runPageSize() {
  return Number(document.getElementById('runPageSize').value) || 10;
}

function pagedRuns(runs) {
  const size = runPageSize();
  const totalPages = Math.max(1, Math.ceil(runs.length / size) || 1);
  if (runPage > totalPages) {
    runPage = totalPages;
  }
  if (runPage < 1) {
    runPage = 1;
  }
  const start = (runPage - 1) * size;
  return {
    pageRuns: runs.slice(start, start + size),
    totalPages,
    start,
    size,
  };
}

function renderRunPager(total, totalPages) {
  const info = document.getElementById('runPageInfo');
  const prev = document.getElementById('runPrevPage');
  const next = document.getElementById('runNextPage');
  const size = runPageSize();
  const from = total === 0 ? 0 : (runPage - 1) * size + 1;
  const to = Math.min(runPage * size, total);
  info.textContent = `第 ${runPage} / ${totalPages} 页，显示 ${from}-${to} / 共 ${total}`;
  prev.disabled = runPage <= 1;
  next.disabled = runPage >= totalPages || total === 0;
}

function renderRuns(runs) {
  latestRuns = Array.isArray(runs) ? runs : [];
  const logScroll = {};
  const openDetails = {};
  document.querySelectorAll('.job-log[data-job-id]').forEach((log) => {
    logScroll[log.dataset.jobId] = log.scrollTop;
  });
  document.querySelectorAll('.run[data-job-id] .run-details').forEach((details) => {
    const runEl = details.closest('.run[data-job-id]');
    if (runEl && runEl.dataset.jobId) {
      openDetails[runEl.dataset.jobId] = details.open;
    }
  });
  const rows = visibleRuns(latestRuns);
  const { pageRuns, totalPages } = pagedRuns(rows);
  runsEl.innerHTML = pageRuns.map((run) => `
    <div class="run" data-job-id="${escapeHtml(run.job_id)}">
      <div><strong>${escapeHtml(run.repo_id)}</strong> <span class="${run.status}">${escapeHtml(run.status)}</span> <span class="tag">${escapeHtml(run.mode || 'test')}</span>${run.group_label ? ` <span class="tag">${escapeHtml(run.group_label)}</span>` : ''}</div>
      <div class="muted">${escapeHtml(run.runner)} ${run.prompt_tokens}+${run.output_tokens}${run.group_label ? ` (${escapeHtml(run.group_label)})` : ''}</div>
      ${run.error ? `<div class="failed">${escapeHtml(run.error)}</div>` : ''}
      <div class="muted">${escapeHtml((run.events || []).slice(-1).join('') || '')}</div>
      <div class="actions dual-actions run-actions">
        ${ACTIVE_RUN_STATUSES.includes(run.status) ? `<button class="secondary cancel-run" data-job-id="${escapeHtml(run.job_id)}" type="button">停止</button>` : ''}
        <button class="secondary delete-run" data-job-id="${escapeHtml(run.job_id)}" type="button">删除</button>
      </div>
      <details class="run-details" data-job-id="${escapeHtml(run.job_id)}" ${openDetails[run.job_id] ? 'open' : ''}>
        <summary>查看详情</summary>
        ${run.run_id ? `<div class="muted">run id: ${escapeHtml(run.run_id)}</div>` : ''}
        ${run.model_dir ? `<div class="muted" title="${escapeHtml(run.model_dir)}">model dir: ${escapeHtml(shortPath(run.model_dir, 72))}</div>` : ''}
        ${run.flow_log ? `<div class="muted">flow log: ${escapeHtml(run.flow_log)}</div>` : ''}
        <div class="muted">${escapeHtml((run.events || []).slice(-3).join(' | '))}</div>
        ${(run.logs || []).length ? `<pre class="job-log" data-job-id="${escapeHtml(run.job_id)}">${escapeHtml((run.logs || []).join('\n'))}</pre>` : ''}
        ${renderRunArtifacts(run)}
      </details>
    </div>
  `).join('') || '<p class="muted">当前没有 Run Status 记录。</p>';
  document.querySelectorAll('.job-log[data-job-id]').forEach((log) => {
    if (Object.prototype.hasOwnProperty.call(logScroll, log.dataset.jobId)) {
      log.scrollTop = logScroll[log.dataset.jobId];
    }
  });
  renderRunPager(rows.length, totalPages);
  renderBatchSummary(rows);
}

async function refreshLogPaths() {
  try {
    const paths = await fetchJson('/api/logs');
    serverSupportsMultiTokenGroups = Boolean(paths.features && paths.features.multi_token_groups);
    serverApiVersion = String((paths.features && paths.features.api_version) || '');
    const flowTail = String(paths.flow_tail || '').trim();
    const keepBottom = flowLogsEl.dataset.stickBottom !== '0';
    flowLogsEl.innerHTML = `
      <div class="run">
        <div><strong>实时流程（最近片段）</strong></div>
        <pre class="job-log" id="flowTailLog">${escapeHtml(flowTail || '暂无流程日志。启动下载/测试后会在这里和 PowerShell 窗口同步出现。')}</pre>
      </div>
      <div class="run">
        <div><strong>Readable Flow Log</strong></div>
        <div class="muted">${escapeHtml(paths.flow_log || '')}</div>
      </div>
      <div class="run">
        <div><strong>Structured Event JSONL</strong></div>
        <div class="muted">${escapeHtml(paths.event_log || '')}</div>
      </div>
      <div class="run">
        <div><strong>Per-Run Flow Log Directory</strong></div>
        <div class="muted">${escapeHtml(paths.job_flow_root || '')}</div>
      </div>
    `;
    const tailEl = document.getElementById('flowTailLog');
    if (tailEl && keepBottom) {
      tailEl.scrollTop = tailEl.scrollHeight;
    }
  } catch (error) {
    flowLogsEl.innerHTML = `<p class="failed">${error.message}</p>`;
  }
}

async function cancelRun(jobId) {
  logUiEvent('cancel_run_clicked', { job_id: jobId });
  await fetchJson(`/api/runs/${encodeURIComponent(jobId)}/cancel`, { method: 'POST' });
  await refreshRuns();
}

function dismissRuns(jobIds) {
  jobIds.forEach((jobId) => {
    if (jobId) {
      dismissedRunIds.add(jobId);
    }
  });
  saveDismissedRunIds(dismissedRunIds);
  renderRuns(latestRuns);
}

async function deleteRunOnServer(jobId) {
  await fetchJson(`/api/runs/${encodeURIComponent(jobId)}/delete`, { method: 'POST' });
}

async function deleteRun(jobId) {
  const runsMessage = document.getElementById('runsMessage');
  logUiEvent('delete_run_clicked', { job_id: jobId });
  dismissRuns([jobId]);
  try {
    await deleteRunOnServer(jobId);
    runsMessage.textContent = '已永久删除这条记录（刷新也不会回来）';
  } catch (error) {
    runsMessage.textContent = `已从网页移除并记住；后台删除失败：${error.message}`;
  }
}

async function clearFinishedRuns() {
  const runsMessage = document.getElementById('runsMessage');
  const finishedIds = latestRuns
    .filter((run) => !ACTIVE_RUN_STATUSES.includes(run.status))
    .map((run) => run.job_id)
    .filter(Boolean);
  if (!finishedIds.length) {
    runsMessage.textContent = '没有已完成的记录可清空';
    return;
  }
  logUiEvent('clear_finished_runs_clicked', { count: finishedIds.length });
  dismissRuns(finishedIds);
  try {
    const result = await fetchJson('/api/runs/clear-finished', { method: 'POST' });
    runsMessage.textContent = `已永久清空 ${result.deleted_jobs} 条已完成记录`;
  } catch (error) {
    // 兜底：逐条删除，尽量让刷新后也不回来
    let deleted = 0;
    for (const jobId of finishedIds) {
      try {
        await deleteRunOnServer(jobId);
        deleted += 1;
      } catch (_) {
        // keep dismissed locally
      }
    }
    runsMessage.textContent = `已清空显示；服务端删除 ${deleted}/${finishedIds.length}。${error.message}`;
  }
}

async function clearAllDisplayedRuns() {
  const runsMessage = document.getElementById('runsMessage');
  const allIds = latestRuns.map((run) => run.job_id).filter(Boolean);
  if (!allIds.length) {
    runsMessage.textContent = '当前没有可清空的记录';
    return;
  }
  logUiEvent('clear_all_runs_clicked', { count: allIds.length });
  dismissRuns(allIds);
  try {
    const result = await fetchJson('/api/runs/clear-all', { method: 'POST' });
    runsMessage.textContent = `已永久清空全部 ${result.deleted_jobs} 条记录（刷新也不会回来）`;
  } catch (error) {
    let deleted = 0;
    for (const jobId of allIds) {
      try {
        await deleteRunOnServer(jobId);
        deleted += 1;
      } catch (_) {
        // keep dismissed locally
      }
    }
    runsMessage.textContent = `已清空显示；服务端删除 ${deleted}/${allIds.length}。${error.message}`;
  }
}

function shortPath(value, maxLength = 64) {
  const text = String(value || '');
  if (text.length <= maxLength) {
    return text;
  }
  const keep = Math.max(12, Math.floor((maxLength - 3) / 2));
  return `${text.slice(0, keep)}...${text.slice(-keep)}`;
}

function renderRunArtifacts(run) {
  const records = run.records || [];
  const links = [];
  records.forEach((record) => {
    const artifacts = record.artifacts || {};
    if (artifacts.stdout_log) {
      links.push(`<span class="tag">stdout: ${artifacts.stdout_log}</span>`);
    }
    if (artifacts.stderr_log) {
      links.push(`<span class="tag">stderr: ${artifacts.stderr_log}</span>`);
    }
  });
  return links.length ? `<div class="artifacts">${links.join(' ')}</div>` : '';
}

function renderBatchSummary(runs) {
  const counts = runs.reduce((acc, run) => {
    acc[run.status] = (acc[run.status] || 0) + 1;
    return acc;
  }, {});
  const parts = Object.entries(counts).map(([status, count]) => `${status}: ${count}`);
  batchSummaryEl.textContent = parts.length ? `Run summary: ${parts.join(' | ')}` : '';
}

function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>"']/g, (char) => ({
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#39;',
  }[char]));
}

function hiddenAttempts() {
  try {
    return new Set(JSON.parse(localStorage.getItem(HIDDEN_RESULTS_KEY) || '[]'));
  } catch {
    return new Set();
  }
}

function saveHiddenAttempts(attempts) {
  localStorage.setItem(HIDDEN_RESULTS_KEY, JSON.stringify([...attempts]));
}

function resultKey(item) {
  const dashboard = item.dashboard || {};
  return [
    dashboard.cpu || dashboard.platform || '',
    dashboard.version || '',
    dashboard.model || '',
    dashboard.mode || '',
    dashboard.prompt,
    dashboard.output,
  ].join('|');
}

function visibleResults(results) {
  const hidden = hiddenAttempts();
  const filter = document.getElementById('resultFilter').value.trim().toLowerCase();
  const latestOnly = document.getElementById('latestOnly').checked;
  const filtered = results.filter((item) => {
    const attemptId = (item.record || {}).attempt_id || '';
    if (attemptId && hidden.has(attemptId)) {
      return false;
    }
    if (!filter) {
      return true;
    }
    const dashboard = item.dashboard || {};
    const record = item.record || {};
    const haystack = `${dashboard.cpu || ''} ${dashboard.model || ''} ${dashboard.mode || ''} ${record.runner || ''} ${record.sdk_version || ''} ${record.status || ''}`.toLowerCase();
    return haystack.includes(filter);
  });
  if (!latestOnly) {
    return filtered;
  }
  const seen = new Set();
  return filtered.filter((item) => {
    const record = item.record || {};
    if (record.status !== 'pass') {
      return false;
    }
    const key = resultKey(item);
    if (seen.has(key)) {
      return false;
    }
    seen.add(key);
    return true;
  });
}

function resultPageSize() {
  return Number(document.getElementById('resultPageSize').value) || 10;
}

function pagedResults(rows) {
  const size = resultPageSize();
  const totalPages = Math.max(1, Math.ceil(rows.length / size) || 1);
  if (resultPage > totalPages) {
    resultPage = totalPages;
  }
  if (resultPage < 1) {
    resultPage = 1;
  }
  const start = (resultPage - 1) * size;
  return {
    pageRows: rows.slice(start, start + size),
    totalPages,
    start,
    size,
  };
}

function renderResultPager(total, totalPages) {
  const info = document.getElementById('resultPageInfo');
  const prev = document.getElementById('resultPrevPage');
  const next = document.getElementById('resultNextPage');
  const size = resultPageSize();
  const from = total === 0 ? 0 : (resultPage - 1) * size + 1;
  const to = Math.min(resultPage * size, total);
  info.textContent = `第 ${resultPage} / ${totalPages} 页，显示 ${from}-${to} / 共 ${total}`;
  prev.disabled = resultPage <= 1;
  next.disabled = resultPage >= totalPages || total === 0;
}

function renderResults(results) {
  const checked = new Set(
    [...document.querySelectorAll('.result-row-check:checked')].map((box) => box.value),
  );
  const rows = visibleResults(results);
  const { pageRows, totalPages } = pagedResults(rows);
  const hiddenCount = hiddenAttempts().size;
  resultCountEl.textContent = `当前 ${rows.length} 行，已隐藏 ${hiddenCount} 行`;
  renderResultPager(rows.length, totalPages);
  resultsEl.innerHTML = pageRows.map((item) => {
    const dashboard = item.dashboard || {};
    const record = item.record || {};
    const attemptId = record.attempt_id || '';
    const checkedAttr = checked.has(attemptId) ? 'checked' : '';
    const testedAt = dashboard.testedAt || record.created_at || '';
    return `
      <tr>
        <td><input class="result-check result-row-check" type="checkbox" value="${escapeHtml(attemptId)}" ${checkedAttr}></td>
        <td>${escapeHtml(testedAt || '-')}</td>
        <td>${escapeHtml(dashboard.cpu || dashboard.platform || '未识别')}</td>
        <td>${escapeHtml(dashboard.version || '')}</td>
        <td>${escapeHtml(dashboard.model || '')}</td>
        <td>${escapeHtml(dashboard.mode || '')}</td>
        <td>${escapeHtml(dashboard.prompt)}</td>
        <td>${escapeHtml(dashboard.output)}</td>
        <td>${escapeHtml(dashboard.ttft)}</td>
        <td>${escapeHtml(dashboard.tokenSpeed)}</td>
        <td>${escapeHtml(dashboard.e2e)}</td>
        <td>${escapeHtml(dashboard.memory)}</td>
        <td>${escapeHtml(record.status || dashboard.status || '')}</td>
      </tr>
    `;
  }).join('') || '<tr><td colspan="13">没有可显示的结果</td></tr>';
  document.getElementById('resultSelectAll').checked = false;
}

function csvCell(value) {
  const text = String(value ?? '');
  if (/[",\n]/.test(text)) {
    return `"${text.replace(/"/g, '""')}"`;
  }
  return text;
}

function exportVisibleTable() {
  const rows = visibleResults(resultRows);
  const header = ['Tested At', 'CPU', 'SDK', 'Model', 'Mode', 'Prompt', 'Output', 'TTFT(s)', 'Token/s', 'E2E(s)', 'Memory(GB)', 'Status'];
  const lines = [header.join(',')];
  rows.forEach((item) => {
    const dashboard = item.dashboard || {};
    const record = item.record || {};
    lines.push([
      dashboard.testedAt || record.created_at || '',
      dashboard.cpu || dashboard.platform || '未识别',
      dashboard.version || '',
      dashboard.model || '',
      dashboard.mode || '',
      dashboard.prompt,
      dashboard.output,
      dashboard.ttft,
      dashboard.tokenSpeed,
      dashboard.e2e,
      dashboard.memory,
      record.status || dashboard.status || '',
    ].map(csvCell).join(','));
  });
  const blob = new Blob([`\uFEFF${lines.join('\n')}\n`], { type: 'text/csv;charset=utf-8' });
  const link = document.createElement('a');
  link.href = URL.createObjectURL(blob);
  link.download = 'ryzenai-results.csv';
  link.click();
  URL.revokeObjectURL(link.href);
  exportMessage.textContent = `已导出当前表格 ${rows.length} 行`;
  logUiEvent('export_visible_clicked', { record_count: rows.length });
}

function hideSelectedResults() {
  const selected = [...document.querySelectorAll('.result-row-check:checked')].map((box) => box.value).filter(Boolean);
  if (!selected.length) {
    exportMessage.textContent = '先勾选要隐藏的行';
    return;
  }
  const hidden = hiddenAttempts();
  selected.forEach((attemptId) => hidden.add(attemptId));
  saveHiddenAttempts(hidden);
  exportMessage.textContent = `已隐藏 ${selected.length} 行`;
  renderResults(resultRows);
}

async function deleteSelectedResults() {
  const selected = [...document.querySelectorAll('.result-row-check:checked')].map((box) => box.value).filter(Boolean);
  if (!selected.length) {
    exportMessage.textContent = '先勾选要删除的记录';
    return;
  }
  if (!window.confirm(`确认从历史里删除 ${selected.length} 条结果？此操作不可恢复。`)) {
    return;
  }
  logUiEvent('delete_results_clicked', { count: selected.length });
  exportMessage.textContent = '正在删除...';
  try {
    const result = await fetchJson('/api/results/delete', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ attempt_ids: selected }),
    });
    const hidden = hiddenAttempts();
    selected.forEach((attemptId) => hidden.delete(attemptId));
    saveHiddenAttempts(hidden);
    exportMessage.textContent = `已删除 ${result.deleted_count} 条记录`;
    await refreshResults();
  } catch (error) {
    exportMessage.textContent = error.message;
  }
}

function restoreHiddenResults() {
  saveHiddenAttempts(new Set());
  exportMessage.textContent = '已恢复隐藏行';
  renderResults(resultRows);
}

async function refreshRuns() {
  const data = await fetchJson('/api/runs');
  renderRuns(data.runs);
  await refreshResults();
  const hasDownloadActivity = (data.runs || []).some((run) => run.mode === 'download' && ['completed', 'failed', 'running'].includes(run.status));
  if (hasDownloadActivity) {
    await refreshModels();
  }
}

async function refreshModels() {
  const version = document.getElementById('sdkVersion').value;
  const promptTokens = Number(document.getElementById('promptTokens').value);
  const outputTokens = Number(document.getElementById('outputTokens').value);
  try {
    modelCatalog = await fetchJson(`/api/models?version=${encodeURIComponent(version)}&prompt_tokens=${promptTokens}&output_tokens=${outputTokens}`);
    renderModels(modelCatalog);
  } catch (error) {
    modelSummaryEl.textContent = error.message;
  }
}

function modelPageSize() {
  return Number(document.getElementById('modelPageSize').value) || 20;
}

function pagedModels(models) {
  const size = modelPageSize();
  const totalPages = Math.max(1, Math.ceil(models.length / size) || 1);
  if (modelPage > totalPages) {
    modelPage = totalPages;
  }
  if (modelPage < 1) {
    modelPage = 1;
  }
  const start = (modelPage - 1) * size;
  return {
    pageModels: models.slice(start, start + size),
    totalPages,
    start,
    size,
  };
}

function renderModelPager(total, totalPages) {
  const info = document.getElementById('modelPageInfo');
  const prev = document.getElementById('modelPrevPage');
  const next = document.getElementById('modelNextPage');
  const size = modelPageSize();
  const from = total === 0 ? 0 : (modelPage - 1) * size + 1;
  const to = Math.min(modelPage * size, total);
  info.textContent = `第 ${modelPage} / ${totalPages} 页，显示 ${from}-${to} / 共 ${total}`;
  prev.disabled = modelPage <= 1;
  next.disabled = modelPage >= totalPages;
}

function formatContextLimit(limit) {
  const value = Number(limit);
  if (!Number.isFinite(value) || value <= 0) {
    return '未知';
  }
  if (value % 1024 === 0) {
    return `${value / 1024}K`;
  }
  if (value >= 1000 && value % 1000 === 0) {
    return `${value / 1000}K`;
  }
  return String(value);
}

function renderModels(data) {
  const models = filteredModels(data.models || data.testable_npu_models || []);
  const version = document.getElementById('sdkVersion').value;
  const { pageModels, totalPages } = pagedModels(models);
  modelSummaryEl.textContent = `RyzenAI ${version}: ${models.length} visible models, catalog: ${data.catalog_path}`;
  modelListEl.innerHTML = pageModels.map((model) => {
    const ctxLabel = formatContextLimit(model.context_limit);
    const ctxTitle = model.context_limit
      ? `最大支持上下文 ${model.context_limit} tokens`
      : '最大支持上下文未知';
    const fitWarn = model.token_fit === false
      ? '<span class="tag tag-warn" title="当前 Prompt+Output 可能超出该模型上限，运行时会自动压短">超限将钳制</span>'
      : '';
    return `
    <label class="model-row">
      <input type="checkbox" class="model-check" value="${escapeHtml(model.repo_id)}" data-collection="${escapeHtml(model.collection)}" ${selectedModelIds.has(model.repo_id) ? 'checked' : ''}>
      <span>
        <strong>${escapeHtml(model.repo_id)}</strong>
        <span class="tag tag-context" title="${escapeHtml(ctxTitle)}">最大上下文 ${escapeHtml(ctxLabel)}</span>
        <span class="tag">${escapeHtml(model.collection)}</span>
        <span class="tag">${escapeHtml(model.model_type || 'llm')}</span>
        <span class="tag">${escapeHtml((model.supported_runners || []).join(', '))}</span>
        ${fitWarn}
        <span class="${model.downloaded ? 'pass' : 'queued'}">${model.downloaded ? '已下载' : '未下载'}</span>
        <span class="model-path" title="${escapeHtml(model.local_dir || '')}">${escapeHtml(shortPath(model.local_dir || ''))}</span>
      </span>
    </label>
  `;
  }).join('') || '<p class="muted">No visible models. Refresh the catalog first.</p>';
  renderModelPager(models.length, totalPages);
  updateSelectedCount();
  syncTestControls();
}

function updateSelectedCount() {
  const count = selectedModelIds.size;
  const selectedCountEl = document.getElementById('selectedCount');
  const downloadBtn = document.getElementById('startBatchDownload');
  const testBtn = document.getElementById('startBatch');
  selectedCountEl.textContent = `已选 ${count} 个模型`;
  downloadBtn.textContent = `下载选中模型 (${count})`;
  testBtn.textContent = `测试选中模型 (${count})`;
  updateTokenGroupSummary();
}

function filteredModels(models) {
  const typeFilter = document.getElementById('modelTypeFilter').value;
  const downloadedFilter = document.getElementById('downloadedFilter').value;
  const testableFilter = document.getElementById('testableFilter').value;
  const search = document.getElementById('modelSearch').value.trim().toLowerCase();
  return models.filter((model) => {
    if (typeFilter && model.model_type !== typeFilter) {
      return false;
    }
    if (downloadedFilter === 'downloaded' && !model.downloaded) {
      return false;
    }
    if (downloadedFilter === 'missing' && model.downloaded) {
      return false;
    }
    if (testableFilter === 'testable' && !model.testable) {
      return false;
    }
    if (testableFilter === 'blocked' && model.testable) {
      return false;
    }
    if (search) {
      return `${model.repo_id} ${model.collection} ${(model.supported_runners || []).join(' ')}`.toLowerCase().includes(search);
    }
    return true;
  });
}

function applySdkDefaults() {
  const version = document.getElementById('sdkVersion').value;
  const runner = document.getElementById('runner');
  document.getElementById('testKind').value = 'auto_performance';
  activeSdkLabel.textContent = `Active SDK: RyzenAI ${version}`;
  if (version === '1.9.0') {
    runner.value = 'model_benchmark';
    document.getElementById('modelInput').value = 'amd/Llama-3.2-1B_rai_1.9.0_npu';
    document.getElementById('promptTokens').value = 1024;
    document.getElementById('outputTokens').value = 128;
    document.getElementById('repeats').value = 1;
    document.getElementById('warmups').value = 1;
    document.getElementById('testProfile').value = 'custom';
  } else if (version === '1.8.0') {
    runner.value = 'model_benchmark';
    document.getElementById('modelInput').value = 'amd/Qwen3-1.7B_rai_1.8.0_npu_16K';
    document.getElementById('promptTokens').value = 1024;
    document.getElementById('outputTokens').value = 128;
    document.getElementById('repeats').value = 1;
    document.getElementById('warmups').value = 1;
    document.getElementById('testProfile').value = 'custom';
  } else {
    runner.value = 'model_benchmark';
    document.getElementById('modelInput').value = 'amd/Qwen2.5_3B_Instruct_rai_1.7.1_npu_4K';
    document.getElementById('promptTokens').value = 1024;
    document.getElementById('outputTokens').value = 128;
    document.getElementById('repeats').value = 1;
    document.getElementById('warmups').value = 1;
    document.getElementById('testProfile').value = 'custom';
  }
  syncTestControls();
}

function updateVlmInputs() {
  const runner = document.getElementById('runner').value;
  vlmInputs.style.display = runner.startsWith('vlm_') ? 'grid' : 'none';
}

function normalizeRepoInput(value) {
  const text = value.trim();
  try {
    const url = new URL(text);
    if (url.hostname === 'huggingface.co') {
      const parts = url.pathname.split('/').filter(Boolean);
      if (parts.length >= 2) {
        return `${parts[0]}/${parts[1]}`;
      }
    }
  } catch (_) {
    // Plain repo id input is expected in normal use.
  }
  return text.split('?')[0].replace(/\/$/, '');
}

function catalogModels() {
  return modelCatalog.models || modelCatalog.testable_npu_models || [];
}

function selectedCatalogModel() {
  const repoId = normalizeRepoInput(document.getElementById('modelInput').value);
  return catalogModels().find((model) => model.repo_id === repoId);
}

function fallbackRunnersForInput() {
  const repoId = normalizeRepoInput(document.getElementById('modelInput').value).toLowerCase();
  if (repoId.includes('-vl-') || repoId.includes('_vl_') || repoId.includes('videochat') || repoId.includes('internvideo')) {
    return ['vlm_run', 'vlm_benchmark'];
  }
  return ['model_chat', 'model_benchmark'];
}

function modelForRepo(repoId) {
  return catalogModels().find((model) => model.repo_id === normalizeRepoInput(repoId));
}

function repoLooksVlm(repoId) {
  const lowered = normalizeRepoInput(repoId).toLowerCase();
  return lowered.includes('-vl-') || lowered.includes('_vl_') || lowered.includes('videochat') || lowered.includes('internvideo');
}

function modelRequiresImage(repoId) {
  const model = modelForRepo(repoId);
  if (model && Array.isArray(model.input_modalities)) {
    return model.input_modalities.includes('image');
  }
  if (model && Array.isArray(model.supported_runners)) {
    return model.supported_runners.some((runner) => runner.startsWith('vlm_'));
  }
  return repoLooksVlm(repoId);
}

function preferredRunnerForKind(kind, model) {
  if (!AUTO_RUNNERS[kind]) {
    return document.getElementById('runner').value;
  }
  const supported = model && model.supported_runners && model.supported_runners.length
    ? model.supported_runners
    : fallbackRunnersForInput();
  return AUTO_RUNNERS[kind].find((candidate) => supported.includes(candidate)) || supported[0] || document.getElementById('runner').value;
}

function resolveCurrentRunner() {
  const kind = document.getElementById('testKind').value;
  return preferredRunnerForKind(kind, selectedCatalogModel());
}

function payloadRunner() {
  const kind = document.getElementById('testKind').value;
  return kind === 'manual' ? document.getElementById('runner').value : kind;
}

function batchActualRunner(models) {
  const kind = document.getElementById('testKind').value;
  if (kind === 'manual') {
    return document.getElementById('runner').value;
  }
  if (models.some((repoId) => modelRequiresImage(repoId))) {
    return kind === 'auto_performance' ? 'vlm_benchmark' : 'vlm_run';
  }
  return resolveCurrentRunner();
}

function syncTestControls() {
  const kind = document.getElementById('testKind').value;
  const runner = document.getElementById('runner');
  const startRun = document.getElementById('startRun');
  const startDownload = document.getElementById('startDownload');
  const model = selectedCatalogModel();
  const statusEl = document.getElementById('modelDownloadStatus');
  runner.disabled = kind !== 'manual';
  if (kind !== 'manual') {
    runner.value = resolveCurrentRunner();
  }
  if (model) {
    const badge = model.downloaded ? '已下载' : '未下载';
    statusEl.innerHTML = `<strong class="${model.downloaded ? 'pass' : 'queued'}">${badge}</strong> ${escapeHtml(model.repo_id)}<div class="model-path" title="${escapeHtml(model.local_dir || '')}">${escapeHtml(shortPath(model.local_dir || '', 72))}</div>`;
    startRun.disabled = !model.downloaded;
    startRun.title = model.downloaded ? '' : '请先下载模型';
    startDownload.textContent = model.downloaded ? '已下载' : '下载模型';
    startDownload.disabled = Boolean(model.downloaded);
    startDownload.title = model.downloaded ? '本地已有完整模型，可直接点开始测试' : '';
  } else {
    const repoId = normalizeRepoInput(document.getElementById('modelInput').value);
    statusEl.textContent = repoId
      ? `模型不在当前 catalog：${repoId}。仍可尝试下载到 models/ryzenai/<sdk>/ 目录。`
      : '选择模型后显示下载路径与状态。';
    startRun.disabled = false;
    startRun.title = '';
    startDownload.textContent = '下载模型';
    startDownload.disabled = false;
    startDownload.title = '';
  }
  startRun.textContent = '开始测试';
  if (kind === 'auto_performance') {
    if (Number(document.getElementById('repeats').value) < 1) {
      document.getElementById('repeats').value = 5;
    }
    if (Number(document.getElementById('warmups').value) < 0) {
      document.getElementById('warmups').value = 1;
    }
  }
  updateVlmInputs();
}

function applyPerformanceDefaults() {
  document.getElementById('testProfile').value = 'custom';
}

function applyProfile(profileName) {
  const profile = TEST_PROFILES[profileName];
  if (!profile) {
    return;
  }
  document.getElementById('promptTokens').value = profile.promptTokens;
  document.getElementById('outputTokens').value = profile.outputTokens;
  document.getElementById('repeats').value = profile.repeats;
  document.getElementById('warmups').value = profile.warmups;
  updateTokenGroupSummary();
}

function currentCustomTokenGroup(promptOverride) {
  const promptTokens = promptOverride == null
    ? Number(document.getElementById('promptTokens').value)
    : Number(promptOverride);
  return {
    label: formatTokenGroupLabel(promptTokens),
    prompt_tokens: promptTokens,
    output_tokens: Number(document.getElementById('outputTokens').value),
    repeats: Number(document.getElementById('repeats').value),
    warmups: Number(document.getElementById('warmups').value),
  };
}

function formatTokenGroupLabel(promptTokens) {
  if (promptTokens === 16000) {
    return '16K';
  }
  if (promptTokens >= 1024 && promptTokens % 1024 === 0) {
    return `${promptTokens / 1024}K`;
  }
  return `p${promptTokens}`;
}

function tokenGroupKey(group) {
  return [group.prompt_tokens, group.output_tokens, group.repeats, group.warmups].join(':');
}

function findTokenGroupIndex(group) {
  const key = tokenGroupKey(group);
  return customTokenGroups.findIndex((item) => tokenGroupKey(item) === key);
}

function findTokenGroupIndexByPrompt(promptTokens) {
  return customTokenGroups.findIndex((item) => item.prompt_tokens === Number(promptTokens));
}

function addCustomTokenGroup(group) {
  if (!Number.isFinite(group.prompt_tokens) || group.prompt_tokens < 0) {
    return { ok: false, message: 'Prompt 必须是 >= 0 的数字。' };
  }
  if (!Number.isFinite(group.output_tokens) || group.output_tokens < 1) {
    return { ok: false, message: 'Output 必须是 >= 1 的数字。' };
  }
  if (findTokenGroupIndex(group) >= 0) {
    return { ok: false, message: `已在列表中：${group.label} ${group.prompt_tokens}+${group.output_tokens}` };
  }
  customTokenGroups.push(group);
  customTokenGroups.sort((a, b) => a.prompt_tokens - b.prompt_tokens || a.output_tokens - b.output_tokens);
  renderCustomTokenGroups();
  updateTokenGroupSummary();
  return { ok: true, message: `已加入：${group.label} ${group.prompt_tokens}+${group.output_tokens}` };
}

function toggleQuickTokenGroup(promptTokens) {
  const existing = findTokenGroupIndexByPrompt(promptTokens);
  if (existing >= 0) {
    customTokenGroups.splice(existing, 1);
    renderCustomTokenGroups();
    updateTokenGroupSummary();
    return { ok: true, message: `已取消：${formatTokenGroupLabel(promptTokens)}` };
  }
  return addCustomTokenGroup(currentCustomTokenGroup(promptTokens));
}

function removeCustomTokenGroup(index) {
  customTokenGroups.splice(index, 1);
  renderCustomTokenGroups();
  updateTokenGroupSummary();
}

function clearCustomTokenGroups() {
  customTokenGroups = [];
  renderCustomTokenGroups();
  updateTokenGroupSummary();
}

function renderCustomTokenGroups() {
  const listEl = document.getElementById('customTokenGroupList');
  if (!listEl) {
    return;
  }
  document.querySelectorAll('.quick-token-group').forEach((chip) => {
    const prompt = Number(chip.dataset.prompt);
    chip.classList.toggle('active', findTokenGroupIndexByPrompt(prompt) >= 0);
  });
  if (!customTokenGroups.length) {
    listEl.innerHTML = '';
    return;
  }
  listEl.innerHTML = customTokenGroups.map((group, index) => `
    <span class="token-group-item">
      <strong>${escapeHtml(group.label)}</strong>
      <span>${group.prompt_tokens}+${group.output_tokens}</span>
      <span class="muted">r${group.repeats}/w${group.warmups}</span>
      <button type="button" class="remove-token-group" data-index="${index}" aria-label="删除">×</button>
    </span>
  `).join('');
}

function selectedTokenGroups() {
  if (customTokenGroups.length) {
    return customTokenGroups.slice();
  }
  return [currentCustomTokenGroup()];
}

function formatTokenGroupsText(groups) {
  return groups.map((group) => `${group.label || 'custom'} ${group.prompt_tokens}+${group.output_tokens}`).join(' · ');
}

function updateTokenGroupSummary() {
  const groups = selectedTokenGroups();
  const labels = formatTokenGroupsText(groups);
  const summary = document.getElementById('tokenGroupSummary');
  if (summary) {
    summary.textContent = customTokenGroups.length
      ? `将测试 ${groups.length} 组：${labels}`
      : `未选多组时，默认测上方当前参数：${labels}`;
  }
  const batchHint = document.getElementById('batchTokenHint');
  if (batchHint) {
    const selected = selectedModels().length;
    const versionText = serverApiVersion ? `服务端 ${serverApiVersion}` : '服务端版本未知（请只保留一个 dashboard 进程并重启）';
    batchHint.textContent = customTokenGroups.length
      ? `批量测试共用上方参数组：${labels}（约 ${selected || 0} 模型 × ${groups.length} 组）· ${versionText}`
      : `批量测试将使用上方当前参数：${labels} · ${versionText}`;
  }
}

function selectModels(collection) {
  const models = filteredModels(catalogModels());
  models.forEach((model) => {
    if (!collection || model.collection === collection) {
      selectedModelIds.add(model.repo_id);
    }
  });
  renderModels(modelCatalog);
}

function selectedModels() {
  return [...selectedModelIds];
}

function validateVlmPayload(payload) {
  const runner = payload.actual_runner || payload.runner;
  if (runner.startsWith('vlm_') && !payload.image_file.trim()) {
    return 'VLM tests require an uploaded image or a VLM image path.';
  }
  const groups = Array.isArray(payload.token_groups) && payload.token_groups.length
    ? payload.token_groups
    : [{ prompt_tokens: payload.prompt_tokens }];
  if ((runner === 'model_chat' || runner === 'model_benchmark') && groups.some((group) => Number(group.prompt_tokens) <= 0)) {
    return 'LLM tests require Prompt(-l) to be greater than 0.';
  }
  return '';
}

function buildBatchPayload(models, mode) {
  const groups = selectedTokenGroups();
  const first = groups[0];
  const payload = {
    models,
    mode,
    sdk_version: document.getElementById('sdkVersion').value,
    runner: payloadRunner(),
    actual_runner: batchActualRunner(models),
    prompt_tokens: first.prompt_tokens,
    output_tokens: first.output_tokens,
    repeats: first.repeats,
    warmups: first.warmups,
    prompt_text: document.getElementById('promptText').value,
    image_file: document.getElementById('imageFile').value,
  };
  if (mode === 'test') {
    payload.token_groups = groups;
  }
  return payload;
}

async function startBatchDownload() {
  const models = selectedModels();
  logUiEvent('start_batch_download_clicked', { selected_count: models.length });
  if (models.length === 0) {
    batchMessage.textContent = '请先勾选至少一个模型。';
    return;
  }
  batchMessage.textContent = `正在提交 ${models.length} 个下载任务...`;
  try {
    const result = await fetchJson('/api/runs/batch', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(buildBatchPayload(models, 'download')),
    });
    batchMessage.textContent = `已启动 ${result.jobs.length} 个下载任务。完成后可点“测试选中模型”。`;
    await refreshRuns();
  } catch (error) {
    batchMessage.textContent = error.message;
  }
}

async function startBatch() {
  const models = selectedModels();
  logUiEvent('start_batch_clicked', { selected_count: models.length });
  if (models.length === 0) {
    batchMessage.textContent = '请先勾选至少一个模型。';
    return;
  }
  const missing = models.filter((repoId) => {
    const model = modelForRepo(repoId);
    return !model || !model.downloaded;
  });
  if (missing.length) {
    batchMessage.textContent = `还有 ${missing.length} 个模型未下载，请先点“下载选中模型”。`;
    return;
  }
  const payload = buildBatchPayload(models, 'test');
  const validationError = validateVlmPayload(payload);
  if (validationError) {
    batchMessage.textContent = validationError;
    return;
  }
  const groupCount = (payload.token_groups || []).length || 1;
  const expectedJobs = models.length * groupCount;
  batchMessage.textContent = `正在提交批量测试：${models.length} 模型 × ${groupCount} 组参数（共 ${expectedJobs} 个任务）...`;
  try {
    await refreshLogPaths();
    const result = await fetchJson('/api/runs/batch', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const started = (result.jobs || []).length;
    if (started > 0) {
      serverSupportsMultiTokenGroups = serverSupportsMultiTokenGroups || started >= expectedJobs;
    }
    const note = multiGroupMismatchNote(expectedJobs, started);
    batchMessage.textContent = note
      || `已启动 ${started} 个任务：先跑完一个模型的全部参数组，再开始下一个模型。参数组：${formatTokenGroupsText(payload.token_groups || [])}`;
    await refreshRuns();
  } catch (error) {
    batchMessage.textContent = error.message;
  }
}

async function refreshResults() {
  const data = await fetchJson('/api/results');
  resultRows = data.results || [];
  renderResults(resultRows);
}

async function exportStandardData(recordType, format) {
  exportMessage.textContent = 'Exporting...';
  logUiEvent('export_results_clicked', { record_type: recordType, format });
  try {
    const result = await fetchJson(`/api/export?record_type=${encodeURIComponent(recordType)}&format=${encodeURIComponent(format)}`);
    exportMessage.textContent = `Exported ${result.record_count} records: ${result.path}`;
  } catch (error) {
    exportMessage.textContent = error.message;
  }
}

async function uploadImage() {
  const input = document.getElementById('imageUpload');
  logUiEvent('upload_image_clicked', { has_file: Boolean(input.files && input.files.length) });
  if (!input.files || input.files.length === 0) {
    uploadMessage.textContent = 'Select an image first.';
    return;
  }
  const formData = new FormData();
  formData.append('image', input.files[0]);
  uploadMessage.textContent = 'Uploading image...';
  try {
    const result = await fetchJson('/api/assets/upload', {
      method: 'POST',
      body: formData,
    });
    document.getElementById('imageFile').value = result.image_file;
    uploadMessage.textContent = `Image uploaded: ${result.image_file}`;
  } catch (error) {
    uploadMessage.textContent = error.message;
  }
}

function buildSinglePayload(mode) {
  const groups = selectedTokenGroups();
  const first = groups[0];
  const payload = {
    model: document.getElementById('modelInput').value,
    mode,
    sdk_version: document.getElementById('sdkVersion').value,
    runner: resolveCurrentRunner(),
    actual_runner: resolveCurrentRunner(),
    prompt_tokens: first.prompt_tokens,
    output_tokens: first.output_tokens,
    repeats: first.repeats,
    warmups: first.warmups,
    prompt_text: document.getElementById('promptText').value,
    image_file: document.getElementById('imageFile').value,
  };
  if (mode === 'test') {
    payload.token_groups = groups;
  }
  return payload;
}

async function startDownload() {
  formMessage.textContent = '正在提交下载任务...';
  const payload = buildSinglePayload('download');
  logUiEvent('start_download_clicked', {
    model: payload.model,
    sdk_version: payload.sdk_version,
  });
  try {
    const job = await fetchJson('/api/runs', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    formMessage.textContent = `已开始下载 ${job.job_id}，目标目录：${job.model_dir || ''}`;
    await refreshRuns();
  } catch (error) {
    formMessage.textContent = error.message;
  }
}

function multiGroupMismatchNote(expectedJobs, startedJobs) {
  if (expectedJobs <= 1 || startedJobs >= expectedJobs) {
    return '';
  }
  const versionHint = serverApiVersion
    ? `当前服务端 ${serverApiVersion}`
    : '当前服务端缺少 multi-groups 版本号（多半还是旧进程）';
  if (startedJobs <= 0) {
    return `未能启动任务（期望 ${expectedJobs} 个）。${versionHint}。请关掉所有 dashboard 窗口后只开一个，再 Ctrl+F5。`;
  }
  return `已启动 ${startedJobs}/${expectedJobs} 个任务。${versionHint}。请结束所有 python dashboard 进程后，只重新运行一次 scripts\\run_dashboard.ps1，再 Ctrl+F5。`;
}

async function startRun() {
  const model = selectedCatalogModel();
  if (model && !model.downloaded) {
    formMessage.textContent = '模型尚未下载，请先点“下载模型”。';
    return;
  }
  formMessage.textContent = '正在提交测试任务...';
  const payload = buildSinglePayload('test');
  const groupCount = (payload.token_groups || []).length || 1;
  logUiEvent('start_run_clicked', {
    model: payload.model,
    sdk_version: payload.sdk_version,
    runner: payload.runner,
    prompt_tokens: payload.prompt_tokens,
    output_tokens: payload.output_tokens,
    repeats: payload.repeats,
    warmups: payload.warmups,
    token_group_count: groupCount,
  });
  const validationError = validateVlmPayload(payload);
  if (validationError) {
    formMessage.textContent = validationError;
    return;
  }
  try {
    await refreshLogPaths();
    let jobCount = 0;
    let jobId = '';
    if (groupCount > 1) {
      const result = await fetchJson('/api/runs/batch', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          models: [payload.model],
          mode: 'test',
          sdk_version: payload.sdk_version,
          runner: payload.runner,
          prompt_tokens: payload.prompt_tokens,
          output_tokens: payload.output_tokens,
          repeats: payload.repeats,
          warmups: payload.warmups,
          prompt_text: payload.prompt_text,
          image_file: payload.image_file,
          token_groups: payload.token_groups,
        }),
      });
      jobCount = (result.jobs || []).length;
      jobId = result.jobs && result.jobs[0] ? result.jobs[0].job_id : '';
    } else {
      const job = await fetchJson('/api/runs', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      jobCount = Array.isArray(job.jobs) ? job.jobs.length : 1;
      jobId = job.job_id || '';
    }
    if (jobCount > 0) {
      serverSupportsMultiTokenGroups = serverSupportsMultiTokenGroups || jobCount >= groupCount;
    }
    const note = multiGroupMismatchNote(groupCount, jobCount);
    if (note) {
      formMessage.textContent = note;
    } else {
      formMessage.textContent = jobCount > 1
        ? `已启动 ${jobCount} 个测试任务（多组参数，按顺序串行）。`
        : `已开始测试 ${jobId}`;
    }
    await refreshRuns();
  } catch (error) {
    formMessage.textContent = error.message;
  }
}

document.getElementById('refreshEnv').addEventListener('click', () => {
  logUiEvent('refresh_environment_clicked', { sdk_version: document.getElementById('sdkVersion').value, runner: resolveCurrentRunner() });
  refreshEnvironment();
});
document.getElementById('refreshSdks').addEventListener('click', () => {
  logUiEvent('refresh_sdks_clicked');
  refreshSdks();
});
document.getElementById('sdkVersion').addEventListener('change', async () => {
  logUiEvent('sdk_version_changed', { sdk_version: document.getElementById('sdkVersion').value });
  applySdkDefaults();
  modelPage = 1;
  selectedModelIds.clear();
  await refreshEnvironment();
  await refreshModels();
});
document.getElementById('startDownload').addEventListener('click', startDownload);
document.getElementById('startRun').addEventListener('click', startRun);
document.getElementById('uploadImage').addEventListener('click', uploadImage);
document.getElementById('imageUpload').addEventListener('change', uploadImage);
document.getElementById('runner').addEventListener('change', async () => {
  logUiEvent('runner_changed', { runner: document.getElementById('runner').value });
  updateVlmInputs();
  await refreshEnvironment();
});
document.getElementById('testKind').addEventListener('change', async () => {
  logUiEvent('test_kind_changed', { test_kind: document.getElementById('testKind').value });
  if (document.getElementById('testKind').value === 'auto_performance') {
    applyPerformanceDefaults();
  }
  syncTestControls();
  await refreshEnvironment();
  await refreshModels();
});
document.getElementById('modelInput').addEventListener('change', async () => {
  logUiEvent('model_input_changed', { model: document.getElementById('modelInput').value });
  syncTestControls();
  await refreshEnvironment();
});
document.getElementById('refreshModels').addEventListener('click', () => {
  logUiEvent('refresh_models_clicked', { sdk_version: document.getElementById('sdkVersion').value });
  refreshModels();
});
document.getElementById('testProfile').addEventListener('change', (event) => {
  logUiEvent('profile_changed', { profile: event.target.value });
  applyProfile(event.target.value);
  refreshModels();
});
['promptTokens', 'outputTokens', 'repeats', 'warmups'].forEach((id) => {
  document.getElementById(id).addEventListener('input', updateTokenGroupSummary);
});
document.getElementById('addTokenGroup').addEventListener('click', () => {
  const group = currentCustomTokenGroup();
  const result = addCustomTokenGroup(group);
  formMessage.textContent = result.message;
  logUiEvent('add_token_group_clicked', group);
});
document.querySelectorAll('.quick-token-group').forEach((button) => {
  button.addEventListener('click', () => {
    const promptTokens = Number(button.dataset.prompt);
    const result = toggleQuickTokenGroup(promptTokens);
    formMessage.textContent = result.message;
    logUiEvent('quick_token_group_clicked', {
      prompt_tokens: promptTokens,
      active: findTokenGroupIndexByPrompt(promptTokens) >= 0,
    });
  });
});
document.getElementById('clearTokenGroups').addEventListener('click', () => {
  clearCustomTokenGroups();
  formMessage.textContent = '已清空参数组，将回退为上方当前单组。';
  logUiEvent('clear_token_groups_clicked');
});
document.getElementById('customTokenGroupList').addEventListener('click', (event) => {
  const button = event.target.closest && event.target.closest('.remove-token-group');
  if (!button) {
    return;
  }
  removeCustomTokenGroup(Number(button.dataset.index));
});
['modelTypeFilter', 'downloadedFilter', 'testableFilter', 'modelSearch'].forEach((id) => {
  document.getElementById(id).addEventListener('input', () => {
    logUiEvent('model_filter_changed', { filter: id, value: document.getElementById(id).value });
    modelPage = 1;
    renderModels(modelCatalog);
  });
  document.getElementById(id).addEventListener('change', () => {
    logUiEvent('model_filter_changed', { filter: id, value: document.getElementById(id).value });
    modelPage = 1;
    renderModels(modelCatalog);
  });
});
document.getElementById('modelPageSize').addEventListener('change', () => {
  modelPage = 1;
  renderModels(modelCatalog);
});
document.getElementById('modelPrevPage').addEventListener('click', () => {
  if (modelPage > 1) {
    modelPage -= 1;
    renderModels(modelCatalog);
  }
});
document.getElementById('modelNextPage').addEventListener('click', () => {
  modelPage += 1;
  renderModels(modelCatalog);
});
document.getElementById('resultFilter').addEventListener('input', () => {
  resultPage = 1;
  renderResults(resultRows);
});
document.getElementById('latestOnly').addEventListener('change', () => {
  resultPage = 1;
  renderResults(resultRows);
});
document.getElementById('resultPageSize').addEventListener('change', () => {
  resultPage = 1;
  renderResults(resultRows);
});
document.getElementById('resultPrevPage').addEventListener('click', () => {
  if (resultPage > 1) {
    resultPage -= 1;
    renderResults(resultRows);
  }
});
document.getElementById('resultNextPage').addEventListener('click', () => {
  resultPage += 1;
  renderResults(resultRows);
});
document.getElementById('exportVisibleCsv').addEventListener('click', exportVisibleTable);
document.getElementById('deleteSelected').addEventListener('click', deleteSelectedResults);
document.getElementById('hideSelected').addEventListener('click', hideSelectedResults);
document.getElementById('restoreHidden').addEventListener('click', restoreHiddenResults);
document.getElementById('resultSelectAll').addEventListener('change', (event) => {
  document.querySelectorAll('.result-row-check').forEach((box) => {
    box.checked = event.target.checked;
  });
});
document.getElementById('selectNpu4k').addEventListener('click', () => {
  logUiEvent('select_npu_4k_clicked');
  selectModels('npu_4k');
  syncTestControls();
});
document.getElementById('selectNpu16k').addEventListener('click', () => {
  logUiEvent('select_npu_16k_clicked');
  selectModels('npu_16k');
  syncTestControls();
});
document.getElementById('selectAllNpu').addEventListener('click', () => {
  logUiEvent('select_all_npu_clicked');
  selectModels();
  syncTestControls();
});
document.getElementById('clearSelection').addEventListener('click', () => {
  logUiEvent('clear_selection_clicked');
  selectedModelIds.clear();
  renderModels(modelCatalog);
});
document.getElementById('startBatchDownload').addEventListener('click', startBatchDownload);
document.getElementById('startBatch').addEventListener('click', startBatch);
document.getElementById('exportSummaryCsv').addEventListener('click', () => exportStandardData('summary', 'csv'));
document.getElementById('exportRawCsv').addEventListener('click', () => exportStandardData('raw_attempt', 'csv'));
document.getElementById('exportCustomerJson').addEventListener('click', () => exportStandardData('customer_report', 'json'));
document.getElementById('clearFinishedRuns').addEventListener('click', clearFinishedRuns);
document.getElementById('clearAllRuns').addEventListener('click', clearAllDisplayedRuns);
document.getElementById('runPageSize').addEventListener('change', () => {
  runPage = 1;
  renderRuns(latestRuns);
});
document.getElementById('runPrevPage').addEventListener('click', () => {
  if (runPage > 1) {
    runPage -= 1;
    renderRuns(latestRuns);
  }
});
document.getElementById('runNextPage').addEventListener('click', () => {
  runPage += 1;
  renderRuns(latestRuns);
});
runsEl.addEventListener('click', async (event) => {
  const cancelBtn = event.target.closest && event.target.closest('.cancel-run');
  if (cancelBtn) {
    cancelBtn.disabled = true;
    cancelBtn.textContent = '停止中...';
    await cancelRun(cancelBtn.dataset.jobId);
    return;
  }
  const deleteBtn = event.target.closest && event.target.closest('.delete-run');
  if (deleteBtn) {
    deleteBtn.disabled = true;
    deleteBtn.textContent = '已删除';
    await deleteRun(deleteBtn.dataset.jobId);
  }
});
document.getElementById('promptTokens').addEventListener('change', refreshModels);
document.getElementById('outputTokens').addEventListener('change', refreshModels);
modelListEl.addEventListener('change', (event) => {
  const target = event.target;
  if (!(target.classList && target.classList.contains('model-check'))) {
    return;
  }
  if (target.checked) {
    selectedModelIds.add(target.value);
    logUiEvent('model_selected', { model: target.value });
    document.getElementById('modelInput').value = target.value;
    syncTestControls();
    refreshEnvironment();
  } else {
    selectedModelIds.delete(target.value);
  }
  updateSelectedCount();
});

logUiEvent('page_loaded', { path: window.location.pathname });
applySdkDefaults();
renderCustomTokenGroups();
updateTokenGroupSummary();
refreshEnvironment();
refreshSdks();
refreshModels();
refreshRuns();
refreshLogPaths();
setInterval(refreshRuns, 2000);
setInterval(refreshLogPaths, 2000);
