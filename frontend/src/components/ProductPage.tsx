import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSDK } from '../contexts/SDKContext';
import CTAButton from './CTAButton';

// SDK types
interface VariantConfig {
  id: 'A' | 'B' | 'C';
  experimentId: string;
  config: {
    ctaButton: {
      text: string;
      color: string;
      hasEmoji: boolean;
    };
    messaging: {
      showFreeShipping: boolean;
      incentiveText?: string;
    };
    layout: {
      buttonSize: 'small' | 'medium' | 'large';
      position: 'top' | 'bottom' | 'sticky';
    };
  };
}

const ProductPage: React.FC = () => {
  const navigate = useNavigate();
  const { isInitialized, sdk, currentVariant, setCurrentVariant } = useSDK();
  const [variant, setVariant] = useState<VariantConfig | null>(null);
  const [loading, setLoading] = useState(true);
  const [addedToCart, setAddedToCart] = useState(false);
  const [purchased, setPurchased] = useState(false);

  const status = sdk.getStatus();

  const experimentId = process.env.REACT_APP_EXPERIMENT_ID || 'exp-0b52459a';

  useEffect(() => {
    if (!isInitialized) return;

    // Check if we already have a variant for this experiment
    if (currentVariant?.experimentId === experimentId) {
      // Use existing variant
      const variantConfig: VariantConfig = {
        id: currentVariant.variantId as 'A' | 'B' | 'C',
        experimentId: currentVariant.experimentId,
        config: {
          ctaButton: {
            text: 'Buy Now',
            color: '#007bff',
            hasEmoji: currentVariant.variantId === 'B',
          },
          messaging: {
            showFreeShipping: currentVariant.variantId === 'C',
            incentiveText:
              currentVariant.variantId === 'C'
                ? 'Free shipping on all orders!'
                : undefined,
          },
          layout: {
            buttonSize: 'medium',
            position: 'bottom',
          },
        },
      };
      setVariant(variantConfig);
      setLoading(false);
      return;
    }

    // Initialize and get variant only if not cached
    const initializeVariant = async () => {
      try {
        console.log('Initializing variant for experiment:', experimentId);
        console.log('SDK status:', sdk.getStatus());

        // Get variant assignment
        const assignedVariant = await sdk.getVariant(experimentId);
        console.log('Assigned variant:', assignedVariant);

        if (assignedVariant) {
          // Transform SDK response to expected format
          const variantConfig: VariantConfig = {
            id: assignedVariant.id as 'A' | 'B' | 'C',
            experimentId: assignedVariant.experimentId,
            config: {
              ctaButton: {
                text: assignedVariant.config.cta_text || 'Buy Now',
                color: '#007bff',
                hasEmoji: assignedVariant.id === 'B',
              },
              messaging: {
                showFreeShipping: assignedVariant.id === 'C',
                incentiveText:
                  assignedVariant.id === 'C'
                    ? 'Free shipping on all orders!'
                    : undefined,
              },
              layout: {
                buttonSize: 'medium',
                position: 'bottom',
              },
            },
          };
          setVariant(variantConfig);
          setCurrentVariant({
            experimentId: variantConfig.experimentId,
            variantId: variantConfig.id,
          });

          // Track page visit only once after getting variant
          sdk.trackPageVisit(window.location.href, variantConfig.experimentId);

          // Track product view after a short delay
          setTimeout(() => {
            sdk.trackProductView(
              'premium-headphones-001',
              variantConfig.experimentId,
              variantConfig.id
            );
          }, 2000);
        } else {
          throw new Error('No variant returned from SDK');
        }
      } catch (error) {
        console.error('Failed to get variant:', error);
        // Fallback to variant B
        const fallbackVariant: VariantConfig = {
          id: 'B',
          experimentId,
          config: {
            ctaButton: { text: 'Buy Now 🛒', color: '#007bff', hasEmoji: true },
            messaging: { showFreeShipping: false },
            layout: { buttonSize: 'medium', position: 'bottom' },
          },
        };
        setVariant(fallbackVariant);
        setCurrentVariant({ experimentId, variantId: 'B' });
      } finally {
        setLoading(false);
      }
    };

    initializeVariant();
  }, [isInitialized, experimentId, sdk, currentVariant]);

  const handleCTAClick = () => {
    if (!variant) return;

    // Track button click
    sdk.trackEvent('button_clicked', {
      elementId: 'cta-button',
      experimentId: variant.experimentId,
      variantId: variant.id,
    });

    // Simulate add to cart
    setAddedToCart(true);

    // Track add to cart event
    setTimeout(() => {
      sdk.trackEvent('add_to_cart', {
        action: 'add',
        productId: 'premium-headphones-001',
        experimentId: variant.experimentId,
        variantId: variant.id,
      });
    }, 500);

    // Navigate to cart page after brief delay
    setTimeout(() => {
      sdk.trackEvent('page_exit', {
        destination: '/cart',
        experimentId: variant.experimentId,
        variantId: variant.id,
      });
      navigate('/cart');
    }, 1500);
  };

  if (loading) {
    return (
      <div className="product-page">
        <div
          className="loading"
          style={{ padding: '40px', textAlign: 'center' }}
        >
          <div style={{ fontSize: '18px', marginBottom: '10px' }}>🔄</div>
          <p>Loading optimal experience...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="product-page">
      <div
        className="variant-indicator"
        style={{
          textAlign: 'center',
          marginBottom: '20px',
          padding: '10px',
          backgroundColor: '#f8f9fa',
          borderRadius: '4px',
        }}
      >
        <small style={{ color: '#666', fontSize: '12px' }}>
          Variant: <strong>{variant?.id}</strong> | User: {status.userId} |
          Session: {status.sessionId.slice(-8)}
        </small>
      </div>

      <h2>Premium Headphones</h2>
      <p>
        Experience crystal-clear audio with our premium wireless headphones.
      </p>

      <div className="product-image">
        <div
          style={{
            width: '300px',
            height: '200px',
            backgroundColor: '#ddd',
            margin: '20px auto',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            borderRadius: '8px',
            fontSize: '48px',
          }}
        >
          🎧
        </div>
      </div>

      <div className="product-details">
        <p>
          <strong>Price:</strong> $199.99
        </p>
        <p>
          <strong>Features:</strong> Noise cancellation, 30-hour battery,
          Bluetooth 5.0
        </p>

        {variant?.config.messaging.showFreeShipping && (
          <div
            className="free-shipping-banner"
            style={{
              backgroundColor: '#d4edda',
              color: '#155724',
              padding: '12px',
              borderRadius: '6px',
              margin: '15px 0',
              border: '1px solid #c3e6cb',
              fontWeight: 'bold',
            }}
          >
            🚚{' '}
            {variant.config.messaging.incentiveText ||
              'Free shipping on all orders!'}
          </div>
        )}
      </div>

      <div
        className="cta-section"
        style={{ textAlign: 'center', margin: '30px 0' }}
      >
        {variant && (
          <CTAButton
            variant={variant}
            onClick={handleCTAClick}
            isProcessing={addedToCart}
          />
        )}

        {addedToCart && (
          <div
            style={{ marginTop: '10px', color: '#28a745', fontWeight: 'bold' }}
          >
            <small>Item added to cart successfully!</small>
            <button
              onClick={() => {
                if (variant) {
                  sdk.trackConversion(
                    'purchase',
                    199.99,
                    variant.experimentId,
                    variant.id
                  );
                }
                setPurchased(true);
                setTimeout(() => setPurchased(false), 3000);
              }}
              style={{
                marginLeft: '10px',
                padding: '5px 10px',
                backgroundColor: '#28a745',
                color: 'white',
                border: 'none',
                borderRadius: '4px',
                cursor: 'pointer',
              }}
            >
              Complete Purchase
            </button>
          </div>
        )}

        {purchased && (
          <div
            style={{ marginTop: '10px', color: '#dc3545', fontWeight: 'bold' }}
          >
            <small>🎉 Purchase completed! Thank you!</small>
          </div>
        )}
      </div>

      <div
        className="variant-info"
        style={{
          marginTop: '40px',
          padding: '20px',
          backgroundColor: '#f8f9fa',
          borderRadius: '8px',
          fontSize: '14px',
          color: '#666',
        }}
      >
        <h4 style={{ marginBottom: '15px', color: '#333' }}>
          A/B Test Variants:
        </h4>
        <div style={{ textAlign: 'left', maxWidth: '500px', margin: '0 auto' }}>
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: '1fr 1fr 1fr',
              gap: '15px',
              marginBottom: '20px',
            }}
          >
            <div
              style={{
                padding: '10px',
                backgroundColor: variant?.id === 'A' ? '#e3f2fd' : 'white',
                border:
                  variant?.id === 'A' ? '2px solid #2196f3' : '1px solid #ddd',
                borderRadius: '6px',
              }}
            >
              <strong>Variant A</strong>
              <br />
              Default CTA
              <br />
              "Buy Now"
            </div>
            <div
              style={{
                padding: '10px',
                backgroundColor: variant?.id === 'B' ? '#e8f5e8' : 'white',
                border:
                  variant?.id === 'B' ? '2px solid #4caf50' : '1px solid #ddd',
                borderRadius: '6px',
              }}
            >
              <strong>Variant B</strong>
              <br />
              CTA with emoji
              <br />
              "Buy Now 🛒"
            </div>
            <div
              style={{
                padding: '10px',
                backgroundColor: variant?.id === 'C' ? '#ffebee' : 'white',
                border:
                  variant?.id === 'C' ? '2px solid #f44336' : '1px solid #ddd',
                borderRadius: '6px',
              }}
            >
              <strong>Variant C</strong>
              <br />
              Free shipping
              <br />
              "Buy Now - Free Shipping!"
            </div>
          </div>
        </div>
        <div style={{ marginTop: '15px', textAlign: 'center' }}>
          <small>
            Currently showing: <strong>Variant {variant?.id}</strong>
          </small>
          <div
            style={{
              marginTop: '10px',
              display: 'flex',
              gap: '10px',
              justifyContent: 'center',
              flexWrap: 'wrap',
            }}
          >
            <button
              onClick={() => {
                setCurrentVariant(null);
                sessionStorage.removeItem('currentVariant');
                sessionStorage.removeItem('testUserId');
                sdk.clearVariantCache();
                window.location.reload();
              }}
              style={{
                padding: '5px 10px',
                fontSize: '12px',
                backgroundColor: '#6c757d',
                color: 'white',
                border: 'none',
                borderRadius: '4px',
                cursor: 'pointer',
              }}
            >
              🔄 Refresh Variant
            </button>
            <button
              onClick={() => {
                const userId = prompt('Enter User ID (user_01 to user_10):');
                if (userId) {
                  sessionStorage.removeItem('currentVariant');
                  sessionStorage.setItem('testUserId', userId);
                  window.location.reload();
                }
              }}
              style={{
                padding: '5px 10px',
                fontSize: '12px',
                backgroundColor: '#28a745',
                color: 'white',
                border: 'none',
                borderRadius: '4px',
                cursor: 'pointer',
              }}
            >
              👤 Test User
            </button>
            <button
              onClick={() => navigate('/analytics')}
              style={{
                padding: '5px 10px',
                fontSize: '12px',
                backgroundColor: '#007bff',
                color: 'white',
                border: 'none',
                borderRadius: '4px',
                cursor: 'pointer',
              }}
            >
              📊 Analyze Performance
            </button>

            <button
              onClick={() => {
                sdk.trackEvent('page_exit', {
                  destination: '/cart',
                  experimentId: variant?.experimentId,
                  variantId: variant?.id,
                });
                navigate('/cart');
              }}
              style={{
                padding: '5px 10px',
                fontSize: '12px',
                backgroundColor: '#ffc107',
                color: 'black',
                border: 'none',
                borderRadius: '4px',
                cursor: 'pointer',
              }}
            >
              🛒 View Cart
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ProductPage;
