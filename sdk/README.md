# A/B Testing SDK

A lightweight JavaScript/TypeScript SDK for AI-powered A/B testing with intelligent variant selection and comprehensive event tracking.

## Features

- **AI-Powered Variant Selection**: Uses Amazon Bedrock for intelligent variant assignment based on user behavior
- **Real-time Event Tracking**: Comprehensive event collection with automatic retry logic
- **Personalization Engine**: Learns from user behavior to optimize variant selection
- **Session Management**: Automatic user and session ID generation with persistence
- **Event Queuing**: Reliable event delivery with offline support
- **Behavioral Tracking**: Automatic scroll depth, engagement scoring, and conversion likelihood
- **TypeScript Support**: Full type safety with comprehensive type definitions

## Installation

```bash
npm install ab-testing-sdk
```

## Quick Start with React Context

```typescript
// App.tsx
import { SDKProvider } from './contexts/SDKContext';

function App() {
  return <SDKProvider>{/* Your app components */}</SDKProvider>;
}

// Component usage
import { useSDK } from '../contexts/SDKContext';

function ProductPage() {
  const { isInitialized, sdk, currentVariant } = useSDK();

  useEffect(() => {
    if (!isInitialized) return;

    const getVariant = async () => {
      const variant = await sdk.getVariant('experiment-id');
      // Apply variant configuration
    };

    getVariant();
  }, [isInitialized, sdk]);

  const handleClick = () => {
    sdk.trackEvent('button_clicked', {
      elementId: 'cta-button',
      experimentId: currentVariant?.experimentId,
      variantId: currentVariant?.variantId,
    });
  };
}
```

## Direct SDK Usage

```javascript
import { abTestingSDK } from 'ab-testing-sdk';

// Initialize the SDK
abTestingSDK.init({
  apiEndpoint: 'http://localhost:8000',
});

// Get AI-powered variant assignment
const variant = await abTestingSDK.getVariant('experiment-id');

// Track events with variant context
abTestingSDK.trackEvent('button_clicked', {
  elementId: 'cta-button',
  experimentId: variant.experimentId,
  variantId: variant.id,
});

abTestingSDK.trackPageVisit(window.location.href, variant.experimentId);
abTestingSDK.trackProductView('product-123', variant.experimentId, variant.id);
abTestingSDK.trackConversion(
  'purchase',
  199.99,
  variant.experimentId,
  variant.id
);
```

## API Reference

### Initialization

#### `init(config: SDKConfig)`

```typescript
interface SDKConfig {
  apiEndpoint: string;
  userId?: string;
  sessionId?: string;
  retryAttempts?: number; // default: 3
  retryDelay?: number; // default: 1000ms
  queueSize?: number; // default: 100
}
```

### AI-Powered Variant Selection

#### `getVariant(experimentId: string): Promise<VariantConfig | null>`

Returns AI-selected variant based on user context and behavior patterns.

```typescript
interface VariantConfig {
  id: string;
  experimentId: string;
  config: Record<string, any>;
  confidence: number;
  reasoning: string;
}
```

### Event Tracking Methods

All methods support variant context (`experimentId`, `variantId`):

#### `trackEvent(eventType: EventType, context?: Record<string, any>)`

Generic event tracking with custom context.

#### `trackPageVisit(pageUrl?: string, experimentId?: string)`

Track page visits with automatic session management.

#### `trackProductView(productId: string, experimentId?: string, variantId?: string)`

Track product engagement with behavioral scoring.

#### `trackConversion(conversionType: string, value?: number, experimentId?: string, variantId?: string)`

Track conversion events with value attribution.

#### `trackCartInteraction(action: 'add' | 'remove' | 'view', productId?: string)`

Track e-commerce cart interactions.

### Behavioral Analytics

The SDK automatically tracks:

- **Scroll Depth**: 25%, 50%, 75% milestones
- **Engagement Scoring**: Real-time calculation based on interactions
- **Conversion Likelihood**: Dynamic prediction based on behavior
- **Session Analytics**: Time on site, page views, interaction patterns

### User Context Management

#### `setUserContext(context: Partial<UserContext>)`

```typescript
interface UserContext {
  sessionData: Record<string, any>;
  behaviorProfile: {
    engagementLevel: number;
    conversionLikelihood: number;
    attentionSpan: 'short' | 'medium' | 'long';
    visualPreference: string;
    interactionStyle: string;
  };
  sessionContext: {
    sessionDuration: number;
    pagesVisited: number;
    currentIntent: 'browsing' | 'researching' | 'converting';
    scrollDepth: number;
    engagementSignals: string[];
  };
}
```

## Event Types

| Event Type           | Description         | Context Data                                                      |
| -------------------- | ------------------- | ----------------------------------------------------------------- |
| `page_visited`       | Page navigation     | `pageUrl`, `experimentId`                                         |
| `product_viewed`     | Product engagement  | `productId`, `experimentId`, `variantId`                          |
| `button_clicked`     | CTA interactions    | `elementId`, `experimentId`, `variantId`                          |
| `add_to_cart`        | Cart interactions   | `action`, `productId`, `experimentId`, `variantId`                |
| `conversion`         | Purchase completion | `conversionType`, `value`, `experimentId`, `variantId`            |
| `purchase_completed` | Final purchase      | `orderId`, `amount`, `paymentMethod`, `experimentId`, `variantId` |
| `page_exit`          | Navigation events   | `destination`, `experimentId`, `variantId`                        |

## React Context Integration

### SDKContext Setup

```typescript
// contexts/SDKContext.tsx
interface SDKContextType {
  isInitialized: boolean;
  sdk: typeof abTestingSDK;
  currentVariant: { experimentId: string; variantId: string } | null;
  setCurrentVariant: (
    variant: { experimentId: string; variantId: string } | null
  ) => void;
}

export const SDKProvider: React.FC<{ children: React.ReactNode }> = ({
  children,
}) => {
  const [isInitialized, setIsInitialized] = useState(false);
  const [currentVariant, setCurrentVariant] = useState(null);

  useEffect(() => {
    abTestingSDK.init({
      apiEndpoint:
        process.env.REACT_APP_API_ENDPOINT || 'http://localhost:8000',
    });

    setTimeout(() => setIsInitialized(true), 100);
  }, []);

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
```

### Component Usage Pattern

```typescript
const { isInitialized, sdk, currentVariant, setCurrentVariant } = useSDK();

useEffect(() => {
  if (!isInitialized) return;

  const initVariant = async () => {
    const variant = await sdk.getVariant('experiment-id');
    if (variant) {
      setCurrentVariant({
        experimentId: variant.experimentId,
        variantId: variant.id,
      });
    }
  };

  initVariant();
}, [isInitialized, sdk]);
```

## AI Personalization Features

- **Behavioral Learning**: Adapts variant selection based on user interaction patterns
- **Real-time Optimization**: Continuously improves variant assignment accuracy
- **Context-Aware Selection**: Considers device, session, and behavioral signals
- **Confidence Scoring**: Provides confidence levels for variant assignments
- **Reasoning Transparency**: Explains why specific variants were selected

## Offline Support & Reliability

- **Event Queuing**: Local storage with automatic retry
- **Network Resilience**: Handles connection failures gracefully
- **Session Persistence**: Maintains state across browser sessions
- **Exponential Backoff**: Smart retry logic for failed requests

## Development

```bash
# Install dependencies
npm install

# Build SDK
npm run build

# Development mode
npm run dev

# Run tests
npm test

# Serve demos
npm run demo
```

## Demo File

- `personalization-demo.html` - AI personalization showcase

## Browser Support

- Modern browsers with ES6+ support
- Automatic device detection and optimization
- Mobile-first responsive design considerations
