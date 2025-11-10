import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSDK } from '../contexts/SDKContext';

const CartPage: React.FC = () => {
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

  const updateQuantity = (id: string, newQuantity: number) => {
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
    } else {
      setItems(items.map(item => 
        item.id === id ? { ...item, quantity: newQuantity } : item
      ));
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

  return (
    <div style={{ padding: '20px', maxWidth: '600px', margin: '0 auto' }}>
      <h2>Shopping Cart</h2>
      
      {items.length === 0 ? (
        <div style={{ textAlign: 'center', padding: '40px' }}>
          <p>Your cart is empty</p>
          <button onClick={() => navigate('/')} style={{ padding: '10px 20px', backgroundColor: '#007bff', color: 'white', border: 'none', borderRadius: '4px' }}>
            Continue Shopping
          </button>
        </div>
      ) : (
        <>
          {items.map(item => (
            <div key={item.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '15px', border: '1px solid #ddd', borderRadius: '8px', marginBottom: '10px' }}>
              <div>
                <h4>{item.name}</h4>
                <p>${item.price}</p>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                <button onClick={() => updateQuantity(item.id, item.quantity - 1)} style={{ padding: '5px 10px', backgroundColor: '#dc3545', color: 'white', border: 'none', borderRadius: '4px' }}>-</button>
                <span>{item.quantity}</span>
                <button onClick={() => updateQuantity(item.id, item.quantity + 1)} style={{ padding: '5px 10px', backgroundColor: '#28a745', color: 'white', border: 'none', borderRadius: '4px' }}>+</button>
              </div>
            </div>
          ))}
          
          <div style={{ textAlign: 'right', marginTop: '20px', padding: '20px', backgroundColor: '#f8f9fa', borderRadius: '8px' }}>
            <h3>Total: ${total.toFixed(2)}</h3>
            <button onClick={checkout} style={{ padding: '15px 30px', backgroundColor: '#007bff', color: 'white', border: 'none', borderRadius: '4px', fontSize: '16px', cursor: 'pointer' }}>
              Proceed to Checkout
            </button>
          </div>
        </>
      )}
    </div>
  );
};

export default CartPage;