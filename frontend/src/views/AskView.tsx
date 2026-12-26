import React, { useState, useEffect, useRef } from 'react';
import {
  RefreshCw, Plus, Search, ArrowRight, Loader2, History, Trash2, X
} from 'lucide-react';
import { Message, Citation, Conversation } from '../types';
import { api } from '../api/client';
import { useScope } from '../context/ScopeContext';
import { ChatComposer } from '../components/chat/ChatComposer';
import { AssistantAnswer } from '../components/chat/AssistantAnswer';
import { SourceDrawer } from '../components/chat/SourceDrawer';

const SUGGESTED_PROMPTS = [
  "How many days of paid personal time off (PTO) do employees receive annually?",
  "What are the remote work and in-office collaboration days?",
  "What encryption standards are used for data in transit and at rest?",
  "What happens within 60 seconds when an administrator deletes a document?"
];

export const AskView: React.FC<{ onNavigateToLibrary: () => void }> = ({ onNavigateToLibrary }) => {
  const { selectedCollectionId } = useScope();
  const [messages, setMessages] = useState<Message[]>([]);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [showHistory, setShowHistory] = useState(false);
  const [loading, setLoading] = useState(false);
  const [loadingStage, setLoadingStage] = useState<'searching' | 'preparing' | null>(null);
  const [activeCitationIndex, setActiveCitationIndex] = useState<number | null>(null);
  const [activeCitationsList, setActiveCitationsList] = useState<Citation[]>([]);
  const scrollRef = useRef<HTMLDivElement>(null);

  const loadConversations = async () => {
    try {
      const list = await api.listConversations();
      setConversations(list);
    } catch (e) {
      console.warn('Could not load conversation history:', e);
    }
  };

  useEffect(() => {
    loadConversations();
  }, []);

  const scrollToBottom = () => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, loading]);

  const handleSelectConversation = async (id: string) => {
    try {
      const detail = await api.getConversation(id);
      setConversationId(detail.id);
      setMessages(detail.messages);
      setActiveCitationIndex(null);
      setShowHistory(false);
    } catch (err: any) {
      console.error('Failed to open conversation:', err);
    }
  };

  const handleDeleteConversation = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    try {
      await api.deleteConversation(id);
      if (conversationId === id) {
        setMessages([]);
        setConversationId(null);
        setActiveCitationIndex(null);
      }
      await loadConversations();
    } catch (err: any) {
      console.error('Failed to delete conversation:', err);
    }
  };

  const handleSendQuestion = async (question: string) => {
    setLoading(true);
    setLoadingStage('searching');

    // Add user message to UI immediately
    const userMsg: Message = {
      id: `temp-${Date.now()}`,
      role: 'user',
      content: question,
      status: 'success',
      citations: [],
      created_at: new Date().toISOString()
    };
    setMessages(prev => [...prev, userMsg]);

    const stageTimer = window.setTimeout(() => {
      setLoadingStage('preparing');
    }, 350);

    try {
      const resp = await api.ask(
        question,
        conversationId || undefined,
        selectedCollectionId ? [selectedCollectionId] : undefined
      );

      setConversationId(resp.conversation_id);

      const assistantMsg: Message = {
        id: resp.message_id,
        role: 'assistant',
        content: resp.answer,
        status: resp.status,
        citations: resp.citations,
        search_stats: resp.search_stats,
        latency_ms: resp.search_stats.total_latency_ms,
        suggested_actions: resp.suggested_actions,
        created_at: new Date().toISOString()
      };

      setMessages(prev => [...prev, assistantMsg]);

      if (resp.citations && resp.citations.length > 0) {
        setActiveCitationsList(resp.citations);
      }
      await loadConversations();
    } catch (err: any) {
      const errorMsg: Message = {
        id: `err-${Date.now()}`,
        role: 'assistant',
        content: `Unable to complete query: ${err.message || 'Please verify document index status.'}`,
        status: 'error',
        citations: [],
        created_at: new Date().toISOString()
      };
      setMessages(prev => [...prev, errorMsg]);
    } finally {
      window.clearTimeout(stageTimer);
      setLoading(false);
      setLoadingStage(null);
    }
  };

  const handleOpenCitation = (citationIndex: number, citations: Citation[]) => {
    setActiveCitationsList(citations);
    setActiveCitationIndex(citationIndex);
  };

  const handleClearConversation = () => {
    setMessages([]);
    setConversationId(null);
    setActiveCitationIndex(null);
  };

  return (
    <div style={{ display: 'flex', height: '100%', width: '100%', overflow: 'hidden', position: 'relative' }}>
      {/* Collapsible Conversation History Drawer */}
      {showHistory && (
        <aside style={{
          width: '260px',
          height: '100%',
          backgroundColor: '#FFFFFF',
          borderRight: '1px solid var(--color-divider)',
          display: 'flex',
          flexDirection: 'column',
          flexShrink: 0,
          zIndex: 15
        }}>
          <div style={{
            padding: '14px 16px',
            borderBottom: '1px solid var(--color-divider-light)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between'
          }}>
            <span style={{ fontSize: '13px', fontWeight: 600, color: 'var(--color-ink-primary)' }}>
              Recent Conversations
            </span>
            <button onClick={() => setShowHistory(false)} aria-label="Close history">
              <X size={16} color="var(--color-ink-muted)" />
            </button>
          </div>

          <div style={{ padding: '10px', borderBottom: '1px solid var(--color-divider-light)' }}>
            <button
              onClick={() => { handleClearConversation(); setShowHistory(false); }}
              style={{
                width: '100%',
                padding: '7px 10px',
                borderRadius: 'var(--radius-md)',
                backgroundColor: 'var(--color-primary-light)',
                color: 'var(--color-primary)',
                fontSize: '12.5px',
                fontWeight: 600,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                gap: '6px'
              }}
            >
              <Plus size={14} /> New conversation
            </button>
          </div>

          <div style={{ flex: 1, overflowY: 'auto', padding: '8px' }}>
            {conversations.length === 0 ? (
              <div style={{ padding: '20px 12px', textAlign: 'center', fontSize: '12.5px', color: 'var(--color-ink-muted)' }}>
                No saved conversations yet.
              </div>
            ) : (
              conversations.map(conv => {
                const isActive = conv.id === conversationId;
                return (
                  <div
                    key={conv.id}
                    onClick={() => handleSelectConversation(conv.id)}
                    style={{
                      padding: '9px 10px',
                      borderRadius: 'var(--radius-md)',
                      backgroundColor: isActive ? 'var(--color-primary-light)' : 'transparent',
                      cursor: 'pointer',
                      marginBottom: '4px',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      gap: '8px'
                    }}
                  >
                    <div style={{ overflow: 'hidden', flex: 1 }}>
                      <div style={{
                        fontSize: '12.5px',
                        fontWeight: isActive ? 600 : 500,
                        color: isActive ? 'var(--color-primary)' : 'var(--color-ink-primary)',
                        overflow: 'hidden',
                        textOverflow: 'ellipsis',
                        whiteSpace: 'nowrap'
                      }}>
                        {conv.title}
                      </div>
                      <div style={{ fontSize: '10.5px', color: 'var(--color-ink-muted)' }}>
                        {conv.message_count} messages
                      </div>
                    </div>
                    <button
                      onClick={(e) => handleDeleteConversation(e, conv.id)}
                      title="Delete conversation"
                      style={{ color: 'var(--color-ink-muted)', padding: '3px' }}
                    >
                      <Trash2 size={13} />
                    </button>
                  </div>
                );
              })
            )}
          </div>
        </aside>
      )}

      {/* Central Conversation Zone (600 - 760px centered) */}
      <div style={{
        flex: 1,
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        overflow: 'hidden'
      }}>
        {/* Subtle conversation controls bar */}
        <div style={{
          padding: '10px 20px 0',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          maxWidth: '780px',
          margin: '0 auto',
          width: '100%'
        }}>
          <button
            onClick={() => setShowHistory(h => !h)}
            style={{
              fontSize: '12px',
              color: 'var(--color-ink-secondary)',
              display: 'inline-flex',
              alignItems: 'center',
              gap: '6px',
              padding: '5px 10px',
              borderRadius: 'var(--radius-sm)',
              border: '1px solid var(--color-divider)',
              backgroundColor: '#FFFFFF'
            }}
          >
            <History size={13} />
            <span>History ({conversations.length})</span>
          </button>

          {messages.length > 0 && (
            <button
              onClick={handleClearConversation}
              style={{
                fontSize: '12px',
                color: 'var(--color-ink-muted)',
                display: 'inline-flex',
                alignItems: 'center',
                gap: '4px',
                padding: '5px 8px',
                borderRadius: 'var(--radius-sm)'
              }}
            >
              <RefreshCw size={12} /> New conversation
            </button>
          )}
        </div>

        {/* Messages Scroll Area */}
        <div ref={scrollRef} style={{
          flex: 1,
          overflowY: 'auto',
          padding: '16px 20px 0'
        }}>
          <div style={{ maxWidth: '740px', margin: '0 auto', width: '100%' }}>
            {messages.length === 0 ? (
              /* Empty State matching PRD Section 5 */
              <div style={{
                textAlign: 'center',
                padding: '44px 20px 40px',
                display: 'flex',
                flexDirection: 'column',
                alignItems: 'center'
              }}>
                <div style={{
                  width: '56px',
                  height: '56px',
                  borderRadius: '16px',
                  backgroundColor: '#FFFFFF',
                  border: '1px solid var(--color-divider)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  marginBottom: '20px',
                  boxShadow: 'var(--shadow-subtle)'
                }}>
                  <Search size={26} color="var(--color-primary)" />
                </div>

                <h2 style={{
                  fontSize: '22px',
                  fontWeight: 600,
                  color: 'var(--color-ink-primary)',
                  marginBottom: '8px'
                }}>
                  What do you need to find?
                </h2>
                <p style={{
                  fontSize: '14px',
                  color: 'var(--color-ink-secondary)',
                  maxWidth: '440px',
                  lineHeight: 1.5,
                  marginBottom: '32px'
                }}>
                  Ask a question across the authorized documents in your workspace. Every answer is grounded in retrieved evidence with inspectable citations.
                </p>

                {/* Suggested prompts */}
                <div style={{ width: '100%', maxWidth: '620px' }}>
                  <div style={{
                    fontSize: '12px',
                    fontWeight: 600,
                    textTransform: 'uppercase',
                    letterSpacing: '0.05em',
                    color: 'var(--color-ink-muted)',
                    marginBottom: '12px',
                    textAlign: 'left'
                  }}>
                    Suggested questions
                  </div>

                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '10px' }}>
                    {SUGGESTED_PROMPTS.map((prompt, i) => (
                      <button
                        key={i}
                        onClick={() => handleSendQuestion(prompt)}
                        style={{
                          padding: '14px 16px',
                          backgroundColor: '#FFFFFF',
                          borderRadius: 'var(--radius-md)',
                          border: '1px solid var(--color-divider)',
                          textAlign: 'left',
                          fontSize: '13px',
                          color: 'var(--color-ink-primary)',
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'space-between',
                          gap: '12px',
                          boxShadow: 'var(--shadow-subtle)',
                          transition: 'all var(--transition-fast)'
                        }}
                        onMouseEnter={(e) => {
                          e.currentTarget.style.borderColor = 'var(--color-primary)';
                          e.currentTarget.style.backgroundColor = '#FAFBFD';
                        }}
                        onMouseLeave={(e) => {
                          e.currentTarget.style.borderColor = 'var(--color-divider)';
                          e.currentTarget.style.backgroundColor = '#FFFFFF';
                        }}
                      >
                        <span>{prompt}</span>
                        <ArrowRight size={14} color="var(--color-primary)" style={{ flexShrink: 0 }} />
                      </button>
                    ))}
                  </div>
                </div>

                <div style={{ marginTop: '28px' }}>
                  <button
                    onClick={onNavigateToLibrary}
                    style={{
                      fontSize: '13px',
                      color: 'var(--color-primary)',
                      fontWeight: 600,
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: '6px'
                    }}
                  >
                    <Plus size={14} /> Add more documents to knowledge library
                  </button>
                </div>
              </div>
            ) : (
              /* Message History */
              <div>
                {messages.map((m) => {
                  if (m.role === 'user') {
                    return (
                      <div key={m.id} style={{
                        display: 'flex',
                        justifyContent: 'flex-end',
                        marginBottom: '20px'
                      }}>
                        <div style={{
                          maxWidth: '80%',
                          backgroundColor: 'var(--color-primary)',
                          color: '#FFFFFF',
                          padding: '12px 18px',
                          borderRadius: '16px 16px 2px 16px',
                          fontSize: '14.5px',
                          lineHeight: 1.5,
                          boxShadow: '0 2px 4px rgba(67, 87, 197, 0.2)'
                        }}>
                          {m.content}
                        </div>
                      </div>
                    );
                  } else {
                    return (
                      <AssistantAnswer
                        key={m.id}
                        message={m}
                        onOpenCitation={(idx) => handleOpenCitation(idx, m.citations)}
                      />
                    );
                  }
                })}

                {/* Loading indicator */}
                {loading && (
                  <div style={{
                    backgroundColor: '#FFFFFF',
                    borderRadius: 'var(--radius-lg)',
                    border: '1px solid var(--color-divider)',
                    padding: '16px 20px',
                    marginBottom: '20px',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '12px'
                  }}>
                    <Loader2 size={18} className="animate-spin" color="var(--color-primary)" />
                    <span style={{ fontSize: '13.5px', color: 'var(--color-ink-secondary)' }}>
                      {loadingStage === 'searching'
                        ? 'Searching your authorized documents...'
                        : 'Preparing grounded answer with source citations...'}
                    </span>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Composer Bar */}
        <ChatComposer onSend={handleSendQuestion} loading={loading} />
      </div>

      {/* Signature Right Source Drawer / Panel (360px) */}
      {activeCitationIndex !== null && (
        <SourceDrawer
          citations={activeCitationsList}
          activeCitationIndex={activeCitationIndex}
          onSelectCitation={(idx) => setActiveCitationIndex(idx)}
          onClose={() => setActiveCitationIndex(null)}
        />
      )}
    </div>
  );
};
