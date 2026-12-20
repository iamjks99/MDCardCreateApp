const STAGE_META = [
  { code: "P01_PLAN", short: "1. 계획", card: "workflow/01_PLAN_CARD.md" },
  { code: "P02_ANALYSIS", short: "2. 분석", card: "workflow/02_ANALYSIS_CARD.md" },
  { code: "P03_DESIGN", short: "3. 설계", card: "workflow/03_DESIGN_CARD.md" },
  { code: "P04_BUILD", short: "4. 구현", card: "workflow/04_BUILD_CARD.md" },
  { code: "P05_TEST", short: "5. 테스트", card: "workflow/05_TEST_CARD.md" },
  { code: "P06_DEPLOY", short: "6. 배포", card: "workflow/06_DEPLOY_CARD.md" },
];

const DOC_DISPLAY_ORDER = [
  "AGENTS.md",
  "PROGRESS.md",
  "SKILL.md",
  "workflow/01_PLAN_CARD.md",
  "workflow/02_ANALYSIS_CARD.md",
  "workflow/03_DESIGN_CARD.md",
  "workflow/04_BUILD_CARD.md",
  "workflow/05_TEST_CARD.md",
  "workflow/06_DEPLOY_CARD.md",
  "scripts/install_env.sh",
];

const state = {
  domains: [],
  presets: [],
  projects: [],
  activeProject: null,
  selectedStage: "P01_PLAN",
  selectedDocPath: "AGENTS.md",
  viewMode: "html", // "html" | "raw"
};

function $(id) {
  return document.getElementById(id);
}

function showAlert(elId, type, message) {
  const el = $(elId);
  el.className = `alert alert-${type} show`;
  el.textContent = message;
}

function clearAlert(elId) {
  const el = $(elId);
  el.className = "alert";
  el.textContent = "";
}

async function apiFetch(url, options = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const contentType = res.headers.get("content-type") || "";
  const data = contentType.includes("application/json") ? await res.json() : await res.text();
  if (!res.ok) {
    const detail = typeof data === "object" && data && data.detail ? data.detail : `HTTP ${res.status}`;
    throw new Error(detail);
  }
  return data;
}

function parseLinesToAppend(text) {
  return (text || "")
    .split("\n")
    .map((line) => line.trim())
    .filter((line) => line.length > 0)
    .map((value) => ({ value }));
}

function updateDefaultStackHint() {
  const selectedKey = $("domainSelect").value;
  const found = state.domains.find((d) => d.key === selectedKey);
  $("defaultStackHint").textContent = found
    ? `선택 도메인 기본 스택: ${found.default_tech_stack}`
    : "선택 도메인 기본 스택: -";
}

function applyPresetToForm(preset) {
  $("userId").value = preset.user_id || "user_web";
  $("projectCode").value = preset.code || "CUSTOM_PROJECT";
  $("domainSelect").value = preset.domain || "general";
  $("customDomain").value = "";
  $("topic").value = preset.topic || "";
  $("purpose").value = preset.purpose || "";
  $("background").value = preset.background || "";
  $("targetUsers").value = preset.target_users || "";

  const stackOv = preset.overrides && preset.overrides.tech_stack ? preset.overrides.tech_stack.value || "" : "";
  $("techStackReplace").value = stackOv;

  const tcs = preset.appends && preset.appends.test_cases ? preset.appends.test_cases.map((x) => x.value).join("\n") : "";
  const cons = preset.appends && preset.appends.constraints ? preset.appends.constraints.map((x) => x.value).join("\n") : "";
  const reqs = preset.appends && preset.appends.requirements ? preset.appends.requirements.map((x) => x.value).join("\n") : "";
  $("appendTestCases").value = tcs;
  $("appendConstraints").value = cons;
  $("appendRequirements").value = reqs;

  updateDefaultStackHint();
  showAlert("formAlert", "info", `샘플 프리셋('${preset.topic}')을 입력 폼에 불러왔습니다.`);
}

function resetForm() {
  $("projectForm").reset();
  $("userId").value = "user_web";
  $("projectCode").value = "CUSTOM_PROJECT";
  if (state.domains.length > 0) {
    $("domainSelect").value = state.domains[0].key;
  }
  updateDefaultStackHint();
  clearAlert("formAlert");
}

async function checkHealth() {
  try {
    const data = await apiFetch("/health");
    $("healthStatus").textContent = `API 정상 (${data.config.db_mode} / ${data.config.generator_mode})`;
  } catch (err) {
    $("healthStatus").textContent = "API 연결 오류";
    $("healthStatus").style.color = "#fca5a5";
  }
}

async function loadMeta() {
  const [domainsData, presetsData] = await Promise.all([
    apiFetch("/api/domains"),
    apiFetch("/api/presets"),
  ]);
  state.domains = domainsData.domains || [];
  state.presets = presetsData.presets || [];

  const select = $("domainSelect");
  select.innerHTML = "";
  for (const d of state.domains) {
    const opt = document.createElement("option");
    opt.value = d.key;
    opt.textContent = `${d.name} (${d.key})`;
    select.appendChild(opt);
  }
  updateDefaultStackHint();

  const presetBox = $("presetButtons");
  presetBox.innerHTML = "";
  state.presets.forEach((preset, index) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "btn btn-outline btn-sm";
    btn.dataset.presetCode = preset.code;
    btn.textContent = `샘플 ${index + 1}: ${preset.topic.slice(0, 14)}...`;
    btn.addEventListener("click", () => applyPresetToForm(preset));
    presetBox.appendChild(btn);
  });
}

async function loadProjects() {
  const filterUser = $("filterUserId").value.trim();
  const url = filterUser
    ? `/api/projects?user_id=${encodeURIComponent(filterUser)}`
    : "/api/projects";
  const data = await apiFetch(url);
  state.projects = data.projects || [];
  $("projectCount").textContent = String(data.count || 0);
  renderProjectList();
}

function renderProjectList() {
  const listEl = $("projectList");
  listEl.innerHTML = "";
  if (state.projects.length === 0) {
    const empty = document.createElement("div");
    empty.className = "empty-state";
    empty.style.padding = "20px";
    empty.textContent = "표시할 프로젝트가 없습니다.";
    listEl.appendChild(empty);
    return;
  }

  for (const item of state.projects) {
    const div = document.createElement("div");
    div.className = "project-item";
    if (state.activeProject && state.activeProject.project_id === item.project_id) {
      div.classList.add("active");
    }
    div.dataset.projectId = item.project_id;

    const title = document.createElement("div");
    title.className = "project-item-title";
    title.textContent = item.topic;

    const meta = document.createElement("div");
    meta.className = "project-item-meta";

    const domainBadge = document.createElement("span");
    domainBadge.className = "badge badge-domain";
    domainBadge.textContent = item.domain;

    const stageState = item.stage_states && item.stage_states[item.current_stage]
      ? item.stage_states[item.current_stage].status
      : "PENDING";
    const stageBadge = document.createElement("span");
    stageBadge.className = `badge badge-${stageState}`;
    stageBadge.textContent = item.completed ? "ALL APPROVED" : `${item.current_stage} (${stageState})`;

    const info = document.createElement("span");
    info.textContent = `${item.user_id} · v${item.version}`;

    meta.append(domainBadge, stageBadge, info);
    div.append(title, meta);
    div.addEventListener("click", () => selectProject(item.project_id));
    listEl.appendChild(div);
  }
}

async function selectProject(projectId) {
  clearAlert("detailAlert");
  const project = await apiFetch(`/api/projects/${encodeURIComponent(projectId)}`);
  state.activeProject = project;
  state.selectedStage = project.current_stage || "P01_PLAN";
  if (!project.documents || !project.documents[state.selectedDocPath]) {
    state.selectedDocPath = "AGENTS.md";
  }
  renderProjectList();
  renderProjectDetail();
}

function renderProjectDetail() {
  const proj = state.activeProject;
  if (!proj) {
    $("detailEmpty").style.display = "block";
    $("detailContent").style.display = "none";
    $("btnDownloadZip").disabled = true;
    return;
  }

  $("detailEmpty").style.display = "none";
  $("detailContent").style.display = "block";
  $("btnDownloadZip").disabled = false;

  $("detailTitle").textContent = `${proj.topic} (${proj.code})`;
  $("detailSubtitle").textContent = `project_id: ${proj.project_id} · 버전 v${proj.version} · 생성기: ${proj.generator_name}`;

  const metaStrip = $("projectMetaStrip");
  metaStrip.innerHTML = "";
  const pairs = [
    ["사용자", proj.user_id],
    ["도메인", `${proj.domain}${proj.domain_fallback_used ? " (폴백 적용)" : ""}`],
    ["기술 스택", proj.tech_stack],
    ["현재 단계", proj.completed ? "P06_DEPLOY (전체 완료)" : proj.current_stage],
    ["문서 수", `${Object.keys(proj.documents || {}).length}개`],
  ];
  for (const [k, v] of pairs) {
    const span = document.createElement("span");
    const strong = document.createElement("strong");
    strong.textContent = `${k}: `;
    span.append(strong, document.createTextNode(String(v)));
    metaStrip.appendChild(span);
  }

  renderStageStepper();
  renderDocNav();
  renderDocumentViewer();
  renderHistoryBox();
}

function renderStageStepper() {
  const proj = state.activeProject;
  const stepper = $("stageStepper");
  stepper.innerHTML = "";

  for (const s of STAGE_META) {
    const info = (proj.stage_states && proj.stage_states[s.code]) || { status: "PENDING" };
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "stage-card";
    btn.dataset.stageCode = s.code;
    if (state.selectedStage === s.code) {
      btn.classList.add("selected");
    }

    const codeEl = document.createElement("div");
    codeEl.className = "stage-code";
    codeEl.textContent = s.code;

    const nameEl = document.createElement("div");
    nameEl.className = "stage-name";
    nameEl.textContent = s.short;

    const badge = document.createElement("span");
    badge.className = `badge badge-${info.status}`;
    badge.textContent = info.status;

    btn.append(codeEl, nameEl, badge);
    if (info.rejected_reason) {
      const reasonEl = document.createElement("div");
      reasonEl.className = "hint";
      reasonEl.style.color = "#b91c1c";
      reasonEl.textContent = `반려: ${info.rejected_reason}`;
      btn.appendChild(reasonEl);
    }

    btn.addEventListener("click", () => {
      state.selectedStage = s.code;
      if (proj.documents && proj.documents[s.card]) {
        state.selectedDocPath = s.card;
      }
      renderStageStepper();
      renderDocNav();
      renderDocumentViewer();
    });
    stepper.appendChild(btn);
  }

  const selState = (proj.stage_states && proj.stage_states[state.selectedStage]) || { status: "PENDING" };
  $("selectedStageLabel").textContent = `선택 단계: ${state.selectedStage} (${selState.status})`;
}

function renderDocNav() {
  const proj = state.activeProject;
  const nav = $("docNav");
  nav.innerHTML = "";
  const docs = proj.documents || {};

  const primaryPaths = DOC_DISPLAY_ORDER.filter((p) => Boolean(docs[p]));
  for (const path of primaryPaths) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "doc-nav-btn";
    btn.dataset.docPath = path;
    if (state.selectedDocPath === path) {
      btn.classList.add("active");
    }
    btn.textContent = path;
    btn.addEventListener("click", () => {
      state.selectedDocPath = path;
      renderDocNav();
      renderDocumentViewer();
    });
    nav.appendChild(btn);
  }
}

function renderDocumentViewer() {
  const proj = state.activeProject;
  const docs = (proj && proj.documents) || {};
  const path = state.selectedDocPath;
  const docObj = docs[path];
  const htmlPath = path.endsWith(".md") ? path.slice(0, -3) + ".html" : null;
  const htmlObj = htmlPath ? docs[htmlPath] : null;

  $("docViewerTitle").textContent = docObj ? `${path} (${docObj.title})` : "문서 없음";

  const showHtml = state.viewMode === "html" && Boolean(htmlObj);
  $("btnTabHtml").className = showHtml ? "btn btn-primary btn-sm" : "btn btn-outline btn-sm";
  $("btnTabRaw").className = !showHtml ? "btn btn-primary btn-sm" : "btn btn-outline btn-sm";
  $("btnTabHtml").disabled = !htmlObj;

  if (showHtml) {
    $("docIframe").style.display = "block";
    $("docRaw").style.display = "none";
    $("docIframe").srcdoc = htmlObj.content;
  } else {
    $("docIframe").style.display = "none";
    $("docRaw").style.display = "block";
    $("docRaw").textContent = docObj ? docObj.content : "";
  }
}

function renderHistoryBox() {
  const proj = state.activeProject;
  const box = $("historyBox");
  box.innerHTML = "";

  const heading = document.createElement("strong");
  heading.textContent = "3계층 병합 변경 이력 및 경고 로그";
  box.appendChild(heading);

  const ul = document.createElement("ul");
  const changes = proj.change_history || [];
  if (changes.length === 0) {
    const li = document.createElement("li");
    li.textContent = "기본 Domain Pack 설정을 변경 없이 고정 재사용했습니다.";
    ul.appendChild(li);
  } else {
    for (const c of changes) {
      const li = document.createElement("li");
      li.textContent = `${c.field}: ${c.formatted}`;
      ul.appendChild(li);
    }
  }

  for (const w of proj.warnings || []) {
    const li = document.createElement("li");
    li.style.color = "#b45309";
    li.textContent = `[WARN] ${w}`;
    ul.appendChild(li);
  }
  box.appendChild(ul);
}

async function handleCreateProject(ev) {
  ev.preventDefault();
  clearAlert("formAlert");
  clearAlert("detailAlert");

  const customDomain = $("customDomain").value.trim();
  const domain = customDomain || $("domainSelect").value;
  const stackReplace = $("techStackReplace").value.trim();

  const payload = {
    user_id: $("userId").value.trim() || "user_web",
    code: $("projectCode").value.trim() || "CUSTOM_PROJECT",
    domain,
    topic: $("topic").value.trim(),
    purpose: $("purpose").value.trim(),
    background: $("background").value.trim(),
    target_users: $("targetUsers").value.trim(),
    overrides: stackReplace ? { tech_stack: { mode: "REPLACE", value: stackReplace } } : {},
    appends: {
      test_cases: parseLinesToAppend($("appendTestCases").value),
      constraints: parseLinesToAppend($("appendConstraints").value),
      requirements: parseLinesToAppend($("appendRequirements").value),
    },
  };

  $("btnCreateProject").disabled = true;
  try {
    const res = await apiFetch("/api/projects", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    showAlert(
      "formAlert",
      "success",
      `생성 완료! (${res.document_count}개 파일, v${res.project.version}, project_id=${res.project_id.slice(0, 8)}...)`
    );
    state.activeProject = res.project;
    state.selectedStage = res.project.current_stage || "P01_PLAN";
    state.selectedDocPath = "AGENTS.md";
    await loadProjects();
    renderProjectDetail();
  } catch (err) {
    showAlert("formAlert", "error", `생성 실패: ${err.message}`);
  } finally {
    $("btnCreateProject").disabled = false;
  }
}

async function handleApproveStage() {
  if (!state.activeProject) return;
  clearAlert("detailAlert");
  const pid = state.activeProject.project_id;
  const stage = state.selectedStage;

  try {
    const res = await apiFetch(`/api/projects/${encodeURIComponent(pid)}/stages/${encodeURIComponent(stage)}/approve`, {
      method: "POST",
      body: JSON.stringify({ approver: state.activeProject.user_id || "user_web" }),
    });
    state.activeProject = res.project;
    state.selectedStage = res.project.current_stage || stage;
    state.selectedDocPath = "PROGRESS.md";
    showAlert(
      "detailAlert",
      "success",
      `${stage} 단계가 승인되었습니다. 다음 활성 단계: ${res.project.current_stage} (PROGRESS.md 자동 갱신 완료)`
    );
    await loadProjects();
    renderProjectDetail();
  } catch (err) {
    showAlert("detailAlert", "error", `승인 차단: ${err.message}`);
  }
}

async function handleRejectStage() {
  if (!state.activeProject) return;
  clearAlert("detailAlert");
  const pid = state.activeProject.project_id;
  const stage = state.selectedStage;
  const reason = $("rejectReason").value.trim();

  try {
    const res = await apiFetch(`/api/projects/${encodeURIComponent(pid)}/stages/${encodeURIComponent(stage)}/reject`, {
      method: "POST",
      body: JSON.stringify({
        reason,
        reviewer: state.activeProject.user_id || "user_web",
      }),
    });
    state.activeProject = res.project;
    state.selectedStage = stage;
    state.selectedDocPath = "PROGRESS.md";
    $("rejectReason").value = "";
    showAlert("detailAlert", "warn", `${stage} 단계가 반려되었습니다. 사유: ${reason}`);
    await loadProjects();
    renderProjectDetail();
  } catch (err) {
    showAlert("detailAlert", "error", `반려 실패: ${err.message}`);
  }
}

function handleDownloadZip() {
  if (!state.activeProject) return;
  const pid = state.activeProject.project_id;
  window.location.href = `/api/projects/${encodeURIComponent(pid)}/export`;
}

const LAYOUT_RATIO_STORAGE_KEY = "mdcard_left_pane_ratio";
const DEFAULT_LEFT_RATIO = 60;
const MIN_LEFT_RATIO = 30;
const MAX_LEFT_RATIO = 75;

function clampRatio(pct) {
  return Math.min(MAX_LEFT_RATIO, Math.max(MIN_LEFT_RATIO, pct));
}

function applyLayoutRatio(pct, persist = true) {
  const layout = $("mainLayout");
  if (!layout) return;
  const clamped = Math.round(clampRatio(pct) * 10) / 10;
  layout.style.setProperty("--left-pane-ratio", `${clamped}%`);
  const splitter = $("layoutSplitter");
  if (splitter) {
    splitter.setAttribute("aria-valuenow", String(Math.round(clamped)));
    splitter.title = `좌우 비율 ${Math.round(clamped)}:${Math.round(100 - clamped)} · 드래그로 조절 (더블클릭: 6:4 초기화)`;
  }
  if (persist) {
    try {
      localStorage.setItem(LAYOUT_RATIO_STORAGE_KEY, String(clamped));
    } catch (_) {
      // ignore storage errors
    }
  }
}

function initLayoutSplitter() {
  const layout = $("mainLayout");
  const splitter = $("layoutSplitter");
  if (!layout || !splitter) return;

  let initialRatio = DEFAULT_LEFT_RATIO;
  try {
    const saved = parseFloat(localStorage.getItem(LAYOUT_RATIO_STORAGE_KEY) || "");
    if (Number.isFinite(saved)) {
      initialRatio = clampRatio(saved);
    }
  } catch (_) {
    // ignore storage errors
  }
  applyLayoutRatio(initialRatio, false);

  let isDragging = false;

  const updateFromClientX = (clientX) => {
    const rect = layout.getBoundingClientRect();
    const cs = window.getComputedStyle(layout);
    const padL = parseFloat(cs.paddingLeft) || 0;
    const padR = parseFloat(cs.paddingRight) || 0;
    const splitterWidth = splitter.getBoundingClientRect().width || 8;
    const usableWidth = rect.width - padL - padR - splitterWidth;
    if (usableWidth <= 0) return;
    const leftWidth = clientX - rect.left - padL - splitterWidth / 2;
    const pct = (leftWidth / usableWidth) * 100;
    applyLayoutRatio(pct, true);
  };

  splitter.addEventListener("pointerdown", (ev) => {
    if (ev.button !== 0) return;
    isDragging = true;
    splitter.classList.add("dragging");
    document.body.classList.add("resizing");
    splitter.setPointerCapture(ev.pointerId);
  });

  splitter.addEventListener("pointermove", (ev) => {
    if (!isDragging) return;
    updateFromClientX(ev.clientX);
  });

  const stopDrag = (ev) => {
    if (!isDragging) return;
    isDragging = false;
    splitter.classList.remove("dragging");
    document.body.classList.remove("resizing");
    if (ev && splitter.hasPointerCapture(ev.pointerId)) {
      splitter.releasePointerCapture(ev.pointerId);
    }
  };

  splitter.addEventListener("pointerup", stopDrag);
  splitter.addEventListener("pointercancel", stopDrag);

  splitter.addEventListener("dblclick", () => {
    applyLayoutRatio(DEFAULT_LEFT_RATIO, true);
  });

  splitter.addEventListener("keydown", (ev) => {
    const current = parseFloat(layout.style.getPropertyValue("--left-pane-ratio")) || DEFAULT_LEFT_RATIO;
    if (ev.key === "ArrowLeft") {
      ev.preventDefault();
      applyLayoutRatio(current - 2, true);
    } else if (ev.key === "ArrowRight") {
      ev.preventDefault();
      applyLayoutRatio(current + 2, true);
    } else if (ev.key === "Home") {
      ev.preventDefault();
      applyLayoutRatio(DEFAULT_LEFT_RATIO, true);
    }
  });
}

async function initApp() {
  initLayoutSplitter();
  $("domainSelect").addEventListener("change", updateDefaultStackHint);
  $("projectForm").addEventListener("submit", handleCreateProject);
  $("btnResetForm").addEventListener("click", resetForm);
  $("btnRefreshList").addEventListener("click", loadProjects);
  $("btnFilterList").addEventListener("click", loadProjects);
  $("btnApproveStage").addEventListener("click", handleApproveStage);
  $("btnRejectStage").addEventListener("click", handleRejectStage);
  $("btnDownloadZip").addEventListener("click", handleDownloadZip);

  $("btnTabHtml").addEventListener("click", () => {
    state.viewMode = "html";
    renderDocumentViewer();
  });
  $("btnTabRaw").addEventListener("click", () => {
    state.viewMode = "raw";
    renderDocumentViewer();
  });

  await checkHealth();
  await loadMeta();
  await loadProjects();
}

document.addEventListener("DOMContentLoaded", initApp);
