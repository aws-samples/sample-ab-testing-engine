// Event queue implementation with retry logic for network failures

import { QueuedEvent, EventRequest } from './types';

export class EventQueue {
  private queue: QueuedEvent[] = [];
  private processing = false;
  private maxQueueSize: number;
  private maxRetries: number;
  private retryDelay: number;
  private apiEndpoint: string;
  private online = true;
  private storageKey = 'ab_testing_events';

  constructor(
    apiEndpoint: string,
    maxQueueSize = 100,
    maxRetries = 3,
    retryDelay = 1000
  ) {
    this.apiEndpoint = apiEndpoint;
    this.maxQueueSize = maxQueueSize;
    this.maxRetries = maxRetries;
    this.retryDelay = retryDelay;

    // Load persisted events from localStorage
    this.loadPersistedEvents();

    // Listen for online/offline events
    if (typeof window !== 'undefined') {
      window.addEventListener('online', () => {
        this.online = true;
        this.processQueue();
      });
      window.addEventListener('offline', () => {
        this.online = false;
      });
    }
  }

  /**
   * Add event to queue
   */
  enqueue(event: EventRequest): void {
    // Remove oldest events if queue is full
    if (this.queue.length >= this.maxQueueSize) {
      this.queue.shift();
    }

    const queuedEvent: QueuedEvent = {
      ...event,
      id: this.generateEventId(),
      retryCount: 0,
    };

    this.queue.push(queuedEvent);
    this.persistEvents();
    this.processQueue();
  }

  /**
   * Process queued events
   */
  private async processQueue(): Promise<void> {
    if (this.processing || this.queue.length === 0) {
      return;
    }

    this.processing = true;

    const event = this.queue[0];
    if (!event) {
      this.processing = false;
      return;
    }

    try {
      await this.sendEvent(event);
      // Success - remove from queue
      this.queue.shift();
      this.persistEvents();
    } catch (error) {
      event.retryCount++;

      if (event.retryCount >= this.maxRetries) {
        // Max retries reached - remove from queue
        console.warn('Event failed after max retries:', event.id, error);
        this.queue.shift();
        this.persistEvents();
      } else {
        // Retry after delay
        await this.delay(this.retryDelay * event.retryCount);
      }
    }

    this.processing = false;
    
    // Process next event if queue not empty
    if (this.queue.length > 0) {
      setTimeout(() => this.processQueue(), 100);
    }
  }

  /**
   * Send event to API
   */
  private async sendEvent(event: QueuedEvent): Promise<void> {
    if (!this.online) {
      throw new Error('Network offline');
    }

    const response = await fetch(`${this.apiEndpoint}/api/v1/events`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        user_id: event.user_id,
        session_id: event.session_id,
        event_type: event.event_type,
        experiment_id: event.experiment_id,
        variant_id: event.variant_id,
        context: event.context,
        timestamp: event.timestamp,
      }),
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
  }

  /**
   * Get queue status
   */
  getStatus(): { queueSize: number; processing: boolean; online: boolean } {
    return {
      queueSize: this.queue.length,
      processing: this.processing,
      online: this.online,
    };
  }

  /**
   * Clear the queue
   */
  clear(): void {
    this.queue = [];
    this.persistEvents();
  }

  /**
   * Generate unique event ID
   */
  private generateEventId(): string {
    // Use crypto.randomUUID() if available (modern browsers/Node.js 16+)
    if (typeof crypto !== 'undefined' && crypto.randomUUID) {
      return `evt_${crypto.randomUUID()}`;
    }

    // Fallback to crypto.getRandomValues() for older environments
    if (typeof crypto !== 'undefined' && crypto.getRandomValues) {
      const array = new Uint8Array(16);
      crypto.getRandomValues(array);
      const randomStr = Array.from(array, (byte) =>
        byte.toString(36).padStart(2, '0')
      )
        .join('')
        .substring(0, 11);
      return `evt_${Date.now()}_${randomStr}`;
    }

    // Last resort fallback (should rarely occur in modern environments)
    console.warn(
      'Crypto API not available, falling back to timestamp-based ID'
    );
    return `evt_${Date.now()}_${performance
      .now()
      .toString(36)
      .replace('.', '')}`;
  }

  /**
   * Delay utility
   */
  private delay(ms: number): Promise<void> {
    return new Promise((resolve) => setTimeout(resolve, ms));
  }

  /**
   * Persist events to localStorage
   */
  private persistEvents(): void {
    try {
      localStorage.setItem(this.storageKey, JSON.stringify(this.queue));
    } catch (error) {
      console.warn('Failed to persist events to localStorage:', error);
    }
  }

  /**
   * Load persisted events from localStorage
   */
  private loadPersistedEvents(): void {
    try {
      const stored = localStorage.getItem(this.storageKey);
      if (stored) {
        this.queue = JSON.parse(stored);
        // Process any persisted events
        this.processQueue();
      }
    } catch (error) {
      console.warn('Failed to load persisted events:', error);
      this.queue = [];
    }
  }
}

