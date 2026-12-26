import React from 'react';
import { Layers, FileText } from 'lucide-react';
import { useScope } from '../../context/ScopeContext';

interface TopbarProps {
  title: string;
  subtitle?: string;
}

export const Topbar: React.FC<TopbarProps> = ({ title, subtitle }) => {
  const { collections, selectedCollectionId, setSelectedCollectionId, totalIndexedDocs } = useScope();

  return (
    <header style={{
      height: '60px',
      backgroundColor: '#FFFFFF',
      borderBottom: '1px solid var(--color-divider)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'space-between',
      padding: '0 24px',
      flexShrink: 0
    }}>
      <div>
        <h1 style={{ fontSize: '17px', fontWeight: 600, color: 'var(--color-ink-primary)', lineHeight: 1.2 }}>
          {title}
        </h1>
        {subtitle && (
          <p style={{ fontSize: '12px', color: 'var(--color-ink-secondary)', marginTop: '2px' }}>
            {subtitle}
          </p>
        )}
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
        {/* Scope selector */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '8px',
          padding: '4px 8px 4px 10px',
          backgroundColor: 'var(--color-canvas)',
          borderRadius: 'var(--radius-md)',
          border: '1px solid var(--color-divider)'
        }}>
          <Layers size={14} color="var(--color-teal-evidence)" />
          <span style={{ fontSize: '12px', color: 'var(--color-ink-secondary)', fontWeight: 500 }}>
            Scope:
          </span>
          <select
            value={selectedCollectionId || ''}
            onChange={(e) => setSelectedCollectionId(e.target.value ? e.target.value : null)}
            style={{
              border: 'none',
              background: 'transparent',
              fontSize: '12.5px',
              fontWeight: 600,
              color: 'var(--color-ink-primary)',
              cursor: 'pointer',
              outline: 'none'
            }}
          >
            <option value="">All Documents (Full Workspace)</option>
            {collections.map(col => (
              <option key={col.id} value={col.id}>
                {col.name} ({col.document_count})
              </option>
            ))}
          </select>
        </div>

        {/* Available document count */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '6px',
          fontSize: '12px',
          color: 'var(--color-ink-muted)',
          backgroundColor: 'var(--color-canvas)',
          padding: '5px 10px',
          borderRadius: 'var(--radius-sm)',
          border: '1px solid var(--color-divider-light)'
        }}>
          <FileText size={13} />
          <span>{totalIndexedDocs} documents available</span>
        </div>
      </div>
    </header>
  );
};
