import { jsx as _jsx, jsxs as _jsxs, Fragment as _Fragment } from "react/jsx-runtime";
import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSDK } from '../contexts/SDKContext';
const CartPage = () => {
    const navigate = useNavigate();
    const { isInitialized, sdk, currentVariant } = useSDK();
    const [items, setItems] = useState([
        { id: 'premium-headphones-001', name: 'Premium Headphones', price: 199.99, quantity: 1 }
    ]);
    useEffect(() => {
        if (isInitialized) {
            sdk.trackPageVisit(window.location.href, currentVariant?.experimentId);
        }
    }, [isInitialized, sdk, currentVariant]);
    const updateQuantity = (id, newQuantity) => {
        if (newQuantity === 0) {
            if (isInitialized && currentVariant) {
                sdk.trackEvent('add_to_cart', {
                    action: 'remove',
                    productId: id,
                    experimentId: currentVariant.experimentId,
                    variantId: currentVariant.variantId
                });
            }
            setItems(items.filter(item => item.id !== id));
        }
        else {
            setItems(items.map(item => item.id === id ? { ...item, quantity: newQuantity } : item));
        }
    };
    const checkout = () => {
        const total = items.reduce((sum, item) => sum + (item.price * item.quantity), 0);
        if (isInitialized && currentVariant) {
            sdk.trackConversion('purchase', total, currentVariant.experimentId, currentVariant.variantId);
        }
        navigate('/checkout');
    };
    const total = items.reduce((sum, item) => sum + (item.price * item.quantity), 0);
    return (_jsxs("div", { style: { padding: '20px', maxWidth: '600px', margin: '0 auto' }, children: [_jsx("h2", { children: "Shopping Cart" }), items.length === 0 ? (_jsxs("div", { style: { textAlign: 'center', padding: '40px' }, children: [_jsx("p", { children: "Your cart is empty" }), _jsx("button", { onClick: () => navigate('/'), style: { padding: '10px 20px', backgroundColor: '#007bff', color: 'white', border: 'none', borderRadius: '4px' }, children: "Continue Shopping" })] })) : (_jsxs(_Fragment, { children: [items.map(item => (_jsxs("div", { style: { display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '15px', border: '1px solid #ddd', borderRadius: '8px', marginBottom: '10px' }, children: [_jsxs("div", { children: [_jsx("h4", { children: item.name }), _jsxs("p", { children: ["$", item.price] })] }), _jsxs("div", { style: { display: 'flex', alignItems: 'center', gap: '10px' }, children: [_jsx("button", { onClick: () => updateQuantity(item.id, item.quantity - 1), style: { padding: '5px 10px', backgroundColor: '#dc3545', color: 'white', border: 'none', borderRadius: '4px' }, children: "-" }), _jsx("span", { children: item.quantity }), _jsx("button", { onClick: () => updateQuantity(item.id, item.quantity + 1), style: { padding: '5px 10px', backgroundColor: '#28a745', color: 'white', border: 'none', borderRadius: '4px' }, children: "+" })] })] }, item.id))), _jsxs("div", { style: { textAlign: 'right', marginTop: '20px', padding: '20px', backgroundColor: '#f8f9fa', borderRadius: '8px' }, children: [_jsxs("h3", { children: ["Total: $", total.toFixed(2)] }), _jsx("button", { onClick: checkout, style: { padding: '15px 30px', backgroundColor: '#007bff', color: 'white', border: 'none', borderRadius: '4px', fontSize: '16px', cursor: 'pointer' }, children: "Proceed to Checkout" })] })] }))] }));
};
export default CartPage;
