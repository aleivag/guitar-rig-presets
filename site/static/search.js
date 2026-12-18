// Client-side search over search-index.json: every word must match some field.
(async function () {
  const q = document.getElementById("q");
  const results = document.getElementById("results");
  const browse = document.getElementById("browse");
  const count = document.getElementById("count");
  let index = [];
  try {
    index = await (await fetch("search-index.json")).json();
  } catch (e) {
    return;
  }
  const norm = (s) => String(s).toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  const haystack = (s) => norm([
    s.title, s.artist, s.album, s.year, s.guitarist, ...s.tags, ...s.components, ...s.categories,
    ...s.presets.map((p) => p.name + " " + p.part),
  ].join(" "));
  index.forEach((s) => (s._h = haystack(s)));
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  function render() {
    const words = norm(q.value).split(/\s+/).filter(Boolean);
    const url = new URL(location);
    if (words.length) url.searchParams.set("q", q.value); else url.searchParams.delete("q");
    history.replaceState(null, "", url);
    if (!words.length) {
      results.innerHTML = ""; browse.hidden = false; count.textContent = ""; return;
    }
    const hits = index.filter((s) => words.every((w) => s._h.includes(w)));
    browse.hidden = true;
    count.textContent = `${hits.length} song${hits.length === 1 ? "" : "s"}`;
    results.innerHTML = '<div class="cards">' + hits.map((s) =>
      `<a class="card" href="${esc(s.url)}index.html"><strong>${esc(s.title)}</strong>` +
      `<span>${esc(s.artist)}${s.year ? " · " + esc(s.year) : ""}</span>` +
      `<small>${esc(s.presets.map((p) => p.name).join(", "))}</small></a>`).join("") + "</div>";
  }
  q.addEventListener("input", render);
  const initial = new URL(location).searchParams.get("q");
  if (initial) { q.value = initial; }
  render();
})();
