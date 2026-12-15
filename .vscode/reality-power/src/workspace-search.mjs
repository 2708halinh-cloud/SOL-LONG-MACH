import { readdir, readFile, stat } from "node:fs/promises";
import path from "node:path";

const ALLOWED_EXTENSIONS = new Set([".md", ".txt", ".json", ".jsonl", ".yaml", ".yml", ".toml", ".js", ".mjs", ".ts", ".py", ".csv"]);
const BLOCKED_SEGMENTS = new Set([".git", "node_modules", ".venv", ".tmp.driveupload", "QUARANTINE", "99_SCAN"]);
const BLOCKED_NAMES = /(^|[._-])(auth|credential|secret|token|cookie|password|private[-_]?key)([._-]|$)/iu;

export class WorkspaceSearch {
  constructor({ root = process.env.WORKSPACE_ROOT || process.cwd(), maxFileBytes = 1024 * 1024, maxResults = 40 } = {}) {
    this.root = path.resolve(root);
    this.maxFileBytes = maxFileBytes;
    this.maxResults = maxResults;
  }

  async search(query, { scope = "drive", limit = 20 } = {}) {
    if (!["drive", "mail", "chat"].includes(scope)) throw new TypeError("Unsupported scope");
    if (scope !== "drive") {
      return {
        state: "AUTH_UNBOUND",
        provider: scope,
        results: [],
        detail: "No authenticated " + scope + " adapter is bound to this local backend."
      };
    }
    const q = String(query || "").trim().toLocaleLowerCase("vi");
    if (q.length < 2) throw new TypeError("query must contain at least two characters");
    const wanted = Math.max(1, Math.min(Number(limit) || 20, this.maxResults));
    const results = [];
    let filesScanned = 0;
    const queue = [this.root];
    while (queue.length && results.length < wanted) {
      const current = queue.pop();
      let entries;
      try { entries = await readdir(current, { withFileTypes: true }); }
      catch { continue; }
      for (const entry of entries) {
        if (results.length >= wanted) break;
        if (entry.isSymbolicLink?.()) continue;
        if (BLOCKED_SEGMENTS.has(entry.name) || BLOCKED_NAMES.test(entry.name)) continue;
        const fullPath = path.join(current, entry.name);
        const relative = path.relative(this.root, fullPath);
        if (entry.isDirectory()) {
          if (!entry.name.startsWith(".")) queue.push(fullPath);
          continue;
        }
        const ext = path.extname(entry.name).toLowerCase();
        if (!ALLOWED_EXTENSIONS.has(ext)) continue;
        let metadata;
        try { metadata = await stat(fullPath); } catch { continue; }
        if (!metadata.isFile() || metadata.size > this.maxFileBytes) continue;
        filesScanned += 1;
        let text;
        try { text = await readFile(fullPath, "utf8"); } catch { continue; }
        const lower = text.toLocaleLowerCase("vi");
        const nameMatch = entry.name.toLocaleLowerCase("vi").includes(q);
        const index = lower.indexOf(q);
        if (!nameMatch && index < 0) continue;
        const start = index >= 0 ? Math.max(0, index - 100) : 0;
        const end = index >= 0 ? Math.min(text.length, index + q.length + 140) : Math.min(text.length, 180);
        results.push({
          path: relative,
          size_bytes: metadata.size,
          modified_at: metadata.mtime.toISOString(),
          match: nameMatch ? "FILE_NAME_OR_CONTENT" : "CONTENT",
          snippet: text.slice(start, end).replace(/\s+/gu, " ").trim()
        });
      }
    }
    return {
      state: "CALLABLE",
      provider: "LOCAL_FILESYSTEM_WORKSPACE",
      root: this.root,
      note: "This is a local filesystem search. It is not a Google Drive API search or HOME_SOURCE read.",
      files_scanned: filesScanned,
      results
    };
  }
}
