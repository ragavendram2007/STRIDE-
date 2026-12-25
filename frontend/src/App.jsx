import React, { useState } from 'react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import AppShell from './layouts/AppShell';
import Dashboard from './pages/Dashboard';
import Municipal from './pages/Municipal';
import Rider from './pages/Rider';
import Routing from './pages/Routing';
import Sensors from './pages/Sensors';

export default function App() {
  const [refreshTrigger, setRefreshTrigger] = useState(0);
  const [alertCount, setAlertCount] = useState(0);

  const handleGlobalRefresh = () => {
    setRefreshTrigger((prev) => prev + 1);
  };

  return (
    <BrowserRouter>
      <AppShell onGlobalRefresh={handleGlobalRefresh} alertCount={alertCount}>
        <Routes>
          <Route
            path="/"
            element={
              <Dashboard
                refreshTrigger={refreshTrigger}
                onAlertCountChange={setAlertCount}
              />
            }
          />
          <Route path="/routing" element={<Routing refreshTrigger={refreshTrigger} />} />
          <Route path="/municipal" element={<Municipal refreshTrigger={refreshTrigger} />} />
          <Route path="/rider" element={<Rider refreshTrigger={refreshTrigger} />} />
          <Route path="/sensors" element={<Sensors refreshTrigger={refreshTrigger} />} />
        </Routes>
      </AppShell>
    </BrowserRouter>
  );
}
