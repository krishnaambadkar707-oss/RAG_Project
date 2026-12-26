import React from 'react';
import { X, ChevronLeft, ChevronRight, FileText, Bookmark } from 'lucide-react';
import { Citation } from '../../types';

interface SourceDrawerProps {
  citations: Citation[];
  activeCitationIndex: number;
  onSelectCitation: (index: number) => void;
  onClose: () => void;
}

export const SourceDrawer: React.FC<SourceDrawerProps> = ({
  citations,
  activeCitationIndex,
  onSelectCitation,
  onClose
}) => {
  if (!citations || citations.length === 0) return null;

  const currentCitation = citations[activeCitationIndex] || citations[0];
  const total = citations.length;

  return (
    <aside style={{
      width: '360px',
      height: '100%',
      backgroundColor: '#FFFFFF',
      borderLeft: '1px solid var(--color-divider)',
      display: 'flex',
      flexDirection: 'column',
      flexShrink: 0,
      boxShadow: 'var(--shadow-drawer)',
      zIndex: 20
    }}>
      {/* Header */}
      <div style={{
        padding: '16px 20px',
        borderBottom: '1px solid var(--color-divider-light)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <div style={{
            width: '24px',
            height: '24px',
            borderRadius: '50%',
            backgroundColor: 'var(--color-teal-light)',
            color: 'var(--color-teal-evidence)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            fontSize: '12px',
            fontWeight: 700
          }}>
            {currentCitation.citation_num}
          </div>
          <span style={{ fontSize: '14px', fontWeight: 600, color: 'var(--color-ink-primary)' }}>
            Source Inspection
          </span>
        </div>

        <button
          onClick={onClose}
          aria-label="Close source drawer"
          style={{
            color: 'var(--color-ink-muted)',
            padding: '4px',
            borderRadius: 'var(--radius-sm)',
            display: 'flex',
            alignItems: 'center'
          }}
          onMouseEnter={(e) => e.currentTarget.style.color = 'var(--color-ink-primary)'}
          onMouseLeave={(e) => e.currentTarget.style.color = 'var(--color-ink-muted)'}
        >
          <X size={18} />
        </button>
      </div>

      {/* Citation Metadata Banner */}
      <div style={{
        padding: '14px 20px',
        backgroundColor: 'var(--color-canvas)',
        borderBottom: '1px solid var(--color-divider)'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '6px' }}>
          <FileText size={15} color="var(--color-primary)" />
          <span style={{
            fontSize: '13.5px',
            fontWeight: 600,
            color: 'var(--color-ink-primary)',
            overflow: 'hidden',
            textOverflow: 'ellipsis',
            whiteSpace: 'nowrap'
          }}>
            {currentCitation.filename}
          </span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '12px', fontSize: '12px', color: 'var(--color-ink-secondary)' }}>
          {currentCitation.page_number && (
            <span>Page {currentCitation.page_number}</span>
          )}
          {currentCitation.section_title && (
            <span>Section: {currentCitation.section_title}</span>
          )}
          {currentCitation.score !== undefined && currentCitation.score !== null && (
            <span style={{ color: 'var(--color-teal-evidence)', fontWeight: 500 }}>
              Relevance: {Math.round(currentCitation.score * 100)}%
            </span>
          )}
        </div>
      </div>

      {/* Main Excerpt Body */}
      <div style={{
        flex: 1,
        padding: '20px',
        overflowY: 'auto'
      }}>
        <div style={{
          fontSize: '11px',
          textTransform: 'uppercase',
          letterSpacing: '0.05em',
          fontWeight: 600,
          color: 'var(--color-ink-muted)',
          marginBottom: '10px',
          display: 'flex',
          alignItems: 'center',
          gap: '6px'
        }}>
          <Bookmark size={13} />
          Exact Retrieved Passage
        </div>

        <div style={{
          padding: '16px',
          backgroundColor: '#FAF9F5',
          border: '1px solid #E6E2D8',
          borderLeft: '4px solid var(--color-teal-evidence)',
          borderRadius: 'var(--radius-md)',
          fontSize: '13.5px',
          lineHeight: 1.6,
          color: 'var(--color-ink-primary)',
          whiteSpace: 'pre-wrap',
          wordBreak: 'break-word',
          fontFamily: 'inherit'
        }}>
          {currentCitation.excerpt}
        </div>

        <div style={{
          marginTop: '20px',
          padding: '12px 14px',
          borderRadius: 'var(--radius-md)',
          backgroundColor: 'var(--color-primary-light)',
          color: 'var(--color-primary)',
          fontSize: '12px',
          lineHeight: 1.45
        }}>
          <strong>Grounded Verification:</strong> This passage was directly retrieved from the indexed source file in your authorized workspace.
        </div>
      </div>

      {/* Footer Navigation between citations */}
      {total > 1 && (
        <div style={{
          padding: '12px 20px',
          borderTop: '1px solid var(--color-divider)',
          backgroundColor: '#FFFFFF',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between'
        }}>
          <button
            disabled={activeCitationIndex === 0}
            onClick={() => onSelectCitation(activeCitationIndex - 1)}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '4px',
              fontSize: '12.5px',
              fontWeight: 500,
              color: activeCitationIndex === 0 ? 'var(--color-ink-muted)' : 'var(--color-ink-primary)',
              cursor: activeCitationIndex === 0 ? 'not-allowed' : 'pointer'
            }}
          >
            <ChevronLeft size={16} /> Previous
          </button>

          <span style={{ fontSize: '12px', color: 'var(--color-ink-secondary)', fontWeight: 500 }}>
            {activeCitationIndex + 1} of {total}
          </span>

          <button
            disabled={activeCitationIndex === total - 1}
            onClick={() => onSelectCitation(activeCitationIndex + 1)}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '4px',
              fontSize: '12.5px',
              fontWeight: 500,
              color: activeCitationIndex === total - 1 ? 'var(--color-ink-muted)' : 'var(--color-ink-primary)',
              cursor: activeCitationIndex === total - 1 ? 'not-allowed' : 'pointer'
            }}
          >
            Next <ChevronRight size={16} />
          </button>
        </div>
      )}
    </aside>
  );
};
