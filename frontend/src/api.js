// All server access goes through this file.
// Later, replace these functions with fetch() calls to the backend routes.
const sessionLog = [];

export async function loadLecture(id) {
  const res = await fetch(`/data/${id}_quiz.json`);
  if (!res.ok) throw new Error(`Could not load questions for ${id}`);
  const questions = await res.json();
  return { id, videoUrl: `/data/${id}.mp4`, questions };
}

export function logEvent(type, data = {}) {
  sessionLog.push({ type, t: Date.now(), ...data });
}

export function downloadLog(name) {
  const blob = new Blob([JSON.stringify(sessionLog, null, 2)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `${name}_session_log.json`;
  a.click();
  URL.revokeObjectURL(a.href);
}
