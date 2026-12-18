# Guitar Rig Presets

Native Instruments **Guitar Rig 7** presets for songs, written as readable text and
built with [ngrr](https://github.com/aleivag/ngrr).

**Browse and download: <https://aleivag.github.io/guitar-rig-presets/>**

## Using a preset

1. Find the song on the [site](https://aleivag.github.io/guitar-rig-presets/) and download
   a preset (`.ngrr`) or the `.zip` with all the presets for that song.
2. Load it in Guitar Rig 7: drag the `.ngrr` onto Guitar Rig, or copy it into your user presets folder.
3. Read the song's notes: which guitar and pickup to use, which preset goes with which part,
   and what to adjust by ear (delay times, gain for your guitar's output).

## How the presets are made

Every song is one **sheet**, a TOML file in [`presets/<artist>/<song>.toml`](presets). A sheet has:

- information about the song (title, artist, album, year, guitarist, tags), used for the index and search;
- a Markdown description: the original gear, how the presets approximate it, how to play them;
- one `[[preset]]` per sound in the song (intro, verse, solo ...), each listing Guitar Rig
  components in signal order with their knob settings.

```toml
title     = "Shine On You Crazy Diamond"
artist    = "Pink Floyd"
album     = "Wish You Were Here"
year      = 1975
guitarist = "David Gilmour"
tags      = ["fuzz", "echo"]
description = '''
Gilmour's tone across Parts I–V ...
'''

[[preset]]
name = "Shine On - Lead"
part = "Solos"

[[preset.component]]
type    = "Big Fuzz"
enabled = true
params  = { Sustain = "68%", Tone = "42%", Volume = "35%" }   # or clock positions: "2:00"

[[preset.component]]
type   = "Matched Cabinet Pro"
params = { Cabinet = 5 }      # the cab matched to the High White
```

[ngrr](https://github.com/aleivag/ngrr) turns each `[[preset]]` into a `.ngrr` file.
GitHub Actions validates every sheet on each pull request and, on merge, rebuilds all
presets and publishes the site. Built `.ngrr` files are not stored in the repository.

Full format: [sheet format](https://github.com/aleivag/ngrr/blob/main/src/ngrr/data/sheet-format.md) ·
available components: [component reference](https://github.com/aleivag/ngrr/blob/main/docs/components.md).

## Contributing a song

```bash
pipx install "ngrr[tui] @ git+https://github.com/aleivag/ngrr"   # or download a binary from its releases
ngrr new --title "Song" --artist "Band" -o presets/band/song.toml
ngrr view presets/band/song.toml      # live view of the rack while you edit
ngrr check presets/band/song.toml     # validate
ngrr build presets/band/song.toml -o /tmp/try   # try the presets in Guitar Rig
```

Already have presets you made in Guitar Rig? Turn them into a sheet:

```bash
ngrr export "Song - Clean.ngrr" "Song - Lead.ngrr" --title "Song" --artist "Band" -o presets/band/song.toml
```

Then open a pull request. Rules:

- One song per file: `presets/<artist-slug>/<song-slug>.toml`, lowercase letters, digits and hyphens.
- `title`, `artist` and `description` are required. Preset names look like `"<Song> - <Part>"`.
- Say honestly what's approximated: Guitar Rig's components are models, and knob positions aren't real-world units.
- Fill in `album` and `year`: the site groups each artist's songs by album, in release order.
  Use exactly the same `artist` spelling as the other sheets in that folder.
- Run `python site/build.py --check` (or `ngrr check`) before pushing.

When you open the pull request, CI builds the presets of the sheets you changed and
comments with a download link, so reviewers can load them in Guitar Rig and listen.

### With an AI assistant

The presets can be written by an AI. It needs to know ngrr's format and the
components it can use:

- **Claude Code**: `/plugin marketplace add aleivag/ngrr`, then `/plugin install guitar-rig@ngrr`.
  Then ask, for example: *"Make Guitar Rig presets for Since I've Been Loving You by Led Zeppelin
  and open a PR to guitar-rig-presets."* Working inside a clone of this repo also works without
  the plugin: [AGENTS.md](AGENTS.md) explains the workflow.
- **Other coding agents** (Codex, Cursor, Gemini CLI ...): they read [AGENTS.md](AGENTS.md).
- **Chat AIs**: run `ngrr prompt "Since I've Been Loving You, Led Zeppelin"` and paste the
  output, or give it <https://aleivag.github.io/guitar-rig-presets/llms.txt>.

Check AI-written presets by ear before submitting.

## Building the site locally

```bash
pip install -r requirements.txt
python site/build.py          # writes _site/
python -m http.server -d _site
```

## License

Sheets and presets: [CC BY 4.0](LICENSE). Not affiliated with Native Instruments;
Guitar Rig is a trademark of Native Instruments. Song and artist names are used only to describe which tone a preset approximates.
