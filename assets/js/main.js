// ==========================================================
// PORTFÓLIO VINICIUS DOMINGUES - MAIN SCRIPTS
// ==========================================================

let projectsData = [];

function textWithBreaks(parent, value) {
  String(value ?? '').split('\n').forEach((line, index) => {
    if (index) parent.append(document.createElement('br'));
    parent.append(document.createTextNode(line));
  });
}

function projectLink(project, prefix = '', suffix = '') {
  const link = document.createElement('a');
  link.href = `${encodeURIComponent(project.slug)}.html`;
  link.textContent = `${prefix}${project.title}${suffix}`;
  return link;
}

async function loadProjectsData() {
  if (projectsData.length) return projectsData;
  try {
    const response = await fetch('data/projects.json');
    if (!response.ok) throw new Error('Falha ao carregar dados dos projetos');
    projectsData = await response.json();
    return projectsData;
  } catch (error) {
    console.error('Erro ao carregar projetos:', error);
    return [];
  }
}

async function renderGrid(category = 'work', containerId = 'projects-grid') {
  const container = document.getElementById(containerId);
  if (!container) return;
  const projects = (await loadProjectsData()).filter(project => project.category === category);
  const cards = projects.map((project, index) => {
    const card = document.createElement('a');
    card.href = `${encodeURIComponent(project.slug)}.html`;
    card.className = 'project-card';
    card.dataset.slug = project.slug;

    const thumbWrap = document.createElement('div');
    thumbWrap.className = 'project-thumb-wrap';
    const img = document.createElement('img');
    img.src = project.local_cover || project.cover_img;
    img.alt = project.title;
    img.className = 'project-thumb';
    img.loading = index === 0 ? 'eager' : 'lazy';
    img.decoding = 'async';
    if (project.cover_width && project.cover_height) {
      img.width = project.cover_width;
      img.height = project.cover_height;
    }
    if (index === 0) img.fetchPriority = 'high';
    if (project.cover_img && project.cover_img !== img.src) {
      img.addEventListener('error', () => { img.src = project.cover_img; }, { once: true });
    }
    if (project.cover_img && project.cover_img !== img.src) {
      img.addEventListener('error', () => { img.src = project.cover_img; }, { once: true });
    }
    thumbWrap.append(img);

    const info = document.createElement('div');
    info.className = 'project-info';
    const name = document.createElement('span');
    name.className = 'project-name';
    name.textContent = project.title;
    const year = document.createElement('span');
    year.className = 'project-year';
    year.textContent = project.date || '';
    info.append(name, year);
    card.append(thumbWrap, info);
    return card;
  });
  container.replaceChildren(...cards);
}

async function renderProjectDetail() {
  const slug = new URLSearchParams(window.location.search).get('id');
  if (!slug) {
    window.location.href = 'index.html';
    return;
  }

  const data = await loadProjectsData();
  const projectIndex = data.findIndex(project => project.slug === slug);
  if (projectIndex < 0) {
    const message = document.createElement('section');
    message.className = 'project-not-found';
    const heading = document.createElement('h1');
    heading.textContent = 'Projeto não encontrado';
    const paragraph = document.createElement('p');
    const link = document.createElement('a');
    link.href = 'index.html';
    link.className = 'back-link';
    link.textContent = '← Voltar ao início';
    paragraph.append(link);
    message.append(heading, paragraph);
    document.getElementById('project-content')?.replaceChildren(message);
    return;
  }

  const project = data[projectIndex];
  const previous = projectIndex > 0 ? data[projectIndex - 1] : null;
  const next = projectIndex < data.length - 1 ? data[projectIndex + 1] : null;
  document.title = `${project.title} - Vinicius Domingues`;
  document.getElementById('project-title').textContent = project.title;

  const meta = document.getElementById('project-meta');
  if (meta) {
    const categoryName = project.category === 'detalhamento' ? 'Portfólio Detalhamento' : 'Portfólio 3D';
    meta.textContent = `${project.date ? `${project.date} • ` : ''}${categoryName}`;
  }

  const modulesContainer = document.getElementById('project-modules');
  if (modulesContainer) {
    await customElements.whenDefined('ui-dialog-trigger');
    let firstImage = true;
    const nodes = (project.modules || []).map(module => {
      if (module.type === 'text') {
        const wrapper = document.createElement('div');
        wrapper.className = 'module-text-container';
        const paragraph = document.createElement('p');
        textWithBreaks(paragraph, module.content);
        wrapper.append(paragraph);
        return wrapper;
      }
      if (module.type !== 'image') return null;

      const trigger = document.createElement('ui-dialog-trigger');
      trigger.setAttribute('for', 'lightbox-modal');
      trigger.payload = {
        src: module.local_src || module.src,
        alt: module.alt || project.title,
      };

      const wrapper = document.createElement('button');
      wrapper.className = 'module-img-container';
      wrapper.type = 'button';
      const img = document.createElement('img');
      img.src = module.local_src || module.src;
      img.alt = module.alt || project.title;
      img.className = 'module-img';
      img.loading = firstImage ? 'eager' : 'lazy';
      img.decoding = 'async';
      if (firstImage) img.fetchPriority = 'high';
      if (module.width && module.height) {
        img.width = module.width;
        img.height = module.height;
      }
      if (module.src && module.src !== img.src) {
        img.addEventListener('error', () => {
          img.src = module.src;
          trigger.payload = { src: module.src, alt: img.alt };
        }, { once: true });
      }
      wrapper.append(img);
      trigger.append(wrapper);
      firstImage = false;
      return trigger;
    }).filter(Boolean);
    modulesContainer.replaceChildren(...nodes);
  }

  const nav = document.getElementById('project-nav');
  if (nav) {
    const previousContainer = document.createElement('div');
    const backContainer = document.createElement('div');
    const nextContainer = document.createElement('div');
    if (previous) previousContainer.append(projectLink(previous, '← '));
    const back = document.createElement('a');
    back.href = project.category === 'detalhamento' ? 'detalhamento.html' : 'index.html';
    back.className = 'back-link';
    back.textContent = `Voltar para ${project.category === 'detalhamento' ? 'Portfólio Detalhamento' : 'Portfólio'}`;
    backContainer.append(back);
    if (next) nextContainer.append(projectLink(next, '', ' →'));
    nav.replaceChildren(previousContainer, backContainer, nextContainer);
  }
}
