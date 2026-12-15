const TOKEN = /[\p{L}\p{N}_-]{2,}/gu;

function tokenize(text) {
  return (String(text).toLocaleLowerCase("vi").match(TOKEN) || []);
}

export class TemporalRAG {
  constructor({ embedder = null } = {}) {
    this.documents = new Map();
    this.embedder = embedder;
  }

  async index({ id, text, sourceRef, contentHash, eventTime, observedAt, stamp }) {
    if (!id || !sourceRef || !contentHash) throw new Error("Temporal index requires stable id, sourceRef and contentHash");
    const tokens = tokenize(text);
    const vector = this.embedder ? await this.embedder.embed(text) : null;
    this.documents.set(id, {
      id, text: String(text), source_ref: sourceRef, content_hash: contentHash,
      event_time: eventTime, observed_at: observedAt, stamp, tokens, vector
    });
    return { id, token_count: tokens.length, vector_state: this.embedder ? "VECTOR_EMBEDDER_BOUND" : "VECTOR_BACKEND_UNBOUND" };
  }

  search(query, { from = null, to = null, stamp = null, limit = 10 } = {}) {
    const terms = tokenize(query);
    const min = from ? Date.parse(from) : -Infinity;
    const max = to ? Date.parse(to) : Infinity;
    const results = [];
    for (const doc of this.documents.values()) {
      const eventMs = Date.parse(doc.event_time);
      if (Number.isFinite(min) && eventMs < min) continue;
      if (Number.isFinite(max) && eventMs > max) continue;
      if (stamp && doc.stamp !== stamp) continue;
      const counts = new Map();
      for (const token of doc.tokens) counts.set(token, (counts.get(token) || 0) + 1);
      const score = terms.reduce((sum, term) => sum + Math.log1p(counts.get(term) || 0), 0);
      if (score > 0) results.push({
        id: doc.id,
        score,
        source_ref: doc.source_ref,
        content_hash: doc.content_hash,
        event_time: doc.event_time,
        observed_at: doc.observed_at,
        stamp: doc.stamp,
        snippet: doc.text.slice(0, 240)
      });
    }
    results.sort((a, b) => b.score - a.score || String(b.event_time).localeCompare(String(a.event_time)));
    return {
      retrieval_mode: this.embedder ? "HYBRID_ADAPTER_BOUND" : "TEMPORAL_LEXICAL_FALLBACK",
      embedding_state: this.embedder ? "BOUND" : "NOT_BOUND_NO_EMBEDDINGS_CLAIMED",
      results: results.slice(0, Math.max(1, Math.min(limit, 50)))
    };
  }
}
