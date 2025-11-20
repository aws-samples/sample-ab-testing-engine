import React, { createContext, useContext, useEffect, useState } from 'react';
import { abTestingSDK } from 'ab-testing-engine-sdk';

interface SDKContextType {
  isInitialized: boolean;
  sdk: typeof abTestingSDK;
  currentVariant: { experimentId: string; variantId: string } | null;
  setCurrentVariant: (
    variant: { experimentId: string; variantId: string } | null
  ) => void;
}

const SDKContext = createContext<SDKContextType | undefined>(undefined);

export const SDKProvider: React.FC<{ children: React.ReactNode }> = ({
  children,
}) => {
  const [isInitialized, setIsInitialized] = useState(false);
  const [currentVariant, setCurrentVariant] = useState<{
    experimentId: string;
    variantId: string;
  } | null>(() => {
    // Try to restore from sessionStorage
    const stored = sessionStorage.getItem('currentVariant');
    return stored ? JSON.parse(stored) : null;
  });

  useEffect(() => {
    const initSDK = async () => {
      const testUserId = sessionStorage.getItem('testUserId');
      abTestingSDK.init({
        apiEndpoint:
          process.env.REACT_APP_API_ENDPOINT || 'http://localhost:8000',
        userId: testUserId || undefined,
      });

      // Small delay to ensure initialization completes
      setTimeout(() => {
        setIsInitialized(true);
      }, 100);
    };

    initSDK();
  }, []);

  // Persist current variant to sessionStorage
  useEffect(() => {
    if (currentVariant) {
      sessionStorage.setItem('currentVariant', JSON.stringify(currentVariant));
    }
  }, [currentVariant]);

  return (
    <SDKContext.Provider
      value={{
        isInitialized,
        sdk: abTestingSDK,
        currentVariant,
        setCurrentVariant,
      }}
    >
      {children}
    </SDKContext.Provider>
  );
};

export const useSDK = () => {
  const context = useContext(SDKContext);
  if (!context) {
    throw new Error('useSDK must be used within SDKProvider');
  }
  return context;
};
