const token = location.hash.slice(1);
history.replaceState(null, "", location.pathname);
const el = (id) => document.getElementById(id);
const message = (text) => { el("message").textContent = text; };
let busy = false;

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
  if (!response.ok) throw new Error(response.status === 429 ? "Aguarde um minuto antes de tentar novamente." : "Não foi possível concluir. Tente novamente.");
  return response.json();
}

async function run(action) {
  if (busy) return;
  busy = true;
  try { await action(); }
  catch (error) { message(error.message); }
  finally { busy = false; }
}

function render(state) {
  el("score").textContent = `${state.correct} de ${state.total} resolvidas · ${state.xp} XP`;
  el("task").hidden = state.completed;
  if (state.completed) { message("Trilha concluída. Você resolveu todas as equações!"); return; }
  const q = state.question;
  el("question").textContent = q.prompt;
  el("support").textContent = q.support;
  el("choices").replaceChildren(...q.options.map((text, choice) => {
    const button = document.createElement("button");
    button.textContent = text;
    button.disabled = q.tried.includes(choice);
    button.onclick = () => run(async () => {
      const result = await api("/answer", { item: q.index, choice });
      message(result.correct ? "Certo! Mais 10 XP." : "Ainda não. Peça uma pista ou tente outra opção.");
      render(result.progress);
      if (!result.progress.completed) el("question").focus();
    });
    return button;
  }));
}

el("hint").onclick = () => run(async () => message((await api("/hint")).hint));
run(async () => { render(await api("")); if (!el("task").hidden) message(""); });
