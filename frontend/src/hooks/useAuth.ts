import { useSession, refresh } from '@descope/react-sdk';
import { useCallback } from 'react';

export const useAuth = () => {
  const { isAuthenticated, isSessionLoading } = useSession();

  const refreshToken = useCallback(async () => {
    try {
      await refresh();
    } catch (error) {
      console.error('Failed to refresh token:', error);
      throw error;
    }
  }, []);

  return {
    isAuthenticated,
    isSessionLoading,
    refreshToken,
  };
}; 