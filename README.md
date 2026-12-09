# briannagrimm.com

A static copy of the Wix site, built for GitHub Pages.

## Folders

- `Posts/YYMMDD/`: one folder per LinkedIn post (`description.md`, `img.png`, optional `img.gif`). This is the content you edit.
- `Resources/template/`: copy this folder to start a new post.
- `site/`: the stylesheet and search script.
- `build.py`: turns `Posts/` into the website.
- `docs/`: the generated website. Don't edit it by hand; every build overwrites it.

## Add a post

1. Copy `Resources/template` to `Posts/YYMMDD` (the post date).
2. Fill in `description.md`, and add `img.png` (the grid thumbnail) and `img.gif` (shown on the post page, if you have one).
3. Run the build, then commit and push.

```powershell
python build.py
```

## Preview locally

```powershell
python -m http.server 8000 --directory docs
```

Then open http://localhost:8000.

## Publish on GitHub Pages

1. Push this repository to GitHub.
2. In the repository, go to **Settings > Pages**.
3. Under **Build and deployment**, choose **Deploy from a branch**, then pick `main` and the `/docs` folder.
4. To keep the briannagrimm.com domain, set `CUSTOM_DOMAIN` in `build.py`, rebuild, enter the same domain under **Custom domain**, and point your DNS at GitHub Pages.
