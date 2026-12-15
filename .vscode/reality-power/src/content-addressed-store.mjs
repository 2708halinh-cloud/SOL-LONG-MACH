import { mkdir, open, readFile } from "node:fs/promises";
import path from "node:path";
import { isSha256, sha256 } from "./canonical.mjs";

export class ContentAddressedStore {
  constructor(root) {
    this.root = path.resolve(root);
  }

  resolve(hash) {
    if (!isSha256(hash)) throw new TypeError("Invalid SHA-256 content id");
    return path.join(this.root, "sha256", hash.slice(0, 2), hash);
  }

  async put(input) {
    const bytes = Buffer.isBuffer(input) ? input : Buffer.from(input);
    const hash = sha256(bytes);
    const target = this.resolve(hash);
    await mkdir(path.dirname(target), { recursive: true });
    let created = false;
    try {
      const handle = await open(target, "wx", 0o600);
      try {
        await handle.writeFile(bytes);
        await handle.sync();
        created = true;
      } finally {
        await handle.close();
      }
    } catch (error) {
      if (error.code !== "EEXIST") throw error;
      const existing = await readFile(target);
      if (sha256(existing) !== hash) {
        throw new Error("CAS collision or corrupted object at " + target);
      }
    }
    return { algorithm: "sha256", hash, bytes: bytes.length, path: target, created };
  }

  async get(hash) {
    const bytes = await readFile(this.resolve(hash));
    if (sha256(bytes) !== hash) throw new Error("CAS integrity check failed for " + hash);
    return bytes;
  }

  async has(hash) {
    try {
      await this.get(hash);
      return true;
    } catch (error) {
      if (error.code === "ENOENT") return false;
      throw error;
    }
  }
}
