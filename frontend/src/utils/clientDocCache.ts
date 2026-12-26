import { ClientDocumentInput } from '../types';

const STORAGE_KEY = 'atlas_uploaded_docs_v1';
const MAX_TOTAL_CHARS = 3_000_000; // ~3 MB safe localStorage budget

export function getCachedDocs(): ClientDocumentInput[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function writeCachedDocs(docs: ClientDocumentInput[]) {
  try {
    let list = [...docs];
    let serialized = JSON.stringify(list);
    // Evict oldest docs if exceeding safe browser quota
    while (serialized.length > MAX_TOTAL_CHARS && list.length > 0) {
      list.shift();
      serialized = JSON.stringify(list);
    }
    localStorage.setItem(STORAGE_KEY, serialized);
  } catch {
    // Ignore storage quota errors gracefully
  }
}

export function saveCachedDoc(doc: ClientDocumentInput) {
  if (!doc.content_hash || !doc.chunks || doc.chunks.length === 0) return;
  const existing = getCachedDocs().filter(d => d.content_hash !== doc.content_hash);
  existing.push(doc);
  writeCachedDocs(existing);
}

export function removeCachedDoc(contentHash?: string | null) {
  if (!contentHash) return;
  const filtered = getCachedDocs().filter(d => d.content_hash !== contentHash);
  writeCachedDocs(filtered);
}

export function updateCachedDocCollection(
  contentHash: string | undefined | null,
  collectionId: string | null,
  collectionName: string | null
) {
  if (!contentHash) return;
  const updated = getCachedDocs().map(d =>
    d.content_hash === contentHash
      ? { ...d, collection_id: collectionId, collection_name: collectionName }
      : d
  );
  writeCachedDocs(updated);
}
