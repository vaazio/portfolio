import os
import json
import glob
import html
import struct
import re

# ==========================================================
# BUILDER UNIFICADO COM SUPORTE A CATEGORIAS DINÂMICAS
# ==========================================================

HEADER_TEMPLATE = """  <!-- Site Header -->
  <header class="site-header">
    <div class="logo-area">
      <a href="index.html" class="site-title">Vinicius Domingues</a>
      <span class="site-subtitle">Visualização Arquitetônica & Detalhamento</span>
    </div>

    <nav class="site-nav" id="site-navigation" aria-label="Navegação principal">
{nav_links}
    </nav>
  </header>"""

FOOTER_HTML = """  <!-- Site Footer -->
  <footer class="site-footer">
    <div>&copy; 2026 Vinicius Domingues. Todos os direitos reservados.</div>
    <div>
      <a href="admin/" class="admin-link" title="Painel de Edição">Área de Edição</a>
    </div>
  </footer>"""

def image_dimensions(source):
    """Read common raster dimensions without adding a build dependency."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), source)
    try:
        with open(path, "rb") as image:
            header = image.read(24)
            if header.startswith(b"\x89PNG\r\n\x1a\n"):
                return struct.unpack(">II", header[16:24])
            if header[:3] == b"GIF":
                return struct.unpack("<HH", header[6:10])
            if header[:2] != b"\xff\xd8":
                return None
            image.seek(2)
            while True:
                marker = image.read(1)
                if not marker:
                    return None
                if marker != b"\xff":
                    continue
                while marker == b"\xff":
                    marker = image.read(1)
                if marker in (b"\xd8", b"\xd9"):
                    continue
                length_data = image.read(2)
                if len(length_data) != 2:
                    return None
                length = struct.unpack(">H", length_data)[0]
                if marker in (b"\xc0", b"\xc1", b"\xc2", b"\xc3", b"\xc5", b"\xc6", b"\xc7", b"\xc9", b"\xca", b"\xcb", b"\xcd", b"\xce", b"\xcf"):
                    frame = image.read(5)
                    height, width = struct.unpack(">HH", frame[1:5])
                    return width, height
                image.seek(length - 2, os.SEEK_CUR)
    except (OSError, struct.error, ValueError):
        return None

    return None

GRID_PAGE_TEMPLATE = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{page_title} - Vinicius Domingues</title>
  <meta name="description" content="Projetos de {category_name} - Vinicius Domingues." />
  <link rel="stylesheet" href="assets/css/style.css" />
  <link rel="stylesheet" href="https://ui-sdk.dev/web@0.css" />
  <script type="module" src="https://ui-sdk.dev/web@0.js"></script>
</head>
<body>

{header}

  <!-- Main Content -->
  <main class="main-content">
    <section class="portfolio-intro" aria-labelledby="page-heading">
      <p class="eyebrow">{page_kicker}</p>
      <h1 id="page-heading">{page_title}</h1>
      <p class="intro-copy">{page_intro}</p>
      <a class="intro-link" href="contact.html">Vamos conversar <span aria-hidden="true">↗</span></a>
    </section>

    {hero_html}

    <section class="gallery-section" aria-labelledby="gallery-heading">
      <div class="section-heading">
        <div>
          <p class="eyebrow">Portfólio selecionado</p>
          <h2 id="gallery-heading">Projetos</h2>
        </div>
        <p class="project-count">{project_count_label}</p>
      </div>
      <ui-tabs class="portfolio-tabs" default-value="selected">
        <ui-tabs-list aria-label="Visualização dos projetos">
      <ui-tabs-tab value="selected"><button type="button">Seleção</button></ui-tabs-tab>
          <ui-tabs-tab value="all"><button type="button">Arquivo completo</button></ui-tabs-tab>
        </ui-tabs-list>
        <ui-tabs-panel value="selected">
          <div class="projects-grid projects-grid-featured">{featured_cards}</div>
        </ui-tabs-panel>
        <ui-tabs-panel value="all" hidden>
          <div class="projects-grid">{cards_html}</div>
        </ui-tabs-panel>
      </ui-tabs>
    </section>
  </main>

{footer}

  <script src="assets/js/main.js"></script>
  <script type="module" src="assets/js/ui-sdk.js"></script>
</body>
</html>
"""

PROJECT_PAGE_TEMPLATE = """<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title} - Vinicius Domingues</title>
  <meta name="description" content="{meta_desc}" />
  <link rel="stylesheet" href="assets/css/style.css" />
  <link rel="stylesheet" href="https://ui-sdk.dev/web@0.css" />
  <script type="module" src="https://ui-sdk.dev/web@0.js"></script>
</head>
<body>

{header}

  <!-- Project Container -->
  <main class="main-content" id="project-content">
    <div class="project-header">
      <h1 class="project-detail-title">{title}</h1>
      <div class="project-detail-meta">{date_meta}</div>
    </div>

    <div class="project-modules" id="project-modules">
{modules_html}
    </div>

    <nav class="project-navigation" id="project-nav" aria-label="Navegação entre projetos">
      <div>
        {prev_link}
      </div>
      <div>
        <a href="{back_url}" class="back-link">Voltar para {back_label}</a>
      </div>
      <div>
        {next_link}
      </div>
    </nav>
  </main>

  <ui-dialog id="lightbox-modal">
    <ui-dialog-backdrop class="lightbox-backdrop" hidden></ui-dialog-backdrop>
    <ui-dialog-content class="lightbox-modal" hidden>
      <ui-dialog-title class="visually-hidden">Visualização ampliada</ui-dialog-title>
      <ui-dialog-close class="lightbox-close">
        <button type="button" aria-label="Fechar ampliação" autofocus>&times;</button>
      </ui-dialog-close>
      <img id="lightbox-img" class="lightbox-img" src="" alt="" />
    </ui-dialog-content>
  </ui-dialog>

{footer}

  <script src="assets/js/main.js"></script>
  <script type="module" src="assets/js/ui-sdk.js"></script>
</body>
</html>
"""

def build():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    cat_dir = os.path.join(base_dir, "content", "categories")
    proj_dir = os.path.join(base_dir, "content", "projects")
    data_dir = os.path.join(base_dir, "data")
    os.makedirs(data_dir, exist_ok=True)

    # 1. Carregar Categorias
    categories = []
    if os.path.exists(cat_dir):
        for f in sorted(glob.glob(os.path.join(cat_dir, "*.json"))):
            with open(f, "r", encoding="utf-8") as fp:
                try:
                    c = json.load(fp)
                    categories.append(c)
                except Exception as e:
                    print(f"Erro lendo categoria {f}: {e}")

    # Fallback se não houver categorias gravadas
    if not categories:
        categories = [
            {"name": "Portfólio 3D", "slug": "work", "order": 1},
            {"name": "Portfólio Detalhamento", "slug": "detalhamento", "order": 2}
        ]

    categories.sort(key=lambda x: x.get("order", 999))
    for category in categories:
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", str(category.get("slug", ""))):
            raise ValueError(f"Slug de categoria inválido: {category.get('slug')!r}")
    with open(os.path.join(data_dir, "categories.json"), "w", encoding="utf-8") as fp:
        json.dump(categories, fp, indent=2, ensure_ascii=False)

    cat_map = {c["slug"]: c["name"] for c in categories}

    # 2. Carregar Projetos
    projects = []
    if os.path.exists(proj_dir):
        for f in sorted(glob.glob(os.path.join(proj_dir, "*.json"))):
            with open(f, "r", encoding="utf-8") as fp:
                try:
                    data = json.load(fp)
                    slug = data.get("slug") or os.path.splitext(os.path.basename(f))[0]
                    normalized = {
                        "slug": slug,
                        "title": data.get("title", ""),
                        "date": data.get("date", ""),
                        "category": data.get("category", "work"),
                        "order": data.get("order", 999),
                        "local_cover": data.get("cover", ""),
                        "cover_img": data.get("cover", ""),
                        "cover_width": (image_dimensions(data.get("cover", "")) or (None, None))[0],
                        "cover_height": (image_dimensions(data.get("cover", "")) or (None, None))[1],
                        "modules": []
                    }
                    for m in data.get("modules", []):
                        if m.get("type") == "image":
                            img_src = m.get("image") or m.get("local_src") or m.get("src", "")
                            normalized["modules"].append({
                                "type": "image",
                                "local_src": img_src,
                                "src": img_src,
                                "width": (image_dimensions(img_src) or (None, None))[0],
                                "height": (image_dimensions(img_src) or (None, None))[1]
                            })
                        elif m.get("type") == "video":
                            normalized["modules"].append({"type": "video", "video": m.get("video", "")})
                        elif m.get("type") == "text":
                            normalized["modules"].append({
                                "type": "text",
                                "content": m.get("text") or m.get("content", "")
                            })
                    projects.append(normalized)
                except Exception as e:
                    print(f"Erro lendo projeto {f}: {e}")

    projects.sort(key=lambda x: x.get("order", 999))
    for project in projects:
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", str(project.get("slug", ""))):
            raise ValueError(f"Slug de projeto inválido: {project.get('slug')!r}")
    with open(os.path.join(data_dir, "projects.json"), "w", encoding="utf-8") as fp:
        json.dump(projects, fp, indent=2, ensure_ascii=False)

    print(f"[1/3] Banco compilado: {len(categories)} categorias e {len(projects)} projetos.")

    # 3. Função auxiliar para gerar menu de navegação
    def render_nav(active_slug):
        links = []
        for c in categories:
            c_slug = c["slug"]
            c_name = c["name"]
            url = "index.html" if c_slug == "work" else f"{c_slug}.html"
            is_active = " active" if active_slug == c_slug else ""
            links.append(f'      <a href="{html.escape(url, quote=True)}" class="nav-link{is_active}" aria-current="page">{html.escape(c_name)}</a>' if is_active else f'      <a href="{html.escape(url, quote=True)}" class="nav-link">{html.escape(c_name)}</a>')
        
        links.append('      <a href="https://www.instagram.com/vini.domingue.s" target="_blank" rel="noopener" class="nav-link nav-social">Instagram</a>')
        links.append('      <a href="https://www.linkedin.com/in/vinicius-domingues-596ab3199/" target="_blank" rel="noopener" class="nav-link nav-social">LinkedIn</a>')
        contact_active = " active" if active_slug == "contact" else ""
        links.append(f'      <a href="contact.html" class="nav-link active" aria-current="page">Contato</a>' if contact_active else '      <a href="contact.html" class="nav-link">Contato</a>')
        return "\n".join(links)

    # 4. Gerar Páginas de Grade de cada Categoria
    for c in categories:
        c_slug = c["slug"]
        c_name = c["name"]
        cat_projects = [p for p in projects if p["category"] == c_slug]

        cards = []
        for card_index, p in enumerate(cat_projects):
            safe_slug = html.escape(p['slug'], quote=True)
            safe_cover = html.escape(p['local_cover'], quote=True)
            safe_title = html.escape(p['title'])
            safe_date = html.escape(str(p.get('date', '')))
            dimensions = image_dimensions(p['local_cover'])
            dimension_attrs = f' width="{dimensions[0]}" height="{dimensions[1]}"' if dimensions else ""
            cards.append(f"""      <a href="{safe_slug}.html" class="project-card" data-slug="{safe_slug}">
        <div class="project-thumb-wrap">
          <img src="{safe_cover}" alt="{safe_title}" class="project-thumb" loading="{'eager' if card_index == 0 else 'lazy'}" decoding="async"{' fetchpriority="high"' if card_index == 0 else ''}{dimension_attrs} />
        </div>
        <div class="project-info">
          <span class="project-name">{safe_title}</span>
          <span class="project-year">{safe_date}</span>
        </div>
      </a>""")

        featured = cat_projects[:3]
        hero_project = next((p for p in projects if p["slug"] == c.get("featured_project")), None)
        if hero_project is None:
            hero_project = cat_projects[0] if cat_projects else None
        if hero_project:
            hero_image = html.escape(hero_project['local_cover'], quote=True)
            hero_title = html.escape(hero_project['title'])
            hero_slug = html.escape(hero_project['slug'], quote=True)
            hero_date = html.escape(str(hero_project.get('date', '')))
            hero_dims = image_dimensions(hero_project['local_cover'])
            hero_attrs = f' width="{hero_dims[0]}" height="{hero_dims[1]}"' if hero_dims else ""
            hero_html = f'''<a class="feature-project" href="{hero_slug}.html" aria-label="Ver projeto {hero_title}">
      <img src="{hero_image}" alt="" loading="eager" decoding="async" fetchpriority="high"{hero_attrs} />
      <span class="feature-scrim" aria-hidden="true"></span>
      <span class="feature-caption"><span class="eyebrow">Projeto em destaque · {hero_date}</span><span class="feature-title">{hero_title}</span><span class="feature-action">Explorar projeto <span aria-hidden="true">↗</span></span></span>
    </a>'''
        else:
            hero_html = ''

        featured_cards = []
        for p in featured:
            safe_slug = html.escape(p['slug'], quote=True)
            safe_cover = html.escape(p['local_cover'], quote=True)
            safe_title = html.escape(p['title'])
            safe_date = html.escape(str(p.get('date', '')))
            dims = image_dimensions(p['local_cover'])
            attrs = f' width="{dims[0]}" height="{dims[1]}"' if dims else ""
            featured_cards.append(f'''<a href="{safe_slug}.html" class="project-card" data-slug="{safe_slug}">
            <div class="project-thumb-wrap"><img src="{safe_cover}" alt="{safe_title}" class="project-thumb" loading="{'eager' if p is cat_projects[0] else 'lazy'}" decoding="async"{' fetchpriority="high"' if p is cat_projects[0] else ''}{attrs} /></div>
            <div class="project-info"><span class="project-name">{safe_title}</span><span class="project-year">{safe_date}</span></div>
          </a>''')

        category_intro = {
            "work": "Imagens para imaginar espaços antes que eles existam.",
            "detalhamento": "Precisão técnica para transformar boas ideias em espaços construídos.",
            "ia": "Experimentos visuais entre arquitetura, imagem e inteligência artificial."
        }.get(c_slug, "Uma seleção de projetos de visualização e design espacial.")
        page_html = GRID_PAGE_TEMPLATE.format(
            page_title=html.escape(c_name),
            category_name=html.escape(c_name),
            page_kicker="VINI DOMINGUES · ESTÚDIO INDEPENDENTE",
            page_intro=category_intro,
            hero_html=hero_html,
            featured_cards="\n".join(featured_cards) or '<p class="empty-state">Ainda não há projetos em destaque.</p>',
            project_count_label=f"{len(cat_projects)} {'projeto' if len(cat_projects) == 1 else 'projetos'}",
            header=HEADER_TEMPLATE.format(nav_links=render_nav(c_slug)),
            cards_html="\n".join(cards) if cards else '<p class="empty-state">Nenhum projeto cadastrado nesta categoria ainda.</p>',
            footer=FOOTER_HTML
        )

        # Se for "work", grava index.html e também work.html
        if c_slug == "work":
            with open(os.path.join(base_dir, "index.html"), "w", encoding="utf-8") as fp:
                fp.write(page_html)
            with open(os.path.join(base_dir, "work.html"), "w", encoding="utf-8") as fp:
                fp.write(page_html)
        else:
            with open(os.path.join(base_dir, f"{c_slug}.html"), "w", encoding="utf-8") as fp:
                fp.write(page_html)

    # Atualizar contact.html com os links dinâmicos do cabeçalho
    contact_path = os.path.join(base_dir, "contact.html")
    if os.path.exists(contact_path):
        with open(contact_path, "r", encoding="utf-8") as fp:
            c_content = fp.read()
        # Substitui apenas a tag <nav class="site-nav">...</nav>
        c_content = re.sub(r'<nav class="site-nav"[^>]*>.*?</nav>', f'<nav class="site-nav" id="site-navigation" aria-label="Navegação principal">\n{render_nav("contact")}\n    </nav>', c_content, flags=re.DOTALL)
        c_content = re.sub(r'\s*<button class="nav-toggle"[^>]*>.*?</button>', '', c_content, flags=re.DOTALL)
        with open(contact_path, "w", encoding="utf-8") as fp:
            fp.write(c_content)

    print(f"[2/3] Páginas de grade de todas as {len(categories)} categorias geradas com sucesso.")

    # 5. Gerar Páginas Individuais de Projetos
    for idx, p in enumerate(projects):
        slug = p["slug"]
        title = p["title"]
        date = p.get("date", "")
        category = p.get("category", "work")
        cat_name = cat_map.get(category, "Portfólio")

        date_meta = f"{date} • {cat_name}" if date else cat_name
        prev_p = projects[idx - 1] if idx > 0 else None
        next_p = projects[idx + 1] if idx < len(projects) - 1 else None

        prev_link = f'<a href="{html.escape(prev_p["slug"], quote=True)}.html">← {html.escape(prev_p["title"])}</a>' if prev_p else ""
        next_link = f'<a href="{html.escape(next_p["slug"], quote=True)}.html">{html.escape(next_p["title"])} →</a>' if next_p else ""
        back_url = "index.html" if category == "work" else f"{html.escape(category, quote=True)}.html"

        modules_parts = []
        meta_desc_parts = []
        first_image = True
        for m in p.get("modules", []):
            if m.get("type") == "text":
                text_content = m.get("content", "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;").replace("'", "&#x27;").replace("\n", "<br>")
                meta_desc_parts.append(m.get("content", ""))
                modules_parts.append(f"""      <div class="module-text-container">
        <p>{text_content}</p>
      </div>""")
            elif m.get("type") == "video":
                video_src = html.escape(m.get("video", ""), quote=True)
                modules_parts.append(f'<div class="module-video-container"><video controls playsinline preload="metadata" aria-label="Vídeo do projeto"><source src="{video_src}" type="video/mp4">Seu navegador não suporta vídeo. <a href="{video_src}">Baixar vídeo</a></video></div>')
            elif m.get("type") == "image":
                img_src = m.get("local_src") or m.get("src", "")
                safe_src = html.escape(img_src, quote=True)
                safe_title = html.escape(title, quote=True)
                dimensions = image_dimensions(img_src)
                dimension_attrs = f' width="{dimensions[0]}" height="{dimensions[1]}"' if dimensions else ""
                modules_parts.append(f"""      <button class="module-img-container" type="button">
        <img src="{safe_src}" alt="{safe_title}" class="module-img" loading="{'eager' if first_image else 'lazy'}" decoding="async"{' fetchpriority="high"' if first_image else ''}{dimension_attrs} />
      </button>""")
                first_image = False

        meta_desc = (" ".join(meta_desc_parts)[:150] or f"Projeto {title} - {cat_name} de Vinicius Domingues.").replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")

        proj_html = PROJECT_PAGE_TEMPLATE.format(
            title=html.escape(title),
            meta_desc=meta_desc,
            header=HEADER_TEMPLATE.format(nav_links=render_nav(category)),
            date_meta=html.escape(date_meta),
            modules_html="\n".join(modules_parts),
            prev_link=prev_link,
            next_link=next_link,
            back_url=back_url,
            back_label=html.escape(cat_name),
            footer=FOOTER_HTML
        )

        with open(os.path.join(base_dir, f"{slug}.html"), "w", encoding="utf-8") as fp:
            fp.write(proj_html)

    print(f"[3/3] Todas as {len(projects)} páginas estáticas de projetos geradas com sucesso!")

if __name__ == "__main__":
    build()
