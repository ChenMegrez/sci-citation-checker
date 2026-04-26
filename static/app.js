let lastResult = null;

async function checkCitations() {
  const text   = document.getElementById("input-text").value.trim();
  const format = document.getElementById("format-select").value;

  if (!text) {
    alert("请先粘贴参考文献列表");
    return;
  }

  showLoading();

  try {
    const resp = await fetch("/api/check", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, format }),
    });
    const data = await resp.json();
    if (data.error) {
      showError(data.error);
      return;
    }
    lastResult = data;
    renderResults(data);
  } catch (e) {
    showError("请求失败：" + e.message);
  }
}

function showLoading() {
  document.getElementById("result-placeholder").style.display = "none";
  document.getElementById("result-summary").style.display = "none";
  document.getElementById("result-list").innerHTML =
    '<div class="loading"><div class="spinner"></div>检查中…</div>';
  document.getElementById("export-row").style.display = "none";
}

function showError(msg) {
  document.getElementById("result-list").innerHTML =
    `<div class="loading" style="color:#dc2626">${escHtml(msg)}</div>`;
}

function renderResults(data) {
  const summary = document.getElementById("result-summary");
  summary.style.display = "flex";
  summary.innerHTML = `
    <div class="stat stat-total"><span class="stat-num">${data.total}</span><span class="stat-label">共计</span></div>
    <div class="stat stat-pass"><span class="stat-num">${data.passed}</span><span class="stat-label">通过</span></div>
    <div class="stat stat-fail"><span class="stat-num">${data.failed}</span><span class="stat-label">失败</span></div>
    <div class="stat stat-fmt"><span class="stat-num">${data.detected_format}</span><span class="stat-label">识别格式</span></div>
  `;
  document.getElementById("format-hint").textContent =
    `已识别为 ${data.detected_format} 格式，共 ${data.total} 条引用`;

  const list = document.getElementById("result-list");
  list.innerHTML = "";

  data.results.forEach((r) => {
    const hasIssues = r.errors.length > 0 || r.warnings.length > 0;
    const cls   = r.passed ? (r.warnings.length > 0 ? "warn" : "pass") : "fail";
    const icon  = r.passed ? (r.warnings.length > 0 ? "⚠" : "✓") : "✗";
    const shortText = r.raw_text.length > 120 ? r.raw_text.slice(0, 120) + "…" : r.raw_text;

    const detailsHtml = buildDetails(r);

    const item = document.createElement("div");
    item.className = `citation-item ${cls}`;
    item.innerHTML = `
      <div class="citation-header" onclick="toggleDetail(this)">
        <span class="citation-icon">${icon}</span>
        <span class="citation-index">#${r.index}</span>
        <span class="citation-text">${escHtml(shortText)}</span>
        ${hasIssues ? '<span class="citation-toggle">▼</span>' : ""}
      </div>
      ${hasIssues ? `<div class="citation-details">${detailsHtml}</div>` : ""}
    `;
    list.appendChild(item);

    // 自动展开失败项
    if (!r.passed) {
      const details = item.querySelector(".citation-details");
      if (details) {
        details.classList.add("open");
        const toggle = item.querySelector(".citation-toggle");
        if (toggle) toggle.textContent = "▲";
      }
    }
  });

  document.getElementById("export-row").style.display = "flex";
}

function buildDetails(r) {
  let html = "";
  r.errors.forEach((e) => {
    html += `
      <div class="error-item">
        <span class="err-badge error">错误</span>
        <div class="err-body">
          <div class="err-msg">[${escHtml(e.field)}] ${escHtml(e.message)}</div>
          ${e.suggestion ? `<div class="err-sug">${escHtml(e.suggestion)}</div>` : ""}
        </div>
      </div>`;
  });
  r.warnings.forEach((w) => {
    html += `
      <div class="warn-item">
        <span class="err-badge warning">警告</span>
        <div class="err-body">
          <div class="err-msg">[${escHtml(w.field)}] ${escHtml(w.message)}</div>
          ${w.suggestion ? `<div class="err-sug">${escHtml(w.suggestion)}</div>` : ""}
        </div>
      </div>`;
  });

  // 修正建议区块
  if (r.corrected) {
    html += `
      <div class="corrected-block">
        <div class="corrected-label">建议修正格式：</div>
        <div class="corrected-row">
          <code class="corrected-text" id="corrected-${r.index}">${escHtml(r.corrected)}</code>
          <button class="btn-copy-corrected" onclick="copyCorrected(${r.index}, ${JSON.stringify(r.corrected)})" title="复制修正后的引用">复制</button>
        </div>
        <div class="corrected-note">注：期刊名缩写等无法自动修正，请以此为基础手动调整。</div>
      </div>`;
  }
  return html;
}

function copyCorrected(index, text) {
  navigator.clipboard.writeText(text).then(() => {
    const btn = document.querySelector(`#corrected-${index}`)?.nextElementSibling;
    if (btn) { btn.textContent = "已复制！"; setTimeout(() => { btn.textContent = "复制"; }, 1500); }
  }).catch(() => alert("复制失败，请手动选择文本"));
}

function toggleDetail(header) {
  const details = header.nextElementSibling;
  if (!details) return;
  const open = details.classList.toggle("open");
  const toggle = header.querySelector(".citation-toggle");
  if (toggle) toggle.textContent = open ? "▲" : "▼";
}

function clearAll() {
  document.getElementById("input-text").value = "";
  document.getElementById("result-list").innerHTML = "";
  document.getElementById("result-summary").style.display = "none";
  document.getElementById("result-placeholder").style.display = "flex";
  document.getElementById("export-row").style.display = "none";
  document.getElementById("format-hint").textContent = "";
  lastResult = null;
}

function copyReport() {
  if (!lastResult) return;
  const lines = lastResult.results.map((r) => {
    const status = r.passed ? "[PASS]" : "[FAIL]";
    const preview = r.raw_text.slice(0, 100);
    const errs = r.errors.map((e) => `  错误 [${e.field}]: ${e.message}${e.suggestion ? " → " + e.suggestion : ""}`).join("\n");
    const warns = r.warnings.map((w) => `  警告 [${w.field}]: ${w.message}${w.suggestion ? " → " + w.suggestion : ""}`).join("\n");
    const fix = r.corrected ? `  建议修正：${r.corrected}` : "";
    return [status + ` #${r.index}: ${preview}`, errs, warns, fix].filter(Boolean).join("\n");
  });
  const report = `格式：${lastResult.detected_format} | 共 ${lastResult.total} 条 | 通过 ${lastResult.passed} | 失败 ${lastResult.failed}\n\n` + lines.join("\n\n");
  navigator.clipboard.writeText(report).then(() => alert("报告已复制到剪贴板")).catch(() => alert("复制失败，请手动选择文本"));
}

function exportJSON() {
  if (!lastResult) return;
  const blob = new Blob([JSON.stringify(lastResult, null, 2)], { type: "application/json" });
  const url  = URL.createObjectURL(blob);
  const a    = document.createElement("a");
  a.href = url;
  a.download = "citation_check_result.json";
  a.click();
  URL.revokeObjectURL(url);
}

function escHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}
