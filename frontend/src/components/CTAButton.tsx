import React from 'react';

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

interface CTAButtonProps {
  variant: VariantConfig;
  onClick: () => void;
  disabled?: boolean;
  isProcessing?: boolean;
}

const CTAButton: React.FC<CTAButtonProps> = ({
  variant,
  onClick,
  disabled = false,
  isProcessing = false,
}) => {
  const getButtonText = () => {
    if (isProcessing) {
      return '✅ Added to Cart!';
    }

    switch (variant.id) {
      case 'A':
        return 'Buy Now';
      case 'B':
        return 'Buy Now 🛒';
      case 'C':
        return 'Buy Now - Free Shipping!';
      default:
        return variant.config.ctaButton.text;
    }
  };

  const getButtonStyle = () => {
    const { ctaButton, layout } = variant.config;

    const baseStyle = {
      backgroundColor: disabled || isProcessing ? '#6c757d' : ctaButton.color,
      color: 'white',
      border: 'none',
      borderRadius: '6px',
      cursor: disabled ? 'not-allowed' : 'pointer',
      fontWeight: 'bold' as const,
      transition: 'all 0.3s ease',
      minWidth: '200px',
      margin: '20px 0',
      opacity: disabled ? 0.7 : 1,
      transform: isProcessing ? 'scale(0.98)' : 'scale(1)',
    };

    // Size-specific styles
    switch (layout.buttonSize) {
      case 'large':
        return {
          ...baseStyle,
          padding: '16px 32px',
          fontSize: '18px',
          minWidth: '250px',
        };
      case 'small':
        return {
          ...baseStyle,
          padding: '8px 16px',
          fontSize: '14px',
          minWidth: '150px',
        };
      case 'medium':
      default:
        return {
          ...baseStyle,
          padding: '12px 24px',
          fontSize: '16px',
        };
    }
  };

  const handleClick = () => {
    if (!disabled && !isProcessing) {
      onClick();
    }
  };

  return (
    <button
      className={`cta-button variant-${variant.id}`}
      style={getButtonStyle()}
      onClick={handleClick}
      disabled={disabled || isProcessing}
      data-variant={variant.id}
      data-experiment={variant.experimentId}
    >
      {getButtonText()}
    </button>
  );
};

export default CTAButton;
