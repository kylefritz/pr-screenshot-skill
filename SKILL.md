---
name: pr-screenshots
description: Put screenshots in a GitHub PR description with GitHub's own uploads (`gh pr edit --attach`), so they work in private repos with nothing pushed to the repo. Use whenever you open or update a PR that changes anything visible (UI, layout, copy, emails, a rendered page, a chart, CLI output), when someone asks for screenshots on a PR or to add them to old PRs, when a picture would explain a change faster than words, or when you need an image in a PR, issue or comment.
---

# PR screenshots

Images beat words. A reviewer who opens a PR on a phone, or reads it over SSH, or just doesn't
want to run the branch, should see what changed without running anything. So:

- **Every PR that changes something you can see gets screenshots**, in its **description** under
  `## Screenshots`, never in a comment (comments scroll away; the description is what people read
  and what gets linked).
- **Reach for a picture for non-UI changes too, whenever it explains faster:** a before/after of a
  rendered page or email, a terminal render of a CLI's new output, a chart of a timing or size
  change (test suite 212 s → 59 s, bundle 1.4 MB → 380 KB), a diagram of a new data flow.

## Uploading: GitHub's native attachments

`gh` (2.102+) uploads files itself with `--attach` on `pr create`, `pr edit`, `pr comment`,
`issue create`, `issue edit` and `issue comment`. Files go to GitHub's attachment store (the same
one as drag-and-drop in the web editor) as `https://github.com/user-attachments/assets/<id>`. In
a private repo those load only for signed-in viewers who can see the repo (anyone else gets a
404). Nothing is pushed to the repo: no branch, no ref, no repo weight.

`scripts/pr-screenshots` (next to this file; also on PATH as `pr-screenshots`) wraps
`gh pr edit --attach`. It lays out a captioned `## Screenshots` section, appends to it or replaces
it on re-runs, and keeps the rest of the description alone. Run it from inside a clone of the
repo, or pass `--repo`:

```sh
pr-screenshots before.png after-phone.png            # PR for the current branch; appends to ## Screenshots
pr-screenshots 'menu.png=Menu, phone, empty cart'    # caption on the file; or --caption TEXT before it
pr-screenshots --replace shots/*.png                 # redo the whole section
pr-screenshots --pr 12 --repo owner/name chart.png   # another PR, or from outside a clone (--pr also takes the URL)
pr-screenshots --dry-run shots/*.png                 # print the new body, change nothing
```

Images (png, jpg, gif, webp, svg) embed with the caption as alt text; video (mp4, mov, webm)
becomes a player. GitHub takes images up to 10 MB and video up to 100 MB (10 MB if the repo's
owner is on a free plan). Any file name works, spaces and parentheses included. If an upload
fails, the script says which file, leaves it out of the PR and exits 1.

Plain `gh` is fine too, especially for comments and issues:

```sh
gh pr comment 12 --attach './timing.png#Test suite, 212 s to 59 s'   # alt text after '#'
gh issue create --title "..." --body-file body.md --attach ./bug.png
gh pr edit 12 --attach ./after.png          # no body flag: appended to the end of the body
```

When the body already references a file by the same path given to `--attach`
(`![Empty cart](./empty.png)`), gh swaps in the uploaded URL there instead of appending. In plain
`gh`, a path with a space or a parenthesis needs angle brackets, `![Cart](<./empty cart.png>)`;
otherwise the image lands at the end of the body and the local path stays in the text.

**Run it from the right checkout.** With no `--pr`, the script picks the PR for the current
directory's branch. From the main checkout, that's whatever branch is checked out there, which can
be another PR. In a worktree, run it from the worktree or pass `--pr N`.

## Taking the screenshots

- **Shoot the real thing**: the dev server, a preview build, or the deployed site. Never a mockup.
- **Phone width (390×844) by default.** Add desktop (1280×900) when the layout differs there.
- **Before and after** for a visual fix, taken at the same size and scroll position.
- **Show the state the PR is about**: the empty state, the open menu, the error, the toggle
  switched on, not just the page's first screen.
- **Name files for what they show** (`after-phone-empty-cart.png`, not `shot1.png`); the name
  becomes the default caption. Write a caption (`file.png=Caption`) for anything the name can't say.
- **Look at every image yourself before uploading.** A screenshot of a spinner, a login wall or
  the wrong page is worse than none.
- **Check what's in the frame.** In a public repo anyone can see the images, and an uploaded
  attachment can't be deleted from the command line. No secrets or tokens, no personal data, no
  other customers' records, no notification banners. Use seed or demo data. Strip EXIF (GPS) from
  photos: re-saving through an image tool does it. Crop to the change.
- With the Playwright MCP, screenshots can only be written inside its allowed directories; save
  there and pass the paths.

## Putting them in the PR

1. Open the PR first, then run the script (or `gh pr edit --attach`). Or attach at creation:
   `gh pr create ... --attach ./after.png`.
2. **Verify the images load in a logged-in browser.** `curl` is unauthenticated (it gets a 404
   for a private repo's attachments) and `gh` doesn't fetch images, so neither proves it. Open the
   PR and check every image in the description rendered (in a browser automation tool:
   `naturalWidth > 0` on the body's `img` elements).
3. **Captions are by hand.** When a later change renumbers or moves what the screenshots show,
   re-shoot and re-run with `--replace`, then read each caption against its image.

## Getting an image back

To reuse a PR's screenshot (say, in a What's New entry), download its attachment URL with gh's
token. That works for private repos:

```sh
curl -sL -H "Authorization: Bearer $(gh auth token)" -o shot.png \
  https://github.com/user-attachments/assets/<id>
```

For an older hidden-ref link (`github.com/<owner>/<repo>/raw/<sha>/<file>`):
`git fetch origin '+refs/pr-screenshots/*:refs/pr-screenshots/*'`, then
`git show <sha>:<file> > shot.png`.

## Older PRs: hidden-ref images

Before gh had `--attach`, this skill stored images on hidden refs (`refs/pr-screenshots/<pr>`,
or a `screenshots/pr-<pr>` branch) and linked them as `github.com/<owner>/<repo>/raw/<sha>/<file>`.
Those PRs still depend on those refs. **Don't delete them**: the images break once GitHub
garbage-collects the commits. New uploads don't create refs.

Don't push image files to the PR's own branch just to get a URL: they'd land in the diff and,
after a merge, in the default branch forever.
