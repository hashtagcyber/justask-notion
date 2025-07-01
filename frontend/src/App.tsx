import { AuthProvider } from '@descope/react-sdk';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import Login from './components/Login';
import Dashboard from './components/Dashboard';
import Settings from './components/Settings';
import Submissions from './components/Submissions';
import ProtectedRoute from './components/ProtectedRoute';
import Navigation from './components/Navigation';
import Splash from './components/Splash';

function App() {
  // Debug environment variables
  console.log('Environment variables:', {
    VITE_DESCOPE_PROJECT_ID: import.meta.env.VITE_DESCOPE_PROJECT_ID,
    VITE_API_BASE_URL: import.meta.env.VITE_API_BASE_URL
  });

  // Determine if we're in development or production
  const isDevelopment = import.meta.env.DEV;
  const isSecure = !isDevelopment; // Only use secure cookies in production

  return (
    <AuthProvider
      projectId={import.meta.env.VITE_DESCOPE_PROJECT_ID}
      sessionTokenViaCookie={{
        sameSite: 'Strict',
        secure: isSecure // Only secure in production
      }}
    >
      <Router>
        <Routes>
          {/* Splash page at root */}
          <Route path="/" element={<Splash />} />
          {/* Login page */}
          <Route path="/login" element={<Login />} />
          {/* Protected routes */}
          <Route element={<ProtectedRoute />}>
            <Route path="/dashboard" element={
              <>
                <Navigation />
                <Dashboard />
              </>
            } />
            <Route path="/settings" element={
              <>
                <Navigation />
                <Settings />
              </>
            } />
            <Route path="/submissions" element={
              <>
                <Navigation />
                <Submissions />
              </>
            } />
          </Route>
          {/* Redirect unknown routes to splash */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Router>
    </AuthProvider>
  );
}

export default App;
