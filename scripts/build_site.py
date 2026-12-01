"""Build the shared pages of Sarah's research website."""
import json
import re
from datetime import datetime
from html import escape
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
PROJECTS = json.loads((ROOT / 'files/projects.json').read_text())
THEMES = json.loads((ROOT / 'files/research-themes.json').read_text())
PAPERS = json.loads((ROOT / 'files/publications.json').read_text())
TALKS = json.loads((ROOT / 'files/presentations.json').read_text())
EMAIL = 'sarahhancock@seas.harvard.edu'
NAVIGATION = [('About me', '/#about'), ('Research', '/research/'), ('Publications', '/publications/'), ('Presentations', '/presentations/'), ('Updates & media', '/updates/'), ('CV', '/cv/')]
ORIGIN = 'https://sarahhancock.github.io'


def profile_metadata():
    profile = {
        '@context': 'https://schema.org',
        '@type': 'ProfilePage',
        '@id': ORIGIN + '/#profile',
        'url': ORIGIN + '/',
        'name': 'Sarah Hancock',
        'mainEntity': {
            '@type': 'Person',
            '@id': ORIGIN + '/#sarah-hancock',
            'name': 'Sarah Hancock',
            'alternateName': 'Sarah E. Hancock',
            'url': ORIGIN + '/',
            'image': ORIGIN + '/images/profilepic.jpg',
            'description': "Staff researcher in Harvard University's Atmospheric Chemistry Modeling Group, studying methane emissions with satellite observations and atmospheric modeling.",
            'jobTitle': 'Staff Researcher',
            'worksFor': {'@type': 'Organization', 'name': 'Harvard University'},
            'affiliation': {
                '@type': 'Organization',
                'name': 'Atmospheric Chemistry Modeling Group',
                'url': 'https://acmg.seas.harvard.edu/',
            },
            'sameAs': [
                'https://scholar.google.com/citations?user=AaRgiAwAAAAJ&hl=en',
                'https://www.linkedin.com/in/sarah-e-hancock/',
            ],
        },
    }
    data = json.dumps(profile, ensure_ascii=True, indent=2).replace('<', r'\u003c')
    return f'<script type="application/ld+json">\n{data}\n</script>'


def sitemap():
    root = ET.Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    paths = ['/'] + [url for _, url in NAVIGATION if '#' not in url]
    for path in paths:
        entry = ET.SubElement(root, 'url')
        ET.SubElement(entry, 'loc').text = ORIGIN + path
    ET.indent(root, space='  ')
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding='unicode') + '\n'


def page(title, active, content, description):
    canonical = next(url for label, url in NAVIGATION if label == active)
    nav = ''.join(f'<a href="{url}"' + (' aria-current="page"' if label == active else '') + f'>{escape(label)}</a>' for label, url in NAVIGATION)
    heading = '' if active == 'Home' else f'<div class="page-banner"><h1>{escape(title)}</h1></div>'
    page_class = re.sub(r'[^a-z]+', '-', active.lower()).strip('-')
    footer_pages = ''.join(f'<a href="{url}">{escape(label)}</a>' for label, url in NAVIGATION if label != active)
    return f'''<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)} | Sarah Hancock</title>
  <meta name="description" content="{escape(description, quote=True)}">
  <link rel="canonical" href="{ORIGIN}{canonical}">
  <link rel="icon" type="image/png" sizes="64x64" href="/favicon.png?v=methane-ocean-blue">
  <link rel="icon" type="image/svg+xml" href="/favicon.svg?v=methane-ocean-blue">
  <link rel="stylesheet" href="/css/site.css">
  <link rel="stylesheet" href="/css/research.css">
  <script src="/js/site.js?v=nav-20261130" defer></script>
</head>
<body id="top" class="{'home-page' if active == 'Home' else 'inner-page'} page-{page_class}">
  <a class="skip-link" href="#main">Skip to content</a>
  <header class="page-header">
    <a class="site-name" href="/">Sarah Hancock</a>
    <div class="nav-wrap">
      <button class="menu-toggle" type="button" aria-expanded="false" aria-controls="site-nav" hidden aria-label="Open navigation"><span></span><span></span><span></span></button>
      <nav id="site-nav" aria-label="Main navigation">{nav}</nav>
    </div>
  </header>
{heading}
  <main id="main" class="wrap">{content}</main>
  <footer class="site-footer"><nav class="footer-pages" aria-label="More pages">{footer_pages}</nav><div class="footer-contact"><a href="mailto:{EMAIL}">Email</a><a href="https://www.linkedin.com/in/sarah-e-hancock/">LinkedIn</a><a href="https://scholar.google.com/citations?user=AaRgiAwAAAAJ&amp;hl=en">Google Scholar</a></div></footer>
</body>
</html>
'''


def home():
    content = (ROOT / 'files/home-template.html').read_text()
    links = []
    for label, url in NAVIGATION:
        local = label == 'About me'
        if local:
            url = '#about'
        link_class = ' class="smoothscroll"' if local else ''
        current = ' class="current"' if local else ''
        links.append(f'<li{current}><a{link_class} href="{url}">{escape(label)}</a></li>')
    content = re.sub(r'(<ul id="nav" class="nav">).*?(</ul>)', lambda match: match[1] + ''.join(links) + match[2], content, flags=re.S)
    footer_links = ''.join(f'<a href="{url}">{escape(label)}</a>' for label, url in NAVIGATION if label != 'About me')
    research_links = ''.join(f'<li><a class="research-topic-link" href="/research/#{theme["slug"]}"><img class="research-topic-circle" src="/images/research/{theme["thumbnail"]}" alt="" width="230" height="230" loading="lazy"><span>{escape(theme["title"])}</span></a></li>' for theme in THEMES)
    more = f'''<section class="home-more" id="research-overview" aria-labelledby="home-research-heading"><div class="home-section-inner">
    <h2 id="home-research-heading">Research</h2>
    <div class="home-research-overview">
    <p>I started researching methane during my PhD because I was interested in livestock emissions. This led me to South America, where cattle are the largest source of anthropogenic methane.</p>
    <p>We use TROPOMI satellite observations and the <a href="https://carboninversion.com/">Integrated Methane Inversion (IMI)</a> to better estimate methane emissions, but South America is a complex methane landscape. Wetland emissions overlap with those from agriculture, fossil fuels, and waste, making it difficult to tell how much each source emits and which sources are driving changes over time.</p>
    <p>My work has since expanded to use South America and Colombia as regional case studies for broader scientific questions about what drives methane variability, how satellite observations can inform national reporting and mitigation, and how we can improve the methods we use to estimate emissions and quantify their uncertainties.</p>
    </div>
    <ul class="home-research-links">{research_links}</ul></div></section>'''
    return content.replace('<!-- PROFILE_DATA -->', profile_metadata()).replace('<!-- HOME_MORE -->', more).replace('<!-- FOOTER_LINKS -->', footer_links)


def updates():
    entries = json.loads((ROOT / 'files/updates.json').read_text())
    content = '<div class="updates-list">'
    for entry in entries:
        links = ''.join(f'<li><a href="{escape(link["url"], quote=True)}">{escape(link["label"])}</a></li>' for link in entry['links'])
        content += f'''<article class="update-entry" id="{escape(entry['slug'], quote=True)}">
        <p class="update-date"><time datetime="{escape(entry['date'], quote=True)}">{escape(entry['display_date'])}</time></p>
        <div class="update-body"><h2>{escape(entry['title'])}</h2><p>{escape(entry['summary'])}</p>
        <ul class="update-links">{links}</ul>
        </div>
        </article>'''
    content += '</div>'
    return page('Updates & Media', 'Updates & media', content, 'Research mentions, workshops, and conference news from Sarah Hancock.')


def about():
    return redirect('/#about', 'About Sarah Hancock')


def redirect(destination, title):
    # JavaScript preserves old fragment links; the refresh and link work without it.
    script = f'''const target = new URL({json.dumps(destination)}, location.origin);
target.search = location.search;
if (!target.hash) target.hash = location.hash;
location.replace(target.href);'''
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>{escape(title)}</title>
<link rel="canonical" href="{ORIGIN}{escape(destination, quote=True)}">
<script>{script}</script>
<meta http-equiv="refresh" content="0;url={escape(destination, quote=True)}">
</head><body><a href="{escape(destination, quote=True)}">{escape(title)}</a></body></html>
'''


def research():
    content = '''<div class="research-overview">
    <p>My research focuses on what drives variability in methane emissions, how atmospheric observations can inform national reporting and mitigation, and how we can improve the methods used to estimate emissions. I have used South America and Colombia as case studies to explore these questions at continental and national scales.</p>
    <p>This work is a partnership with scientists in Colombia and elsewhere in South America. Together, we shape the research questions and bring atmospheric observations, local emission inventories, and knowledge of emission sources together to interpret the results.</p>
    <p>To estimate emissions from TROPOMI satellite observations, I build on the work of the team that developed and maintains the <a href="https://carboninversion.com/">Integrated Methane Inversion (IMI)</a>. The IMI is an open-source tool that uses the GEOS-Chem atmospheric model to connect surface emissions to the methane concentrations satellites observe. I also contribute to its ongoing development.</p>
    </div>
    <ul class="research-logos" aria-label="Research organizations and tools">
    <li><a href="https://acmg.seas.harvard.edu/"><img class="acmg-logo" src="/images/acmg-logo.png" alt="Harvard Atmospheric Chemistry Modeling Group" width="541" height="482"></a></li>
    <li><a href="https://www.unep.org/imeo"><img class="imeo-logo" src="/images/imeo-logo.png" alt="UNEP International Methane Emissions Observatory (IMEO)" width="1932" height="441"></a></li>
    <li><a href="https://carboninversion.com/"><img class="imi-logo" src="/images/imi-logo.png" alt="Integrated Methane Inversion (IMI)" width="480" height="480"></a></li>
    <li><a href="https://geoschem.github.io/"><img class="geos-chem-logo" src="/images/geos-chem-logo.png" alt="GEOS-Chem" width="2306" height="336"></a></li>
    </ul>'''
    projects = {p['slug']: p for p in PROJECTS}
    content += ''.join(project_section(projects[theme['project']], theme) for theme in THEMES)
    return page('Research', 'Research', content, 'Research on methane variability and its drivers, national emission reporting and mitigation, and analytical inversion methodology.')


def project_section(p, theme):
    content = f'<section class="research-project" id="{theme["slug"]}" aria-labelledby="{theme["slug"]}-heading"><span class="project-anchor" id="{p["slug"]}"></span><h2 id="{theme["slug"]}-heading">{escape(theme["title"])}</h2>'
    layout_class = 'theme-layout theme-layout-wide' if theme['figure'].get('layout') == 'wide' else 'theme-layout'
    content += f'<div class="{layout_class}"><div class="theme-copy">'
    content += '<p class="theme-intro">' + escape(theme['intro']) + '</p>'
    content += ''.join('<p>' + escape(paragraph) + '</p>' for paragraph in theme.get('paragraphs', []))
    links = list(theme['papers']) + theme.get('resources', [])
    if links:
        content += '<ul class="project-resources" aria-label="Research links">' + ''.join(f'<li><a href="{escape(r["url"], quote=True)}">{escape(r["label"])}</a></li>' for r in links) + '</ul>'
    content += '</div><div class="theme-media">'
    figures = [theme['figure']] + theme.get('additional_figures', [])
    for index, figure in enumerate(figures):
        caption_id = theme['slug'] + ('-caption' if index == 0 else f'-figure-{index + 1}-caption')
        content += research_figure(figure, caption_id)
    return content + '</div></div></section>'


def research_figure(figure, caption_id):
    image = '/images/research/' + figure['image']
    content = '<figure class="research-figure">'
    if 'mp4' in figure:
        content += f'''<video data-autoplay controls muted loop playsinline preload="metadata" width="{figure['width']}" height="{figure['height']}" poster="/images/research/{figure['poster']}" aria-label="{escape(figure['alt'], quote=True)}" aria-describedby="{caption_id}">
        <source src="/images/research/{figure['webm']}" type="video/webm">
        <source src="/images/research/{figure['mp4']}" type="video/mp4">
        Your browser does not support embedded video.
        </video>'''
        figure_link = ''
    else:
        content += f'<a href="{image}" aria-label="Open full-size research figure"><img src="{image}" alt="{escape(figure["alt"], quote=True)}" width="{figure["width"]}" height="{figure["height"]}" loading="lazy"></a>'
        figure_link = f' <a href="{image}">View full size</a>'
    content += f'<figcaption id="{caption_id}">{escape(figure["caption"])}{figure_link}</figcaption></figure>'
    return content


def project_redirect(p):
    return redirect(f'/research/#{p["slug"]}', p['title'])


def publications():
    content = ''
    for group, label in [('first', 'First-Author'), ('co', 'Co-Author')]:
        content += f'<section class="publication-section"><h2>{label}</h2>'
        for p in (p for p in PAPERS if p['group'] == group):
            detail = 'Preprint, under review' if p['status'] == 'preprint' else p['details']
            content += f'''<article class="paper"><p class="paper-year"><time datetime="{p['year']}">{p['year']}</time></p><div class="paper-body"><h3><a href="{p['doi']}">{p['title']}</a></h3><p class="authors">{p['authors']}</p><p class="journal"><i>{p['journal']}</i>, {detail}.</p><p class="paper-link"><a href="{p['doi']}">doi:{p['doi'].removeprefix('https://doi.org/')}</a></p></div></article>'''
        content += '</section>'
    return page('Publications', 'Publications', content, 'First-author and coauthored publications by Sarah Hancock on methane emissions and atmospheric chemistry.')


def presentations():
    talks = []
    for talk in TALKS:
        event, _, title = talk.partition('. ')
        date_match = re.search(r', ([A-Za-z]+ \d{4})$', event)
        if not date_match:
            raise ValueError(f'Presentation is missing a month and year: {talk}')
        date_text = date_match[1]
        date = datetime.strptime(date_text, '%B %Y').strftime('%Y-%m')
        event = event[:date_match.start()]
        if title.startswith('Remote. '):
            event += ' (remote)'
            title = title.removeprefix('Remote. ')
        talks.append((date, date_text, event, title.removesuffix('.')))
    content = '<div class="talks">'
    for date, date_text, event, title in sorted(talks, key=lambda talk: talk[0], reverse=True):
        content += f'<article class="talk"><p class="talk-date"><time datetime="{date}">{escape(date_text)}</time></p><div class="talk-body"><h2>{escape(title)}</h2><p class="talk-event">{escape(event)}</p></div></article>'
    content += '</div>'
    return page('Selected presentations', 'Presentations', content, 'Selected presentations by Sarah Hancock on methane emissions and atmospheric chemistry.')


def cv():
    content = '<p class="pdf-link"><a href="/files/Hancock_CV.pdf" target="_blank" rel="noopener">Open PDF in a new tab</a></p><object class="cv-viewer" data="/files/Hancock_CV.pdf#view=FitH" type="application/pdf" aria-label="Sarah Hancock curriculum vitae"><p>Your browser cannot display the embedded PDF. <a href="/files/Hancock_CV.pdf">Read the CV here.</a></p></object>'
    return page('Curriculum Vitae', 'CV', content, 'Read Sarah Hancock’s curriculum vitae, including education, research experience, publications, and teaching.')


def build():
    pages = {'index.html': home(), 'about.html': about()}
    for slug, render in [('research', research), ('publications', publications), ('presentations', presentations), ('updates', updates), ('cv', cv)]:
        pages[f'{slug}/index.html'] = render()
        pages[f'{slug}.html'] = redirect(f'/{slug}/', f'{slug.title()} | Sarah Hancock')
    pages.update({p['slug'] + '.html': project_redirect(p) for p in PROJECTS})
    for filename, content in pages.items():
        path = ROOT / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    (ROOT / 'sitemap.xml').write_text(sitemap())
    (ROOT / 'robots.txt').write_text('User-agent: *\nAllow: /\n\nSitemap: ' + ORIGIN + '/sitemap.xml\n')
    print(f'Built {len(pages)} pages')


if __name__ == '__main__':
    build()
