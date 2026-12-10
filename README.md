# ranefattesingh.github.io

Personal site and blog of Fattesingh Rane: **https://ranefattesingh.github.io**

Built with [Hugo](https://gohugo.io) and the [PaperMod](https://github.com/adityatelange/hugo-PaperMod) theme and deployed to GitHub Pages. Blog posts are written on [Medium](https://medium.com/@ranefattesingh) and synced here automatically.

## How it works

| Piece | What it does |
|---|---|
| `.github/workflows/medium-sync.yml` | Runs daily (or on demand), runs `sync-medium.py` and commits any new or changed posts |
| `.github/scripts/sync-medium.py` | Reads the Medium RSS feed and writes a stub per article to `content/posts/` (title, date, summary, tags, cover, canonical URL). Standard-library Python only |
| `layouts/list.html` | PaperMod override: post cards with an `externalUrl` link straight to Medium |
| `layouts/_partials/extend_head.html` | Redirects a post stub to its Medium article |
| `.github/workflows/hugo.yaml` | Builds and deploys on push to `main` and after each successful sync |

Notes on the sync:

- Medium's feed only includes the ~10 most recent articles. Older stubs are kept, so the archive keeps growing.
- Articles are matched by Medium post ID, so renaming one on Medium updates the existing file instead of creating a duplicate.
- Add `mediumSync: false` to a post's front matter to stop the sync from overwriting it.
- Requires the repository secret `MEDIUM_USERNAME`.

## Editing

- **Resume:** edit `data/resume.yaml`. It renders `/resume/` (layout `layouts/resume.html`, styles `assets/css/extended/resume.css`, print-ready with Ctrl+P). Never add a phone number; the repo is public.
- **Contact email:** set once as `params.email` in `hugo.yaml`. The email icon, resume and `{{< email >}}` shortcode all use it.
- **Projects / About:** `content/projects.md`, `content/about.md`.

## Local development

```bash
git clone --recurse-submodules https://github.com/ranefattesingh/ranefattesingh.github.io.git
cd ranefattesingh.github.io

# Hugo extended through Nix (no global install)
nix shell nixpkgs#hugo -c hugo server -D

# Sync Medium posts locally
MEDIUM_USERNAME=ranefattesingh python3 .github/scripts/sync-medium.py
```

`public/` is build output and is not committed.
