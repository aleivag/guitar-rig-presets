// Client-side search over search-index.json.
// Free text (every word must match some field) plus artist / album / guitarist filters.
// State lives in the URL (?q=&artist=&album=&guitarist=) so searches can be linked.
(async function () {
  const $ = (id) => document.getElementById(id);
  const q = $("q"), fArtist = $("f-artist"), fAlbum = $("f-album"), fGuitarist = $("f-guitarist");
  const results = $("results"), browse = $("browse"), count = $("count");
  let index = [];
  try {
    index = await (await fetch("search-index.json")).json();
  } catch (e) {
    return;
  }
  const norm = (s) => String(s).toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  index.forEach((s) => {
    s._h = norm([s.title, s.artist, s.album, s.year, s.guitarist, ...s.tags, ...s.components,
                 ...s.categories, ...s.presets.map((p) => p.name + " " + p.part)].join(" "));
  });
  const uniq = (xs) => [...new Set(xs.filter(Boolean))].sort((a, b) => a.localeCompare(b));

  function fill(select, values, label) {
    const keep = select.value;
    select.innerHTML = `<option value="">${label}</option>` +
      values.map((v) => `<option value="${esc(v)}">${esc(v)}</option>`).join("");
    select.value = values.includes(keep) ? keep : "";
  }
  function refreshOptions() {
    fill(fArtist, uniq(index.map((s) => s.artist)), "All artists");
    const pool = fArtist.value ? index.filter((s) => s.artist === fArtist.value) : index;
    // albums in release order when one artist is picked, alphabetical otherwise
    const albums = fArtist.value
      ? [...new Map(pool.filter((s) => s.album).sort((a, b) => (a.year || 9999) - (b.year || 9999))
          .map((s) => [s.album, 1])).keys()]
      : uniq(pool.map((s) => s.album));
    fill(fAlbum, albums, "All albums");
    fill(fGuitarist, uniq(pool.map((s) => s.guitarist)), "All guitarists");
  }

  function render() {
    refreshOptions();
    const words = norm(q.value).split(/\s+/).filter(Boolean);
    const filters = { artist: fArtist.value, album: fAlbum.value, guitarist: fGuitarist.value };
    const url = new URL(location);
    url.search = "";
    if (q.value.trim()) url.searchParams.set("q", q.value.trim());
    for (const [k, v] of Object.entries(filters)) if (v) url.searchParams.set(k, v);
    history.replaceState(null, "", url);

    const active = words.length || Object.values(filters).some(Boolean);
    if (!active) {
      results.innerHTML = ""; browse.hidden = false; count.textContent = ""; return;
    }
    const hits = index
      .filter((s) => words.every((w) => s._h.includes(w)))
      .filter((s) => Object.entries(filters).every(([k, v]) => !v || s[k] === v))
      .sort((a, b) => a.artist.localeCompare(b.artist) || (a.year || 9999) - (b.year || 9999) ||
                      a.title.localeCompare(b.title));
    browse.hidden = true;
    count.textContent = `${hits.length} song${hits.length === 1 ? "" : "s"}`;
    results.innerHTML = '<div class="cards">' + hits.map((s) =>
      `<a class="card" href="${esc(s.url)}index.html"><strong>${esc(s.title)}</strong>` +
      `<span>${esc([s.artist, s.album, s.year].filter(Boolean).join(" · "))}</span>` +
      `<small>${esc(s.presets.map((p) => p.name).join(", "))}</small></a>`).join("") + "</div>";
  }

  const params = new URL(location).searchParams;
  q.value = params.get("q") || "";
  refreshOptions();
  fArtist.value = params.get("artist") || "";
  refreshOptions();
  fAlbum.value = params.get("album") || "";
  fGuitarist.value = params.get("guitarist") || "";
  q.addEventListener("input", render);
  fArtist.addEventListener("change", () => { fAlbum.value = ""; render(); });
  fAlbum.addEventListener("change", render);
  fGuitarist.addEventListener("change", render);
  render();
})();
