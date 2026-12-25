/* Browser-owned workspaces for static hosting. Project contents stay on this device. */
const HostedWorkspace = (() => {
  const enabled = !['localhost', '127.0.0.1', '[::1]', '::1'].includes(location.hostname) ||
    new URLSearchParams(location.search).get('workspace') === 'browser';
  const limit = 64 * 1024 * 1024;
  const encoder = new TextEncoder();
  let database, active = null;
  let writes = Promise.resolve();

  function db() {
    if (!database) database = new Promise((resolve, reject) => {
      const request = indexedDB.open('brownfield-browser-projects', 1);
      request.onupgradeneeded = () => request.result.createObjectStore('projects', { keyPath: 'id' });
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(new Error('Browser storage is unavailable. Enable site storage and retry.'));
    });
    return database;
  }
  async function transaction(mode, action) {
    const connection = await db();
    return new Promise((resolve, reject) => {
      const tx = connection.transaction('projects', mode);
      const request = action(tx.objectStore('projects'));
      tx.oncomplete = () => resolve(request.result);
      tx.onerror = tx.onabort = () => reject(tx.error || new Error('Browser storage failed.'));
    });
  }
  const get = id => transaction('readonly', store => store.get(id));
  const put = project => transaction('readwrite', store => store.put(project));
  const all = () => transaction('readonly', store => store.getAll());
  const remove = id => transaction('readwrite', store => store.delete(id));
  function clean(path) {
    const value = String(path || '').replace(/\\/g, '/').replace(/\/$/, '');
    if (!value || value.startsWith('/') || /^[A-Za-z]:/.test(value) ||
        value.split('/').some(p => !p || p === '.' || p === '..' || /[\x00-\x1f]/.test(p)))
      throw new Error('Invalid project path.');
    return value;
  }
  const parent = path => path.includes('/') ? path.slice(0, path.lastIndexOf('/')) : '';
  const basename = path => path.split('/').pop();
  const uri = id => 'browser://' + id;
  function idFrom(path) {
    if (!/^browser:\/\/[a-zA-Z0-9-]+$/.test(path || ''))
      throw new Error('Choose a ZIP or browser project.');
    return path.slice(10);
  }
  async function current(expected) {
    if (!active || (expected && expected !== uri(active))) throw new Error('The workspace changed. Reopen the project.');
    const project = await get(active);
    if (!project) throw new Error('Project not found in browser storage.');
    return project;
  }
  function mutate(expected, action) {
    const id = active;
    const task = writes.then(async () => {
      if (active !== id) throw new Error('The workspace changed.');
      const project = await current(expected);
      const result = action(project);
      project.updated_at = new Date().toISOString();
      await put(project);
      return result;
    });
    writes = task.catch(() => {});
    return task;
  }
  function addParents(project, path) {
    let dir = parent(path);
    while (dir) { project.folders.add(dir); dir = parent(dir); }
  }
  function node(project, path, depth = 0) {
    const bytes = project.files.get(path);
    const isFolder = path === '' || project.folders.has(path);
    const name = path ? basename(path) : project.name;
    const result = { name, path, type: isFolder ? 'folder' : 'file',
      extension: !isFolder && name.includes('.') ? name.split('.').pop().toLowerCase() : null,
      size: isFolder ? null : bytes?.length || 0, modified: null, children: null };
    if (isFolder && depth > 0) {
      const entries = [...project.folders, ...project.files.keys()].filter(p => parent(p) === path);
      result.children = entries.sort((a,b) => {
        const af = project.folders.has(a), bf = project.folders.has(b);
        return af !== bf ? (af ? -1 : 1) : basename(a).localeCompare(basename(b));
      }).map(p => node(project, p, depth - 1));
    }
    return result;
  }
  async function open(path) {
    const id = idFrom(path);
    await writes;
    const project = await get(id);
    if (!project) throw new Error('This project is no longer in browser storage.');
    project.hidden = false;
    project.opened_at = new Date().toISOString();
    await put(project);
    active = id;
    return { project_name: project.name, project_path: uri(id), tree: node(project, '', 1) };
  }
  async function install(name, entries, folders = []) {
    const id = crypto.randomUUID ? crypto.randomUUID() : Date.now().toString(36) + Math.random().toString(36).slice(2);
    const project = { id, name: String(name || 'Imported project').slice(0, 120),
      files: new Map(), folders: new Set(), opened_at: new Date().toISOString() };
    for (const folder of folders) { const p = clean(folder); project.folders.add(p); addParents(project, p); }
    for (const [path, bytes] of entries) {
      const p = clean(path);
      if (project.files.has(p) || project.folders.has(p)) throw new Error('Duplicate ZIP entry: ' + p);
      project.files.set(p, bytes); addParents(project, p);
    }
    for (const p of project.files.keys()) if (project.folders.has(p)) throw new Error('Conflicting project paths.');
    await put(project);
    return open(uri(id));
  }
  async function demo() {
    const projects = await all();
    const existing = projects.find(p => p.demo === true);
    if (existing) return open(uri(existing.id));
    const result = await install('Inventory Demo', Object.entries(BROWNFIELD_DEMO_FILES)
      .map(([p, text]) => [p, encoder.encode(text)]));
    const project = await current();
    project.demo = true;
    await put(project);
    return result;
  }
  async function uploadZip(file) {
    if (!file.name.toLowerCase().endsWith('.zip') || file.size > limit) throw new Error('Choose a ZIP smaller than 64 MB.');
    let total = 0, count = 0;
    const folders = [];
    const bytes = new Uint8Array(await file.arrayBuffer());
    const unpacked = fflate.unzipSync(bytes, { filter(entry) {
      const dir = entry.name.endsWith('/');
      const p = clean(entry.name);
      if (++count > 10000 || (total += entry.originalSize) > limit) throw new Error('ZIP exceeds browser workspace limits.');
      if (dir) { folders.push(p); return false; }
      return true;
    }});
    const paths = Object.keys(unpacked);
    if (!paths.length && !folders.length) throw new Error('ZIP is empty.');
    const first = (paths[0] || '').split('/')[0];
    const nested = first && paths.every(p => p.startsWith(first + '/')) &&
      folders.every(p => p === first || p.startsWith(first + '/'));
    const entries = paths.map(p => [nested ? p.slice(first.length + 1) : p, unpacked[p]]);
    const dirs = folders.filter(p => !nested || p !== first).map(p => nested ? p.slice(first.length + 1) : p);
    return install(nested ? first : file.name.replace(/\.zip$/i, ''), entries, dirs);
  }
  async function uploadFolder(files) {
    if (!files.length || files.length > 10000) throw new Error('Choose a folder with up to 10,000 files.');
    let total = 0;
    const entries = [];
    const name = clean(files[0].webkitRelativePath).split('/')[0];
    for (const file of files) {
      const path = clean(file.webkitRelativePath);
      if (!path.startsWith(name + '/') || (total += file.size) > limit) throw new Error('Folder exceeds browser workspace limits.');
      entries.push([path.slice(name.length + 1), new Uint8Array(await file.arrayBuffer())]);
    }
    return install(name, entries);
  }
  async function tree(depth = 1) { return node(await current(), '', depth); }
  async function children(path) {
    const p = await current(), folder = path ? clean(path) : '';
    if (folder && !p.folders.has(folder)) throw new Error('Folder not found.');
    return node(p, folder, 1).children;
  }
  async function readFile(path) {
    const p = clean(path), project = await current(), bytes = project.files.get(p);
    if (!bytes) throw new Error('File not found.');
    if (bytes.length > 10 * 1024 * 1024 || bytes.includes(0)) throw new Error('Binary or oversized file cannot be opened in the editor.');
    let content;
    try { content = new TextDecoder('utf-8', { fatal: true }).decode(bytes); }
    catch { throw new Error('This file is not UTF-8 text.'); }
    const ext = basename(p).split('.').pop().toLowerCase();
    const languages = { py:'python', js:'javascript', ts:'typescript', java:'java', cs:'csharp',
      json:'json', md:'markdown', html:'html', css:'css', jsx:'javascript', tsx:'typescript' };
    return { path: p, content, size: bytes.length, encoding: 'utf-8', language: languages[ext] || 'plaintext' };
  }
  function writeFile(path, content, expected) {
    const p = clean(path);
    return mutate(expected, project => {
      if (!project.files.has(p)) throw new Error('File not found.');
      project.files.set(p, encoder.encode(content));
      return { success: true };
    });
  }
  function create(path, folder) {
    const p = clean(path);
    return mutate(null, project => {
      if (project.files.has(p) || project.folders.has(p)) throw new Error('Path already exists.');
      addParents(project, p);
      if (folder) project.folders.add(p); else project.files.set(p, new Uint8Array());
      return node(project, p);
    });
  }
  function deleteItem(path) {
    const p = clean(path);
    return mutate(null, project => {
      if (!project.files.has(p) && !project.folders.has(p)) throw new Error('Path not found.');
      for (const collection of [project.files, project.folders])
        for (const key of [...collection.keys()]) if (key === p || key.startsWith(p + '/')) collection.delete(key);
      return { success: true };
    });
  }
  function rename(path, newName) {
    const p = clean(path), name = clean(newName);
    if (name.includes('/')) throw new Error('Enter a name without folders.');
    const dest = parent(p) ? parent(p) + '/' + name : name;
    return mutate(null, project => {
      if (!project.files.has(p) && !project.folders.has(p)) throw new Error('Path not found.');
      if (project.files.has(dest) || project.folders.has(dest)) throw new Error('Path already exists.');
      for (const collection of [project.files, project.folders]) {
        for (const key of [...collection.keys()]) if (key === p || key.startsWith(p + '/')) {
          const value = collection instanceof Map ? collection.get(key) : null;
          collection.delete(key);
          const next = dest + key.slice(p.length);
          if (collection instanceof Map) collection.set(next, value); else collection.add(next);
        }
      }
      return node(project, dest);
    });
  }
  async function search(q, max = 100) {
    const project = await current();
    const nodes = [...project.folders, ...project.files.keys()]
      .filter(p => basename(p).toLowerCase().includes(q.toLowerCase())).slice(0, max).map(p => node(project, p));
    return { nodes, total: nodes.length, query: q };
  }
  async function exportZip() {
    await writes;
    const project = await current(), entries = Object.create(null);
    for (const [p, bytes] of project.files) entries[p] = bytes;
    for (const p of project.folders) entries[p + '/'] = new Uint8Array();
    const blob = new Blob([fflate.zipSync(entries)], { type: 'application/zip' });
    const url = URL.createObjectURL(blob), link = document.createElement('a');
    link.href = url; link.download = project.name.replace(/[^\w .-]/g, '_') + '.zip';
    link.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  const sensitive = /(^|[._/\\-])(secret|secrets|credentials|password|private|token|keys?)([._/\\-]|$)/i;
  const secretValue = /\b(?:gsk_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9]{20,})\b|-----BEGIN [^-]*PRIVATE KEY-----|\b(?:api[_-]?key|password|secret|access[_-]?token|authorization)\s*[:=]/i;
  async function aiContext(activeFile, query = '') {
    const project = await current();
    const words = (query.toLowerCase().match(/[a-z0-9_]{3,}/g) || []).slice(0, 15);
    const paths = [...project.files.keys()].filter(p =>
      !p.split('/').some(part => part.startsWith('.')) && !sensitive.test(p) &&
      /\.(py|js|jsx|ts|tsx|java|cs|go|rs|rb|php|c|cpp|h|html|css|sql|md|json|ya?ml|toml)$/i.test(p));
    paths.sort((a,b) => {
      const score = p => (p === activeFile ? 1000 : 0) + words.filter(w => p.toLowerCase().includes(w)).length;
      return score(b) - score(a);
    });
    const files = [];
    let total = 0;
    for (const path of paths) {
      const bytes = project.files.get(path);
      if (bytes.length > 12000 || bytes.includes(0)) continue;
      let content;
      try { content = new TextDecoder('utf-8', { fatal: true }).decode(bytes); } catch { continue; }
      if (secretValue.test(content) || total + content.length > 36000) continue;
      files.push({ path, content }); total += content.length;
      if (files.length >= 12) break;
    }
    return files;
  }
  async function applyPatches(patches, expected) {
    return mutate(expected, project => {
      for (const patch of patches) {
        const path = clean(patch.path);
        if (sensitive.test(path) || path.split('/').some(p => p.startsWith('.')) || patch.syntax_failed)
          throw new Error('A proposed change needs review.');
        const bytes = project.files.get(path);
        if (patch.change_type === 'modify') {
          if (!bytes || new TextDecoder().decode(bytes) !== patch.before) throw new Error(path + ' changed since the proposal.');
        } else if (patch.change_type !== 'create' || bytes || project.folders.has(path)) {
          throw new Error('Cannot create ' + path);
        }
        let dir = parent(path);
        while (dir) { if (project.files.has(dir)) throw new Error('A parent path is a file.'); dir = parent(dir); }
      }
      for (const patch of patches) {
        addParents(project, patch.path);
        project.files.set(patch.path, encoder.encode(patch.after));
      }
      return { success: true };
    });
  }
  async function terminalSnapshot(expected) {
    await writes;
    const project = await current(expected);
    return { project: uri(project.id), files: [...project.files], folders: [...project.folders] };
  }
  function terminalCommit(snapshot, changes) {
    const equal = (a, b) => a === b || (a && b && a.length === b.length && a.every((v, i) => v === b[i]));
    return mutate(snapshot.project, project => {
      const original = new Map(snapshot.files);
      const seen = new Set();
      for (const [raw, bytes] of changes) {
        const path = clean(raw);
        if (seen.has(path) || !(bytes instanceof Uint8Array) || project.folders.has(path) ||
            !equal(project.files.get(path), original.get(path))) {
          throw new Error('A file changed in the editor. Terminal changes were not saved.');
        }
        let dir = parent(path);
        while (dir) {
          if (project.files.has(dir)) throw new Error('A parent path is a file.');
          dir = parent(dir);
        }
        seen.add(path);
      }
      for (const [path, bytes] of changes) { project.files.set(path, bytes); addParents(project, path); }
      const size = [...project.files.values()].reduce((n, bytes) => n + bytes.length, 0);
      if (size > limit || project.files.size + project.folders.size > 10000)
        throw new Error('Terminal changes exceed browser workspace limits.');
      return [...seen];
    });
  }
  return { enabled, open, openDemo: demo, uploadZip, uploadFolder, tree, children, readFile, writeFile,
    createFile: p => create(p, false), createFolder: p => create(p, true), deleteItem, rename, search, exportZip,
    aiContext, applyPatches, terminalSnapshot, terminalCommit,
    close: async () => { await writes; active = null; return { success: true }; },
    recent: async () => (await all()).filter(p => !p.hidden).sort((a,b) => b.opened_at.localeCompare(a.opened_at))
      .map(p => ({ path: uri(p.id), name: p.name, opened_at: p.opened_at })),
    removeRecent: async path => {
      const project = await get(idFrom(path));
      if (project) { project.hidden = true; await put(project); }
    },
    state: async () => ({ current_project: active ? uri(active) : null, recent_projects: [] })
  };
})();
