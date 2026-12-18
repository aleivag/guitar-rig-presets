# Guide for AI agents

This repository is a collection of Guitar Rig 7 presets. Each song is a TOML **sheet** in
`presets/<artist-slug>/<song-slug>.toml`; the [ngrr](https://github.com/aleivag/ngrr) tool
builds sheets into `.ngrr` presets, and `site/build.py` builds the website.

## Adding a song (the usual request: "make presets for <song>")

1. **Get ngrr.** `ngrr --version`; otherwise use
   `uvx --from git+https://github.com/aleivag/ngrr ngrr ...` or
   `pip install git+https://github.com/aleivag/ngrr`.
2. **Read the references. Don't guess names.**
   `ngrr docs format` (sheet format) and `ngrr components --markdown` (every component and
   parameter that can be built, with the real gear each one is modeled on).
   Look at an existing sheet, e.g. `presets/pink-floyd/shine-on-you-crazy-diamond.toml`.
3. **Research the tone.** What the guitarist used on that recording (guitar, amp, pedals,
   effects) and how the parts of the song differ. Say when you aren't sure.
4. **Write the sheet** at `presets/<artist-slug>/<song-slug>.toml`:
   - Slugs: lowercase ASCII letters, digits, hyphens (`led-zeppelin/since-ive-been-loving-you.toml`).
   - Required: `title`, `artist`, `description`. Also fill `album`, `year`, `guitarist`,
     `genre`, `tags` and `author` if known. The site groups songs by artist, then by album in
     release order, so use the original studio album (not a compilation) and spell `artist`
     exactly like the other sheets in the same folder.
   - One `[[preset]]` per distinct sound, named `"<Song> - <Part>"`, each with a `part` and a short `description`.
   - Signal chain: dynamics/boost/drive -> amp -> cabinet -> modulation -> delay -> reverb.
     Every amp needs a cabinet: `Matched Cabinet Pro` with `Cabinet` set to the number listed for that amp in its notes (`ngrr components "Matched Cabinet Pro"`).
   - Write every value explicitly. Don't use `template`: factory setups aren't shipped with ngrr, so CI can't build them.
   - Use only listed components. If the original gear has no match, use the closest one and
     say so in the description.
   - Knob values are positions (`0.45`, `"45%"`, `"2:00"`), not milliseconds or dB.
   - In the song `description` (Markdown): the original gear, how the presets approximate it,
     which guitar/pickup to use, which preset is for which part, what to adjust by ear.
5. **Validate:** `ngrr check presets/<artist>/<song>.toml`, then `python site/build.py --check`.
   Fix every error.
6. **Don't commit `.ngrr` files.** CI builds them.
7. **Pull request** (only after the user agrees): branch `preset/<artist-slug>-<song-slug>`,
   commit `Add <Song> by <Artist>`, `gh pr create`. If there's no write access, fork first
   (`gh repo fork --remote`). Say in the PR that AI-written presets haven't been checked by ear.
   CI then comments with a download link to the built presets so a reviewer can listen to them
   in Guitar Rig.

## Other changes

- `site/build.py` (generator), `site/static/` (CSS/JS). Keep the site dependency-free on the
  client: no frameworks or CDNs. Check with `python site/build.py && python -m http.server -d _site`.
- The tool itself (format, components) lives in the ngrr repo, not here.
