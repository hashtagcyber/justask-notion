import { useNavigate, useLocation } from 'react-router-dom';
import { useDescope } from '@descope/react-sdk';

function Navigation() {
  const navigate = useNavigate();
  const location = useLocation();
  const descope = useDescope();

  const handleLogout = async () => {
    try {
      await descope.logout();
      navigate('/login');
    } catch (error) {
      console.error('Logout error:', error);
    }
  };

  const isActive = (path: string) => location.pathname === path;

  return (
    <nav className="navigation">
      <div className="nav-container">
        <div className="nav-brand">
          <h2>JustAsk Security</h2>
        </div>
        
        <div className="nav-links">
          <button
            className={`nav-link ${isActive('/dashboard') ? 'active' : ''}`}
            onClick={() => navigate('/dashboard')}
          >
            Dashboard
          </button>
          <button
            className={`nav-link ${isActive('/submissions') ? 'active' : ''}`}
            onClick={() => navigate('/submissions')}
          >
            Submissions
          </button>
          <button
            className={`nav-link ${isActive('/settings') ? 'active' : ''}`}
            onClick={() => navigate('/settings')}
          >
            Settings
          </button>
        </div>

        <div className="nav-actions">
          <button className="logout-button" onClick={handleLogout}>
            Logout
          </button>
        </div>
      </div>
    </nav>
  );
}

export default Navigation; 