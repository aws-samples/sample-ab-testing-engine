// Core types for the A/B Testing SDK

export interface SDKConfig {
  apiEndpoint: string;
  userId?: string;
  sessionId?: string;
  retryAttempts?: number;
  retryDelay?: number;
  queueSize?: number;
}

export interface UserContext {
  deviceType: 'desktop' | 'mobile' | 'tablet';
  location: string;
  userAgent: string;
  pageUrl: string;
  referrer: string;
  sessionData: Record<string, any>;
  // Enhanced context for personalization
  behaviorProfile?: {
    engagementLevel: number;
    conversionLikelihood: number;
    attentionSpan: 'short' | 'medium' | 'long';
    visualPreference: 'minimal' | 'balanced' | 'rich';
    interactionStyle: 'quick' | 'standard' | 'thorough';
  };
  sessionContext?: {
    sessionDuration: number;
    pagesVisited: number;
    currentIntent: 'browsing' | 'researching' | 'converting';
    scrollDepth: number;
    engagementSignals: string[];
  };
}

export interface EventRequest {
  user_id: string;
  session_id: string;
  event_type: string;
  experiment_id?: string;
  variant_id?: string;
  context: Record<string, any>;
  timestamp?: number;
}

export interface VariantConfig {
  id: string;
  experimentId: string;
  config: Record<string, any>;
  confidence?: number;
  reasoning?: string;
}

export type EventType =
  | 'button_clicked'
  | 'page_visited'
  | 'product_viewed'
  | 'add_to_cart'
  | 'purchase_completed'
  | 'page_exit'
  | 'conversion';

export interface QueuedEvent extends EventRequest {
  id: string;
  retryCount: number;
}
