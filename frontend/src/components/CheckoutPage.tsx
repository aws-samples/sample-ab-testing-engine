import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSDK } from '../contexts/SDKContext';

const CheckoutPage: React.FC = () => {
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
    return (
      <div style={{ padding: '40px', textAlign: 'center' }}>
        <h2>🎉 Order Complete!</h2>
        <p>Thank you for your purchase. You will be redirected shortly.</p>
      </div>
    );
  }

  return (
    <div style={{ padding: '20px', maxWidth: '500px', margin: '0 auto' }}>
      <h2>Checkout</h2>
      
      <div style={{ marginBottom: '20px', padding: '15px', backgroundColor: '#f8f9fa', borderRadius: '8px' }}>
        <h4>Order Summary</h4>
        <div style={{ display: 'flex', justifyContent: 'space-between' }}>
          <span>Premium Headphones</span>
          <span>$199.99</span>
        </div>
        <hr />
        <div style={{ display: 'flex', justifyContent: 'space-between', fontWeight: 'bold' }}>
          <span>Total</span>
          <span>$199.99</span>
        </div>
      </div>

      <form style={{ display: 'flex', flexDirection: 'column', gap: '15px' }}>
        <input type="email" placeholder="Email" style={{ padding: '10px', border: '1px solid #ddd', borderRadius: '4px' }} />
        <input type="text" placeholder="Full Name" style={{ padding: '10px', border: '1px solid #ddd', borderRadius: '4px' }} />
        <input type="text" placeholder="Address" style={{ padding: '10px', border: '1px solid #ddd', borderRadius: '4px' }} />
        <input type="text" placeholder="Card Number" style={{ padding: '10px', border: '1px solid #ddd', borderRadius: '4px' }} />
        
        <button 
          type="button"
          onClick={completePurchase}
          disabled={processing}
          style={{ 
            padding: '15px', 
            backgroundColor: processing ? '#6c757d' : '#28a745', 
            color: 'white', 
            border: 'none', 
            borderRadius: '4px', 
            fontSize: '16px',
            cursor: processing ? 'not-allowed' : 'pointer'
          }}
        >
          {processing ? 'Processing...' : 'Complete Purchase'}
        </button>
      </form>
    </div>
  );
};

export default CheckoutPage;