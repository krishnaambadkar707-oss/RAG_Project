import React, { useState, useRef, useEffect } from 'react';
import { Send, CornerDownLeft, Layers, Loader2 } from 'lucide-react';
import { useScope } from '../../context/ScopeContext';

interface ChatComposerProps {
  onSend: (question: string) => void;
  loading: boolean;
}

export const ChatComposer: React.FC<ChatComposerProps> = ({ onSend, loading }) => {
  const [input, setInput] = useState('');
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const { selectedCollection } = useScope();

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 180)}px`;
    }
  }, [input]);

  const handleSubmit = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    if (!input.trim() || loading) return;
    onSend(input.trim());
    setInput('');
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  return (
    <div style={{
      maxWidth: '740px',
      margin: '0 auto',
      width: '100%',
      padding: '0 20px 24px'
    }}>
      <div style={{
        backgroundColor: '#FFFFFF',
        borderRadius: 'var(--radius-lg)',
        border: '1px solid var(--color-divider)',
        boxShadow: 'var(--shadow-card)',
        padding: '12px 16px 10px',
        transition: 'border-color var(--transition-fast)'
      }}>
        {/* Scope context indicator */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: '6px',
          fontSize: '11px',
          color: 'var(--color-ink-muted)',
          marginBottom: '8px'
        }}>
          <Layers size={12} color="var(--color-teal-evidence)" />
          <span>Searching in: </span>
          <strong style={{ color: 'var(--color-ink-secondary)' }}>
            {selectedCollection ? selectedCollection.name : 'All Workspace Documents'}
          </strong>
        </div>

        {/* Input Textarea */}
        <textarea
          ref={textareaRef}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask a question about your documents... (e.g. 'What is the release strategy?')"
          rows={1}
          disabled={loading}
          style={{
            width: '100%',
            border: 'none',
            outline: 'none',
            fontSize: '14px',
            lineHeight: 1.5,
            color: 'var(--color-ink-primary)',
            backgroundColor: 'transparent',
            resize: 'none',
            maxHeight: '180px',
            overflowY: 'auto'
          }}
        />

        {/* Action row & keyboard hint */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          marginTop: '8px',
          paddingTop: '6px',
          borderTop: '1px solid var(--color-divider-light)'
        }}>
          <div style={{
            fontSize: '11px',
            color: 'var(--color-ink-muted)',
            display: 'flex',
            alignItems: 'center',
            gap: '4px'
          }}>
            <CornerDownLeft size={11} /> Enter sends • Shift+Enter creates new line
          </div>

          <button
            onClick={() => handleSubmit()}
            disabled={!input.trim() || loading}
            aria-label="Send question"
            style={{
              backgroundColor: !input.trim() || loading ? '#E2E5EA' : 'var(--color-primary)',
              color: !input.trim() || loading ? '#9CA3AF' : '#FFFFFF',
              borderRadius: 'var(--radius-md)',
              padding: '6px 14px',
              display: 'flex',
              alignItems: 'center',
              gap: '6px',
              fontSize: '13px',
              fontWeight: 600,
              cursor: !input.trim() || loading ? 'not-allowed' : 'pointer',
              transition: 'background-color var(--transition-fast)'
            }}
          >
            {loading ? (
              <>
                <Loader2 size={14} className="animate-spin" />
                <span>Searching...</span>
              </>
            ) : (
              <>
                <span>Ask</span>
                <Send size={13} />
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
};
