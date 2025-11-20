# A/B Testing Engine - Frontend

React TypeScript application demonstrating AI-powered A/B testing with real-time variant assignment, comprehensive event tracking, and analytics dashboard.

## Features

- **AI-Powered Product Demo**: Interactive product page with intelligent variant selection
- **Real-time Analytics Dashboard**: Live experiment metrics and performance data
- **SDK Context Integration**: Proper SDK initialization and state management
- **Comprehensive Event Tracking**: All user interactions tracked with variant context
- **Multi-page Flow**: Product → Cart → Checkout conversion funnel
- **Responsive Design**: Optimized for desktop, tablet, and mobile devices
- **TypeScript**: Full type safety with comprehensive type definitions

## Tech Stack

- **React 18** - Modern React with hooks and concurrent features
- **TypeScript** - Type-safe development
- **Webpack** - Build tool and development server
- **React Router** - Client-side routing
- **A/B Testing SDK** - Custom SDK with AI-powered variant selection
- **Jest** - Unit testing framework

## Project Structure

```
frontend/
├── src/
│   ├── components/          # React components
│   │   ├── ProductPage.tsx  # Main product demo with A/B testing
│   │   ├── CartPage.tsx     # Shopping cart with event tracking
│   │   ├── CheckoutPage.tsx # Checkout flow with conversion tracking
│   │   ├── Dashboard.tsx    # Analytics dashboard
│   │   ├── AnalyticsPage.tsx # Detailed analytics view
│   │   └── CTAButton.tsx    # A/B tested CTA component
│   ├── contexts/           # React contexts
│   │   └── SDKContext.tsx  # SDK initialization and state management
│   ├── hooks/              # Custom React hooks
│   ├── services/           # API service layer
│   ├── App.tsx             # Main application with SDK provider
│   ├── main.tsx            # Application entry point
│   └── index.css           # Global styles
├── public/                 # Static assets
├── package.json            # Dependencies and scripts
├── webpack.config.cjs      # Webpack configuration
└── tsconfig.json           # TypeScript configuration
```

## Getting Started

### Prerequisites

- Node.js 18+
- Backend API running on port 8000
- AWS credentials configured (for AI features)

### Installation

1. **Install dependencies**:

   ```bash
   npm install
   ```

2. **Configure environment**:

   ```bash
   # Create .env file
   REACT_APP_API_ENDPOINT=http://localhost:8000
   REACT_APP_EXPERIMENT_ID=exp-0b52459a
   ```

3. **Start development server**:

   ```bash
   npm run dev
   ```

4. **Open browser**: Navigate to http://localhost:3000

## SDK Integration

### Context-Based Architecture

The application uses React Context for proper SDK initialization:

```typescript
// App.tsx - SDK Provider Setup
import { SDKProvider } from './contexts/SDKContext';

function App() {
  return (
    <SDKProvider>
      <Router>{/* App components */}</Router>
    </SDKProvider>
  );
}
```

### Component Usage Pattern

```typescript
// ProductPage.tsx - Component Integration
import { useSDK } from '../contexts/SDKContext';

const ProductPage: React.FC = () => {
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
        // Apply variant configuration
      }
    };

    initVariant();
  }, [isInitialized, sdk]);

  const handleClick = () => {
    sdk.trackEvent('button_clicked', {
      elementId: 'cta-button',
      experimentId: currentVariant?.experimentId,
      variantId: currentVariant?.variantId,
    });
  };
};
```

## Event Tracking Implementation

### Comprehensive Event Coverage

| Page             | Events Tracked                                                                               | Variant Context |
| ---------------- | -------------------------------------------------------------------------------------------- | --------------- |
| **ProductPage**  | `page_visited`, `product_viewed`, `button_clicked`, `add_to_cart`, `conversion`, `page_exit` | ✅ All events   |
| **CartPage**     | `page_visited`, `add_to_cart` (remove), `conversion`                                         | ✅ All events   |
| **CheckoutPage** | `page_visited`, `purchase_completed`                                                         | ✅ All events   |
| **Dashboard**    | `page_visited`                                                                               | ✅ All events   |

### Event Flow Example

```typescript
// 1. Page Load
sdk.trackPageVisit(window.location.href, experimentId);

// 2. Product Interaction (2s delay)
sdk.trackProductView('product-id', experimentId, variantId);

// 3. CTA Click
sdk.trackEvent('button_clicked', {
  elementId: 'cta-button',
  experimentId,
  variantId,
});

// 4. Add to Cart (500ms delay)
sdk.trackEvent('add_to_cart', {
  action: 'add',
  productId: 'product-id',
  experimentId,
  variantId,
});

// 5. Navigation (1.5s delay)
sdk.trackEvent('page_exit', {
  destination: '/cart',
  experimentId,
  variantId,
});
```

## A/B Testing Variants

The application demonstrates three variants:

- **Variant A**: Default "Buy Now" button
- **Variant B**: "Buy Now 🛒" with emoji
- **Variant C**: "Buy Now - Free Shipping!" with incentive

Each variant is tracked with full context for proper attribution.

## Development

### Available Scripts

- `npm run dev` - Start development server with hot reload
- `npm run build` - Build production bundle
- `npm run preview` - Preview production build
- `npm run lint` - Run ESLint
- `npm run test` - Run unit tests

### Environment Variables

```bash
# .env
REACT_APP_API_ENDPOINT=http://localhost:8000
REACT_APP_EXPERIMENT_ID=exp-0b52459a
REACT_APP_ENVIRONMENT=development
```

### Adding New Pages

1. Create component in `src/components/`
2. Add route in `App.tsx`
3. Integrate SDK context with `useSDK()`
4. Implement event tracking with variant context

```typescript
// NewPage.tsx
const NewPage: React.FC = () => {
  const { isInitialized, sdk, currentVariant } = useSDK();

  useEffect(() => {
    if (isInitialized) {
      sdk.trackPageVisit(window.location.href, currentVariant?.experimentId);
    }
  }, [isInitialized, sdk, currentVariant]);

  const handleAction = () => {
    sdk.trackEvent('custom_action', {
      experimentId: currentVariant?.experimentId,
      variantId: currentVariant?.variantId,
    });
  };
};
```

## Testing

### SDK Integration Tests

```typescript
// __tests__/sdk-integration.test.tsx
import { render, screen, waitFor } from '@testing-library/react';
import { SDKProvider } from '../contexts/SDKContext';
import ProductPage from '../components/ProductPage';

test('SDK initializes and tracks events', async () => {
  render(
    <SDKProvider>
      <ProductPage />
    </SDKProvider>
  );

  await waitFor(() => {
    expect(screen.getByText(/Variant:/)).toBeInTheDocument();
  });
});
```

### Event Tracking Tests

```typescript
// Mock SDK for testing
vi.mock('ab-testing-engine-sdk', () => ({
  abTestingSDK: {
    init: vi.fn(),
    getVariant: vi.fn().mockResolvedValue({ id: 'A', experimentId: 'test' }),
    trackEvent: vi.fn(),
    trackPageVisit: vi.fn(),
  },
}));
```

## Build and Deployment

### Production Build

```bash
npm run build
```

### Deployment with Environment Variables

```bash
# Production environment
REACT_APP_API_ENDPOINT=https://your-api-gateway.amazonaws.com/prod
REACT_APP_EXPERIMENT_ID=prod-experiment-id
REACT_APP_ENVIRONMENT=production
```

## Troubleshooting

### Common Issues

1. **SDK Not Initialized**

   - Check console for "SDK not initialized" warnings
   - Ensure `SDKProvider` wraps your app
   - Verify `isInitialized` state before SDK calls

2. **Events Not Tracked**

   - Check browser Network tab for API calls
   - Verify backend is running on correct port
   - Check variant context is properly passed

3. **Variant Assignment Failed**
   - Check backend logs for DynamoDB table errors
   - Verify AWS credentials and permissions
   - Check experiment configuration

### Debug Mode

```typescript
// Enable debug logging
console.log('SDK Status:', sdk.getStatus());
console.log('Current Variant:', currentVariant);
```

## Performance Considerations

- SDK initialization happens once at app startup
- Events are queued and batched for efficiency
- Variant assignment is cached per session
- Automatic retry logic for failed requests

## Browser Support

- Modern browsers with ES6+ support
- Automatic device detection and optimization
- Mobile-responsive design
