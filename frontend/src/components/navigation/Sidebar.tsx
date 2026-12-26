import React from 'react';
import { 
  MessageSquare, BookOpen, Layers, CheckSquare, 
  Settings, LogOut, ChevronRight
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

export type ActiveTab = 'ask' | 'library' | 'collections' | 'evaluation' | 'settings';

interface SidebarProps {
  activeTab: ActiveTab;
  onSelectTab: (tab: ActiveTab) => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ activeTab, onSelectTab }) => {
  const { user, workspaceName, role, logout } = useAuth();

  const navItems = [
    { id: 'ask' as ActiveTab, label: 'Ask / Chat', icon: MessageSquare },
    { id: 'library' as ActiveTab, label: 'Knowledge Library', icon: BookOpen },
    { id: 'collections' as ActiveTab, label: 'Collections', icon: Layers },
  ];

  const adminItems = [
    { id: 'evaluation' as ActiveTab, label: 'Evaluation & Benchmarks', icon: CheckSquare, badge: 'Quality' },
    { id: 'settings' as ActiveTab, label: 'Settings & Access', icon: Settings },
  ];

  return (
    <aside style={{
      width: '236px',
      backgroundColor: '#FFFFFF',
      borderRight: '1px solid var(--color-divider)',
      display: 'flex',
      flexDirection: 'column',
      height: '100vh',
      flexShrink: 0,
      userSelect: 'none',
      zIndex: 10
    }}>
      {/* Brand & Workspace Header */}
      <div style={{
        padding: '20px 18px 16px',
        borderBottom: '1px solid var(--color-divider-light)'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <div style={{
            width: '32px',
            height: '32px',
            borderRadius: '8px',
            backgroundColor: 'var(--color-primary)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: '#FFFFFF',
            fontWeight: 700,
            fontSize: '16px',
            letterSpacing: '-0.5px',
            boxShadow: '0 2px 5px rgba(67, 87, 197, 0.25)'
          }}>
            A
          </div>
          <div>
            <div style={{ fontWeight: 600, fontSize: '15px', color: 'var(--color-ink-primary)', lineHeight: 1.2 }}>
              Atlas Knowledge
            </div>
            <div style={{ fontSize: '11px', color: 'var(--color-ink-secondary)', marginTop: '2px' }}>
              Enterprise Assistant
            </div>
          </div>
        </div>

        {/* Workspace pill */}
        <div style={{
          marginTop: '14px',
          padding: '6px 10px',
          backgroundColor: 'var(--color-canvas)',
          borderRadius: 'var(--radius-sm)',
          fontSize: '12px',
          color: 'var(--color-ink-secondary)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          border: '1px solid var(--color-divider-light)'
        }}>
          <span style={{ fontWeight: 500, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
            {workspaceName}
          </span>
          <span style={{
            fontSize: '10px',
            textTransform: 'uppercase',
            fontWeight: 600,
            padding: '1px 5px',
            borderRadius: '4px',
            backgroundColor: role === 'admin' ? 'var(--color-primary-light)' : '#E5E7EB',
            color: role === 'admin' ? 'var(--color-primary)' : 'var(--color-ink-secondary)'
          }}>
            {role}
          </span>
        </div>
      </div>

      {/* Main Navigation Links */}
      <nav style={{ padding: '16px 12px', flex: 1, display: 'flex', flexDirection: 'column', gap: '4px' }}>
        <div style={{ fontSize: '11px', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-ink-muted)', padding: '0 8px 6px' }}>
          Workspace
        </div>
        {navItems.map(item => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => onSelectTab(item.id)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '10px',
                padding: '9px 12px',
                borderRadius: 'var(--radius-md)',
                backgroundColor: isActive ? 'var(--color-primary-light)' : 'transparent',
                color: isActive ? 'var(--color-primary)' : 'var(--color-ink-secondary)',
                fontWeight: isActive ? 600 : 500,
                fontSize: '13.5px',
                textAlign: 'left',
                width: '100%',
                transition: 'all var(--transition-fast)',
                border: 'none',
              }}
              onMouseEnter={(e) => {
                if (!isActive) e.currentTarget.style.backgroundColor = 'var(--color-canvas)';
              }}
              onMouseLeave={(e) => {
                if (!isActive) e.currentTarget.style.backgroundColor = 'transparent';
              }}
            >
              <Icon size={18} strokeWidth={isActive ? 2.3 : 1.8} />
              <span style={{ flex: 1 }}>{item.label}</span>
              {isActive && <ChevronRight size={14} />}
            </button>
          );
        })}

        <div style={{ fontSize: '11px', fontWeight: 600, textTransform: 'uppercase', letterSpacing: '0.05em', color: 'var(--color-ink-muted)', padding: '18px 8px 6px' }}>
          Governance & Operations
        </div>
        {adminItems.map(item => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => onSelectTab(item.id)}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '10px',
                padding: '9px 12px',
                borderRadius: 'var(--radius-md)',
                backgroundColor: isActive ? 'var(--color-primary-light)' : 'transparent',
                color: isActive ? 'var(--color-primary)' : 'var(--color-ink-secondary)',
                fontWeight: isActive ? 600 : 500,
                fontSize: '13.5px',
                textAlign: 'left',
                width: '100%',
                transition: 'all var(--transition-fast)',
                border: 'none',
              }}
              onMouseEnter={(e) => {
                if (!isActive) e.currentTarget.style.backgroundColor = 'var(--color-canvas)';
              }}
              onMouseLeave={(e) => {
                if (!isActive) e.currentTarget.style.backgroundColor = 'transparent';
              }}
            >
              <Icon size={18} strokeWidth={isActive ? 2.3 : 1.8} />
              <span style={{ flex: 1 }}>{item.label}</span>
              {item.badge && (
                <span style={{
                  fontSize: '10px',
                  backgroundColor: 'var(--color-teal-light)',
                  color: 'var(--color-teal-evidence)',
                  padding: '2px 6px',
                  borderRadius: '10px',
                  fontWeight: 600
                }}>
                  {item.badge}
                </span>
              )}
            </button>
          );
        })}
      </nav>

      {/* User profile & footer */}
      <div style={{
        padding: '14px 16px',
        borderTop: '1px solid var(--color-divider)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        backgroundColor: 'var(--color-surface-subtle)'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', overflow: 'hidden' }}>
          <div style={{
            width: '28px',
            height: '28px',
            borderRadius: '50%',
            backgroundColor: '#E0E7FF',
            color: 'var(--color-primary)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            fontSize: '12px',
            fontWeight: 600,
            flexShrink: 0
          }}>
            {user?.username ? user.username.substring(0, 2).toUpperCase() : 'AD'}
          </div>
          <div style={{ overflow: 'hidden' }}>
            <div style={{ fontSize: '13px', fontWeight: 600, color: 'var(--color-ink-primary)', textOverflow: 'ellipsis', overflow: 'hidden', whiteSpace: 'nowrap' }}>
              {user?.username || 'admin'}
            </div>
            <div style={{ fontSize: '11px', color: 'var(--color-ink-secondary)', textOverflow: 'ellipsis', overflow: 'hidden', whiteSpace: 'nowrap' }}>
              {user?.email || 'admin@atlas.local'}
            </div>
          </div>
        </div>

        <button
          onClick={logout}
          title="Sign out"
          style={{
            padding: '6px',
            borderRadius: 'var(--radius-sm)',
            color: 'var(--color-ink-muted)',
            transition: 'color var(--transition-fast)'
          }}
          onMouseEnter={(e) => e.currentTarget.style.color = '#B91C1C'}
          onMouseLeave={(e) => e.currentTarget.style.color = 'var(--color-ink-muted)'}
        >
          <LogOut size={16} />
        </button>
      </div>
    </aside>
  );
};
