import React, { useState, useEffect } from 'react';
import { Users, Server, FileText, Plus, X, Shield } from 'lucide-react';
import { User, AuditEvent, SystemInfo } from '../types';
import { api } from '../api/client';
import { useAuth } from '../context/AuthContext';

export const SettingsView: React.FC = () => {
  const { role: currentRole } = useAuth();
  const [users, setUsers] = useState<User[]>([]);
  const [auditEvents, setAuditEvents] = useState<AuditEvent[]>([]);
  const [sysInfo, setSysInfo] = useState<SystemInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Invite modal state
  const [showInviteModal, setShowInviteModal] = useState(false);
  const [newUsername, setNewUsername] = useState('');
  const [newEmail, setNewEmail] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [newRole, setNewRole] = useState('member');

  const isAdmin = currentRole === 'admin';

  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      const infoPromise = api.getSystemInfo().catch(() => null);
      if (isAdmin) {
        const [info, uList, auditList] = await Promise.all([
          infoPromise,
          api.listUsers().catch(() => []),
          api.listAuditEvents().catch(() => [])
        ]);
        setSysInfo(info);
        setUsers(uList);
        setAuditEvents(auditList);
      } else {
        const info = await infoPromise;
        setSysInfo(info);
        setUsers([]);
        setAuditEvents([]);
      }
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [isAdmin]);

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await api.createUser({
        username: newUsername,
        email: newEmail,
        password: newPassword,
        role: newRole
      });
      setShowInviteModal(false);
      setNewUsername('');
      setNewEmail('');
      setNewPassword('');
      await fetchData();
    } catch (err: any) {
      setError(`User creation failed: ${err.message}`);
    }
  };

  const handleToggleRole = async (userId: string, role: string) => {
    const targetRole = role === 'admin' ? 'member' : 'admin';
    setError(null);
    try {
      await api.updateUserRole(userId, targetRole);
      await fetchData();
    } catch (err: any) {
      setError(`Role update failed: ${err.message}`);
    }
  };

  return (
    <div style={{ padding: '28px 32px', maxWidth: '1200px', margin: '0 auto' }}>
      <div style={{ marginBottom: '24px' }}>
        <h2 style={{ fontSize: '22px', fontWeight: 600, color: 'var(--color-ink-primary)' }}>
          Settings & Access Management
        </h2>
        <p style={{ fontSize: '13.5px', color: 'var(--color-ink-secondary)', marginTop: '4px' }}>
          Configure system providers, role-based access control, and review audit logs.
        </p>
      </div>

      {error && (
        <div style={{
          padding: '12px 16px',
          backgroundColor: '#FEE2E2',
          border: '1px solid #FCA5A5',
          borderRadius: 'var(--radius-md)',
          color: '#991B1B',
          fontSize: '13px',
          marginBottom: '20px'
        }}>
          {error}
        </div>
      )}

      {/* Provider & Architecture Configuration Card */}
      <div style={{
        backgroundColor: '#FFFFFF',
        borderRadius: 'var(--radius-lg)',
        border: '1px solid var(--color-divider)',
        padding: '20px 24px',
        marginBottom: '28px',
        boxShadow: 'var(--shadow-card)'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '14px' }}>
          <Server size={18} color="var(--color-primary)" />
          <h3 style={{ fontSize: '16px', fontWeight: 600 }}>Active RAG Configuration</h3>
        </div>

        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
          gap: '16px',
          fontSize: '13px'
        }}>
          <div style={{ padding: '12px', backgroundColor: 'var(--color-canvas)', borderRadius: 'var(--radius-md)' }}>
            <div style={{ color: 'var(--color-ink-muted)', fontSize: '11.5px', fontWeight: 600, textTransform: 'uppercase' }}>
              Embedding Provider
            </div>
            <div style={{ fontWeight: 600, color: 'var(--color-ink-primary)', marginTop: '4px' }}>
              {sysInfo ? `${sysInfo.embedding_model}` : (loading ? 'Loading...' : 'Unavailable')}
            </div>
            <div style={{ fontSize: '11px', color: 'var(--color-ink-secondary)', marginTop: '2px' }}>
              {sysInfo ? `Provider: ${sysInfo.embedding_provider} • ${sysInfo.embedding_dimension}d` : 'Swappable to OpenAI or Gemini in .env'}
            </div>
          </div>

          <div style={{ padding: '12px', backgroundColor: 'var(--color-canvas)', borderRadius: 'var(--radius-md)' }}>
            <div style={{ color: 'var(--color-ink-muted)', fontSize: '11.5px', fontWeight: 600, textTransform: 'uppercase' }}>
              Grounded LLM Provider
            </div>
            <div style={{ fontWeight: 600, color: 'var(--color-ink-primary)', marginTop: '4px' }}>
              {sysInfo ? `${sysInfo.llm_model}` : (loading ? 'Loading...' : 'Unavailable')}
            </div>
            <div style={{ fontSize: '11px', color: 'var(--color-ink-secondary)', marginTop: '2px' }}>
              {sysInfo ? `Provider: ${sysInfo.llm_provider} • Strict Abstention` : 'Strict Abstention & Citation Verification'}
            </div>
          </div>

          <div style={{ padding: '12px', backgroundColor: 'var(--color-canvas)', borderRadius: 'var(--radius-md)' }}>
            <div style={{ color: 'var(--color-ink-muted)', fontSize: '11.5px', fontWeight: 600, textTransform: 'uppercase' }}>
              Chunking & Retrieval
            </div>
            <div style={{ fontWeight: 600, color: 'var(--color-ink-primary)', marginTop: '4px' }}>
              {sysInfo ? `${sysInfo.chunk_size}w • Overlap: ${sysInfo.chunk_overlap}w` : '—'}
            </div>
            <div style={{ fontSize: '11px', color: 'var(--color-ink-secondary)', marginTop: '2px' }}>
              {sysInfo ? `Top-K: ${sysInfo.top_k_retrieval} • Threshold: ${sysInfo.similarity_threshold}` : 'Sliding window with offset boundaries'}
            </div>
          </div>

          <div style={{ padding: '12px', backgroundColor: 'var(--color-canvas)', borderRadius: 'var(--radius-md)' }}>
            <div style={{ color: 'var(--color-ink-muted)', fontSize: '11.5px', fontWeight: 600, textTransform: 'uppercase' }}>
              Vector Index Status
            </div>
            <div style={{ fontWeight: 600, color: 'var(--color-ink-primary)', marginTop: '4px' }}>
              {sysInfo ? `${sysInfo.total_chunks} chunks indexed` : '—'}
            </div>
            <div style={{ fontSize: '11px', color: 'var(--color-ink-secondary)', marginTop: '2px' }}>
              {sysInfo ? `${sysInfo.indexed_documents} / ${sysInfo.total_documents} documents ready` : 'Cosine similarity & scope isolation'}
            </div>
          </div>
        </div>
      </div>

      {/* Workspace Users & RBAC */}
      <div style={{
        backgroundColor: '#FFFFFF',
        borderRadius: 'var(--radius-lg)',
        border: '1px solid var(--color-divider)',
        padding: '20px 24px',
        marginBottom: '28px',
        boxShadow: 'var(--shadow-card)'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '16px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Users size={18} color="var(--color-primary)" />
            <h3 style={{ fontSize: '16px', fontWeight: 600 }}>Workspace Users & RBAC</h3>
          </div>

          {isAdmin && (
            <button
              onClick={() => setShowInviteModal(true)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                padding: '6px 14px',
                backgroundColor: 'var(--color-primary)',
                color: '#FFFFFF',
                borderRadius: 'var(--radius-md)',
                fontSize: '13px',
                fontWeight: 600
              }}
            >
              <Plus size={14} /> Add User
            </button>
          )}
        </div>

        {!isAdmin ? (
          <div style={{
            padding: '16px',
            backgroundColor: 'var(--color-canvas)',
            borderRadius: 'var(--radius-md)',
            fontSize: '13px',
            color: 'var(--color-ink-secondary)',
            display: 'flex',
            alignItems: 'center',
            gap: '8px'
          }}>
            <Shield size={16} color="var(--color-primary)" />
            <span>Administrative privileges are required to view or modify workspace users and audit logs.</span>
          </div>
        ) : (
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
            <thead>
              <tr style={{
                fontSize: '11.5px',
                fontWeight: 600,
                color: 'var(--color-ink-secondary)',
                textTransform: 'uppercase',
                borderBottom: '1px solid var(--color-divider)'
              }}>
                <th style={{ padding: '10px 0' }}>Username</th>
                <th style={{ padding: '10px 14px' }}>Email</th>
                <th style={{ padding: '10px 14px' }}>Role</th>
                <th style={{ padding: '10px 14px' }}>Status</th>
                <th style={{ padding: '10px 0', textAlign: 'right' }}>Action</th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id} style={{ borderBottom: '1px solid var(--color-divider-light)', fontSize: '13.5px' }}>
                  <td style={{ padding: '12px 0', fontWeight: 600 }}>{u.username}</td>
                  <td style={{ padding: '12px 14px', color: 'var(--color-ink-secondary)' }}>{u.email}</td>
                  <td style={{ padding: '12px 14px' }}>
                    <span style={{
                      padding: '2px 8px',
                      borderRadius: '4px',
                      fontSize: '11px',
                      fontWeight: 700,
                      textTransform: 'uppercase',
                      backgroundColor: u.role === 'admin' ? 'var(--color-primary-light)' : '#F3F4F6',
                      color: u.role === 'admin' ? 'var(--color-primary)' : 'var(--color-ink-secondary)'
                    }}>
                      {u.role}
                    </span>
                  </td>
                  <td style={{ padding: '12px 14px' }}>
                    <span style={{ color: u.status === 'active' ? '#047857' : 'var(--color-ink-muted)', fontWeight: 500, fontSize: '12px', textTransform: 'capitalize' }}>
                      {u.status}
                    </span>
                  </td>
                  <td style={{ padding: '12px 0', textAlign: 'right' }}>
                    <button
                      onClick={() => handleToggleRole(u.id, u.role)}
                      style={{
                        fontSize: '12px',
                        color: 'var(--color-primary)',
                        fontWeight: 600,
                        padding: '4px 8px',
                        borderRadius: 'var(--radius-sm)',
                        border: '1px solid var(--color-primary-light)'
                      }}
                    >
                      Switch to {u.role === 'admin' ? 'Member' : 'Admin'}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Audit Log */}
      {auditEvents.length > 0 && (
        <div style={{
          backgroundColor: '#FFFFFF',
          borderRadius: 'var(--radius-lg)',
          border: '1px solid var(--color-divider)',
          padding: '20px 24px',
          boxShadow: 'var(--shadow-card)'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '14px' }}>
            <FileText size={18} color="var(--color-primary)" />
            <h3 style={{ fontSize: '16px', fontWeight: 600 }}>Security Audit Trail</h3>
          </div>

          <div style={{ fontSize: '13px' }}>
            {auditEvents.map(evt => (
              <div key={evt.id} style={{
                padding: '8px 0',
                borderBottom: '1px solid var(--color-divider-light)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between'
              }}>
                <div>
                  <strong>Action:</strong> {evt.action} • <strong>Resource:</strong> {evt.resource_type} ({evt.resource_id.slice(0, 8)})
                </div>
                <span style={{ fontSize: '11.5px', color: 'var(--color-ink-muted)' }}>
                  {new Date(evt.created_at).toLocaleString()}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Modal to add user */}
      {showInviteModal && (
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
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '16px' }}>
              <h3 style={{ fontSize: '17px', fontWeight: 600 }}>Add Workspace User</h3>
              <button onClick={() => setShowInviteModal(false)}><X size={18} /></button>
            </div>

            <form onSubmit={handleCreateUser}>
              <div style={{ marginBottom: '12px' }}>
                <label style={{ display: 'block', fontSize: '12.5px', fontWeight: 600, marginBottom: '4px' }}>Username</label>
                <input
                  required
                  value={newUsername}
                  onChange={(e) => setNewUsername(e.target.value)}
                  style={{ width: '100%', padding: '8px 12px', borderRadius: 'var(--radius-md)', border: '1px solid var(--color-divider)' }}
                />
              </div>

              <div style={{ marginBottom: '12px' }}>
                <label style={{ display: 'block', fontSize: '12.5px', fontWeight: 600, marginBottom: '4px' }}>Email</label>
                <input
                  type="email"
                  required
                  value={newEmail}
                  onChange={(e) => setNewEmail(e.target.value)}
                  style={{ width: '100%', padding: '8px 12px', borderRadius: 'var(--radius-md)', border: '1px solid var(--color-divider)' }}
                />
              </div>

              <div style={{ marginBottom: '12px' }}>
                <label style={{ display: 'block', fontSize: '12.5px', fontWeight: 600, marginBottom: '4px' }}>Password</label>
                <input
                  type="password"
                  required
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  style={{ width: '100%', padding: '8px 12px', borderRadius: 'var(--radius-md)', border: '1px solid var(--color-divider)' }}
                />
              </div>

              <div style={{ marginBottom: '20px' }}>
                <label style={{ display: 'block', fontSize: '12.5px', fontWeight: 600, marginBottom: '4px' }}>Role</label>
                <select
                  value={newRole}
                  onChange={(e) => setNewRole(e.target.value)}
                  style={{ width: '100%', padding: '8px 12px', borderRadius: 'var(--radius-md)', border: '1px solid var(--color-divider)' }}
                >
                  <option value="member">Member</option>
                  <option value="admin">Admin</option>
                </select>
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '10px' }}>
                <button
                  type="button"
                  onClick={() => setShowInviteModal(false)}
                  style={{ padding: '8px 14px', borderRadius: 'var(--radius-md)', border: '1px solid var(--color-divider)' }}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  style={{ padding: '8px 16px', borderRadius: 'var(--radius-md)', backgroundColor: 'var(--color-primary)', color: '#FFFFFF', fontWeight: 600 }}
                >
                  Save User
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
