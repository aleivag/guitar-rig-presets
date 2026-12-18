#!/usr/bin/env python3
"""Validate every sheet in presets/ and build the static site.

    python site/build.py            # build into _site/
    python site/build.py --check    # validate only (what CI runs on pull requests)

Needs ngrr (https://github.com/aleivag/ngrr) and, for nicer descriptions, the
`markdown` package (pip install -r requirements.txt).
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path
from urllib.parse import quote

import ngrr
from ngrr.reference import components_markdown, format_guide
from ngrr.values import knob_to_clock

try:
    import markdown as _md
except ImportError:                       # optional
    _md = None

ROOT = Path(__file__).resolve().parent.parent
PRESETS = ROOT / "presets"
STATIC = Path(__file__).resolve().parent / "static"
REPO = "https://github.com/aleivag/guitar-rig-presets"
SITE_TITLE = "Guitar Rig Presets"
SLUG = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
REQUIRED = ("title", "artist", "description")

CATEGORY_COLORS = {
    "Amplifiers": "#e06c4f", "Cabinets & Mics": "#c8a464", "Distortion": "#f0a030",
    "Dynamics": "#5fb3b3", "Modulation": "#7ccf6a", "Delay": "#5c9ded", "Reverb": "#b48ead",
}


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def md(text: str) -> str:
    if not text:
        return ""
    if _md:
        return _md.markdown(text, extensions=["tables", "fenced_code", "sane_lists"])
    return "".join(f"<p>{esc(p)}</p>" for p in text.split("\n\n"))


def as_list(v) -> list[str]:
    if not v:
        return []
    return [str(x) for x in (v if isinstance(v, list) else [v])]


# -- loading and validation ------------------------------------------------

class Song:
    def __init__(self, path: Path, sheet: ngrr.Sheet, built: list):
        self.path, self.sheet, self.built = path, sheet, built
        rel = path.relative_to(PRESETS)
        self.artist_slug, self.slug = rel.parts[0], path.stem
        self.url = f"{self.artist_slug}/{self.slug}/"
        self.meta = sheet.meta

    @property
    def title(self):
        return str(self.meta.get("title", self.slug))

    @property
    def artist(self):
        return str(self.meta.get("artist", self.artist_slug))

    @property
    def album(self) -> str:
        return str(self.meta.get("album", "") or "")

    @property
    def year(self):
        y = self.meta.get("year")
        return y if isinstance(y, int) and y > 0 else None

    @property
    def album_slug(self) -> str:
        return slugify(self.album) if self.album else "other-songs"


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "x"


def plural(n: int, word: str) -> str:
    return f"{n} {word}{'' if n == 1 else 's'}"


def group_by_artist(songs: list[Song]) -> dict[str, list[Song]]:
    """artist slug -> songs, artists sorted by name."""
    out: dict[str, list[Song]] = {}
    for song in sorted(songs, key=lambda x: (x.artist.lower(), x.title.lower())):
        out.setdefault(song.artist_slug, []).append(song)
    return out


def group_by_album(songs: list[Song]) -> list[tuple[str, int | None, list[Song]]]:
    """(album, year, songs) sorted by year then name; songs without an album last."""
    albums: dict[str, list[Song]] = {}
    for song in songs:
        albums.setdefault(song.album, []).append(song)
    out = []
    for name, items in albums.items():
        years = [x.year for x in items if x.year]
        out.append((name, min(years) if years else None, sorted(items, key=lambda x: x.title.lower())))
    return sorted(out, key=lambda a: (a[0] == "", a[1] or 9999, a[0].lower()))


def load_songs(lib: ngrr.Library) -> tuple[list[Song], list[str]]:
    songs, errors = [], []
    for path in sorted(PRESETS.rglob("*")):
        if path.is_dir() or path.name.startswith("."):
            continue
        rel = path.relative_to(ROOT)
        if path.suffix != ".toml":
            errors.append(f"{rel}: only .toml sheets belong in presets/ (built .ngrr files are made by CI)")
            continue
        parts = path.relative_to(PRESETS).parts
        if len(parts) != 2 or not SLUG.match(parts[0]) or not SLUG.match(path.stem):
            errors.append(f"{rel}: must be presets/<artist-slug>/<song-slug>.toml "
                          "(lowercase letters, digits and hyphens)")
            continue
        try:
            sheet = ngrr.load_sheet(path)
            missing = [k for k in REQUIRED if not sheet.meta.get(k)]
            if missing:
                raise ValueError(f"missing {', '.join(missing)}")
            built = ngrr.build_sheet(sheet, lib)
        except (ValueError, OSError) as ex:
            errors.append(f"{rel}: {ex}")
            continue
        songs.append(Song(path, sheet, built))
    names: dict[str, set[str]] = {}
    for song in songs:
        names.setdefault(song.artist_slug, set()).add(song.artist)
    for slug, found in names.items():
        if len(found) > 1:
            errors.append(f"presets/{slug}/: sheets disagree on the artist name: {', '.join(sorted(found))}")
    return songs, errors


# -- rendering -------------------------------------------------------------

def page(title: str, body: str, depth: int, description: str = "") -> str:
    up = "../" * depth
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description or 'Guitar Rig 7 presets for songs, built from text with ngrr')}">
<link rel="stylesheet" href="{up}static/style.css">
</head>
<body>
<header class="top"><a class="brand" href="{up}index.html">🎸 {SITE_TITLE}</a>
<nav><a href="{up}index.html#artists">Artists</a><a href="{up}about.html">How it works</a><a href="{REPO}">GitHub</a></nav></header>
<main>
{body}
</main>
<footer>Presets built with <a href="https://github.com/aleivag/ngrr">ngrr</a>.
Not affiliated with Native Instruments. Guitar Rig is a trademark of Native Instruments.</footer>
</body>
</html>
"""


def knob(name: str, v, mine: bool, color: str) -> str:
    cls = "param mine" if mine else "param"
    if isinstance(v, int):
        state = ("on" if v else "off") if v in (0, 1) else str(v)
        return f'<div class="{cls}"><span class="pname">{esc(name)}</span><span class="switch s{min(v, 1)}">{esc(state)}</span></div>'
    pct = v * 100
    return (f'<div class="{cls}"><span class="pname">{esc(name)}</span>'
            f'<span class="bar"><span style="width:{pct:.1f}%;background:{color}"></span></span>'
            f'<span class="pval">{pct:.0f}%</span><span class="clock">{knob_to_clock(v)}</span></div>')


def rack_html(pdef: ngrr.PresetDef, data: bytes, lib: ngrr.Library) -> str:
    units = ngrr.Preset(data).units()
    out = ['<div class="rack">']
    for i, u in enumerate(units):
        comp = lib.components.get(u.type)
        cat = comp.category if comp else ""
        color = CATEGORY_COLORS.get(cat, "#aaa")
        explicit = {k.lower() for k in pdef.components[i].params} if i < len(pdef.components) else set()
        mine = [knob(k, v, True, color) for k, v in u.params.items() if k.lower() in explicit]
        rest = [knob(k, v, False, "#666") for k, v in u.params.items() if k.lower() not in explicit]
        state = {True: "on", False: "off", None: ""}[u.enabled]
        tpl = f'<p class="tpl">setup: {esc(u.template)}</p>' if u.template else ""
        note = pdef.components[i].note if i < len(pdef.components) else ""
        title = esc(comp.description) if comp and comp.description else ""
        out.append(f'<section class="unit {state}" style="--c:{color}">'
                   f'<h4 title="{title}"><span class="led"></span>{esc(u.type)}'
                   f'<span class="cat">{esc(cat)}</span></h4>{tpl}')
        if note:
            out.append(f'<p class="note">{esc(note)}</p>')
        out.append("".join(mine) or '<p class="note">Baseline settings' + (" of the setup" if u.template else "") + "</p>")
        if rest:
            out.append(f'<details><summary>{len(rest)} more parameters</summary>{"".join(rest)}</details>')
        out.append("</section>")
    out.append("</div>")
    return "".join(out)


def song_page(song: Song, lib: ngrr.Library) -> str:
    m = song.meta
    facts = []
    for k, label in (("album", "Album"), ("year", "Year"), ("guitarist", "Guitarist"), ("author", "Sheet by"),
                     ("guitar_rig", "Guitar Rig")):
        if m.get(k):
            facts.append(f"<dt>{label}</dt><dd>{esc(m[k])}</dd>")
    tags = "".join(f'<a class="tag" href="../../index.html?q={quote(t)}">{esc(t)}</a>'
                   for t in as_list(m.get("genre")) + as_list(m.get("tags")))
    links = "".join(f'<li><a href="{esc(u)}">{esc(u)}</a></li>' for u in as_list(m.get("links")))
    presets = []
    for pdef, data in song.built:
        fname = ngrr.safe_filename(pdef.name)
        presets.append(
            f'<article class="preset" id="{esc(re.sub(r"[^a-z0-9]+", "-", pdef.name.lower()))}">'
            f'<div class="phead"><div><h3>{esc(pdef.name)}</h3>'
            + (f'<p class="part">{esc(pdef.part)}</p>' if pdef.part else "")
            + f'</div><a class="btn" href="{quote(fname)}" download>Download .ngrr</a></div>'
            + md(pdef.description) + rack_html(pdef, data, lib) + "</article>")
    src = song.path.relative_to(ROOT).as_posix()
    body = f"""
<p class="crumbs"><a href="../../index.html#artists">Artists</a> › <a href="../index.html">{esc(song.artist)}</a>{(' › <a href="../index.html#' + esc(song.album_slug) + '">' + esc(song.album) + '</a>') if song.album else ''}</p>
<h1>{esc(song.title)}</h1>
<p class="artist">{esc(song.artist)}</p>
<dl class="facts">{''.join(facts)}</dl>
<p class="tags">{tags}</p>
<div class="actions"><a class="btn" href="{esc(song.slug)}.zip">Download all ({len(song.built)} preset{"s" if len(song.built) != 1 else ""}, .zip)</a>
<a class="btn ghost" href="{esc(song.slug)}.toml">Sheet (TOML)</a>
<a class="btn ghost" href="{REPO}/blob/main/{esc(src)}">Edit on GitHub</a></div>
<div class="desc">{md(song.sheet.description)}</div>
{('<h2>Links</h2><ul>' + links + '</ul>') if links else ''}
<h2>Presets</h2>
{''.join(presets)}
"""
    return page(f"{song.title} - {song.artist} | {SITE_TITLE}", body, 2,
                f"Guitar Rig 7 presets for {song.title} by {song.artist}")


def song_card(song: Song, prefix: str, show_artist: bool, show_album: bool) -> str:
    sub = []
    if show_artist:
        sub.append(song.artist)
    if show_album and song.album:
        sub.append(song.album)
    if song.year:
        sub.append(str(song.year))
    names = ", ".join(p.name for p, _ in song.built)
    return (f'<a class="card" href="{prefix}{esc(song.url)}index.html">'
            f'<strong>{esc(song.title)}</strong><span>{esc(" · ".join(sub))}</span>'
            f'<small>{plural(len(song.built), "preset")}: {esc(names)}</small></a>')


def artist_page(items: list[Song]) -> str:
    artist = items[0].artist
    albums = group_by_album(items)
    real = [a for a in albums if a[0]]
    toc = " ".join(f'<a href="#{esc(items_[0].album_slug)}">{esc(name)}</a>' for name, _y, items_ in real)
    sections = []
    for name, year, songs_ in albums:
        title = esc(name) if name else "Other songs"
        when = f' <span class="muted">({year})</span>' if year and name else ""
        cards = "".join(song_card(x, "../", show_artist=False, show_album=False) for x in songs_)
        sections.append(f'<section class="album" id="{esc(songs_[0].album_slug)}"><h2>{title}{when}</h2>'
                        f'<div class="cards">{cards}</div></section>')
    guitarists = sorted({x.meta.get("guitarist") for x in items if x.meta.get("guitarist")})
    n_presets = sum(len(x.built) for x in items)
    body = f"""
<p class="crumbs"><a href="../index.html#artists">Artists</a></p>
<h1>{esc(artist)}</h1>
<p class="artist">{plural(len(items), "song")} · {plural(n_presets, "preset")}{(' · ' + esc(', '.join(guitarists))) if guitarists else ''}</p>
{('<p class="artists-nav left">' + toc + '</p>') if len(real) > 1 else ''}
{''.join(sections)}
"""
    return page(f"{artist} | {SITE_TITLE}", body, 1, f"Guitar Rig 7 presets for songs by {artist}")


def index_page(songs: list[Song]) -> str:
    artists = []
    for slug, items in group_by_artist(songs).items():
        albums = [a for a, _y, _s in group_by_album(items) if a]
        artists.append(
            f'<a class="card" href="{esc(slug)}/index.html"><strong>{esc(items[0].artist)}</strong>'
            f'<span>{plural(len(items), "song")}' + (f' · {plural(len(albums), "album")}' if albums else "") + '</span>'
            f'<small>{esc(", ".join(albums))}</small></a>')
    n_presets = sum(len(x.built) for x in songs)
    body = f"""
<section class="hero">
<h1>Guitar Rig presets for songs</h1>
<p>{n_presets} presets for {len(songs)} songs. Each one is a readable text sheet that
<a href="https://github.com/aleivag/ngrr">ngrr</a> turns into Guitar Rig 7 presets.
<a href="about.html">How it works</a> · <a href="{REPO}">Contribute</a></p>
<input id="q" type="search" placeholder="Search songs, artists, guitarists, gear, tags…" autofocus autocomplete="off">
<div class="filters">
<select id="f-artist" aria-label="Artist"><option value="">All artists</option></select>
<select id="f-album" aria-label="Album"><option value="">All albums</option></select>
<select id="f-guitarist" aria-label="Guitarist"><option value="">All guitarists</option></select>
</div>
<p id="count" class="muted"></p>
</section>
<div id="results"></div>
<div id="browse">
<h2 id="artists">Artists</h2>
<div class="cards">{''.join(artists)}</div>
</div>
<script src="static/search.js"></script>
"""
    return page(SITE_TITLE, body, 0)


def about_page(readme: str) -> str:
    return page(f"How it works | {SITE_TITLE}", f'<div class="desc">{md(readme)}</div>', 0)


def search_index(songs: list[Song], lib: ngrr.Library) -> list[dict]:
    out = []
    for s in songs:
        m = s.meta
        comps = sorted({c.type for p, _ in s.built for c in p.components})
        cats = sorted({lib.components[c].category for c in comps if c in lib.components})
        out.append({
            "url": s.url, "title": s.title, "artist": s.artist, "artist_url": f"{s.artist_slug}/",
            "album": s.album, "year": s.year or "",
            "guitarist": str(m.get("guitarist", "")),
            "tags": as_list(m.get("genre")) + as_list(m.get("tags")),
            "presets": [{"name": p.name, "part": p.part} for p, _ in s.built],
            "components": comps, "categories": cats,
        })
    return out


def llms_txt(songs: list[Song], base: str) -> str:
    lines = [f"# {SITE_TITLE}", "",
             "> Guitar Rig 7 presets for songs. Each song is a TOML sheet that the ngrr tool "
             "(https://github.com/aleivag/ngrr) builds into .ngrr preset files.", "",
             "To create a new preset for a song: read sheet-format.md and components.md below, write a "
             f"sheet, validate it with `ngrr check`, and open a pull request to {REPO} adding "
             "presets/<artist-slug>/<song-slug>.toml. See the repository's AGENTS.md.", "",
             "## Docs", "",
             f"- [Sheet format]({base}sheet-format.md)",
             f"- [Component reference]({base}components.md): every buildable component and parameter",
             f"- [Search index]({base}search-index.json)", "",
             "## Songs", ""]
    for s in sorted(songs, key=lambda s: (s.artist.lower(), s.title.lower())):
        lines.append(f"- [{s.artist} - {s.title}]({base}{s.url}{s.slug}.toml)")
    return "\n".join(lines) + "\n"


# -- main ------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="validate only, don't write the site")
    ap.add_argument("-o", "--output", default=str(ROOT / "_site"))
    ap.add_argument("--base-url", default="https://aleivag.github.io/guitar-rig-presets/")
    args = ap.parse_args(argv)

    lib = ngrr.Library.load(user=False)
    songs, errors = load_songs(lib)
    for e in errors:
        print(f"ERROR {e}", file=sys.stderr)
    print(f"{len(songs)} songs, {sum(len(s.built) for s in songs)} presets OK; {len(errors)} errors")
    if errors:
        sys.exit(1)
    if args.check:
        return

    out = Path(args.output)
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(STATIC, out / "static")
    for s in songs:
        d = out / s.artist_slug / s.slug
        d.mkdir(parents=True)
        shutil.copy(s.path, d / f"{s.slug}.toml")
        with zipfile.ZipFile(d / f"{s.slug}.zip", "w", zipfile.ZIP_DEFLATED) as z:
            for pdef, data in s.built:
                (d / ngrr.safe_filename(pdef.name)).write_bytes(data)
                z.writestr(ngrr.safe_filename(pdef.name), data)
            z.write(s.path, f"{s.slug}.toml")
        (d / "index.html").write_text(song_page(s, lib), encoding="utf-8")
    for slug, items in group_by_artist(songs).items():
        (out / slug / "index.html").write_text(artist_page(items), encoding="utf-8")
    (out / "index.html").write_text(index_page(songs), encoding="utf-8")
    (out / "about.html").write_text(about_page((ROOT / "README.md").read_text(encoding="utf-8")), encoding="utf-8")
    (out / "search-index.json").write_text(json.dumps(search_index(songs, lib), ensure_ascii=False, indent=1),
                                           encoding="utf-8")
    (out / "sheet-format.md").write_text(format_guide(), encoding="utf-8")
    (out / "components.md").write_text(components_markdown(lib), encoding="utf-8")
    (out / "llms.txt").write_text(llms_txt(songs, args.base_url), encoding="utf-8")
    (out / ".nojekyll").write_text("")
    print(f"site written to {out}")


if __name__ == "__main__":
    main()
