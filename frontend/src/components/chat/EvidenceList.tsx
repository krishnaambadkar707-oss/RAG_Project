import React from 'react';
import { Citation } from '../../types';
import { BookOpen } from 'lucide-react';

interface EvidenceListProps {
  citations: Citation[];
  onOpenCitation: (index: number) => void;
}

export const EvidenceList: React.FC<EvidenceListProps> = ({ citations, onOpenCitation }) => {
  if (!citations || citations.length === 0) return null;

  return (
    <div style={{ marginTop: '16px', paddingTop: '14px', borderTop: '1px solid var(--color-divider-light)' }}>
      <div style={{
        display: 'flex',
        alignItems: 'center',
        gap: '6px',
        fontSize: '11px',
        fontWeight: 600,
        textTransform: 'uppercase',
        letterSpacing: '0.05em',
        color: 'var(--color-ink-muted)',
        marginBottom: '8px'
      }}>
        <BookOpen size={13} color="var(--color-teal-evidence)" />
        Sources used ({citations.length})
      </div>

      <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
        {citations.map((cit, idx) => (
          <button
            key={cit.chunk_id || idx}
            onClick={() => onOpenCitation(idx)}
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '6px',
              padding: '4px 10px',
              borderRadius: 'var(--radius-sm)',
              backgroundColor: 'var(--color-teal-light)',
              color: 'var(--color-teal-evidence)',
              border: '1px solid #B6E0DE',
              fontSize: '12px',
              fontWeight: 500,
              cursor: 'pointer',
              transition: 'all var(--transition-fast)'
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.backgroundColor = '#D4ECE9';
              e.currentTarget.style.borderColor = 'var(--color-teal-evidence)';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.backgroundColor = 'var(--color-teal-light)';
              e.currentTarget.style.borderColor = '#B6E0DE';
            }}
          >
            <span style={{
              fontWeight: 700,
              fontSize: '11px',
              width: '16px',
              height: '16px',
              borderRadius: '50%',
              backgroundColor: 'var(--color-teal-evidence)',
              color: '#FFFFFF',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center'
            }}>
              {cit.citation_num}
            </span>
            <span style={{ maxWidth: '180px', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
              {cit.filename}
            </span>
            {cit.page_number && (
              <span style={{ fontSize: '11px', opacity: 0.8 }}>p.{cit.page_number}</span>
            )}
          </button>
        ))}
      </div>
    </div>
  );
};
