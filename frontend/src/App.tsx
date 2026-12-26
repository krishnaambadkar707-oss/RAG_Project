import React, { useState } from 'react';
import { AuthProvider } from './context/AuthContext';
import { ScopeProvider } from './context/ScopeContext';
import { Sidebar, ActiveTab } from './components/navigation/Sidebar';
import { Topbar } from './components/navigation/Topbar';
import { LoginModal } from './components/navigation/LoginModal';
import { AskView } from './views/AskView';
import { LibraryView } from './views/LibraryView';
import { CollectionsView } from './views/CollectionsView';
import { EvaluationView } from './views/EvaluationView';
import { SettingsView } from './views/SettingsView';

export const AppContent: React.FC = () => {
  const [activeTab, setActiveTab] = useState<ActiveTab>('ask');

  const getPageTitle = (tab: ActiveTab) => {
    switch (tab) {
      case 'ask':
        return { title: 'Ask your knowledge', subtitle: 'Grounded conversation over authorized enterprise documents' };
      case 'library':
        return { title: 'Knowledge Library', subtitle: 'Manage, index, and audit workspace files and chunks' };
      case 'collections':
        return { title: 'Collections', subtitle: 'Group documents to constrain and scope RAG answers' };
      case 'evaluation':
        return { title: 'Evaluation & Benchmarks', subtitle: 'Offline quality metrics, hit rate, and citation integrity' };
      case 'settings':
        return { title: 'Settings & Access', subtitle: 'Workspace members, roles, model parameters, and audit trail' };
    }
  };

  const { title, subtitle } = getPageTitle(activeTab);

  return (
    <div className="app-container">
      {/* 232px Sidebar Navigation */}
      <Sidebar activeTab={activeTab} onSelectTab={setActiveTab} />

      {/* Main Content Area */}
      <div className="main-content">
        <Topbar title={title} subtitle={subtitle} />
        
        <main className="view-body">
          {activeTab === 'ask' && (
            <AskView onNavigateToLibrary={() => setActiveTab('library')} />
          )}
          {activeTab === 'library' && <LibraryView />}
          {activeTab === 'collections' && (
            <CollectionsView onNavigateToChat={() => setActiveTab('ask')} />
          )}
          {activeTab === 'evaluation' && <EvaluationView />}
          {activeTab === 'settings' && <SettingsView />}
        </main>
      </div>
    </div>
  );
};

export const App: React.FC = () => {
  return (
    <AuthProvider>
      <ScopeProvider>
        <AppContent />
        <LoginModal />
      </ScopeProvider>
    </AuthProvider>
  );
};

export default App;
