import React, { createContext, useContext, useState, useEffect } from 'react';
import { CollectionItem } from '../types';
import { api } from '../api/client';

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
      const [cols, docs] = await Promise.all([
        api.listCollections(),
        api.listDocuments()
      ]);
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
