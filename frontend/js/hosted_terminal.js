/* A small workspace shell backed by a dedicated Pyodide worker. */
const HostedTerminal = (() => {
  function words(line) {
    const result = [];
    let value = '', quote = '', started = false;
    for (let i = 0; i < line.length; i++) {
      const c = line[i];
      if (quote) {
        if (c === quote) quote = '';
        else if (c === '\\' && quote === '"' && i + 1 < line.length && ['"', '\\'].includes(line[i + 1])) value += line[++i];
        else value += c;
      } else if (c === '"' || c === "'") { quote = c; started = true; }
      else if (/\s/.test(c)) {
        if (started) { result.push(value); value = ''; started = false; }
      } else if (c === '\\' && i + 1 < line.length) { value += line[++i]; started = true; }
      else { value += c; started = true; }
    }
    if (quote) throw new Error('Unclosed quote.');
    if (started) result.push(value);
    return result;
  }
  function resolve(cwd, path) {
    const parts = path.startsWith('/') ? [] : cwd.split('/').filter(Boolean);
    for (const part of path.split('/')) {
      if (!part || part === '.') continue;
      if (part === '..') { if (!parts.length) throw new Error('Outside workspace.'); parts.pop(); }
      else parts.push(part);
    }
    return parts.join('/');
  }
  function create(term, project) {
    let cwd = '', line = '', cursor = 0, historyIndex = 0, worker, busy = false, repl = false, more = false, generation = 0;
    const history = [];
    const write = text => term.write(String(text).replace(/\r?\n/g, '\r\n'));
    const prompt = () => write(repl ? (more ? '... ' : '>>> ') : '/' + cwd + ' $ ');
    const redraw = () => {
      term.write('\r\x1b[2K');
      prompt(); term.write(line);
      if (cursor < line.length) term.write('\x1b[' + (line.length - cursor) + 'D');
    };
    function stop() {
      generation++;
      if (worker) { worker.terminate(); worker = null; }
      busy = false; repl = false; more = false;
      line = ''; cursor = 0;
    }
    async function snapshot() {
      await Editor.flush();
      return HostedWorkspace.terminalSnapshot(project);
    }
    async function runPython(mode, args, code = '') {
      const token = generation;
      const snap = await snapshot();
      if (token !== generation) return;
      if (!worker) {
        write('[Loading Python runtime...]\n');
        worker = new Worker('js/python_terminal_worker.js');
      }
      const currentWorker = worker;
      const result = await new Promise((resolveResult, reject) => {
        currentWorker.onmessage = ({ data }) => {
          if (data.type === 'output') write(data.data);
          else if (data.type === 'done') resolveResult(data);
          else if (data.type === 'failed') reject(new Error(data.error));
        };
        currentWorker.onerror = () => { currentWorker.terminate(); worker = null; reject(new Error('Python runtime failed to load.')); };
        currentWorker.postMessage({ type: 'run', mode, args, code, cwd, files: snap.files, folders: snap.folders });
      });
      if (token !== generation) return;
      more = result.more;
      if (result.error) write('\x1b[31m' + result.error + '\x1b[0m\n');
      if (result.changes.length) {
        await Editor.flush();
        const paths = await HostedWorkspace.terminalCommit(snap, result.changes);
        await Editor.refreshOpenFiles(paths);
        EventBus.emit('explorer:refresh');
        write('[Saved ' + paths.length + ' workspace file(s)]\n');
      }
    }
    async function execute(command) {
      if (repl) {
        if (command.trim() === 'exit()' || command.trim() === 'quit()') { repl = false; more = false; return; }
        await runPython('repl', [], command); return;
      }
      const args = words(command), name = args.shift();
      if (!name) return;
      switch (name) {
        case 'help':
          write('Commands: help, pwd, ls [dir], cd [dir], cat <file>, echo [text], clear,\n' +
            'python [file [args]], python -c "code", python -m <module> [args].\n' +
            'python starts an interactive console. Type exit() to leave it.\n' +
            'Python runs in your browser. OS commands and interactive stdin are unavailable.\n'); break;
        case 'pwd': write('/' + cwd + '\n'); break;
        case 'echo': write(args.join(' ') + '\n'); break;
        case 'clear': term.clear(); break;
        case 'ls': case 'cd': case 'cat': {
          const snap = await snapshot(), path = resolve(cwd, args[0] || '.');
          const files = new Map(snap.files), folders = new Set(snap.folders);
          if (name === 'cd') {
            if (path && !folders.has(path)) throw new Error('Directory not found.');
            cwd = path;
          } else if (name === 'cat') {
            if (!files.has(path)) throw new Error('File not found.');
            const bytes = files.get(path);
            if (bytes.includes(0)) throw new Error('Binary file.');
            write(new TextDecoder().decode(bytes) + '\n');
          } else {
            if (files.has(path)) { write(path.split('/').pop() + '\n'); break; }
            if (path && !folders.has(path)) throw new Error('Directory not found.');
            const prefix = path ? path + '/' : '';
            const entries = [...folders, ...files.keys()].filter(p => p.startsWith(prefix) && !p.slice(prefix.length).includes('/'))
              .map(p => p.slice(prefix.length) + (folders.has(p) ? '/' : '')).sort();
            write(entries.join('  ') + '\n');
          }
          break;
        }
        case 'python': case 'python3': {
          if (!args.length) {
            repl = true; more = false;
            write('Python console. Type exit() to return to the workspace shell.\n');
            await runPython('repl', [], ''); break;
          }
          if (args[0] === '-c') {
            if (args.length < 2) throw new Error('Provide Python code after -c.');
            await runPython('code', ['-c', ...args.slice(2)], args[1]);
          } else if (args[0] === '-m') {
            if (!args[1]) throw new Error('Provide a module after -m.');
            await runPython('module', args.slice(1));
          } else {
            const path = resolve(cwd, args[0]);
            await runPython('file', ['/workspace/' + path, ...args.slice(1)]);
          }
          break;
        }
        default: throw new Error('Unknown command. Type help for available commands.');
      }
    }
    const listener = term.onData(data => {
      const tokens = data.match(/\x1b\[[ABCD]|[\s\S]/g) || [];
      for (const c of tokens) {
        if (c === '\x03') {
          stop(); write('^C\n'); prompt(); continue;
        }
        if (busy) continue;
        if (c === '\r' || c === '\n') {
          const command = line; line = ''; cursor = 0;
          write('\n');
          if (command && !repl) { history.push(command); historyIndex = history.length; }
          busy = true;
          const token = generation;
          execute(command).catch(err => write('\x1b[31m' + err.message + '\x1b[0m\n')).finally(() => {
            if (token === generation) { busy = false; prompt(); }
          });
        } else if (c === '\x7f' || c === '\b') {
          if (cursor) { line = line.slice(0, cursor - 1) + line.slice(cursor); cursor--; redraw(); }
        } else if (c === '\x1b[D' || c === '\x1b[C') {
          cursor = Math.max(0, Math.min(line.length, cursor + (c.endsWith('D') ? -1 : 1))); redraw();
        } else if (c === '\x1b[A' || c === '\x1b[B') {
          if (repl) continue;
          historyIndex = Math.max(0, Math.min(history.length, historyIndex + (c.endsWith('A') ? -1 : 1)));
          line = history[historyIndex] || ''; cursor = line.length; redraw();
        } else if (c >= ' ' && !c.startsWith('\x1b')) {
          line = line.slice(0, cursor) + c + line.slice(cursor); cursor += c.length; redraw();
        }
      }
    });
    write('Browser workspace terminal. Type help to see commands.\n'); prompt();
    return {
      afterClear() { line = ''; cursor = 0; prompt(); },
      close() { stop(); listener.dispose(); }
    };
  }
  return { create, words, resolve };
})();
