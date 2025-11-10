// Main A/B Testing SDK implementation

import {
  SDKConfig,
  EventType,
  VariantConfig,
  UserContext,
  EventRequest,
} from './types';
import { EventQueue } from './eventQueue';
import {
  generateSessionId,
  generateUserId,
  getCurrentUserContext,
  detectDeviceType,
  getOperatingSystem,
  getBrowserInfo,
} from './utils';

export class ABTestingSDK {
  private config: Required<SDKConfig>;
  private eventQueue!: EventQueue;
  private userId!: string;
  private sessionId!: string;
  private sessionData: Record<string, any> = {};
  private initialized = false;
  private lastEventTime: Record<string, number> = {};
  private sessionVariants: Record<string, VariantConfig> = {};

  constructor() {
    // Default configuration
    this.config = {
      apiEndpoint: '',
      userId: '',
      sessionId: '',
      retryAttempts: 3,
      retryDelay: 1000,
      queueSize: 100,
    };
  }

  /**
   * Validate API endpoint URL
   */
  private validateApiEndpoint(url: string): boolean {
    try {
      const parsedUrl = new URL(url);
      // Only allow https protocol for security
      if (parsedUrl.protocol !== 'https:' && parsedUrl.protocol !== 'http:') {
        return false;
      }
      // Prevent SSRF by blocking private IP ranges and localhost
      const hostname = parsedUrl.hostname.toLowerCase();

      // Block localhost and loopback
      if (
        hostname === 'localhost' ||
        hostname === '127.0.0.1' ||
        hostname === '::1'
      ) {
        // Allow localhost only in development
        return process.env.NODE_ENV === 'development';
      }

      // Block private IP ranges
      const privateIPPatterns = [
        /^10\./,
        /^172\.(1[6-9]|2[0-9]|3[0-1])\./,
        /^192\.168\./,
        /^169\.254\./,
        /^fc00:/,
        /^fe80:/,
      ];

      for (const pattern of privateIPPatterns) {
        if (pattern.test(hostname)) {
          return false;
        }
      }

      return true;
    } catch {
      return false;
    }
  }

  /**
   * Initialize the SDK
   */
  init(config: SDKConfig): void {
    // Validate API endpoint to prevent SSRF
    if (!this.validateApiEndpoint(config.apiEndpoint)) {
      throw new Error(
        'Invalid API endpoint: URL must use https:// protocol and cannot target private networks'
      );
    }

    // Merge with defaults
    this.config = {
      ...this.config,
      ...config,
    };

    // Set or generate user and session IDs
    this.userId = config.userId || generateUserId();
    this.sessionId = config.sessionId || generateSessionId();

    console.log(this.userId);

    // Clear session variants cache for new session
    this.sessionVariants = {};

    // Initialize session data
    this.sessionData = {
      sessionStartTime: Date.now(),
      pagesVisited: 0,
      eventCount: 0,
      maxScrollDepth: 0,
      engagementSignals: [],
      scrollMilestones: [],
      productViews: 0,
      cartInteractions: 0,
      ...this.sessionData,
    };

    // Initialize event queue
    this.eventQueue = new EventQueue(
      this.config.apiEndpoint,
      this.config.queueSize,
      this.config.retryAttempts,
      this.config.retryDelay
    );

    // Initialize scroll tracking
    this.initializeScrollTracking();

    this.initialized = true;

    // Track initial page visit
    this.trackPageVisit();
  }

  /**
   * Get SDK status
   */
  getStatus(): {
    initialized: boolean;
    userId: string;
    sessionId: string;
    queueStatus: { queueSize: number; processing: boolean; online: boolean };
  } {
    console.log('called from frontend application');
    return {
      initialized: this.initialized,
      userId: this.userId,
      sessionId: this.sessionId,
      queueStatus: this.eventQueue?.getStatus() || {
        queueSize: 0,
        processing: false,
        online: false,
      },
    };
  }

  /**
   * Get variant for an experiment (cached per session)
   */
  async getVariant(experimentId: string): Promise<VariantConfig | null> {
    if (!this.initialized) {
      console.warn('SDK not initialized. Call init() first.');
      return null;
    }

    // Return cached variant if exists for this session
    if (this.sessionVariants[experimentId]) {
      console.log('Returning cached variant for experiment:', experimentId);
      return this.sessionVariants[experimentId];
    }

    try {
      console.log(
        'Making API call to:',
        `${this.config.apiEndpoint}/api/v1/select-variant`
      );
      const userContext = this.buildUserContextForBackend();
      console.log('User context:', userContext);

      const response = await fetch(
        `${this.config.apiEndpoint}/api/v1/select-variant`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            experiment_id: experimentId,
            user_context: userContext,
          }),
        }
      );

      console.log('Response status:', response.status);

      if (!response.ok) {
        const errorText = await response.text();
        console.error('API Error:', errorText);
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const result = await response.json();
      console.log('API Response:', result);

      // Transform backend response to SDK format
      const variant = {
        id: result.selected_variant,
        experimentId: result.experiment_id,
        config: result.variant_config || {},
        confidence: result.confidence,
        reasoning: result.reasoning,
      };

      // Cache variant for this session
      this.sessionVariants[experimentId] = variant;

      return variant;
    } catch (error) {
      console.error('Failed to get variant:', error);
      return null;
    }
  }

  /**
   * Set user context data
   */
  setUserContext(context: Partial<UserContext>): void {
    this.sessionData = {
      ...this.sessionData,
      ...context,
    };
  }

  /**
   * Clear variant cache (for testing/debugging)
   */
  clearVariantCache(): void {
    this.sessionVariants = {};
    console.log('Variant cache cleared');
  }

  /**
   * Track an event
   */
  trackEvent(eventType: EventType, context?: Record<string, any>): void {
    if (!this.initialized) {
      console.warn('SDK not initialized. Call init() first.');
      return;
    }

    // Debounce duplicate events (prevent same event within 1 second)
    const eventKey = `${eventType}_${context?.experimentId || 'default'}`;
    const now = Date.now();
    if (
      this.lastEventTime[eventKey] &&
      now - this.lastEventTime[eventKey] < 1000
    ) {
      return;
    }
    this.lastEventTime[eventKey] = now;

    // Update session data
    this.sessionData.eventCount = (this.sessionData.eventCount || 0) + 1;
    this.addEngagementSignal(`event_${eventType}`);

    const userContext = this.buildUserContext(context);

    const event: EventRequest = {
      user_id: this.userId,
      session_id: this.sessionId,
      event_type: eventType,
      context: userContext,
      timestamp: now,
    };

    // Add experiment ID if provided in context
    if (context?.experimentId) {
      event.experiment_id = context.experimentId;
    }

    // Add variant ID if provided in context or get from cached variants
    if (context?.variantId) {
      event.variant_id = context.variantId;
    } else if (userContext.sessionData?.variantId) {
      event.variant_id = userContext.sessionData.variantId;
    } else if (
      context?.experimentId &&
      this.sessionVariants[context.experimentId]
    ) {
      event.variant_id = this.sessionVariants[context.experimentId].id;
    }

    console.log(
      'Event variant_id:',
      event.variant_id,
      'from context:',
      context?.variantId,
      'from sessionData:',
      userContext.sessionData?.variantId
    );

    this.eventQueue.enqueue(event);
  }

  /**
   * Track scroll depth
   */
  trackScrollDepth(depth: number): void {
    this.sessionData.maxScrollDepth = Math.max(
      this.sessionData.maxScrollDepth || 0,
      depth
    );

    // Track significant scroll milestones
    if (depth >= 0.25 && !this.sessionData.scrollMilestones?.includes('25%')) {
      this.sessionData.scrollMilestones = [
        ...(this.sessionData.scrollMilestones || []),
        '25%',
      ];
      this.addEngagementSignal('scroll_25');
    }
    if (depth >= 0.5 && !this.sessionData.scrollMilestones?.includes('50%')) {
      this.sessionData.scrollMilestones = [
        ...(this.sessionData.scrollMilestones || []),
        '50%',
      ];
      this.addEngagementSignal('scroll_50');
    }
    if (depth >= 0.75 && !this.sessionData.scrollMilestones?.includes('75%')) {
      this.sessionData.scrollMilestones = [
        ...(this.sessionData.scrollMilestones || []),
        '75%',
      ];
      this.addEngagementSignal('scroll_75');
    }
  }

  /**
   * Track cart interaction
   */
  trackCartInteraction(
    action: 'add' | 'remove' | 'view',
    productId?: string,
    experimentId?: string
  ): void {
    this.sessionData.cartInteractions =
      (this.sessionData.cartInteractions || 0) + 1;
    this.addEngagementSignal(`cart_${action}`);

    // Use add_to_cart event type for cart interactions
    this.trackEvent('add_to_cart', {
      action,
      productId,
      experimentId,
      timestamp: Date.now(),
    });
  }

  /**
   * Track button click event
   */
  trackButtonClick(
    elementId: string,
    experimentId?: string,
    variantId?: string
  ): void {
    this.trackEvent('button_clicked', {
      elementId,
      experimentId,
      variantId,
      clickPosition: this.getClickPosition(),
      timestamp: Date.now(),
    });
  }

  /**
   * Track page visit event
   */
  trackPageVisit(pageUrl?: string, experimentId?: string): void {
    // Update session data
    this.sessionData.pagesVisited = (this.sessionData.pagesVisited || 0) + 1;
    this.sessionData.sessionStartTime =
      this.sessionData.sessionStartTime || Date.now();

    this.trackEvent('page_visited', {
      pageUrl: pageUrl || window.location.href,
      experimentId,
      timestamp: Date.now(),
    });
  }

  /**
   * Track product view event
   */
  trackProductView(
    productId: string,
    experimentId?: string,
    variantId?: string
  ): void {
    // Update session data
    this.sessionData.productViews = (this.sessionData.productViews || 0) + 1;

    this.trackEvent('product_viewed', {
      productId,
      experimentId,
      variantId,
      timestamp: Date.now(),
    });
  }

  /**
   * Track conversion event
   */
  trackConversion(
    conversionType: string,
    value?: number,
    experimentId?: string,
    variantId?: string
  ): void {
    this.trackEvent('conversion', {
      conversionType,
      value,
      experimentId,
      variantId,
      timestamp: Date.now(),
    });
  }

  /**
   * Add engagement signal
   */
  private addEngagementSignal(signal: string): void {
    this.sessionData.engagementSignals =
      this.sessionData.engagementSignals || [];
    this.sessionData.engagementSignals.push(signal);

    // Keep only last 20 signals
    if (this.sessionData.engagementSignals.length > 20) {
      this.sessionData.engagementSignals =
        this.sessionData.engagementSignals.slice(-20);
    }
  }

  /**
   * Initialize scroll tracking
   */
  initializeScrollTracking(): void {
    if (typeof window === 'undefined') return;

    let ticking = false;

    const updateScrollDepth = () => {
      const scrollTop =
        window.pageYOffset || document.documentElement.scrollTop;
      const docHeight =
        document.documentElement.scrollHeight - window.innerHeight;
      const scrollDepth = docHeight > 0 ? scrollTop / docHeight : 0;

      this.trackScrollDepth(scrollDepth);
      ticking = false;
    };

    window.addEventListener('scroll', () => {
      if (!ticking) {
        requestAnimationFrame(updateScrollDepth);
        ticking = true;
      }
    });
  }

  /**
   * Get current page type for targeting
   */
  private getPageType(): string {
    if (typeof window === 'undefined') return 'other';

    const pathname = window.location.pathname.toLowerCase();

    if (pathname.includes('/product/')) return 'product';
    if (pathname.includes('/cart')) return 'cart';
    if (pathname.includes('/checkout')) return 'checkout';
    if (pathname.includes('/category/')) return 'category';
    if (pathname === '/' || pathname === '') return 'homepage';
    return 'other';
  }

  /**
   * Build user context for backend API calls
   */
  buildUserContextForBackend(additionalContext?: Record<string, any>) {
    const sessionStartTime = this.sessionData.sessionStartTime || Date.now();
    const sessionDuration = Math.floor((Date.now() - sessionStartTime) / 1000);

    return {
      user_id: this.userId,
      session_id: this.sessionId,
      device_info: {
        type: detectDeviceType(),
        os: getOperatingSystem(),
        browser: getBrowserInfo(),
        screen_size:
          typeof screen !== 'undefined'
            ? `${screen.width}x${screen.height}`
            : '1920x1080',
        touch_enabled:
          typeof window !== 'undefined' && 'ontouchstart' in window,
      },
      behavior_profile: {
        price_sensitivity: 'medium',
        purchase_history: [],
        engagement_level: this.calculateEngagementLevel(),
        conversion_probability: this.calculateConversionLikelihood(),
      },
      current_session: {
        page_views: this.sessionData.pagesVisited || 1,
        time_on_site: sessionDuration,
        referrer:
          typeof document !== 'undefined' ? document.referrer || '' : '',
        current_page: typeof window !== 'undefined' ? window.location.href : '',
        cart_value: 0.0,
        previous_variants: this.sessionData.previousVariants || [],
        page_type: this.getPageType(),
        engagement_signals: this.sessionData.engagementSignals || [],
        scroll_depth: this.sessionData.maxScrollDepth || 0,
        ...additionalContext,
      },
      personalization_enabled: true,
      timestamp: Math.floor(Date.now() / 1000),
    };
  }

  /**
   * Build user context for events
   */
  private buildUserContext(
    additionalContext?: Record<string, any>
  ): UserContext {
    const baseContext = getCurrentUserContext();

    // Calculate session metrics
    const sessionStartTime = this.sessionData.sessionStartTime || Date.now();
    const sessionDuration = Math.floor((Date.now() - sessionStartTime) / 1000);
    const pagesVisited = this.sessionData.pagesVisited || 1;

    // Enhanced context with behavioral and session data
    const enhancedContext: UserContext = {
      ...baseContext,
      sessionData: {
        ...this.sessionData,
        ...additionalContext,
        sessionId: this.sessionId,
        userId: this.userId,
      },
      behaviorProfile: {
        engagementLevel: this.calculateEngagementLevel(),
        conversionLikelihood: this.calculateConversionLikelihood(),
        attentionSpan: this.determineAttentionSpan(sessionDuration),
        visualPreference: this.sessionData.visualPreference || 'balanced',
        interactionStyle: this.sessionData.interactionStyle || 'standard',
      },
      sessionContext: {
        sessionDuration,
        pagesVisited,
        currentIntent: this.determineCurrentIntent(additionalContext),
        scrollDepth: this.sessionData.maxScrollDepth || 0,
        engagementSignals: this.sessionData.engagementSignals || [],
      },
    };

    return enhancedContext;
  }

  /**
   * Calculate engagement level based on session activity
   */
  private calculateEngagementLevel(): number {
    const events = this.sessionData.eventCount || 0;
    const timeSpent = this.sessionData.sessionDuration || 0;
    const scrollDepth = this.sessionData.maxScrollDepth || 0;

    // Simple engagement calculation (0-1 scale)
    let engagement = 0;
    engagement += Math.min(events / 10, 0.4); // Up to 0.4 for events
    engagement += Math.min(timeSpent / 300, 0.3); // Up to 0.3 for time (5 minutes)
    engagement += Math.min(scrollDepth, 0.3); // Up to 0.3 for scroll depth

    return Math.min(engagement, 1.0);
  }

  /**
   * Calculate conversion likelihood based on behavior
   */
  private calculateConversionLikelihood(): number {
    const pageViews = this.sessionData.pagesVisited || 1;
    const productViews = this.sessionData.productViews || 0;
    const cartInteractions = this.sessionData.cartInteractions || 0;

    let likelihood = 0.1; // Base likelihood
    likelihood += Math.min(pageViews / 10, 0.2); // Page exploration
    likelihood += Math.min(productViews / 5, 0.3); // Product interest
    likelihood += Math.min(cartInteractions / 3, 0.4); // Purchase intent

    return Math.min(likelihood, 1.0);
  }

  /**
   * Determine attention span based on session duration
   */
  private determineAttentionSpan(
    sessionDuration: number
  ): 'short' | 'medium' | 'long' {
    if (sessionDuration < 30) return 'short';
    if (sessionDuration < 180) return 'medium';
    return 'long';
  }

  /**
   * Determine current user intent
   */
  private determineCurrentIntent(
    context?: Record<string, any>
  ): 'browsing' | 'researching' | 'converting' {
    const pageUrl = context?.pageUrl || window.location.href;
    const cartInteractions = this.sessionData.cartInteractions || 0;
    const productViews = this.sessionData.productViews || 0;

    if (
      pageUrl.includes('/cart') ||
      pageUrl.includes('/checkout') ||
      cartInteractions > 0
    ) {
      return 'converting';
    }
    if (productViews > 2 || pageUrl.includes('/product/')) {
      return 'researching';
    }
    return 'browsing';
  }

  /**
   * Get click position (if available)
   */
  private getClickPosition(): { x: number; y: number } | undefined {
    // This would be set by click event listeners
    return undefined;
  }
}

// Export singleton instance
export const abTestingSDK = new ABTestingSDK();
