import React, { useEffect } from 'react';
import { BrowserRouter, Routes, Route, Link, useLocation } from 'react-router-dom';
import { Home, Upload, Layers, Search, FileText, Bot } from 'lucide-react';
import './index.css';

// Importing Page Components
import HomePage from './pages/Home';
import SingleUploadPage from './pages/SingleUpload';
import BatchUploadPage from './pages/BatchUpload';
import PatientSearchPage from './pages/PatientSearch';
import ReportsPage from './pages/Reports';
import AboutPage from './pages/About';
import Chatbot from './components/Chatbot';
import { Info } from 'lucide-react';

function Sidebar() {
  const location = useLocation();
  
  const navItems = [
    { path: '/', label: 'Home', icon: <Home size={20} /> },
    { path: '/upload', label: 'Single Upload', icon: <Upload size={20} /> },
    { path: '/batch', label: 'Batch Processing', icon: <Layers size={20} /> },
    { path: '/search', label: 'Patient Search', icon: <Search size={20} /> },
    { path: '/reports', label: 'Reports', icon: <FileText size={20} /> },
    { path: '/about', label: 'About', icon: <Info size={20} /> },
  ];

  return (
    <div className="sidebar" style={{
      width: '250px',
      background: 'rgba(2, 8, 24, 0.8)',
      borderRight: '1px solid var(--glass-border)',
      padding: '2rem 1rem',
      display: 'flex',
      flexDirection: 'column',
      backdropFilter: 'blur(10px)'
    }}>
      <div style={{ padding: '0 1rem', marginBottom: '2rem' }}>
        <h2 style={{ fontSize: '1.25rem', fontWeight: 800, color: 'white', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          🧠 NeuroPrecision
        </h2>
      </div>
      
      <nav style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', height: '100%', flex: 1 }}>
        {navItems.filter(i => i.path !== '/about').map((item) => {
          const isActive = location.pathname === item.path;
          return (
            <Link 
              key={item.path} 
              to={item.path}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '0.75rem',
                padding: '0.75rem 1rem',
                borderRadius: '8px',
                color: isActive ? 'white' : 'var(--text-muted)',
                background: isActive ? 'linear-gradient(135deg, var(--accent-primary) 0%, var(--accent-primary-hover) 100%)' : 'transparent',
                textDecoration: 'none',
                fontWeight: 500,
                transition: 'all 0.2s ease'
              }}
            >
              {item.icon}
              {item.label}
            </Link>
          )
        })}

        {/* --- About link pushed to bottom --- */}
        {(() => {
          const aboutItem = navItems.find(i => i.path === '/about');
          const isActive = location.pathname === '/about';
          return (
            <div style={{ marginTop: 'auto', borderTop: '1px solid var(--glass-border)', paddingTop: '1.5rem' }}>
              <Link 
                to={aboutItem.path}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '0.75rem',
                  padding: '0.75rem 1rem',
                  borderRadius: '8px',
                  color: isActive ? 'white' : 'var(--text-muted)',
                  background: isActive ? 'linear-gradient(135deg, var(--accent-primary) 0%, var(--accent-primary-hover) 100%)' : 'transparent',
                  textDecoration: 'none',
                  fontWeight: 500,
                  transition: 'all 0.2s ease'
                }}
              >
                {aboutItem.icon}
                {aboutItem.label}
              </Link>
            </div>
          );
        })()}
      </nav>
    </div>
  );
}

function App() {
  useEffect(() => {
    // 1. Disable Right-Click (Context Menu)
    const handleContextMenu = (e) => {
      e.preventDefault();
    };

    // 2. Disable Common DevTools Keyboard Shortcuts
    const handleKeyDown = (e) => {
      if (e.keyCode === 123 || 
         (e.ctrlKey && e.shiftKey && (e.keyCode === 73 || e.keyCode === 74)) ||
         (e.ctrlKey && e.keyCode === 85)) {
        e.preventDefault();
      }
    };

    // 3. THE DEBUGGER TRAP (Aggressive Active Defense)
    // This will pause the execution constantly if DevTools is open.
    const debuggerTrap = setInterval(() => {
        (function() {
            (function a() {
                try {
                    (function b(i) {
                        if (("" + i / i).length !== 1 || i % 20 === 0) {
                            (function() {}).constructor("debugger")();
                        } else {
                            debugger;
                        }
                        b(++i);
                    })(0);
                } catch (e) {
                    setTimeout(a, 5000);
                }
            })();
        })();
    }, 1000);

    // 4. Console Purge
    const consolePurge = setInterval(() => {
        console.clear();
    }, 100);

    window.addEventListener('contextmenu', handleContextMenu);
    window.addEventListener('keydown', handleKeyDown);

    return () => {
      clearInterval(debuggerTrap);
      clearInterval(consolePurge);
      window.removeEventListener('contextmenu', handleContextMenu);
      window.removeEventListener('keydown', handleKeyDown);
    };
  }, []);

  return (
    <BrowserRouter>
      <div className="app-container">
        <Sidebar />
        <main className="main-content" style={{ display: 'flex', flexDirection: 'column', minHeight: '100vh' }}>
          <div style={{ flex: 1 }}>
            <Routes>
              <Route path="/" element={<HomePage />} />
              <Route path="/upload" element={<SingleUploadPage />} />
              <Route path="/batch" element={<BatchUploadPage />} />
              <Route path="/search" element={<PatientSearchPage />} />
              <Route path="/reports" element={<ReportsPage />} />
              <Route path="/about" element={<AboutPage />} />
              {/* Additional routes will map here */}
              <Route path="*" element={<div style={{textAlign: 'center', marginTop: '10vh'}}><h2>404 - Coming Soon</h2></div>} />
            </Routes>
          </div>

          {/* --- Global Footer --- */}
          <footer style={{
            marginTop: '4rem',
            padding: '2rem 1rem',
            borderTop: '1px solid var(--glass-border)',
            textAlign: 'center',
            color: '#64748b'
          }}>
            <p style={{ fontSize: '0.85rem', margin: 0 }}>
              © 2026 NeuroPrecision AI | Powered by YOLOv26, UNet & MedGemma
            </p>
            <p style={{ fontSize: '0.75rem', marginTop: '5px', opacity: 0.8 }}>
              Medical AI Analysis Platform | For Research & Educational Use Only
            </p>
          </footer>
        </main>
        
        {/* Floating Chatbot */}
        <Chatbot />
      </div>
    </BrowserRouter>
  );
}

export default App;
