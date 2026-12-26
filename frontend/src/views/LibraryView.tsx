import React, { useState, useEffect } from 'react';
import { 
  Upload, FileText, Search, RefreshCw, Trash2, 
  Eye, AlertTriangle, CheckCircle, Clock, AlertCircle, X
} from 'lucide-react';
import { DocumentItem, DocumentDetail, DocumentStatus } from '../types';
import { api } from '../api/client';
import { useScope } from '../context/ScopeContext';
import {
  getCachedDocs, saveCachedDoc, removeCachedDoc, updateCachedDocCollection
} from '../utils/clientDocCache';

export const LibraryView: React.FC = () => {
  const { collections, reloadCollections } = useScope();
  const [documents, setDocuments] = useState<DocumentItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [selectedCollectionFilter, setSelectedCollectionFilter] = useState('');
  
  // Upload state
  const [isDragging, setIsDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadCollectionId, setUploadCollectionId] = useState('');
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [uploadSuccess, setUploadSuccess] = useState<string | null>(null);

  // Inspector & Modal State
  const [inspectDoc, setInspectDoc] = useState<DocumentDetail | null>(null);
  const [deleteDocTarget, setDeleteDocTarget] = useState<DocumentItem | null>(null);

  const fetchDocs = async (allowResync = true) => {
    setLoading(true);
    try {
      const hasFilters = Boolean(searchQuery || statusFilter || selectedCollectionFilter);
      const docs = await api.listDocuments({
        search: searchQuery || undefined,
        status: statusFilter || undefined,
        collection_id: selectedCollectionFilter || undefined
      });

      // Automatically restore any browser-cached uploaded docs missing after a serverless cold start
      if (allowResync && !hasFilters) {
        const cached = getCachedDocs();
        if (cached.length > 0) {
          const remoteHashes = new Set(docs.map(d => d.content_hash));
          const missing = cached.filter(d => !remoteHashes.has(d.content_hash));
          if (missing.length > 0) {
            await api.syncDocuments(missing);
            await fetchDocs(false);
            await reloadCollections();
            return;
          }
        }
      }

      setDocuments(docs);
    } catch (err: any) {
      setUploadError(err.message || 'Failed to load documents');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDocs();
  }, [searchQuery, statusFilter, selectedCollectionFilter]);

  const handleFileUpload = async (files: FileList | File[]) => {
    setUploading(true);
    setUploadError(null);
    setUploadSuccess(null);

    let indexedCount = 0;
    const warnings: string[] = [];

    try {
      for (let i = 0; i < files.length; i++) {
        const file = files[i];
        const resp = await api.uploadDocument(file, uploadCollectionId || undefined);
        if (resp.status === 'Indexed') {
          indexedCount += 1;
          if (resp.content_hash && resp.chunks && resp.chunks.length > 0) {
            saveCachedDoc({
              id: resp.document_id,
              original_name: resp.original_name,
              mime_type: resp.mime_type || file.type || 'application/octet-stream',
              size_bytes: resp.size_bytes ?? file.size,
              content_hash: resp.content_hash,
              collection_id: resp.collection_id ?? null,
              collection_name: resp.collection_name ?? null,
              chunks: resp.chunks.map(c => ({
                chunk_index: c.chunk_index,
                text: c.text,
                page_number: c.page_number ?? null,
                section_title: c.section_title ?? null,
                content_hash: c.content_hash
              }))
            });
          }
        } else {
          warnings.push(`${resp.original_name}: ${resp.error_message || resp.message}`);
        }
      }
      if (indexedCount > 0) {
        setUploadSuccess(`Successfully uploaded and indexed ${indexedCount} document(s).`);
      }
      if (warnings.length > 0) {
        setUploadError(`Some files need attention — ${warnings.join('; ')}`);
      }
      await fetchDocs(false);
      await reloadCollections();
    } catch (err: any) {
      setUploadError(err.message || 'Upload failed');
    } finally {
      setUploading(false);
    }
  };

  const handleAssignCollection = async (docId: string, collectionId: string) => {
    setUploadError(null);
    try {
      const targetDoc = documents.find(d => d.id === docId);
      const colName = collections.find(c => c.id === collectionId)?.name || null;
      await api.updateDocument(docId, collectionId || null);
      if (targetDoc) {
        updateCachedDocCollection(targetDoc.content_hash, collectionId || null, colName);
      }
      await fetchDocs(false);
      await reloadCollections();
    } catch (err: any) {
      setUploadError(`Failed to update collection: ${err.message}`);
    }
  };

  const handleReindex = async (docId: string) => {
    setUploadError(null);
    setUploadSuccess(null);
    try {
      const updated = await api.reindexDocument(docId);
      if (updated.status === 'Indexed') {
        setUploadSuccess(`Re-indexed "${updated.original_name}" (${updated.chunk_count} chunks).`);
      } else {
        setUploadError(`Re-index warning for "${updated.original_name}": ${updated.error_message || updated.status}`);
      }
      await fetchDocs(false);
      await reloadCollections();
    } catch (err: any) {
      setUploadError(`Reindex failed: ${err.message}`);
    }
  };

  const handleConfirmDelete = async () => {
    if (!deleteDocTarget) return;
    setUploadError(null);
    try {
      await api.deleteDocument(deleteDocTarget.id);
      removeCachedDoc(deleteDocTarget.content_hash);
      setDeleteDocTarget(null);
      await fetchDocs(false);
      await reloadCollections();
    } catch (err: any) {
      setUploadError(`Delete failed: ${err.message}`);
    }
  };

  const handleInspect = async (docId: string) => {
    setUploadError(null);
    try {
      const detail = await api.getDocument(docId);
      setInspectDoc(detail);
    } catch (err: any) {
      setUploadError(`Failed to load details: ${err.message}`);
    }
  };

  const formatFileSize = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  const renderStatusBadge = (status: DocumentStatus) => {
    switch (status) {
      case 'Indexed':
        return (
          <span style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '4px',
            padding: '3px 8px',
            borderRadius: '12px',
            fontSize: '11.5px',
            fontWeight: 600,
            backgroundColor: 'var(--color-status-indexed-bg)',
            color: 'var(--color-status-indexed)'
          }}>
            <CheckCircle size={12} /> Indexed
          </span>
        );
      case 'Processing':
        return (
          <span style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '4px',
            padding: '3px 8px',
            borderRadius: '12px',
            fontSize: '11.5px',
            fontWeight: 600,
            backgroundColor: 'var(--color-status-processing-bg)',
            color: 'var(--color-status-processing)'
          }}>
            <RefreshCw size={12} className="animate-spin" /> Processing
          </span>
        );
      case 'Needs attention':
        return (
          <span style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '4px',
            padding: '3px 8px',
            borderRadius: '12px',
            fontSize: '11.5px',
            fontWeight: 600,
            backgroundColor: 'var(--color-status-attention-bg)',
            color: 'var(--color-status-attention)'
          }}>
            <AlertTriangle size={12} /> Needs attention
          </span>
        );
      case 'Queued':
      default:
        return (
          <span style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '4px',
            padding: '3px 8px',
            borderRadius: '12px',
            fontSize: '11.5px',
            fontWeight: 600,
            backgroundColor: 'var(--color-status-queued-bg)',
            color: 'var(--color-status-queued)'
          }}>
            <Clock size={12} /> Queued
          </span>
        );
    }
  };

  return (
    <div style={{ padding: '28px 32px', maxWidth: '1200px', margin: '0 auto' }}>
      {/* Title & Description */}
      <div style={{ marginBottom: '24px' }}>
        <h2 style={{ fontSize: '22px', fontWeight: 600, color: 'var(--color-ink-primary)' }}>
          Knowledge Library
        </h2>
        <p style={{ fontSize: '13.5px', color: 'var(--color-ink-secondary)', marginTop: '4px' }}>
          Inspect, upload, and govern the documents indexed for authorized RAG retrieval.
        </p>
      </div>

      {/* Upload Zone */}
      <div
        onDragOver={(e) => { e.preventDefault(); setIsDragging(true); }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setIsDragging(false);
          if (e.dataTransfer.files) handleFileUpload(e.dataTransfer.files);
        }}
        style={{
          border: `2px dashed ${isDragging ? 'var(--color-primary)' : 'var(--color-divider)'}`,
          backgroundColor: isDragging ? 'var(--color-primary-light)' : '#FFFFFF',
          borderRadius: 'var(--radius-lg)',
          padding: '28px',
          textAlign: 'center',
          marginBottom: '24px',
          transition: 'all var(--transition-fast)',
          cursor: 'pointer'
        }}
        onClick={() => document.getElementById('file-upload-input')?.click()}
      >
        <input
          id="file-upload-input"
          type="file"
          multiple
          accept=".pdf,.docx,.doc,.txt,.md"
          style={{ display: 'none' }}
          onChange={(e) => {
            if (e.target.files && e.target.files.length > 0) {
              handleFileUpload(e.target.files);
            }
            e.target.value = '';
          }}
        />
        <div style={{
          width: '44px',
          height: '44px',
          borderRadius: '50%',
          backgroundColor: 'var(--color-primary-light)',
          color: 'var(--color-primary)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          margin: '0 auto 12px'
        }}>
          <Upload size={20} />
        </div>
        <div style={{ fontSize: '14.5px', fontWeight: 600, color: 'var(--color-ink-primary)' }}>
          {uploading ? 'Processing & indexing documents...' : 'Drop files here, or click to browse'}
        </div>
        <div style={{ fontSize: '12px', color: 'var(--color-ink-muted)', marginTop: '4px' }}>
          Supports PDF, Word (.docx), Markdown (.md), and Text (.txt) up to 50 MB
        </div>
        <div
          onClick={(e) => e.stopPropagation()}
          style={{
            marginTop: '14px',
            display: 'inline-flex',
            alignItems: 'center',
            gap: '8px',
            fontSize: '12px',
            color: 'var(--color-ink-secondary)',
            backgroundColor: 'var(--color-canvas)',
            padding: '5px 10px',
            borderRadius: 'var(--radius-md)',
            border: '1px solid var(--color-divider-light)'
          }}
        >
          <span>Upload to collection:</span>
          <select
            value={uploadCollectionId}
            onChange={(e) => setUploadCollectionId(e.target.value)}
            style={{
              border: 'none',
              background: 'transparent',
              fontSize: '12px',
              fontWeight: 600,
              color: 'var(--color-ink-primary)',
              outline: 'none',
              cursor: 'pointer'
            }}
          >
            <option value="">Unassigned (Workspace-wide)</option>
            {collections.map(c => (
              <option key={c.id} value={c.id}>{c.name}</option>
            ))}
          </select>
        </div>
      </div>

      {/* Status Alerts */}
      {uploadError && (
        <div style={{
          padding: '12px 16px',
          backgroundColor: '#FEE2E2',
          border: '1px solid #FCA5A5',
          borderRadius: 'var(--radius-md)',
          color: '#991B1B',
          fontSize: '13px',
          marginBottom: '20px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <AlertCircle size={16} />
            <span>{uploadError}</span>
          </div>
          <button onClick={() => setUploadError(null)}><X size={14} /></button>
        </div>
      )}

      {uploadSuccess && (
        <div style={{
          padding: '12px 16px',
          backgroundColor: '#ECFDF5',
          border: '1px solid #A7F3D0',
          borderRadius: 'var(--radius-md)',
          color: '#065F46',
          fontSize: '13px',
          marginBottom: '20px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <CheckCircle size={16} />
            <span>{uploadSuccess}</span>
          </div>
          <button onClick={() => setUploadSuccess(null)}><X size={14} /></button>
        </div>
      )}

      {/* Toolbar / Filters */}
      <div style={{
        backgroundColor: '#FFFFFF',
        borderRadius: 'var(--radius-lg)',
        border: '1px solid var(--color-divider)',
        padding: '12px 16px',
        marginBottom: '16px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        gap: '16px',
        flexWrap: 'wrap'
      }}>
        {/* Search */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
          backgroundColor: 'var(--color-canvas)',
          padding: '6px 12px',
          borderRadius: 'var(--radius-md)',
          border: '1px solid var(--color-divider-light)',
          flex: 1,
          minWidth: '220px'
        }}>
          <Search size={15} color="var(--color-ink-muted)" />
          <input
            type="text"
            placeholder="Search by filename..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            style={{
              border: 'none',
              background: 'transparent',
              outline: 'none',
              fontSize: '13px',
              width: '100%',
              color: 'var(--color-ink-primary)'
            }}
          />
        </div>

        {/* Status filter */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            style={{
              padding: '6px 10px',
              borderRadius: 'var(--radius-md)',
              border: '1px solid var(--color-divider)',
              fontSize: '12.5px',
              backgroundColor: '#FFFFFF',
              color: 'var(--color-ink-primary)'
            }}
          >
            <option value="">All Statuses</option>
            <option value="Indexed">Indexed</option>
            <option value="Processing">Processing</option>
            <option value="Needs attention">Needs attention</option>
            <option value="Queued">Queued</option>
          </select>

          <select
            value={selectedCollectionFilter}
            onChange={(e) => setSelectedCollectionFilter(e.target.value)}
            style={{
              padding: '6px 10px',
              borderRadius: 'var(--radius-md)',
              border: '1px solid var(--color-divider)',
              fontSize: '12.5px',
              backgroundColor: '#FFFFFF',
              color: 'var(--color-ink-primary)'
            }}
          >
            <option value="">All Collections</option>
            {collections.map(c => (
              <option key={c.id} value={c.id}>{c.name}</option>
            ))}
          </select>

          <button
            onClick={() => fetchDocs()}
            style={{
              padding: '6px 10px',
              borderRadius: 'var(--radius-md)',
              border: '1px solid var(--color-divider)',
              backgroundColor: '#FFFFFF',
              color: 'var(--color-ink-secondary)',
              display: 'flex',
              alignItems: 'center',
              gap: '4px',
              fontSize: '12.5px'
            }}
          >
            <RefreshCw size={13} /> Refresh
          </button>
        </div>
      </div>

      {/* Documents Table */}
      <div style={{
        backgroundColor: '#FFFFFF',
        borderRadius: 'var(--radius-lg)',
        border: '1px solid var(--color-divider)',
        overflow: 'hidden',
        boxShadow: 'var(--shadow-card)'
      }}>
        <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
          <thead>
            <tr style={{
              backgroundColor: 'var(--color-canvas)',
              borderBottom: '1px solid var(--color-divider)',
              fontSize: '12px',
              fontWeight: 600,
              color: 'var(--color-ink-secondary)',
              textTransform: 'uppercase',
              letterSpacing: '0.04em'
            }}>
              <th style={{ padding: '12px 18px' }}>Document Name</th>
              <th style={{ padding: '12px 16px' }}>Collection</th>
              <th style={{ padding: '12px 16px' }}>Size</th>
              <th style={{ padding: '12px 16px' }}>Chunks</th>
              <th style={{ padding: '12px 16px' }}>Status</th>
              <th style={{ padding: '12px 18px', textAlign: 'right' }}>Actions</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr>
                <td colSpan={6} style={{ padding: '48px', textAlign: 'center', color: 'var(--color-ink-muted)', fontSize: '14px' }}>
                  <RefreshCw size={16} className="animate-spin" style={{ verticalAlign: 'middle', marginRight: '8px' }} />
                  Loading documents...
                </td>
              </tr>
            ) : documents.length === 0 ? (
              <tr>
                <td colSpan={6} style={{ padding: '48px', textAlign: 'center', color: 'var(--color-ink-muted)', fontSize: '14px' }}>
                  No documents found matching the selected filters.
                </td>
              </tr>
            ) : (
              documents.map((doc) => (
                <tr
                  key={doc.id}
                  style={{
                    borderBottom: '1px solid var(--color-divider-light)',
                    fontSize: '13.5px',
                    color: 'var(--color-ink-primary)',
                    transition: 'background-color var(--transition-fast)'
                  }}
                  onMouseEnter={(e) => e.currentTarget.style.backgroundColor = 'var(--color-surface-subtle)'}
                  onMouseLeave={(e) => e.currentTarget.style.backgroundColor = '#FFFFFF'}
                >
                  <td style={{ padding: '14px 18px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                      <FileText size={18} color="var(--color-primary)" />
                      <div>
                        <div style={{ fontWeight: 600 }}>{doc.original_name}</div>
                        <div style={{ fontSize: '11px', color: 'var(--color-ink-muted)' }}>
                          Parser: {doc.parser_version} • Added {new Date(doc.created_at).toLocaleDateString()}
                        </div>
                      </div>
                    </div>
                  </td>
                  <td style={{ padding: '14px 16px', color: 'var(--color-ink-secondary)', fontSize: '12.5px' }}>
                    <select
                      aria-label={`Collection for ${doc.original_name}`}
                      value={doc.collection_id || ''}
                      onChange={(e) => handleAssignCollection(doc.id, e.target.value)}
                      style={{
                        padding: '4px 8px',
                        borderRadius: 'var(--radius-sm)',
                        border: '1px solid var(--color-divider-light)',
                        fontSize: '12px',
                        backgroundColor: '#FFFFFF',
                        color: 'var(--color-ink-primary)',
                        maxWidth: '180px'
                      }}
                    >
                      <option value="">Unassigned</option>
                      {collections.map(c => (
                        <option key={c.id} value={c.id}>{c.name}</option>
                      ))}
                    </select>
                  </td>
                  <td style={{ padding: '14px 16px', color: 'var(--color-ink-secondary)', fontSize: '12.5px' }}>
                    {formatFileSize(doc.size_bytes)}
                  </td>
                  <td style={{ padding: '14px 16px', color: 'var(--color-ink-secondary)', fontSize: '12.5px' }}>
                    {doc.chunk_count}
                  </td>
                  <td style={{ padding: '14px 16px' }}>
                    {renderStatusBadge(doc.status)}
                    {doc.error_message && (
                      <div style={{ fontSize: '11px', color: '#B91C1C', marginTop: '2px', maxWidth: '180px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }} title={doc.error_message}>
                        {doc.error_message}
                      </div>
                    )}
                  </td>
                  <td style={{ padding: '14px 18px', textAlign: 'right' }}>
                    <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'flex-end', gap: '6px' }}>
                      <button
                        onClick={() => handleInspect(doc.id)}
                        title="Inspect Chunks and Content"
                        style={{
                          padding: '6px',
                          borderRadius: 'var(--radius-sm)',
                          color: 'var(--color-ink-secondary)',
                          border: '1px solid var(--color-divider-light)'
                        }}
                      >
                        <Eye size={14} />
                      </button>
                      <button
                        onClick={() => handleReindex(doc.id)}
                        title="Re-index Document"
                        style={{
                          padding: '6px',
                          borderRadius: 'var(--radius-sm)',
                          color: 'var(--color-ink-secondary)',
                          border: '1px solid var(--color-divider-light)'
                        }}
                      >
                        <RefreshCw size={14} />
                      </button>
                      <button
                        onClick={() => setDeleteDocTarget(doc)}
                        title="Delete Document"
                        style={{
                          padding: '6px',
                          borderRadius: 'var(--radius-sm)',
                          color: '#DC2626',
                          border: '1px solid #FECACA'
                        }}
                      >
                        <Trash2 size={14} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Document Chunks Inspector Modal */}
      {inspectDoc && (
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
            borderRadius: 'var(--radius-xl)',
            width: '90%',
            maxWidth: '800px',
            maxHeight: '85vh',
            display: 'flex',
            flexDirection: 'column',
            boxShadow: 'var(--shadow-dropdown)',
            overflow: 'hidden'
          }}>
            <div style={{
              padding: '18px 24px',
              borderBottom: '1px solid var(--color-divider)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between'
            }}>
              <div>
                <h3 style={{ fontSize: '16px', fontWeight: 600 }}>{inspectDoc.original_name}</h3>
                <span style={{ fontSize: '12px', color: 'var(--color-ink-secondary)' }}>
                  Total Indexed Chunks: {inspectDoc.chunks.length} • Hash: {inspectDoc.content_hash.slice(0, 16)}...
                </span>
              </div>
              <button onClick={() => setInspectDoc(null)}><X size={18} /></button>
            </div>

            <div style={{ flex: 1, overflowY: 'auto', padding: '20px 24px' }}>
              {inspectDoc.chunks.map((c, i) => (
                <div key={c.id} style={{
                  padding: '14px 16px',
                  backgroundColor: 'var(--color-canvas)',
                  border: '1px solid var(--color-divider)',
                  borderRadius: 'var(--radius-md)',
                  marginBottom: '12px'
                }}>
                  <div style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    fontSize: '11.5px',
                    fontWeight: 600,
                    color: 'var(--color-ink-muted)',
                    marginBottom: '6px'
                  }}>
                    <span>Chunk #{c.chunk_index + 1} {c.page_number && `(Page ${c.page_number})`}</span>
                    <span>{c.section_title || 'General'}</span>
                  </div>
                  <div style={{ fontSize: '13px', lineHeight: 1.5, color: 'var(--color-ink-primary)' }}>
                    {c.text}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Delete Confirmation Modal (matching Section 10 microcopy) */}
      {deleteDocTarget && (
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
            maxWidth: '440px',
            width: '90%',
            boxShadow: 'var(--shadow-dropdown)'
          }}>
            <h3 style={{ fontSize: '17px', fontWeight: 600, color: 'var(--color-ink-primary)', marginBottom: '8px' }}>
              Delete this document?
            </h3>
            <p style={{ fontSize: '13.5px', color: 'var(--color-ink-secondary)', lineHeight: 1.5, marginBottom: '20px' }}>
              The document <strong>{deleteDocTarget.original_name}</strong> and its searchable index entries ({deleteDocTarget.chunk_count} chunks) will be permanently removed from this workspace.
            </p>
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
              <button
                onClick={() => setDeleteDocTarget(null)}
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
                onClick={handleConfirmDelete}
                style={{
                  padding: '8px 14px',
                  borderRadius: 'var(--radius-md)',
                  backgroundColor: '#DC2626',
                  color: '#FFFFFF',
                  fontSize: '13px',
                  fontWeight: 600
                }}
              >
                Delete document
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
