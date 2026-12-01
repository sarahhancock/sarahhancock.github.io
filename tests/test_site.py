"""Local integrity checks; live DOI checks are in scripts/check_publications.py."""
from html.parser import HTMLParser
from html import unescape
import json
import re
from pathlib import Path
import unittest
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
CLEAN_ROUTES = ['research', 'publications', 'presentations', 'updates', 'cv']
SITE_PAGES = sorted(set(ROOT.glob('*.html')) | {ROOT / slug / 'index.html' for slug in CLEAN_ROUTES})


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.links = []
        self.assets = []
        self.ids = set()
        self.nav_links = []
        self.in_nav = False
        self.feed(path.read_text())

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == 'nav':
            self.in_nav = attrs.get('aria-label') == 'Main navigation'
        if 'id' in attrs:
            self.ids.add(attrs['id'])
        if tag == 'a' and 'href' in attrs:
            self.links.append(attrs['href'])
            if self.in_nav and 'mobile-btn' not in attrs.get('class', ''):
                self.nav_links.append(attrs['href'])
        if tag == 'link' and attrs.get('rel') in ('stylesheet', 'icon'):
            self.assets.append(attrs['href'])
        if tag in ('img', 'script', 'object', 'video', 'source'):
            self.assets.append(attrs.get('src', attrs.get('data', '')))
            if attrs.get('poster'):
                self.assets.append(attrs['poster'])

    def handle_endtag(self, tag):
        if tag == 'nav':
            self.in_nav = False


class SiteTests(unittest.TestCase):
    def test_home_search_title_without_changing_visible_name(self):
        home = (ROOT / 'index.html').read_text()
        self.assertIn('<title>Sarah Hancock | Methane Researcher at Harvard</title>', home)
        self.assertIn('<h1 class="responsive-headline">Sarah Hancock</h1>', home)
        self.assertIn('name="description"', home)

    def test_home_profile_metadata_matches_public_biography_and_profiles(self):
        home = (ROOT / 'index.html').read_text()
        blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', home, re.S)
        self.assertEqual(len(blocks), 1)
        profile = json.loads(blocks[0])
        self.assertEqual(profile['@context'], 'https://schema.org')
        self.assertEqual(profile['@type'], 'ProfilePage')
        self.assertEqual(profile['url'], 'https://sarahhancock.github.io/')
        person = profile['mainEntity']
        self.assertEqual(person['@type'], 'Person')
        self.assertEqual(person['name'], 'Sarah Hancock')
        self.assertEqual(person['jobTitle'], 'Staff Researcher')
        self.assertEqual(person['worksFor']['name'], 'Harvard University')
        self.assertEqual(person['affiliation']['name'], 'Atmospheric Chemistry Modeling Group')
        self.assertEqual(person['image'], 'https://sarahhancock.github.io/images/profilepic.jpg')
        for url in person['sameAs']:
            self.assertIn(url, Page(ROOT / 'index.html').links)
        self.assertNotIn('<!-- PROFILE_DATA -->', home)
        self.assertLess(home.index('type="application/ld+json"'), home.index('</head>'))

    def test_sitemap_contains_only_canonical_public_pages(self):
        root = ET.fromstring((ROOT / 'sitemap.xml').read_text())
        namespace = {'sm': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
        urls = [node.text for node in root.findall('sm:url/sm:loc', namespace)]
        expected = ['https://sarahhancock.github.io/'] + [f'https://sarahhancock.github.io/{slug}/' for slug in CLEAN_ROUTES]
        self.assertEqual(urls, expected)
        self.assertEqual(len(urls), len(set(urls)))
        for url in urls:
            target = ROOT / urlsplit(url).path.lstrip('/') / 'index.html'
            html = target.read_text()
            self.assertIn(f'<link rel="canonical" href="{url}">', html)
            self.assertNotIn('http-equiv="refresh"', html)
        self.assertNotIn('.html', ''.join(urls))
        self.assertNotIn('#', ''.join(urls))

    def test_crawler_file_allows_pages_and_points_to_sitemap(self):
        robots = (ROOT / 'robots.txt').read_text()
        self.assertIn('User-agent: *\nAllow: /', robots)
        self.assertIn('Sitemap: https://sarahhancock.github.io/sitemap.xml', robots)
        self.assertNotIn('Disallow:', robots)

    def test_local_destinations(self):
        for path in SITE_PAGES:
            page = Page(path)
            for link in page.links + page.assets:
                url = urlsplit(link)
                if url.scheme or url.netloc or not link:
                    continue
                target = (ROOT / unquote(url.path).lstrip('/') if url.path.startswith('/') else path.parent / unquote(url.path)) if url.path else path
                if target.is_dir():
                    target /= 'index.html'
                with self.subTest(page=path.name, link=link):
                    self.assertTrue(target.is_file(), str(target))
                    if url.fragment and target.suffix == '.html':
                        self.assertIn(unquote(url.fragment), Page(target).ids)

    def test_publication_links(self):
        links = Page(ROOT / 'publications/index.html').links
        for paper in json.loads((ROOT / 'files/publications.json').read_text()):
            with self.subTest(paper=paper['title']):
                self.assertEqual(links.count(paper['doi']), 2)

    def test_seasonal_paper_is_published_version(self):
        papers = json.loads((ROOT / 'files/publications.json').read_text())
        paper = next(p for p in papers if p['doi'] == 'https://doi.org/10.1021/acsestair.6c00300')
        self.assertEqual(paper['status'], 'published')
        self.assertEqual(paper['group'], 'co')
        self.assertNotIn('https://doi.org/10.31223/x5n52s', Page(ROOT / 'publications/index.html').links)

    def test_navigation_consistency(self):
        expected = ['/#about', '/research/', '/publications/', '/presentations/', '/updates/', '/cv/']
        for path in SITE_PAGES:
            if 'http-equiv="refresh"' in path.read_text():
                continue  # Backward-compatible redirect, not a duplicate biography.
            links = Page(path).nav_links
            normalized = [{'#about': '/#about'}.get(link, link) for link in links]
            self.assertEqual(normalized, expected, path.name)

    def test_home_identity_preserved(self):
        home = (ROOT / 'index.html').read_text()
        self.assertNotIn('Methane Emissions |', home)
        self.assertNotIn('>Google Scholar</a>', home)
        self.assertIn('images/google-scholar.svg', home)
        self.assertIn('Outside of research, I enjoy vegan baking, swimming, and spending time in the sun.', home)

    def test_home_has_links_below_biography(self):
        home = (ROOT / 'index.html').read_text()
        footer = home.split('<footer class="home-footer">', 1)[1].split('</footer>', 1)[0]
        self.assertIn('aria-label="More pages"', footer)
        for page in [f'/{slug}/' for slug in CLEAN_ROUTES]:
            self.assertIn(f'href="{page}"', footer)

    def test_home_has_research_without_update_feed(self):
        home = Page(ROOT / 'index.html')
        for theme in json.loads((ROOT / 'files/research-themes.json').read_text()):
            self.assertIn('/research/#' + theme['slug'], home.links)
        for entry in json.loads((ROOT / 'files/updates.json').read_text()):
            self.assertNotIn('/updates/#' + entry['slug'], home.links)
        html = (ROOT / 'index.html').read_text()
        self.assertIn('id="research-overview"', html)
        self.assertIn('home-research-overview', html)
        self.assertNotIn('>Home</a>', html)
        self.assertEqual(html.count('class="research-topic-circle"'), 3)
        self.assertNotIn('home-updates', html)
        self.assertNotIn('home-updates-heading', html)
        self.assertIn('/updates/', home.links)
        for theme in json.loads((ROOT / 'files/research-themes.json').read_text()):
            self.assertIn(theme['thumbnail'], html)
        self.assertNotIn('More about my research', html)
        self.assertIn('I started researching methane during my PhD because I was interested in livestock emissions.', html)
        self.assertIn('estimate emissions and quantify their uncertainties.', html)

    def test_research_overview_mentions_imi_and_collaborators(self):
        html = (ROOT / 'research/index.html').read_text()
        self.assertIn('images/imi-logo.png', html)
        self.assertIn('Integrated Methane Inversion (IMI)', html)
        self.assertIn('I also contribute to its ongoing development.', html)
        self.assertNotIn('I use and develop', html)
        self.assertIn('This work is a partnership with scientists in Colombia and elsewhere in South America.', html)
        self.assertIn('continental and national scales.', html)

    def test_unfinished_slides_are_not_linked(self):
        for path in SITE_PAGES:
            self.assertNotIn('Hancock_AGU_2026.pptx', path.read_text())

    def test_research_logos_below_overview(self):
        html = (ROOT / 'research/index.html').read_text()
        logos = html.split('<ul class="research-logos"', 1)[1].split('</ul>', 1)[0]
        self.assertLess(html.index('I also contribute to its ongoing development.'), html.index('class="research-logos"'))
        self.assertLess(html.index('class="research-logos"'), html.index('class="research-project"'))
        self.assertNotIn('class="project-index"', html)
        self.assertEqual(logos.count('<img '), 4)
        for name in ['acmg', 'imeo', 'imi', 'geos-chem']:
            self.assertIn(f'images/{name}-logo.png', logos)
        for url in ['https://acmg.seas.harvard.edu/', 'https://www.unep.org/imeo', 'https://carboninversion.com/', 'https://geoschem.github.io/']:
            self.assertIn(f'href="{url}"', logos)

    def test_new_media_mentions_are_in_date_order(self):
        entries = json.loads((ROOT / 'files/updates.json').read_text())
        dates = [entry['date'] for entry in entries]
        self.assertEqual(dates, sorted(dates, reverse=True))
        slugs = {entry['slug'] for entry in entries}
        self.assertTrue({'harvard-seas-commencement-2026', 'colombia-in-imeo-2025-report'} <= slugs)
        self.assertNotIn('climate-trace-south-america', slugs)

    def test_scholar_profile(self):
        profile = 'https://scholar.google.com/citations?user=AaRgiAwAAAAJ&hl=en'
        for path in SITE_PAGES:
            if 'http-equiv="refresh"' not in path.read_text():
                self.assertIn(profile, Page(path).links, path.name)

    def test_research_is_one_page(self):
        path = ROOT / 'research/index.html'
        page = Page(path)
        for project in json.loads((ROOT / 'files/projects.json').read_text()):
            self.assertIn(project['slug'], page.ids)
            self.assertNotIn(project['slug'] + '.html', page.links)
        self.assertIn('https://carboninversion.com/', page.links)
        self.assertIn('https://github.com/geoschem/integrated_methane_inversion', page.links)

    def test_research_theme_order(self):
        themes = json.loads((ROOT / 'files/research-themes.json').read_text())
        self.assertEqual([theme['title'] for theme in themes], [
            'Methane variability and its drivers',
            'National emission reporting and methane mitigation',
            'Analytical inversion methodology',
        ])
        self.assertEqual(themes[1]['project'], 'palm-oil-methane')
        html = (ROOT / 'research/index.html').read_text()
        positions = [html.index(f'<h2 id="{theme["slug"]}-heading">') for theme in themes]
        self.assertEqual(positions, sorted(positions))

    def test_research_media_have_autoplay_controls_and_no_notes(self):
        html = (ROOT / 'research/index.html').read_text()
        self.assertIn('<video data-autoplay controls muted loop playsinline preload="metadata"', html)
        self.assertNotIn('Figure notes', html)
        self.assertNotIn('figure-notes', html)
        self.assertNotIn('research-credit', html)
        self.assertNotIn('View static figure', html)
        self.assertNotIn('View the static figure', html)
        themes = json.loads((ROOT / 'files/research-themes.json').read_text())
        figures = [figure for theme in themes for figure in [theme['figure']] + theme.get('additional_figures', [])]
        for figure in figures:
            self.assertGreater(figure['width'], 0)
            self.assertGreater(figure['height'], 0)
            self.assertIn(f'width="{figure["width"]}" height="{figure["height"]}"', html)
            status = figure['status']
            self.assertIn(status, ('preliminary', 'illustrative', 'published'))
            if status != 'published':
                self.assertIn(status, figure['caption'].lower())
            else:
                self.assertNotIn('preliminary', figure['caption'].lower())
            displayed_image = figure.get('poster', figure['image'])
            self.assertIn(displayed_image, html)
            self.assertIn('_navy', figure['image'])
        self.assertNotIn('Image / figure to come', html)
        self.assertNotIn('source/data/', html)
        self.assertNotIn('.csv', html)

    def test_palm_oil_movie_follows_colombia_figure(self):
        html = unescape((ROOT / 'research/index.html').read_text())
        section = html.split('<section class="research-project" id="national-reporting-and-mitigation"', 1)[1].split('</section>', 1)[0]
        self.assertIn('<div class="theme-media">', section)
        self.assertLess(section.index('colombia_inventory_schematic_navy.png'), section.index('palm_oil_mills_navy.webm'))
        self.assertEqual(section.count('<figure class="research-figure">'), 2)
        self.assertIn('palm_oil_mills_poster_navy.png', section)
        self.assertIn('width="1216" height="986"', section)
        self.assertIn('aria-describedby="national-reporting-and-mitigation-figure-2-caption"', section)
        self.assertEqual(html.count('<video data-autoplay controls muted loop playsinline'), 2)
        self.assertNotIn('View static figure', html)

    def test_updates_are_real_links_not_photo_placeholders(self):
        html = (ROOT / 'updates/index.html').read_text()
        self.assertIn('Updates &amp; Media', html)
        self.assertNotIn('Photo to add', html)
        self.assertNotIn('Example caption', html)
        self.assertNotIn('update-meta', html)
        self.assertNotIn('>Workshop<', html)
        self.assertNotIn('>Research brief<', html)
        entries = json.loads((ROOT / 'files/updates.json').read_text())
        self.assertEqual([e['date'] for e in entries], sorted([e['date'] for e in entries], reverse=True))
        for entry in entries:
            for link in entry['links']:
                self.assertIn(link['url'], Page(ROOT / 'updates/index.html').links)
        workshop = next(entry for entry in entries if entry['slug'] == 'sao-paulo-methane-workshop')
        self.assertEqual(len(workshop['links']), 2)

    def test_research_is_concise_and_first_author_only(self):
        themes = json.loads((ROOT / 'files/research-themes.json').read_text())
        research = Page(ROOT / 'research/index.html')
        papers = json.loads((ROOT / 'files/publications.json').read_text())
        for paper in papers:
            if paper['group'] == 'co':
                self.assertNotIn(paper['doi'], research.links)
        for theme in themes:
            self.assertLessEqual(len(theme['intro'].split()), 75)
            self.assertIn(theme['intro'], unescape((ROOT / 'research/index.html').read_text()))
            for paragraph in theme.get('paragraphs', []):
                self.assertIn(paragraph, unescape((ROOT / 'research/index.html').read_text()))
        self.assertNotIn('Current project:', (ROOT / 'research/index.html').read_text())

    def test_research_descriptions_use_general_audience_language(self):
        themes = json.loads((ROOT / 'files/research-themes.json').read_text())
        for theme in themes:
            for jargon in ['covariance', 'averaging kernels', 'ENSO', 'TROPOMI', 'state vector']:
                self.assertNotIn(jargon, theme['intro'])

    def test_home_wording_and_manuscript_link_labels(self):
        home = (ROOT / 'index.html').read_text()
        self.assertNotIn('satellite estimates', home)
        self.assertIn('how satellite observations can inform national reporting', home)
        for theme in json.loads((ROOT / 'files/research-themes.json').read_text()):
            for paper in theme['papers']:
                self.assertTrue(paper['label'].startswith('Manuscript on '))
                self.assertIn(paper['label'], unescape((ROOT / 'research/index.html').read_text()))

    def test_updated_research_media_and_sunset(self):
        themes = json.loads((ROOT / 'files/research-themes.json').read_text())
        self.assertEqual(themes[1]['figure']['image'], 'colombia_inventory_schematic_navy.png')
        self.assertEqual(themes[1]['figure']['status'], 'published')
        self.assertEqual(themes[1]['figure']['layout'], 'wide')
        self.assertTrue((ROOT / 'images/ocean-sunset.jpg').is_file())
        for css in ['css/home.css', 'css/site.css']:
            self.assertIn('images/ocean-sunset.jpg', (ROOT / css).read_text())
        self.assertNotIn('source/data/', (ROOT / 'research/index.html').read_text())

    def test_methodology_omits_removed_passages(self):
        html = unescape((ROOT / 'research/index.html').read_text())
        self.assertNotIn('Several are already part of the IMI, and others are under review.', html)
        self.assertNotIn('We also combine TROPOMI with GOSAT and point-source observations', html)
        self.assertIn('We separate sectors that overlap in space', html)

    def test_methane_ocean_favicon_is_shared_across_pages(self):
        self.assertTrue((ROOT / 'favicon.png').is_file())
        svg = (ROOT / 'favicon.svg').read_text()
        self.assertIn('viewBox="0 0 64 64"', svg)
        self.assertNotIn('<rect', svg)
        self.assertNotIn('#111b27', svg)
        self.assertIn('#416f99', svg)
        self.assertIn('#6d96b5', svg)
        self.assertIn('#9bbfdf', svg)
        self.assertIn('<title>Methane and ocean</title>', svg)
        for path in SITE_PAGES:
            html = path.read_text()
            if 'http-equiv="refresh"' not in html:
                self.assertIn('type="image/svg+xml" href="/favicon.svg?v=methane-ocean-blue"', html, path.name)
                self.assertIn('href="/favicon.png?v=methane-ocean-blue"', html, path.name)

    def test_commencement_update_uses_requested_wording(self):
        entries = json.loads((ROOT / 'files/updates.json').read_text())
        entry = next(item for item in entries if item['slug'] == 'harvard-seas-commencement-2026')
        self.assertEqual(entry['summary'], 'Harvard SEAS featured me in its 2026 commencement coverage.')

    def test_inner_pages_offer_onward_navigation(self):
        destinations = ['/#about', '/research/', '/publications/', '/presentations/', '/updates/', '/cv/']
        for filename in destinations[1:]:
            html = (ROOT / filename.strip('/') / 'index.html').read_text()
            footer = html.split('<footer class="site-footer">', 1)[1].split('</footer>', 1)[0]
            self.assertIn('aria-label="More pages"', footer)
            for destination in destinations:
                if destination != filename:
                    self.assertIn(f'href="{destination}"', footer)

    def test_talks_are_chronological_and_title_led(self):
        html = (ROOT / 'presentations/index.html').read_text()
        dates = re.findall(r'<time datetime="(\d{4}-\d{2})">', html)
        self.assertEqual(len(dates), len(json.loads((ROOT / 'files/presentations.json').read_text())))
        self.assertEqual(dates, sorted(dates, reverse=True))
        self.assertIn('<div class="talk-body"><h2>Explaining the rapid', html)
        self.assertIn('class="talk-event"', html)

    def test_research_keeps_main_imi_links_without_contribution_list(self):
        html = (ROOT / 'research/index.html').read_text()
        self.assertNotIn('IMI code contributions', html)
        self.assertNotIn('development-links', html)
        links = Page(ROOT / 'research/index.html').links
        self.assertFalse(any('/pull/' in link for link in links))
        for url in ['https://carboninversion.com/', 'https://imi.readthedocs.io/', 'https://github.com/geoschem/integrated_methane_inversion']:
            self.assertIn(url, links)

    def test_home_has_main_landmark_and_accessible_scroll_link(self):
        html = (ROOT / 'index.html').read_text()
        self.assertIn('<main id="main" tabindex="-1">', html)
        self.assertIn('aria-label="Read about me"', html)

    def test_home_mobile_menu_has_button_controls(self):
        html = (ROOT / 'index.html').read_text()
        self.assertIn('class="home-menu-toggle" type="button"', html)
        self.assertIn('aria-controls="nav"', html)
        self.assertIn("['.home-menu-toggle', '#nav']", (ROOT / 'js/site.js').read_text())

    def test_home_navigation_starts_hidden_without_hiding_mobile_fallback(self):
        html = (ROOT / 'index.html').read_text()
        self.assertIn('<nav id="nav-wrap" class="is-hidden"', html)
        self.assertIn('#home #nav-wrap:not([data-visible]) { opacity: 0; visibility: hidden;', html)
        self.assertLess(html.index('id="home-navigation-guard"'), html.index('href="/css/default.css"'))
        self.assertIn('<noscript><style>#home #nav-wrap { opacity: 1 !important;', html)
        self.assertIn('@media (max-width: 767px)', html)
        script = (ROOT / 'js/site.js').read_text()
        self.assertIn("homeNav.toggleAttribute('data-visible', visible)", script)
        self.assertIn('window.scrollY > 0', script)
        self.assertIn("window.addEventListener('pageshow', syncHomeNavigation)", script)
        self.assertIn("window.addEventListener('pagehide'", script)
        self.assertNotIn('syncNavigationVisibility', (ROOT / 'js/init.js').read_text())
        for asset in ['/js/site.js', '/js/init.js', '/css/home.css']:
            self.assertIn(asset + '?v=nav-20261130', html)

    def test_analytical_topic_keeps_existing_links(self):
        home = (ROOT / 'index.html').read_text()
        research = (ROOT / 'research/index.html').read_text()
        for html in [home, research]:
            self.assertIn('Analytical inversion methodology', html)
            self.assertNotIn('Methane inversion methodology', html)
        self.assertIn('/research/#methane-inversion-methodology', Page(ROOT / 'index.html').links)
        self.assertIn('methane-inversion-methodology', Page(ROOT / 'research/index.html').ids)

    def test_unfinished_assets_are_excluded_from_publishing(self):
        ignored = (ROOT / '.gitignore').read_text()
        self.assertIn('/files/Hancock_AGU_2026.pptx', ignored)
        self.assertIn('/output/favicon-options/', ignored)

    def test_publication_title_matches_registered_ozone_paper(self):
        from scripts.check_publications import normalize
        papers = json.loads((ROOT / 'files/publications.json').read_text())
        ozone = next(p for p in papers if p['doi'] == 'https://doi.org/10.1088/2752-5295/ac9cc2')
        self.assertIn('chemistry–climate model ensembles', ozone['title'])
        self.assertIn(ozone['title'], ozone['citation'])
        self.assertEqual(normalize('PM<sub>2.5</sub>'), normalize('PM2.5'))


    def test_clean_pages_have_canonical_urls_and_legacy_redirects(self):
        for slug in CLEAN_ROUTES:
            page = ROOT / slug / 'index.html'
            html = page.read_text()
            self.assertIn(f'<link rel="canonical" href="https://sarahhancock.github.io/{slug}/">', html)
            self.assertNotIn('http-equiv="refresh"', html)
            alias = (ROOT / f'{slug}.html').read_text()
            self.assertIn(f'content="0;url=/{slug}/"', alias)
            self.assertIn('target.hash = location.hash', alias)
            self.assertIn('target.search = location.search', alias)
            for link in Page(page).nav_links:
                self.assertTrue(link.startswith('/'))
                self.assertNotIn('.html', link)
        self.assertIn('href="https://sarahhancock.github.io/"', (ROOT / 'index.html').read_text())
        self.assertIn('content="0;url=/#about"', (ROOT / 'about.html').read_text())

    def test_nested_pages_use_root_relative_assets(self):
        for slug in CLEAN_ROUTES:
            for asset in Page(ROOT / slug / 'index.html').assets:
                if asset:
                    self.assertTrue(asset.startswith('/'), (slug, asset))


if __name__ == '__main__':
    unittest.main()
