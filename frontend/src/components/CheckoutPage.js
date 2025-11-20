import { jsx as _jsx, jsxs as _jsxs } from "react/jsx-runtime";
import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSDK } from '../contexts/SDKContext';
const CheckoutPage = () => {
    const navigate = useNavigate();
    const { isInitialized, sdk, currentVariant } = useSDK();
    const [processing, setProcessing] = useState(false);
    const [completed, setCompleted] = useState(false);
    useEffect(() => {
        if (isInitialized) {
            sdk.trackPageVisit(window.location.href, currentVariant?.experimentId);
        }
    }, [isInitialized, sdk, currentVariant]);
    const completePurchase = async () => {
        setProcessing(true);
        // Simulate processing
        setTimeout(() => {
            if (isInitialized) {
                sdk.trackEvent('purchase_completed', {
                    orderId: `order_${Date.now()}`,
                    amount: 199.99,
                    paymentMethod: 'credit_card',
                    experimentId: currentVariant?.experimentId,
                    variantId: currentVariant?.variantId
                });
            }
            setProcessing(false);
            setCompleted(true);
            // Redirect after success
            setTimeout(() => {
                navigate('/');
            }, 3000);
        }, 2000);
    };
    if (completed) {
        return (_jsxs("div", { style: { padding: '40px', textAlign: 'center' }, children: [_jsx("h2", { children: "\uD83C\uDF89 Order Complete!" }), _jsx("p", { children: "Thank you for your purchase. You will be redirected shortly." })] }));
    }
    return (_jsxs("div", { style: { padding: '20px', maxWidth: '500px', margin: '0 auto' }, children: [_jsx("h2", { children: "Checkout" }), _jsxs("div", { style: { marginBottom: '20px', padding: '15px', backgroundColor: '#f8f9fa', borderRadius: '8px' }, children: [_jsx("h4", { children: "Order Summary" }), _jsxs("div", { style: { display: 'flex', justifyContent: 'space-between' }, children: [_jsx("span", { children: "Premium Headphones" }), _jsx("span", { children: "$199.99" })] }), _jsx("hr", {}), _jsxs("div", { style: { display: 'flex', justifyContent: 'space-between', fontWeight: 'bold' }, children: [_jsx("span", { children: "Total" }), _jsx("span", { children: "$199.99" })] })] }), _jsxs("form", { style: { display: 'flex', flexDirection: 'column', gap: '15px' }, children: [_jsx("input", { type: "email", placeholder: "Email", style: { padding: '10px', border: '1px solid #ddd', borderRadius: '4px' } }), _jsx("input", { type: "text", placeholder: "Full Name", style: { padding: '10px', border: '1px solid #ddd', borderRadius: '4px' } }), _jsx("input", { type: "text", placeholder: "Address", style: { padding: '10px', border: '1px solid #ddd', borderRadius: '4px' } }), _jsx("input", { type: "text", placeholder: "Card Number", style: { padding: '10px', border: '1px solid #ddd', borderRadius: '4px' } }), _jsx("button", { type: "button", onClick: completePurchase, disabled: processing, style: {
                            padding: '15px',
                            backgroundColor: processing ? '#6c757d' : '#28a745',
                            color: 'white',
                            border: 'none',
                            borderRadius: '4px',
                            fontSize: '16px',
                            cursor: processing ? 'not-allowed' : 'pointer'
                        }, children: processing ? 'Processing...' : 'Complete Purchase' })] })] }));
};
export default CheckoutPage;
