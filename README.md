# pr-screenshot-skill

A [Claude Code](https://claude.com/claude-code) skill that puts screenshots in GitHub PR
descriptions. Images beat words, so the skill also tells the agent when to reach for one: every
visible change, and any change a picture explains faster (a before/after, a terminal render, a
timing chart).

## How it uploads

With GitHub's own attachments. The [GitHub CLI](https://cli.github.com) (2.102+) takes
`--attach` on `pr create/edit/comment` and `issue create/edit/comment`, uploading to the same
store as drag-and-drop in the web editor (`github.com/user-attachments/assets/<id>`).

- **Private repos work.** Attachments in a private repo load only for signed-in viewers who can
  see it.
- **Nothing goes in the repo.** No branch, no ref, no repo weight.
- **No bucket and no third party.**

`scripts/pr-screenshots` is a thin layer over `gh pr edit --attach`. It writes a captioned
`## Screenshots` section between `<!-- pr-screenshots:begin/end -->` markers, appends to it or
replaces it with `--replace`, and leaves the rest of the description alone.

Earlier versions stored images on a hidden ref (`refs/pr-screenshots/<pr>`) and linked them by
commit SHA. PRs made that way still read from those refs, so keep them.

![A PR description with screenshots attached by pr-screenshots](docs/img/pr-example.png)

## Install

```bash
git clone https://github.com/kylefritz/pr-screenshot-skill ~/code/pr-screenshot-skill
ln -s ~/code/pr-screenshot-skill ~/.claude/skills/pr-screenshots
ln -s ~/code/pr-screenshot-skill/scripts/pr-screenshots ~/.local/bin/pr-screenshots   # optional: on PATH
```

Needs Python 3 and `gh` 2.102 or newer, logged in. Then Claude puts screenshots on PRs by
itself; you can also ask: "add before/after screenshots to PR 42", "show the new timing in the PR
as a chart".

## Usage

Run it after the PR exists, from a clone of the repo (or pass `--repo`):

```text
pr-screenshots [--pr N|URL] [--repo owner/name] [--replace] [--dry-run]
               FILE[=CAPTION] [FILE[=CAPTION] ...]
```

| Example | What it does |
|---|---|
| `pr-screenshots before.png after-phone.png` | attach to the current branch's PR and append to `## Screenshots` |
| `pr-screenshots 'cart.png=Cart, phone, empty'` | caption a file (default caption: the file name); `--caption TEXT` before the file does the same |
| `pr-screenshots --pr https://github.com/owner/name/pull/12 a.png` | any PR, from any folder |
| `pr-screenshots --replace shots/*.png` | replace the section instead of appending |
| `pr-screenshots --dry-run shots/*.png` | print the new description, change nothing |

png, jpg, gif, webp and svg embed (up to 10 MB); mp4, mov and webm become players (up to 100 MB,
or 10 MB if the repo's owner is on a free plan). File names can have spaces, commas and
parentheses. A file that fails to upload is named, left out of the PR, and the exit code is 1.
For a comment or an issue, use gh directly: `gh pr comment 12 --attach './chart.png#alt text'`.

## What's in here

| File | What it does |
|---|---|
| `SKILL.md` | the instructions Claude follows: when to take screenshots, how, and how to check them |
| `scripts/pr-screenshots` | lays out the Screenshots section and calls `gh pr edit --attach` (Python 3, standard library only) |
| `tests/` | `python3 -m unittest discover tests`, against a stand-in `gh` |

## Event log (off unless you turn it on)

If the folder `~/.local/state/skill-events` (or `$SKILL_EVENTS_DIR`) exists, each run adds one
line to `pr-screenshots.jsonl` there: the time, the operation, whether it worked, how long it
took, how many images and videos, and a short error class. No file names, captions, repos or PR
numbers, and nothing leaves your computer. The script never creates the folder, so without it
nothing is written.

## License

MIT. See [LICENSE](LICENSE).
