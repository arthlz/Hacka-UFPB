const token = location.hash.slice(1);
history.replaceState(null, "", location.pathname);
const el = (id) => document.getElementById(id);
const message = (text) => { el("message").textContent = text; };
let busy = false;
let state = null;

// O apelido fica só neste navegador; o servidor nunca o recebe.
const nickname = el("nickname");
nickname.value = localStorage.getItem("nickname") || "";
nickname.addEventListener("input", () => {
  localStorage.setItem("nickname", nickname.value.trim());
});

async function api(path, body) {
  const response = await fetch(`/practice${path}`, {
    method: path ? "POST" : "GET",
    headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
    credentials: "omit",
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (response.status === 401) {
    el("task").hidden = true;
    throw new Error("Reabra o link individual enviado pelo docente. Se expirou, peça um novo.");
  }
  if (!response.ok) {
    throw new Error(response.status === 429 ? "Aguarde um minuto antes de tentar novamente." : "Não foi possível concluir. Tente novamente.");
  }
  return response.json();
}

async function run(action) {
  if (busy) return;
  busy = true;
  try { await action(); }
  catch (error) { message(error.message); }
  finally { busy = false; }
}

function applyAdaptation(adaptation) {
  document.body.classList.toggle("density-reduced", adaptation.visual_density === "reduced");
  document.body.classList.toggle("motion-reduced", adaptation.motion === "reduced");
  el("pause").hidden = !adaptation.encourage_breaks;
  el("rationale").textContent = adaptation.rationale || "";
}

function renderProfile(profile) {
  el("level").textContent = profile.level;
  const pct = profile.xp_to_next > 0
    ? Math.round((profile.xp_in_level / profile.xp_to_next) * 100)
    : 100;
  el("xpFill").style.width = `${pct}%`;
  el("xpBar").setAttribute("aria-valuenow", String(pct));
  el("xpText").textContent = `${profile.xp} XP · ${profile.xp_to_next - profile.xp_in_level} para o nível ${profile.level + 1}`;
  el("streak").textContent = `${profile.streak_days} ${profile.streak_days === 1 ? "dia seguido" : "dias seguidos"}`;
}

function badgeNode(badge, earned) {
  const wrap = document.createElement("div");
  wrap.className = `badge ${earned ? "earned" : "locked"}`;
  wrap.title = badge.description;
  wrap.setAttribute("aria-label", `${badge.title}: ${badge.description}${earned ? " (conquistada)" : " (a conquistar)"}`);
  const icon = document.createElement("span");
  icon.className = "badge-icon";
  icon.textContent = earned ? "OK" : "…";
  const title = document.createElement("span");
  title.textContent = badge.title;
  wrap.append(icon, title);
  return wrap;
}

function renderBadges(profile) {
  const earned = profile.badges.map((b) => badgeNode(b, true));
  const locked = (profile.next_badges || []).map((b) => badgeNode(b, false));
  el("badges").replaceChildren(...earned, ...locked);
}

function renderPath() {
  const total = state.total;
  const current = state.completed ? null : state.question.index;
  const nodes = [];
  for (let i = 0; i < total; i++) {
    const node = document.createElement("button");
    node.type = "button";
    node.className = "node";
    node.disabled = true;
    if (i === current) node.classList.add("current");
    else if (i < current || state.completed) node.classList.add("done");
    else node.classList.add("todo");
    node.setAttribute("aria-label", `Questão ${i + 1}`);
    const ring = document.createElement("span");
    ring.className = "ring";
    ring.textContent = i < current || state.completed ? "" : String(i + 1);
    const cap = document.createElement("span");
    cap.className = "cap";
    cap.textContent = `Questão ${i + 1}`;
    node.append(ring, cap);
    nodes.push(node);
  }
  el("path").replaceChildren(...nodes);
}

function renderTask() {
  const task = el("task");
  if (state.completed) {
    task.hidden = true;
    message("Trilha concluída. Você resolveu todas as questões!");
    return;
  }
  task.hidden = false;
  const q = state.question;
  el("support").textContent = q.support;
  el("question").textContent = q.prompt;
  el("choices").replaceChildren(...q.options.map((text, choice) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "choice";
    button.textContent = text;
    if (q.tried.includes(choice)) {
      button.disabled = true;
      button.classList.add("tried");
    }
    button.addEventListener("click", () => run(async () => {
      const result = await api("/answer", { item: q.index, choice });
      state = { ...result.progress, profile: result.profile };
      afterAnswer(result, button);
    }));
    return button;
  }));
}

function afterAnswer(result, clicked) {
  const calm = result.profile.adaptation.feedback_tone === "calm";
  if (result.correct) {
    let text = calm ? "Certo. Você ganhou 10 XP." : "Muito bem! Você ganhou 10 XP.";
    if (result.leveled_up) {
      text += ` Você subiu para o nível ${result.profile.level}.`;
    }
    if (result.new_badges && result.new_badges.length) {
      text += ` Nova conquista: ${result.new_badges[0].title}.`;
    }
    message(text);
    render();
    if (!state.completed) el("question").focus();
  } else {
    clicked.classList.add("wrong");
    message("Ainda não. Peça uma pista ou tente outra opção.");
    render();
    el("question").focus();
  }
}

function render() {
  applyAdaptation(state.profile.adaptation);
  renderProfile(state.profile);
  renderBadges(state.profile);
  renderPath();
  renderTask();
}

el("hint").addEventListener("click", () => run(async () => {
  message((await api("/hint")).hint);
}));

el("pause").addEventListener("click", () => {
  message("Respire. Você pode voltar quando quiser.");
});

run(async () => {
  state = await api("");
  render();
  if (!el("task").hidden) message("");
});