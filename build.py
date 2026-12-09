"""Build the static site for GitHub Pages from the Posts/ folders.

Run:  python build.py
Each Posts/YYMMDD/ folder holds description.md, img.png and (optionally) img.gif.
The script writes the finished site into _site/ (index.html, posts/, about/, search/,
assets/posts.json). On every push to main, the GitHub Actions workflow in
.github/workflows/pages.yml runs this script and deploys _site/ to GitHub Pages.
_site/ is not committed; it is rebuilt from scratch every time.
"""
import html
import json
import os
import re
import shutil
from datetime import datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
POSTS_DIR = os.path.join(ROOT, 'Posts')
OUT = os.path.join(ROOT, '_site')
STATIC = os.path.join(ROOT, 'site')  # style.css, site.js, images -> _site/assets/
SITE_NAME = 'Brianna Grimm'

# Site images live in site/ and are copied to _site/assets/ on every build.
HERO_BG = 'hero-bg.jpg'
AVATAR = 'avatar.jpg'
PORTRAIT = 'portrait.jpg'

LINKEDIN = 'https://www.linkedin.com/in/brianna-grimm/'
TIKTOK = 'https://www.tiktok.com/@be.designbuild'
INSTAGRAM = 'https://www.instagram.com/designbuildladies'

ICON_LINKEDIN = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="12"/><path fill="#fff" d="M7.2 9.6h2.1v6.9H7.2zM8.25 6.3a1.2 1.2 0 1 1 0 2.4 1.2 1.2 0 0 1 0-2.4zM10.6 9.6h2v.95h.03c.28-.53.97-1.08 2-1.08 2.13 0 2.53 1.4 2.53 3.23v3.8h-2.1v-3.37c0-.8-.02-1.84-1.12-1.84-1.12 0-1.3.88-1.3 1.78v3.43h-2.1z"/></svg>'
ICON_TIKTOK = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="12"/><path fill="#fff" d="M13.3 6h1.9c.1 1.2.9 2.2 2.2 2.3v1.9c-.8 0-1.6-.3-2.2-.7v3.9a3.4 3.4 0 1 1-3.4-3.4h.3v2a1.4 1.4 0 1 0 1.2 1.4z"/></svg>'
ICON_INSTAGRAM = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="12"/><rect x="6.6" y="6.6" width="10.8" height="10.8" rx="3.2" fill="none" stroke="#fff" stroke-width="1.4"/><circle cx="12" cy="12" r="2.6" fill="none" stroke="#fff" stroke-width="1.4"/><circle cx="15.2" cy="8.8" r=".8" fill="#fff"/></svg>'
ICON_SEARCH = '<svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="8.5" cy="8.5" r="6" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="m13 13 5 5" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>'
ICON_PHONE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="#0c1a4b" d="M6.6 10.8a15.1 15.1 0 0 0 6.6 6.6l2.2-2.2a1 1 0 0 1 1-.25 11.4 11.4 0 0 0 3.6.57 1 1 0 0 1 1 1V20a1 1 0 0 1-1 1A17 17 0 0 1 3 4a1 1 0 0 1 1-1h3.5a1 1 0 0 1 1 1c0 1.25.2 2.45.57 3.57a1 1 0 0 1-.25 1z"/></svg>'


# ---------- Markdown (just enough for description.md) ----------

def inline(text):
    """Escape text, then render [links](url), **bold** and *italic*."""
    out, pos = [], 0
    for m in re.finditer(r'\[([^\]]+)\]\(([^)\s]+)\)', text):
        out.append(_emphasis(html.escape(text[pos:m.start()], quote=False)))
        out.append(f'<a href="{html.escape(m.group(2))}" target="_blank" rel="noopener">'
                   f'{_emphasis(html.escape(m.group(1), quote=False))}</a>')
        pos = m.end()
    out.append(_emphasis(html.escape(text[pos:], quote=False)))
    return ''.join(out)


def _emphasis(s):
    s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
    return re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])', r'<em>\1</em>', s)


def plain(text):
    """Markdown to plain text, for search snippets."""
    text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
    return re.sub(r'\*+', '', text).strip()


def parse_post(folder):
    path = os.path.join(POSTS_DIR, folder)
    lines = open(os.path.join(path, 'description.md'), encoding='utf-8').read().splitlines()
    title, link, image, paras, sources, buf = '', '', '', [], [], []
    in_sources = False
    for line in lines:
        s = line.strip()
        if s.startswith('# ') and not title:
            title = s[2:].strip()
        elif s.lower().startswith('## sources'):
            in_sources = True
        elif m := re.match(r'^\[!\[[^\]]*\]\(([^)]+)\)\]\(([^)]*)\)', s):
            image, link = m.group(1), m.group(2)
        elif in_sources:
            if re.match(r'^[*-]\s+\S', s):
                sources.append(re.sub(r'^[*-]\s+', '', s))
        elif s:
            buf.append(s)
        elif buf:
            paras.append(buf)
            buf = []
    if buf:
        paras.append(buf)

    has_gif = os.path.exists(os.path.join(path, 'img.gif'))
    has_png = os.path.exists(os.path.join(path, 'img.png'))
    if not image:
        image = 'img.gif' if has_gif else 'img.png'
    date = datetime.strptime(folder, '%y%m%d')
    return {
        'folder': folder,
        'date': date,
        'title': title or folder,
        'slug': slugify(title or folder),
        'link': link,
        'paras': paras,
        'sources': sources,
        'image': image,                                 # shown on the post page
        'thumb': 'img.png' if has_png else image,       # shown in the grid
        'text': ' '.join(plain(l) for p in paras for l in p),
    }


def slugify(s):
    s = re.sub(r'[^\w\s-]', '', s.lower().replace('+', ' and ').replace('&', ' and '))
    return re.sub(r'[\s_-]+', '-', s).strip('-')


# ---------- Page shell ----------

def page(title, body, depth, active='', main_class=''):
    r = '../' * depth
    nav = ''.join(
        f'<li><a href="{r}{href}"{" class=\"active\"" if key == active else ""}>{label}</a></li>'
        for key, href, label in (('home', '', 'HOME'), ('posts', 'posts/', 'POSTS'), ('about', 'about/', 'ABOUT')))
    year = datetime.now().year  # build year; GitHub Actions rebuilds on every push and each January 1
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Raleway:wght@400;700&family=Jost:wght@400&family=Nunito+Sans:wght@300;400;700&family=Bodoni+Moda:ital@1&display=swap" rel="stylesheet">
<link rel="icon" href="{r}assets/favicon.ico" sizes="any">
<link rel="icon" type="image/png" href="{r}assets/favicon-32.png" sizes="32x32">
<link rel="apple-touch-icon" href="{r}assets/apple-touch-icon.png">
<link rel="stylesheet" href="{r}assets/style.css">
</head>
<body data-root="{r}">
<a class="skip" href="#main">Skip to main content</a>
<header class="site-header">
  <div class="wrap header-inner">
    <a class="logo" href="{r}">BRIANNA GRIMM</a>
    <form class="search" action="{r}search/" role="search" autocomplete="off">
      <span class="search-icon">{ICON_SEARCH}</span>
      <input type="search" name="q" placeholder="Search..." aria-label="Search">
      <button type="button" class="search-clear" aria-label="Clear search">&times;</button>
      <div class="search-drop" hidden></div>
    </form>
    <nav aria-label="Site"><ul>{nav}</ul></nav>
  </div>
</header>
<main id="main" class="{main_class}">
{body}
</main>
<footer class="site-footer">
  <ul class="social">
    <li><a href="{LINKEDIN}" target="_blank" rel="noopener" aria-label="LinkedIn">{ICON_LINKEDIN}</a></li>
    <li><a href="{TIKTOK}" target="_blank" rel="noopener" aria-label="TikTok">{ICON_TIKTOK}</a></li>
    <li><a href="{INSTAGRAM}" target="_blank" rel="noopener" aria-label="Instagram">{ICON_INSTAGRAM}</a></li>
  </ul>
  <p class="copyright">&copy; {year} by {SITE_NAME}</p>
</footer>
<script src="{r}assets/site.js"></script>
</body>
</html>
'''


# ---------- Emoji ----------
# Every emoji in page text is wrapped in <span class="emoji">, which CSS keeps upright,
# so emoji never pick up a slant from italic text around them.
_PIC = ('‼⁉ℹ↔-↙↩↪⌚⌛⌨⏏⏩-⏺'
        'Ⓜ▪▫▶◀◻-◾☀-➿⤴⤵⬅-⬇'
        '⬛⬜⭐⭕〰〽㊗㊙\U0001F000-\U0001FAFF')
_ONE = rf'(?:[{_PIC}]️?|[©®™]️)[\U0001F3FB-\U0001F3FF]?'
EMOJI = re.compile(rf'(?:[0-9#*]️?⃣|[\U0001F1E6-\U0001F1FF]{{2}}|{_ONE}(?:‍{_ONE})*)+')
_SKIP = ('title', 'script', 'style')


def wrap_emoji(doc):
    """Wrap emoji found in text (not in tags, attributes, <title> or <script>)."""
    out, skip = [], None
    for part in re.split(r'(<[^>]*>)', doc):
        if part.startswith('<'):
            m = re.match(r'<(/?)(\w+)', part)
            if m and m.group(2).lower() in _SKIP:
                skip = None if m.group(1) else m.group(2).lower()
            out.append(part)
        elif skip:
            out.append(part)
        else:
            out.append(EMOJI.sub(lambda e: f'<span class="emoji">{e.group(0)}</span>', part))
    return ''.join(out)


def write(rel, content):
    path = os.path.join(OUT, rel)
    if rel.endswith('.html'):
        content = wrap_emoji(content)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(content)


# ---------- Pages ----------

def home():
    body = f'''<section class="home-hero">
  <div class="home-bg" style="background-image:url('assets/{HERO_BG}')" aria-hidden="true"></div>
  <div class="home-card">
    <span class="avatar-ring"><img class="avatar" src="assets/{AVATAR}" alt="{SITE_NAME}" width="106" height="100"></span>
    <h1>Welcome.</h1>
    <p class="tagline">Did something I say catch your attention 👀</p>
    <a class="btn" href="posts/">Dig Deeper</a>
  </div>
</section>'''
    write('index.html', page(f'HOME | {SITE_NAME}', body, 0, 'home'))


def posts_list(posts):
    cards = '\n'.join(
        f'  <a class="card" href="{p["slug"]}/"><img src="{p["slug"]}/{p["thumb"]}" '
        f'alt="{html.escape(p["title"])}" loading="lazy" width="307" height="307"></a>'
        for p in posts)
    body = f'''<section class="posts-hero wrap">
  <div class="posts-hero-img" style="background-image:url('../assets/{HERO_BG}')"></div>
  <div class="posts-hero-text">
    <h1>LinkedIn Posts.</h1>
    <p>👍 Like what you saw on LinkedIn, but want more context?<br>Look no further . . . 👀</p>
  </div>
</section>
<section class="grid wrap">
{cards}
</section>'''
    write('posts/index.html', page(f'LinkedIn Posts | {SITE_NAME}', body, 1, 'posts'))


def post_page(p):
    up = ''
    desc = '\n'.join('<p>' + '<br>'.join(inline(l) for l in para) + '</p>' for para in p['paras'])
    img = f'<img src="{up}{p["image"]}" alt="{html.escape(p["title"])}" width="400" height="400">'
    if p['link']:
        img = f'<a href="{html.escape(p["link"])}" target="_blank" rel="noopener">{img}</a>'
    sources = ''
    if p['sources']:
        items = '\n'.join(f'    <li>{inline(s)}</li>' for s in p['sources'])
        sources = f'<div class="sources">\n  <p>Sources</p>\n  <ul>\n{items}\n  </ul>\n</div>'
    body = f'''<article class="post">
  <h1>{html.escape(p["title"])}</h1>
  <div class="post-desc">{desc}</div>
  <div class="post-img">{img}</div>
  {sources}
  <a class="btn" href="../">More Posts</a>
</article>'''
    write(f'posts/{p["slug"]}/index.html', page(f'{p["title"]} | {SITE_NAME}', body, 2, 'posts'))


def about():
    def rows(items):
        return '\n'.join(f'''      <div class="row">
        <div class="when"><p class="date">{d}</p><p class="org">{o}</p></div>
        <p class="what">{w}</p>
      </div>''' for d, o, w in items)

    experience = rows([
        ('May 2020 - Present', 'Autodesk', '📍 <strong>From Technical Support to Global BIM Coordinator, and Technical Specialist to Technical Lead.</strong> I have helped hundreds of customers design &amp; make a better world.'),
        ('January - March 2020', 'CorePower Yoga', '📍 <strong>Preconstruction Manager.</strong> I leveraged Autodesk solutions to lead the design and pre-construction process for more than 30 studios across the Eastern United States.'),
        ('January - December 2019', 'LIVstudio', '📍 <strong>Architectural Project Lead.</strong> Led the design and pre-construction process for more than 9 adaptive reuse and new construction projects in the Colorado area.'),
        ('May 2017 - January 2019', '505Design', '📍 <strong>Architectural Designer.</strong> Balanced time between design and full service architecture work. My focus was on adaptive reuse of existing grocery stores, big box retail stores, etc as clients\' saw the rising need for mixed use properties. Major clients included Simon Property Group and Fox Restaurant Concepts.'),
        ('January - August 2016', 'Lawrence Group', '📍 <strong>Designer.</strong> Created a variety of programmatic and schematic design packages including full renderings for clients. Developed a new responsibility chart to clear up communication between stakeholders. Major clients included include Warby Parker and The BLK TUX.'),
    ])
    education = rows([
        ('August 2012 - May 2017', 'Kansas State University', '🎓 <strong>Master of Architecture.</strong> Studied in the College of Architecture, Planning &amp; Design, finishing with a 4.0 GPA and was elected to be the graduation speaker.'),
        ('August 2016 - May 2017', 'Kansas State University.', '🎓 <strong>Graduate Teaching Assistant.</strong> Instructed undergraduate students in Structural Systems by conducting lab sessions and mentoring students.'),
    ])
    volunteer = rows([
        ('March 2022 - Present', 'NCARB', '🤝 <strong>SME &amp; Taskforce Member.</strong> I remain close to the Architecture industry by assisting with the Analysis of Practice and redefining Multiple Pathways to Architecture Licensure in the United States.'),
        ('May 2021 - January 2023', 'MASS Design Group', '🤝 <strong>Consultant.</strong> Streamlined their architectural and structural workflows and guided the digital data transition from BIM 360 to Autodesk Construction Cloud.'),
    ])
    body = f'''<section class="box about-hero">
  <div class="portrait" style="background-image:url('../assets/{PORTRAIT}')" role="img" aria-label="{SITE_NAME}"></div>
  <div class="about-intro">
    <h1>Hello.</h1>
    <p>👋 I am a Licensed Architect and Technical Solutions Executive at Autodesk. I have a passion for the built environment, technology, and helping those around me <strong>thrive</strong>!</p>
    <a class="btn" href="#resume">Resume</a>
  </div>
</section>
<section class="box wide" id="story">
  <h2>My Story</h2>
  <p>Architecture gives life to ideas 💡</p>
  <p>Growing up you could find me enjoying building cities with LEGO or imagining new worlds in Sims, all because I wanted to see these ideas come to fruition. This passion led me to pursue my Master of Architecture, obtain my Architect License, and moved me from Kansas to Italy and New York to Colorado.</p>
  <p>💻 Technology has always been a part of the journey, and Autodesk solutions play a fundamental role in the realization of these ideas. I want to enable the AECO industry to see their ideas come to life because that is how we will design and make a better world!</p>
</section>
<section class="box wider" id="resume">
  <div class="resume-block">
    <h2>Experience</h2>
{experience}
  </div>
</section>
<section class="box wider">
  <div class="resume-block">
    <h2>Education</h2>
{education}
  </div>
  <div class="resume-block">
    <h2>Volunteer</h2>
{volunteer}
  </div>
</section>
<section class="box contact">
  <h2>Contact</h2>
  <div class="contact-cols">
    <div>
      <p>Feel free to connect with me on <strong>LinkedIn</strong>.</p>
      <p>I love helping people!</p>
    </div>
    <div>
      <p class="contact-line"><span class="ico">{ICON_LINKEDIN}</span><a href="{LINKEDIN}" target="_blank" rel="noopener">www.linkedin.com/in/brianna-grimm/</a></p>
      <p class="contact-line"><span class="ico">{ICON_PHONE}</span>720 - Four Three Two - 2489</p>
    </div>
  </div>
</section>'''
    write('about/index.html', page(f'ABOUT | {SITE_NAME}', body, 1, 'about', 'gray'))


def search_page():
    body = '''<section class="search-page">
  <h1>Search Results</h1>
  <form class="search-big" action="./" role="search" autocomplete="off">
    <span class="search-icon">''' + ICON_SEARCH + '''</span>
    <input type="search" name="q" aria-label="Search">
    <button type="button" class="search-clear" aria-label="Clear search">&times;</button>
  </form>
  <p class="result-count"></p>
  <ol class="results"></ol>
</section>'''
    write('search/index.html', page(f'Search Results | {SITE_NAME}', body, 1, '', 'gray'))


def main():
    folders = sorted((f for f in os.listdir(POSTS_DIR)
                      if re.fullmatch(r'\d{6}', f) and os.path.exists(os.path.join(POSTS_DIR, f, 'description.md'))),
                     reverse=True)
    posts = [parse_post(f) for f in folders]

    seen = {}
    for p in posts:  # keep slugs unique
        n = seen.get(p['slug'], 0)
        seen[p['slug']] = n + 1
        if n:
            p['slug'] = f'{p["slug"]}-{n + 1}'

    # _site/ is generated output only; Posts/ (the source) lives outside it.
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(os.path.join(OUT, 'assets'))
    for name in os.listdir(STATIC):
        shutil.copy2(os.path.join(STATIC, name), os.path.join(OUT, 'assets', name))
    open(os.path.join(OUT, '.nojekyll'), 'w').close()
    home()
    posts_list(posts)
    for p in posts:
        post_page(p)
        for name in ('img.png', 'img.gif'):
            src = os.path.join(POSTS_DIR, p['folder'], name)
            if os.path.exists(src):
                shutil.copy2(src, os.path.join(OUT, 'posts', p['slug'], name))
    about()
    search_page()

    index = [{'t': p['title'], 'u': f'posts/{p["slug"]}/', 'i': f'posts/{p["slug"]}/{p["thumb"]}',
              'd': p['text'], 's': ' '.join(plain(s) for s in p['sources'])} for p in posts]
    index += [{'t': 'HOME', 'u': '', 'i': '', 'd': 'Welcome. Did something I say catch your attention', 's': ''},
              {'t': 'ABOUT', 'u': 'about/', 'i': '', 'd': 'I am a Licensed Architect and Technical Solutions Executive at Autodesk.', 's': ''}]
    write('assets/posts.json', json.dumps(index, ensure_ascii=False))
    print(f'Built {len(posts)} posts.')


if __name__ == '__main__':
    main()
