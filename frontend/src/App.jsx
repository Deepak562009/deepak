import React, { useState } from 'react';
import Sidebar, { NAV_ITEMS } from './components/Sidebar';
import TopBar from './components/TopBar';
import OverviewDashboard from './components/OverviewDashboard';
import SatelliteBhuvan from './components/SatelliteBhuvan';
import DroneUpload from './components/DroneUpload';
import DetectionDamage from './components/DetectionDamage';
import GeospatialNavIC from './components/GeospatialNavIC';
import AgenticAICentre from './components/AgenticAICentre';
import RiskAssessment from './components/RiskAssessment';
import EmergencyPlanning from './components/EmergencyPlanning';
import ReportsDownloads from './components/ReportsDownloads';
import { api, getStoredAuth } from './api/client';

export default function App() {
  const [activePage, setActivePage] = useState('overview');
  const [mobileOpen, setMobileOpen] = useState(false);
  const [activeDisaster, setActiveDisaster] = useState('flood');
  const [user, setUser] = useState(() => getStoredAuth().user);

  const handleEnsureAuth = async () => {
    const auth = await api.demoLogin();
    setUser(auth);
    return auth;
  };

  const currentNav = NAV_ITEMS.find((n) => n.id === activePage) || NAV_ITEMS[0];

  const renderPage = () => {
    switch (activePage) {
      case 'overview':
        return <OverviewDashboard onNavigate={setActivePage} />;
      case 'satellite':
        return <SatelliteBhuvan />;
      case 'upload':
        return (
          <DroneUpload
            user={user}
            onEnsureAuth={handleEnsureAuth}
            onAnalysisComplete={() => {}}
          />
        );
      case 'detection':
        return <DetectionDamage />;
      case 'geospatial':
        return <GeospatialNavIC user={user} onEnsureAuth={handleEnsureAuth} />;
      case 'agents':
        return <AgenticAICentre />;
      case 'risk':
        return <RiskAssessment />;
      case 'planning':
        return <EmergencyPlanning user={user} onEnsureAuth={handleEnsureAuth} />;
      case 'reports':
        return <ReportsDownloads />;
      default:
        return <OverviewDashboard onNavigate={setActivePage} />;
    }
  };

  return (
    <div className="min-h-screen flex bg-[#060b16] text-slate-100">
      <Sidebar
        activePage={activePage}
        onSelect={setActivePage}
        mobileOpen={mobileOpen}
        setMobileOpen={setMobileOpen}
      />

      <div className="flex-1 flex flex-col min-w-0">
        <TopBar
          title={currentNav.label}
          user={user}
          onAuthChange={setUser}
          onOpenMobileNav={() => setMobileOpen(true)}
          activeDisaster={activeDisaster}
          setActiveDisaster={setActiveDisaster}
        />

        <main className="flex-1 p-4 lg:p-6 max-w-[1600px] w-full mx-auto">
          {renderPage()}
        </main>
      </div>
    </div>
  );
}
