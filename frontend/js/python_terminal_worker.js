/* Python runs in a dedicated browser worker. No host shell is available. */
let runtime;
let outputSize = 0;
const runtimeUrl = new URL('../vendor/pyodide/', self.location.href).href;
function output(line) {
  outputSize += line.length;
  if (outputSize < 1000000) self.postMessage({ type: 'output', data: line + '\n' });
}
async function python() {
  if (!runtime) {
    importScripts(runtimeUrl + 'pyodide.js');
    runtime = await loadPyodide({ indexURL: runtimeUrl, stdout: output, stderr: output });
    runtime.setStdin({ stdin: () => null });
    runtime.runPython('import sys; sys.dont_write_bytecode = True');
  }
  return runtime;
}
function clearTree(fs, path) {
  for (const name of fs.readdir(path)) {
    if (name === '.' || name === '..') continue;
    const child = path + '/' + name;
    if (fs.isDir(fs.lstat(child).mode)) { clearTree(fs, child); fs.rmdir(child); }
    else fs.unlink(child);
  }
}
function collect(fs, root, relative, changes, original, budget) {
  for (const name of fs.readdir(root)) {
    if (name === '.' || name === '..' || name === '__pycache__') continue;
    const full = root + '/' + name, path = relative ? relative + '/' + name : name;
    const mode = fs.lstat(full).mode;
    if (fs.isDir(mode)) { collect(fs, full, path, changes, original, budget); continue; }
    if (!fs.isFile(mode)) continue;
    const size = fs.stat(full).size;
    if (++budget.count > 10000 || (budget.bytes += size) > 64 * 1024 * 1024)
      throw new Error('Workspace limits exceeded. Changes were not saved.');
    const bytes = fs.readFile(full), before = original.get(path);
    if (!before || before.length !== bytes.length || !bytes.every((v, i) => v === before[i]))
      changes.push([path, bytes]);
  }
}
self.onmessage = async ({ data }) => {
  if (data.type !== 'run') return;
  outputSize = 0;
  try {
    const py = await python(), fs = py.FS;
    if (!fs.analyzePath('/workspace').exists) fs.mkdir('/workspace');
    fs.chdir('/');
    clearTree(fs, '/workspace');
    for (const dir of data.folders) fs.mkdirTree('/workspace/' + dir);
    for (const [path, bytes] of data.files) {
      const full = '/workspace/' + path;
      fs.mkdirTree(full.slice(0, full.lastIndexOf('/')));
      fs.writeFile(full, bytes);
    }
    py.globals.set('_bf_args', data.args);
    py.globals.set('_bf_cwd', '/workspace' + (data.cwd ? '/' + data.cwd : ''));
    py.globals.set('_bf_code', data.code || '');
    py.globals.set('_bf_mode', data.mode);
    let error = '';
    try {
      await py.runPythonAsync(`
import os, sys, runpy, code
if '_bf_console' not in globals():
    _bf_console = code.InteractiveConsole()
_bf_more = False
def _bf_run():
    global _bf_more
    args = list(_bf_args)
    os.chdir(_bf_cwd)
    sys.argv = args[:]
    sys.path.insert(0, os.getcwd())
    try:
        if _bf_mode == 'repl':
            _bf_more = _bf_console.push(_bf_code)
        elif _bf_mode == 'code':
            exec(compile(_bf_code, '<terminal>', 'exec'), {'__name__': '__main__'})
        elif _bf_mode == 'module':
            runpy.run_module(args[0], run_name='__main__', alter_sys=True)
        else:
            runpy.run_path(args[0], run_name='__main__')
    finally:
        sys.path.pop(0)
        for name, module in list(sys.modules.items()):
            path = getattr(module, '__file__', '') or ''
            if isinstance(path, str) and path.startswith('/workspace/'):
                sys.modules.pop(name, None)
_bf_run()
`);
    } catch (err) { error = String(err).replace(/^PythonError: /, ''); }
    const changes = [];
    collect(fs, '/workspace', '', changes, new Map(data.files), { count: 0, bytes: 0 });
    self.postMessage({ type: 'done', changes, error, more: !!py.globals.get('_bf_more') });
  } catch (err) {
    self.postMessage({ type: 'failed', error: String(err.message || err) });
  }
};
