# briannagrimm.com

A static copy of the Wix site, built and published to GitHub Pages by GitHub Actions.

## Folders

- `Posts/YYMMDD/`: one folder per LinkedIn post (`description.md`, `img.png`, optional `img.gif`). This is the content you edit.
- `Resources/template/`: copy this folder to start a new post.
- `site/`: the stylesheet, search script and site images.
- `build.py`: turns `Posts/` and `site/` into the website, in `_site/`.
- `.github/workflows/pages.yml`: builds and publishes the site on every push to `main`.

`_site/` is generated and isn't committed.

## Add a post

1. Copy `Resources/template` to `Posts/YYMMDD` (the post date).
2. Fill in `description.md`, and add `img.png` (the grid thumbnail) and `img.gif` (shown on the post page, if you have one).
3. Commit and push to `main`. GitHub Actions rebuilds the site and publishes it in a minute or two; you can follow it on the repository's **Actions** tab.

## Preview locally

Build and serve the site (needs Python 3.12 or later):

```powershell
python build.py
```

```powershell
python -m http.server 8000 --directory _site
```

Then open http://localhost:8000.

## One-time GitHub Pages setup

1. In the repository on GitHub, go to **Settings > Pages**.
2. Under **Build and deployment**, set **Source** to **GitHub Actions**.
3. Push to `main`, or run the **Build and deploy site** workflow from the **Actions** tab.

On a free GitHub account, Pages only works if the repository is public.

To use briannagrimm.com, enter it under **Custom domain** in the same settings page and point your DNS at GitHub Pages. With Actions deployment, the domain lives in the settings, not in a file in the repository.
