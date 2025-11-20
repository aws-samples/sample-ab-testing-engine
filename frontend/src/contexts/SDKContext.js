import { jsx as _jsx } from "react/jsx-runtime";
import { createContext, useContext, useEffect, useState } from 'react';
import { abTestingSDK } from 'ab-testing-engine-sdk';
const SDKContext = createContext(undefined);
export const SDKProvider = ({ children, }) => {
    const [isInitialized, setIsInitialized] = useState(false);
    const [currentVariant, setCurrentVariant] = useState(() => {
        // Try to restore from sessionStorage
        const stored = sessionStorage.getItem('currentVariant');
        return stored ? JSON.parse(stored) : null;
    });
    useEffect(() => {
        const initSDK = async () => {
            const testUserId = sessionStorage.getItem('testUserId');
            abTestingSDK.init({
                apiEndpoint: process.env.REACT_APP_API_ENDPOINT || 'http://localhost:8000',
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
    return (_jsx(SDKContext.Provider, { value: {
            isInitialized,
            sdk: abTestingSDK,
            currentVariant,
            setCurrentVariant,
        }, children: children }));
};
export const useSDK = () => {
    const context = useContext(SDKContext);
    if (!context) {
        throw new Error('useSDK must be used within SDKProvider');
    }
    return context;
};
