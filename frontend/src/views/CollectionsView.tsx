import React, { useState } from 'react';
import { Layers, Plus, BookOpen, MessageSquare, Trash2, X } from 'lucide-react';
import { useScope } from '../context/ScopeContext';
import { api } from '../api/client';

export const CollectionsView: React.FC<{ onNavigateToChat: () => void }> = ({ onNavigateToChat }) => {
  const { collections, setSelectedCollectionId, reloadCollections } = useScope();
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newColName, setNewColName] = useState('');
  const [newColDesc, setNewColDesc] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newColName.trim() || submitting) return;

    setSubmitting(true);
    try {
      await api.createCollection(newColName.trim(), newColDesc.trim());
      setNewColName('');
      setNewColDesc('');
      setShowCreateModal(false);
      await reloadCollections();
    } catch (err: any) {
      alert(`Failed to create collection: ${err.message}`);
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (colId: string) => {
    if (!window.confirm('Are you sure you want to delete this collection? Documents will remain in the library.')) return;
    try {
      await api.deleteCollection(colId);
      await reloadCollections();
    } catch (err: any) {
      alert(`Delete failed: ${err.message}`);
    }
  };

  const handleAskCollection = (colId: string) => {
    setSelectedCollectionId(colId);
    onNavigateToChat();
  };

  return (
    <div style={{ padding: '28px 32px', maxWidth: '1200px', margin: '0 auto' }}>
      {/* Header */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        marginBottom: '24px'
      }}>
        <div>
          <h2 style={{ fontSize: '22px', fontWeight: 600, color: 'var(--color-ink-primary)' }}>
            Knowledge Collections
          </h2>
          <p style={{ fontSize: '13.5px', color: 'var(--color-ink-secondary)', marginTop: '4px' }}>
            Organize documents into thematic sets and constrain RAG answers to intentional scopes.
          </p>
        </div>

        <button
          onClick={() => setShowCreateModal(true)}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: '6px',
            padding: '9px 16px',
            backgroundColor: 'var(--color-primary)',
            color: '#FFFFFF',
            borderRadius: 'var(--radius-md)',
            fontWeight: 600,
            fontSize: '13.5px',
            boxShadow: 'var(--shadow-subtle)'
          }}
        >
          <Plus size={16} /> New Collection
        </button>
      </div>

      {/* Grid of collections */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fill, minmax(320px, 1fr))',
        gap: '20px'
      }}>
        {collections.map((col) => (
          <div
            key={col.id}
            style={{
              backgroundColor: '#FFFFFF',
              borderRadius: 'var(--radius-lg)',
              border: '1px solid var(--color-divider)',
              padding: '20px',
              display: 'flex',
              flexDirection: 'column',
              justifyContent: 'space-between',
              boxShadow: 'var(--shadow-card)',
              transition: 'transform var(--transition-fast)'
            }}
          >
            <div>
              <div style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                marginBottom: '10px'
              }}>
                <div style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px'
                }}>
                  <div style={{
                    width: '32px',
                    height: '32px',
                    borderRadius: '8px',
                    backgroundColor: 'var(--color-teal-light)',
                    color: 'var(--color-teal-evidence)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center'
                  }}>
                    <Layers size={18} />
                  </div>
                  <h3 style={{ fontSize: '15.5px', fontWeight: 600, color: 'var(--color-ink-primary)' }}>
                    {col.name}
                  </h3>
                </div>

                <button
                  onClick={() => handleDelete(col.id)}
                  title="Delete collection"
                  style={{
                    color: 'var(--color-ink-muted)',
                    padding: '4px',
                    borderRadius: 'var(--radius-sm)'
                  }}
                  onMouseEnter={(e) => e.currentTarget.style.color = '#DC2626'}
                  onMouseLeave={(e) => e.currentTarget.style.color = 'var(--color-ink-muted)'}
                >
                  <Trash2 size={15} />
                </button>
              </div>

              <p style={{
                fontSize: '13px',
                color: 'var(--color-ink-secondary)',
                lineHeight: 1.5,
                marginBottom: '16px',
                minHeight: '38px'
              }}>
                {col.description || 'No description provided.'}
              </p>
            </div>

            <div style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              paddingTop: '14px',
              borderTop: '1px solid var(--color-divider-light)'
            }}>
              <div style={{
                fontSize: '12px',
                color: 'var(--color-ink-muted)',
                display: 'flex',
                alignItems: 'center',
                gap: '4px'
              }}>
                <BookOpen size={13} />
                <span>{col.document_count} indexed docs</span>
              </div>

              <button
                onClick={() => handleAskCollection(col.id)}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  padding: '5px 12px',
                  borderRadius: 'var(--radius-sm)',
                  backgroundColor: 'var(--color-primary-light)',
                  color: 'var(--color-primary)',
                  fontSize: '12.5px',
                  fontWeight: 600
                }}
              >
                <MessageSquare size={13} /> Ask this collection
              </button>
            </div>
          </div>
        ))}
      </div>

      {/* Modal for creating collection */}
      {showCreateModal && (
        <div style={{
          position: 'fixed',
          top: 0,
          left: 0,
          width: '100vw',
          height: '100vh',
          backgroundColor: 'rgba(32, 37, 43, 0.45)',
          backdropFilter: 'blur(3px)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 100
        }}>
          <div style={{
            backgroundColor: '#FFFFFF',
            borderRadius: 'var(--radius-lg)',
            padding: '24px',
            maxWidth: '460px',
            width: '90%',
            boxShadow: 'var(--shadow-dropdown)'
          }}>
            <div style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              marginBottom: '16px'
            }}>
              <h3 style={{ fontSize: '17px', fontWeight: 600 }}>Create New Collection</h3>
              <button onClick={() => setShowCreateModal(false)}><X size={18} /></button>
            </div>

            <form onSubmit={handleCreate}>
              <div style={{ marginBottom: '14px' }}>
                <label style={{ display: 'block', fontSize: '13px', fontWeight: 600, marginBottom: '6px' }}>
                  Collection Name
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Legal Compliance & Governance"
                  value={newColName}
                  onChange={(e) => setNewColName(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    borderRadius: 'var(--radius-md)',
                    border: '1px solid var(--color-divider)',
                    fontSize: '13.5px',
                    outline: 'none'
                  }}
                />
              </div>

              <div style={{ marginBottom: '20px' }}>
                <label style={{ display: 'block', fontSize: '13px', fontWeight: 600, marginBottom: '6px' }}>
                  Description (optional)
                </label>
                <textarea
                  rows={3}
                  placeholder="Explain what topics or documents this collection holds..."
                  value={newColDesc}
                  onChange={(e) => setNewColDesc(e.target.value)}
                  style={{
                    width: '100%',
                    padding: '8px 12px',
                    borderRadius: 'var(--radius-md)',
                    border: '1px solid var(--color-divider)',
                    fontSize: '13px',
                    outline: 'none',
                    resize: 'none'
                  }}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  style={{
                    padding: '8px 14px',
                    borderRadius: 'var(--radius-md)',
                    border: '1px solid var(--color-divider)',
                    fontSize: '13px',
                    color: 'var(--color-ink-secondary)'
                  }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={submitting}
                  style={{
                    padding: '8px 16px',
                    borderRadius: 'var(--radius-md)',
                    backgroundColor: 'var(--color-primary)',
                    color: '#FFFFFF',
                    fontSize: '13px',
                    fontWeight: 600
                  }}
                >
                  {submitting ? 'Creating...' : 'Create Collection'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
