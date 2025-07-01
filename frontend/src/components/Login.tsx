import { useEffect } from 'react';
import { Descope, useSession } from '@descope/react-sdk';
import { useNavigate } from 'react-router-dom';

function Login() {
  const { isAuthenticated } = useSession();
  const navigate = useNavigate();

  // Debug authentication state
  console.log('Login component - isAuthenticated:', isAuthenticated);

  useEffect(() => {
    if (isAuthenticated) {
      console.log('User is authenticated, navigating to dashboard');
      navigate('/dashboard');
    }
  }, [isAuthenticated, navigate]);

  return (
    <div className="login-container">
      <Descope
        flowId="sign-up-or-in"
        theme="dark"
        onSuccess={(e) => {
          console.log('Auth success:', e);
          navigate('/dashboard');
        }}
        onError={(e) => {
          console.error('Auth error:', e);
        }}
      />
    </div>
  );
}

export default Login; 