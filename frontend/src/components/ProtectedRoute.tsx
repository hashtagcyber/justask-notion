import { useSession } from '@descope/react-sdk';
import { Navigate, Outlet } from 'react-router-dom';

function ProtectedRoute() {
  const { isAuthenticated, isSessionLoading } = useSession();

  // Debug session state
  console.log('ProtectedRoute state:', { isAuthenticated, isSessionLoading });

  // Show loading spinner while checking authentication
  if (isSessionLoading) {
    return (
      <div style={{
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
        height: '100vh',
        fontSize: '1.125rem',
        color: 'var(--text-muted)'
      }}>
        Loading...
      </div>
    );
  }

  // Redirect to login if not authenticated
  if (!isAuthenticated) {
    console.log('User not authenticated, redirecting to login');
    return <Navigate to="/login" replace />;
  }

  console.log('User authenticated, rendering protected content');
  return <Outlet />;
}

export default ProtectedRoute; 