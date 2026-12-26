import React, { useState } from 'react';
import { Copy, Check, ThumbsUp, ThumbsDown, AlertCircle, Sparkles } from 'lucide-react';
import { Message, Citation } from '../../types';
import { EvidenceList } from './EvidenceList';
import { api } from '../../api/client';

interface AssistantAnswerProps {
  message: Message;
  onOpenCitation: (index: number) => void;
}

export const AssistantAnswer: React.FC<AssistantAnswerProps> = ({ message, onOpenCitation }) => {
  const [copied, setCopied] = useState(false);
  const [feedbackGiven, setFeedbackGiven] = useState<'helpful' | 'not_helpful' | null>(null);

  const handleCopy = () => {
    navigator.clipboard.writeText(message.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleFeedback = async (rating: 'helpful' | 'not_helpful') => {
    try {
      await api.submitFeedback(message.id, rating);
      setFeedbackGiven(rating);
    } catch (e) {
      console.warn('Feedback submission error:', e);
    }
  };

  const isAbstention = message.status === 'insufficient_evidence';

  // Parse text to make [1], [2] clickable badges
  const renderFormattedText = (text: string) => {
    const parts = text.split(/(\[\d+\])/g);
    return parts.map((part, i) => {
      const match = part.match(/\[(\d+)\]/);
      if (match) {
        const citNum = parseInt(match[1], 10);
        // Find index in message.citations
        const citIndex = message.citations.findIndex(c => c.citation_num === citNum);
        return (
          <button
            key={i}
            onClick={() => {
              if (citIndex >= 0) {
                onOpenCitation(citIndex);
              }
            }}
            title={`View Source [${citNum}]`}
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              justifyContent: 'center',
              verticalAlign: 'baseline',
              fontSize: '11px',
              fontWeight: 700,
              padding: '1px 5px',
              margin: '0 2px',
              borderRadius: '4px',
              backgroundColor: 'var(--color-teal-light)',
              color: 'var(--color-teal-evidence)',
              border: '1px solid #B6E0DE',
              cursor: 'pointer',
              lineHeight: 1.2
            }}
            onMouseEnter={(e) => {
              e.currentTarget.style.backgroundColor = 'var(--color-teal-evidence)';
              e.currentTarget.style.color = '#FFFFFF';
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.backgroundColor = 'var(--color-teal-light)';
              e.currentTarget.style.color = 'var(--color-teal-evidence)';
            }}
          >
            [{citNum}]
          </button>
        );
      }
      return <span key={i}>{part}</span>;
    });
  };

  return (
    <div style={{
      backgroundColor: '#FFFFFF',
      borderRadius: 'var(--radius-lg)',
      border: '1px solid var(--color-divider)',
      padding: '20px 24px',
      marginBottom: '20px',
      boxShadow: 'var(--shadow-card)',
      transition: 'box-shadow var(--transition-fast)'
    }}>
      {/* Header with Assistant Tag & Timings */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        marginBottom: '12px',
        paddingBottom: '10px',
        borderBottom: '1px solid var(--color-divider-light)'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <div style={{
            width: '24px',
            height: '24px',
            borderRadius: '6px',
            backgroundColor: 'var(--color-primary-light)',
            color: 'var(--color-primary)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center'
          }}>
            <Sparkles size={14} />
          </div>
          <span style={{ fontSize: '13px', fontWeight: 600, color: 'var(--color-ink-primary)' }}>
            Atlas Knowledge
          </span>
          {isAbstention && (
            <span style={{
              fontSize: '11px',
              padding: '2px 8px',
              borderRadius: '10px',
              backgroundColor: '#FEF3C7',
              color: '#92400E',
              fontWeight: 500,
              display: 'flex',
              alignItems: 'center',
              gap: '4px'
            }}>
              <AlertCircle size={12} /> Insufficient Evidence
            </span>
          )}
        </div>

        {/* Honest System Status from search stats */}
        {message.search_stats && (
          <div style={{ fontSize: '11.5px', color: 'var(--color-ink-muted)' }}>
            Searched {message.search_stats.chunks_searched} chunks across {message.search_stats.documents_matched} documents
            {message.latency_ms !== undefined && message.latency_ms !== null && ` • ${message.latency_ms}ms`}
          </div>
        )}
      </div>

      {/* Answer Body */}
      <div style={{
        fontSize: '14.5px',
        lineHeight: 1.65,
        color: 'var(--color-ink-primary)',
        whiteSpace: 'pre-line'
      }}>
        {renderFormattedText(message.content)}
      </div>

      {/* Actionable suggestions on abstention */}
      {isAbstention && message.suggested_actions && message.suggested_actions.length > 0 && (
        <div style={{
          marginTop: '12px',
          display: 'flex',
          flexWrap: 'wrap',
          gap: '8px',
          alignItems: 'center'
        }}>
          <span style={{ fontSize: '11.5px', color: 'var(--color-ink-muted)', fontWeight: 500 }}>Next steps:</span>
          {message.suggested_actions.map((action, idx) => (
            <span
              key={idx}
              style={{
                fontSize: '12px',
                padding: '3px 10px',
                borderRadius: '999px',
                backgroundColor: 'var(--color-canvas)',
                border: '1px solid var(--color-divider)',
                color: 'var(--color-ink-secondary)'
              }}
            >
              {action}
            </span>
          ))}
        </div>
      )}

      {/* Evidence Sources List */}
      <EvidenceList citations={message.citations} onOpenCitation={onOpenCitation} />

      {/* Footer Actions: Copy, Helpful, Not Helpful */}
      <div style={{
        marginTop: '16px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        paddingTop: '12px',
        borderTop: '1px solid var(--color-divider-light)'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <button
            onClick={handleCopy}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '4px',
              fontSize: '12px',
              color: 'var(--color-ink-secondary)',
              padding: '4px 8px',
              borderRadius: 'var(--radius-sm)',
              border: '1px solid var(--color-divider-light)'
            }}
          >
            {copied ? <Check size={13} color="#059669" /> : <Copy size={13} />}
            <span>{copied ? 'Copied' : 'Copy'}</span>
          </button>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span style={{ fontSize: '11.5px', color: 'var(--color-ink-muted)' }}>Was this helpful?</span>
          <button
            onClick={() => handleFeedback('helpful')}
            style={{
              padding: '4px 8px',
              borderRadius: 'var(--radius-sm)',
              border: '1px solid var(--color-divider-light)',
              color: feedbackGiven === 'helpful' ? '#059669' : 'var(--color-ink-secondary)',
              backgroundColor: feedbackGiven === 'helpful' ? '#ECFDF5' : 'transparent',
              display: 'flex',
              alignItems: 'center',
              gap: '4px',
              fontSize: '12px'
            }}
          >
            <ThumbsUp size={13} />
            <span>Helpful</span>
          </button>
          <button
            onClick={() => handleFeedback('not_helpful')}
            style={{
              padding: '4px 8px',
              borderRadius: 'var(--radius-sm)',
              border: '1px solid var(--color-divider-light)',
              color: feedbackGiven === 'not_helpful' ? '#DC2626' : 'var(--color-ink-secondary)',
              backgroundColor: feedbackGiven === 'not_helpful' ? '#FEF2F2' : 'transparent',
              display: 'flex',
              alignItems: 'center',
              gap: '4px',
              fontSize: '12px'
            }}
          >
            <ThumbsDown size={13} />
            <span>Not helpful</span>
          </button>
        </div>
      </div>
    </div>
  );
};
