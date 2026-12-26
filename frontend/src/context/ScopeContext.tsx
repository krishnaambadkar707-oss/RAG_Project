import React, { createContext, useContext, useState, useEffect } from 'react';
import { CollectionItem } from '../types';
import { api } from '../api/client';
import { getCachedDocs } from '../utils/clientDocCache';

interface ScopeContextType {
  collections: CollectionItem[];
  selectedCollectionId: string | null;
  selectedCollection: CollectionItem | null;
  setSelectedCollectionId: (id: string | null) => void;
  reloadCollections: () => Promise<void>;
  totalIndexedDocs: number;
}

const ScopeContext = createContext<ScopeContextType>({
  collections: [],
  selectedCollectionId: null,
  selectedCollection: null,
  setSelectedCollectionId: () => {},
  reloadCollections: async () => {},
  totalIndexedDocs: 0
});

export const ScopeProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [collections, setCollections] = useState<CollectionItem[]>([]);
  const [selectedCollectionId, setSelectedCollectionId] = useState<string | null>(null);
  const [totalIndexedDocs, setTotalIndexedDocs] = useState<number>(0);

  const reloadCollections = async () => {
    try {
      let [cols, docs] = await Promise.all([
        api.listCollections(),
        api.listDocuments()
      ]);

      // Restore any browser-cached uploaded docs on a fresh serverless container before counting
      const cached = getCachedDocs();
      if (cached.length > 0) {
        const remoteHashes = new Set(docs.map(d => d.content_hash));
        const missing = cached.filter(d => !remoteHashes.has(d.content_hash));
        if (missing.length > 0) {
          await api.syncDocuments(missing);
          [cols, docs] = await Promise.all([
            api.listCollections(),
            api.listDocuments()
          ]);
        }
      }
      setCollections(cols);
      setSelectedCollectionId(prev => (prev && !cols.some(c => c.id === prev) ? null : prev));
      const indexedCount = docs.filter(d => d.status === 'Indexed').length;
      setTotalIndexedDocs(indexedCount);
    } catch (err) {
      console.warn('Error loading collections and documents in ScopeProvider:', err);
    }
  };

  useEffect(() => {
    reloadCollections();
  }, []);

  const selectedCollection = collections.find(c => c.id === selectedCollectionId) || null;

  return (
    <ScopeContext.Provider value={{
      collections,
      selectedCollectionId,
      selectedCollection,
      setSelectedCollectionId,
      reloadCollections,
      totalIndexedDocs
    }}>
      {children}
    </ScopeContext.Provider>
  );
};

export const useScope = () => useContext(ScopeContext);
