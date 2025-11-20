// Utility functions for the SDK

import { UserContext } from './types';

/**
 * Generate a cryptographically secure random string
 * Uses base62 encoding (alphanumeric) for URL-safe random strings
 */
function generateSecureRandomString(length: number): string {
  const charset =
    'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789';
  const randomValues = new Uint32Array(length);
  crypto.getRandomValues(randomValues);

  let result = '';
  for (let i = 0; i < length; i++) {
    result += charset[randomValues[i] % charset.length];
  }
  return result;
}

/**
 * Generate a unique session ID using cryptographically secure random values
 */
export function generateSessionId(): string {
  return `sess_${Date.now()}_${generateSecureRandomString(9)}`;
}

/**
 * Generate a user ID from a pool of 10 test users for demo purposes
 * Uses cryptographically secure random number generation
 */
export function generateUserId(): string {
  const userPool = [
    'user_01',
    'user_02',
    'user_03',
    'user_04',
    'user_05',
    'user_06',
    'user_07',
    'user_08',
    'user_09',
    'user_10',
  ];
  // Generate cryptographically secure random index
  const randomArray = new Uint32Array(1);
  crypto.getRandomValues(randomArray);
  const randomIndex = randomArray[0] % userPool.length;
  return userPool[randomIndex];
}

/**
 * Detect device type based on user agent and screen size
 */
export function detectDeviceType(): 'desktop' | 'mobile' | 'tablet' {
  const userAgent = navigator.userAgent.toLowerCase();
  const screenWidth = screen.width;

  // Limit user agent string length to prevent ReDoS
  const safeUserAgent = userAgent.substring(0, 500);

  // Use simple string includes instead of complex regex to prevent ReDoS
  const tabletKeywords = ['tablet', 'ipad', 'playbook', 'silk'];
  const mobileKeywords = [
    'mobile',
    'iphone',
    'ipod',
    'android',
    'blackberry',
    'opera mini',
    'windows ce',
    'palm',
    'smartphone',
    'iemobile',
  ];

  // Check for tablet keywords
  if (tabletKeywords.some((keyword) => safeUserAgent.includes(keyword))) {
    return 'tablet';
  }

  // Check for mobile keywords
  if (mobileKeywords.some((keyword) => safeUserAgent.includes(keyword))) {
    return 'mobile';
  }

  // Fallback to screen size detection
  if (screenWidth <= 768) {
    return 'mobile';
  } else if (screenWidth <= 1024) {
    return 'tablet';
  }

  return 'desktop';
}

/**
 * Get comprehensive device information
 */
export function getDeviceInfo() {
  return {
    type: detectDeviceType(),
    os: getOperatingSystem(),
    browser: getBrowserInfo(),
    screen_size: `${screen.width}x${screen.height}`,
    viewport_size: `${window.innerWidth}x${window.innerHeight}`,
    touch_enabled: 'ontouchstart' in window,
    pixel_ratio: window.devicePixelRatio || 1,
    timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
    language: navigator.language,
  };
}

/**
 * Get operating system from user agent
 */
export function getOperatingSystem(): string {
  const userAgent = navigator.userAgent.toLowerCase();

  if (userAgent.includes('windows')) return 'Windows';
  if (userAgent.includes('mac')) return 'macOS';
  if (userAgent.includes('linux')) return 'Linux';
  if (userAgent.includes('android')) return 'Android';
  if (
    userAgent.includes('ios') ||
    userAgent.includes('iphone') ||
    userAgent.includes('ipad')
  )
    return 'iOS';

  return 'Unknown';
}

/**
 * Get browser information
 */
export function getBrowserInfo(): string {
  const userAgent = navigator.userAgent.toLowerCase();

  if (userAgent.includes('chrome')) return 'Chrome';
  if (userAgent.includes('firefox')) return 'Firefox';
  if (userAgent.includes('safari') && !userAgent.includes('chrome'))
    return 'Safari';
  if (userAgent.includes('edge')) return 'Edge';
  if (userAgent.includes('opera')) return 'Opera';

  return 'Unknown';
}

/**
 * Get session context data
 */
export function getSessionData() {
  return {
    timestamp: Date.now(),
    timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
    language: navigator.language,
    screen_resolution: `${screen.width}x${screen.height}`,
    viewport_size: `${window.innerWidth}x${window.innerHeight}`,
    connection_type: (navigator as any).connection?.effectiveType || 'unknown',
    online: navigator.onLine,
  };
}

/**
 * Extract URL context for targeting
 */
export function getUrlContext() {
  const url = new URL(window.location.href);

  return {
    page_url: window.location.href,
    path: url.pathname,
    query_params: Object.fromEntries(url.searchParams),
    hash: url.hash,
    referrer: document.referrer || '',
    page_title: document.title,
    page_type: classifyPageType(url.pathname),
  };
}

/**
 * Classify page type for targeting
 */
function classifyPageType(pathname: string): string {
  if (pathname.includes('/product/')) return 'product';
  if (pathname.includes('/cart')) return 'cart';
  if (pathname.includes('/checkout')) return 'checkout';
  if (pathname.includes('/category/')) return 'category';
  if (pathname === '/' || pathname === '') return 'homepage';
  return 'other';
}

/**
 * Get current user context with comprehensive data
 */
export function getCurrentUserContext(): UserContext {
  const deviceInfo = getDeviceInfo();
  const sessionData = getSessionData();
  const urlContext = getUrlContext();

  return {
    deviceType: deviceInfo.type,
    location: window.location.href,
    userAgent: navigator.userAgent,
    pageUrl: urlContext.page_url,
    referrer: urlContext.referrer,
    sessionData: {
      ...sessionData,
      ...urlContext,
      device_info: deviceInfo,
    },
  };
}

/**
 * Store data in localStorage with error handling
 */
export function setLocalStorage(key: string, value: any): void {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch (error) {
    console.warn('Failed to store in localStorage:', error);
  }
}

/**
 * Get data from localStorage with error handling
 */
export function getLocalStorage(key: string): any {
  try {
    const item = localStorage.getItem(key);
    return item ? JSON.parse(item) : null;
  } catch (error) {
    console.warn('Failed to read from localStorage:', error);
    return null;
  }
}

/**
 * Remove data from localStorage
 */
export function removeLocalStorage(key: string): void {
  try {
    localStorage.removeItem(key);
  } catch (error) {
    console.warn('Failed to remove from localStorage:', error);
  }
}

/**
 * Check if we're in a browser environment
 */
export function isBrowser(): boolean {
  return typeof window !== 'undefined' && typeof document !== 'undefined';
}

/**
 * Build comprehensive user context object for backend
 */
export function buildUserContextForBackend(
  userId: string,
  sessionId: string,
  additionalContext?: Record<string, any>
) {
  const deviceInfo = getDeviceInfo();
  const urlContext = getUrlContext();

  return {
    user_id: userId,
    session_id: sessionId,
    device_info: {
      type: deviceInfo.type,
      os: deviceInfo.os,
      browser: deviceInfo.browser,
      screen_size: deviceInfo.screen_size,
      touch_enabled: deviceInfo.touch_enabled,
    },
    behavior_profile: {
      price_sensitivity: 'medium',
      purchase_history: [],
      engagement_level: 0.5,
      conversion_probability: 0.0,
    },
    current_session: {
      page_views: 1,
      time_on_site: 0,
      referrer: urlContext.referrer,
      current_page: urlContext.page_url,
      cart_value: 0.0,
      previous_variants: [],
      page_type: urlContext.page_type,
      ...additionalContext,
    },
    personalization_enabled: true,
  };
}
