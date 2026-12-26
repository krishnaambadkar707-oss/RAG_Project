import React, { useState, useEffect } from 'react';
import { Play, CheckCircle, RefreshCw, Trash2, AlertTriangle } from 'lucide-react';
import { EvaluationRun } from '../types';
import { api } from '../api/client';

export const EvaluationView: React.FC = () => {
  const [runs, setRuns] = useState<EvaluationRun[]>([]);
  const [selectedRun, setSelectedRun] = useState<EvaluationRun | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchRuns = async (preferredId?: string) => {
    try {
      const data = await api.listEvaluationRuns();
      setRuns(data);
      if (preferredId) {
        const match = data.find(r => r.id === preferredId);
        if (match) {
          setSelectedRun(match);
          return;
        }
      }
      if (data.length > 0 && (!selectedRun || !data.some(r => r.id === selectedRun.id))) {
        setSelectedRun(data[0]);
      } else if (data.length === 0) {
        setSelectedRun(null);
      }
    } catch (e: any) {
      setError(e.message || 'Failed to list evaluation runs');
    }
  };

  useEffect(() => {
    fetchRuns();
  }, []);

  const handleTriggerRun = async () => {
    setRunning(true);
    setError(null);
    try {
      const newRun = await api.triggerEvaluation(`Benchmark Run ${new Date().toLocaleTimeString()}`);
      await fetchRuns(newRun.id);
    } catch (err: any) {
      setError(`Benchmark execution failed: ${err.message}`);
    } finally {
      setRunning(false);
    }
  };

  const handleDeleteRun = async (id: string) => {
    setError(null);
    try {
      await api.deleteEvaluationRun(id);
      await fetchRuns();
    } catch (err: any) {
      setError(`Failed to delete run: ${err.message}`);
    }
  };

  return (
    <div style={{ padding: '28px 32px', maxWidth: '1200px', margin: '0 auto' }}>
      {/* Header */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        marginBottom: '20px',
        gap: '16px',
        flexWrap: 'wrap'
      }}>
        <div>
          <h2 style={{ fontSize: '22px', fontWeight: 600, color: 'var(--color-ink-primary)' }}>
            Evaluation & Quality Benchmarks
          </h2>
          <p style={{ fontSize: '13.5px', color: 'var(--color-ink-secondary)', marginTop: '4px' }}>
            Measure offline retrieval accuracy, citation integrity, groundedness, and pipeline latency.
          </p>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          {runs.length > 0 && (
            <>
              <select
                value={selectedRun?.id || ''}
                onChange={(e) => {
                  const found = runs.find(r => r.id === e.target.value) || null;
                  setSelectedRun(found);
                }}
                style={{
                  padding: '8px 10px',
                  borderRadius: 'var(--radius-md)',
                  border: '1px solid var(--color-divider)',
                  backgroundColor: '#FFFFFF',
                  fontSize: '12.5px',
                  color: 'var(--color-ink-primary)'
                }}
              >
                {runs.map(r => (
                  <option key={r.id} value={r.id}>
                    {r.name} ({Math.round(r.hit_rate_at_k * 100)}%)
                  </option>
                ))}
              </select>
              {selectedRun && (
                <button
                  onClick={() => handleDeleteRun(selectedRun.id)}
                  title="Delete selected benchmark run"
                  style={{
                    padding: '8px',
                    borderRadius: 'var(--radius-md)',
                    border: '1px solid var(--color-divider)',
                    backgroundColor: '#FFFFFF',
                    color: '#DC2626'
                  }}
                >
                  <Trash2 size={15} />
                </button>
              )}
            </>
          )}

          <button
            onClick={handleTriggerRun}
            disabled={running}
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: '8px',
              padding: '9px 18px',
              backgroundColor: running ? '#9CA3AF' : 'var(--color-primary)',
              color: '#FFFFFF',
              borderRadius: 'var(--radius-md)',
              fontWeight: 600,
              fontSize: '13.5px',
              cursor: running ? 'not-allowed' : 'pointer'
            }}
          >
            {running ? <RefreshCw size={15} className="animate-spin" /> : <Play size={15} />}
            <span>{running ? 'Running Benchmark...' : 'Run Benchmark Evaluation'}</span>
          </button>
        </div>
      </div>

      {error && (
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
          gap: '8px'
        }}>
          <AlertTriangle size={16} />
          <span>{error}</span>
        </div>
      )}

      {/* Metric Cards Row */}
      {selectedRun ? (
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
          gap: '16px',
          marginBottom: '28px'
        }}>
          {/* Hit Rate */}
          <div style={{
            backgroundColor: '#FFFFFF',
            borderRadius: 'var(--radius-lg)',
            border: '1px solid var(--color-divider)',
            padding: '18px 20px',
            boxShadow: 'var(--shadow-card)'
          }}>
            <div style={{ fontSize: '12px', fontWeight: 600, color: 'var(--color-ink-muted)', textTransform: 'uppercase', marginBottom: '4px' }}>
              Retrieval HitRate@k
            </div>
            <div style={{ fontSize: '26px', fontWeight: 700, color: 'var(--color-primary)' }}>
              {Math.round(selectedRun.hit_rate_at_k * 100)}%
            </div>
            <div style={{ fontSize: '11px', color: 'var(--color-teal-evidence)', marginTop: '4px' }}>
              Automated • Top-4 chunks
            </div>
          </div>

          {/* Citation Validity */}
          <div style={{
            backgroundColor: '#FFFFFF',
            borderRadius: 'var(--radius-lg)',
            border: '1px solid var(--color-divider)',
            padding: '18px 20px',
            boxShadow: 'var(--shadow-card)'
          }}>
            <div style={{ fontSize: '12px', fontWeight: 600, color: 'var(--color-ink-muted)', textTransform: 'uppercase', marginBottom: '4px' }}>
              Citation Validity
            </div>
            <div style={{ fontSize: '26px', fontWeight: 700, color: 'var(--color-teal-evidence)' }}>
              {Math.round(selectedRun.citation_validity * 100)}%
            </div>
            <div style={{ fontSize: '11px', color: 'var(--color-ink-secondary)', marginTop: '4px' }}>
              {Math.round(selectedRun.citation_validity * 100)}% resolve to valid stored chunks
            </div>
          </div>

          {/* Groundedness Score */}
          <div style={{
            backgroundColor: '#FFFFFF',
            borderRadius: 'var(--radius-lg)',
            border: '1px solid var(--color-divider)',
            padding: '18px 20px',
            boxShadow: 'var(--shadow-card)'
          }}>
            <div style={{ fontSize: '12px', fontWeight: 600, color: 'var(--color-ink-muted)', textTransform: 'uppercase', marginBottom: '4px' }}>
              Groundedness Score
            </div>
            <div style={{ fontSize: '26px', fontWeight: 700, color: '#047857' }}>
              {(selectedRun.groundedness_score * 10).toFixed(1)} / 10
            </div>
            <div style={{ fontSize: '11px', color: 'var(--color-ink-secondary)', marginTop: '4px' }}>
              Verified evidence alignment
            </div>
          </div>

          {/* Average Latency */}
          <div style={{
            backgroundColor: '#FFFFFF',
            borderRadius: 'var(--radius-lg)',
            border: '1px solid var(--color-divider)',
            padding: '18px 20px',
            boxShadow: 'var(--shadow-card)'
          }}>
            <div style={{ fontSize: '12px', fontWeight: 600, color: 'var(--color-ink-muted)', textTransform: 'uppercase', marginBottom: '4px' }}>
              Avg Latency
            </div>
            <div style={{ fontSize: '26px', fontWeight: 700, color: 'var(--color-ink-primary)' }}>
              {selectedRun.avg_latency_ms} ms
            </div>
            <div style={{ fontSize: '11px', color: 'var(--color-ink-secondary)', marginTop: '4px' }}>
              Retrieval + Grounded generation
            </div>
          </div>
        </div>
      ) : (
        <div style={{
          backgroundColor: '#FFFFFF',
          borderRadius: 'var(--radius-lg)',
          border: '1px solid var(--color-divider)',
          padding: '36px',
          textAlign: 'center',
          color: 'var(--color-ink-secondary)',
          marginBottom: '28px'
        }}>
          No evaluation benchmark runs recorded yet. Click "Run Benchmark Evaluation" to execute the test suite.
        </div>
      )}

      {/* Test Questions Details Table */}
      {selectedRun && selectedRun.items && selectedRun.items.length > 0 && (
        <div style={{
          backgroundColor: '#FFFFFF',
          borderRadius: 'var(--radius-lg)',
          border: '1px solid var(--color-divider)',
          overflow: 'hidden',
          boxShadow: 'var(--shadow-card)'
        }}>
          <div style={{
            padding: '16px 20px',
            borderBottom: '1px solid var(--color-divider)',
            backgroundColor: 'var(--color-canvas)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between'
          }}>
            <div style={{ fontSize: '14px', fontWeight: 600, color: 'var(--color-ink-primary)' }}>
              Curated Test Set Questions ({selectedRun.items.length} items)
            </div>
            <span style={{ fontSize: '12px', color: 'var(--color-ink-secondary)' }}>
              Run Date: {new Date(selectedRun.created_at).toLocaleString()}
            </span>
          </div>

          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
            <thead>
              <tr style={{
                borderBottom: '1px solid var(--color-divider)',
                fontSize: '11.5px',
                fontWeight: 600,
                color: 'var(--color-ink-secondary)',
                textTransform: 'uppercase',
                backgroundColor: '#FAF9F6'
              }}>
                <th style={{ padding: '12px 18px' }}>Question</th>
                <th style={{ padding: '12px 16px' }}>Retrieved Sources</th>
                <th style={{ padding: '12px 16px' }}>Generated Grounded Answer</th>
                <th style={{ padding: '12px 16px' }}>Citation Valid</th>
                <th style={{ padding: '12px 18px', textAlign: 'right' }}>Status</th>
              </tr>
            </thead>
            <tbody>
              {selectedRun.items.map((item, idx) => (
                <tr
                  key={item.id || idx}
                  style={{
                    borderBottom: '1px solid var(--color-divider-light)',
                    fontSize: '13px'
                  }}
                >
                  <td style={{ padding: '14px 18px', fontWeight: 500, maxWidth: '260px' }}>
                    {item.question}
                  </td>
                  <td style={{ padding: '14px 16px', color: 'var(--color-ink-secondary)', maxWidth: '180px' }}>
                    {item.retrieved_sources && item.retrieved_sources.length > 0 ? (
                      item.retrieved_sources.join(', ')
                    ) : (
                      <span style={{ color: 'var(--color-ink-muted)' }}>None (Abstention)</span>
                    )}
                  </td>
                  <td style={{ padding: '14px 16px', color: 'var(--color-ink-primary)', maxWidth: '300px' }}>
                    <div style={{ maxHeight: '64px', overflow: 'auto', fontSize: '12.5px', lineHeight: 1.45 }}>
                      {item.generated_answer}
                    </div>
                    {!item.passed && item.error_details && (
                      <div style={{ fontSize: '11px', color: '#B91C1C', marginTop: '4px' }}>
                        {item.error_details}
                      </div>
                    )}
                  </td>
                  <td style={{ padding: '14px 16px' }}>
                    {item.citation_checked ? (
                      <span style={{ color: '#047857', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '4px' }}>
                        <CheckCircle size={14} /> Passed
                      </span>
                    ) : (
                      <span style={{ color: '#B91C1C', fontWeight: 600 }}>Failed</span>
                    )}
                  </td>
                  <td style={{ padding: '14px 18px', textAlign: 'right' }}>
                    <span style={{
                      padding: '3px 8px',
                      borderRadius: '12px',
                      fontSize: '11px',
                      fontWeight: 700,
                      backgroundColor: item.passed ? 'var(--color-status-indexed-bg)' : 'var(--color-status-attention-bg)',
                      color: item.passed ? 'var(--color-status-indexed)' : 'var(--color-status-attention)'
                    }}>
                      {item.passed ? 'PASSED' : 'FLAGGED'}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
