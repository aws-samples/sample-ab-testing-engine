# Backend Models Documentation

This document provides comprehensive documentation for all data models used in the AI-powered A/B testing engine backend. Each model serves a specific purpose in the system architecture and enables different aspects of intelligent variant selection and performance measurement.

## Model Overview

The backend uses 6 core model files that handle different aspects of the A/B testing system:

1. **Assignment Models** - Track variant assignments and audit trails
2. **Event Models** - Capture user interactions and performance data
3. **Experiment Models** - Define A/B tests and variant configurations
4. **Personalization Models** - Enable AI-driven behavioral profiling
5. **User Context Models** - Provide real-time visitor context
6. **Utility Functions** - Support data processing and validation

---

## 1. Assignment Models (`assignment.py`)

### Purpose
Tracks variant assignments for complete A/B testing audit trails and enables analysis of assignment patterns and effectiveness.

### Models

#### VariantAssignment
**Use Case**: Records every variant assignment decision with full context for audit trails, performance analysis, and debugging AI decisions.

| Field | Type | Use Case |
|-------|------|----------|
| `assignment_id` | str | Unique identifier for tracking individual assignment decisions |
| `user_id` | str | Links assignment to specific visitor for cross-session analysis |
| `experiment_id` | str | Associates assignment with specific A/B test for performance measurement |
| `variant_id` | str | Records which variant was assigned for effectiveness tracking |
| `assigned_at` | int | Timestamp for temporal analysis and assignment sequence tracking |
| `assignment_method` | str | Tracks how assignment was made (hash/ai/manual) for method comparison |
| `confidence_score` | float | AI confidence level for evaluating assignment quality |
| `session_id` | str | Links assignment to session for consistency tracking |
| `user_context` | Dict | Captures context that influenced assignment for debugging |
| `is_current` | bool | Flags active assignments for current experiment state |

---

## 2. Event Models (`events.py`)

### Purpose
Captures visitor interactions and outcomes to measure A/B test effectiveness and train AI models for better variant selection.

### Models

#### EventType (Enum)
**Use Case**: Standardizes trackable visitor actions for consistent performance measurement across all experiments.

| Value | Use Case |
|-------|----------|
| `BUTTON_CLICKED` | Measures CTA effectiveness and interaction rates |
| `PAGE_VISITED` | Tracks reach and impression metrics |
| `PRODUCT_VIEWED` | Monitors product engagement and interest |
| `ADD_TO_CART` | Captures conversion funnel progression |
| `PURCHASE_COMPLETED` | Records final conversion success |
| `PAGE_EXIT` | Analyzes bounce rates and exit patterns |
| `CONVERSION` | Generic conversion tracking for flexible goals |

#### ClickPosition
**Use Case**: Enables heatmap analysis and UI optimization by capturing precise click coordinates.

| Field | Type | Use Case |
|-------|------|----------|
| `x` | int | X coordinate for heatmap visualization and click pattern analysis |
| `y` | int | Y coordinate for UI element effectiveness measurement |

#### EventContext
**Use Case**: Provides environmental context for detailed variant performance analysis and AI learning.

| Field | Type | Use Case |
|-------|------|----------|
| `page_url` | str | Context-aware performance analysis by page type |
| `element_id` | str | Tracks specific variant component interactions |
| `click_position` | ClickPosition | Heatmap analysis and UI optimization insights |
| `scroll_depth` | float | Content engagement measurement for variant effectiveness |
| `time_on_page` | int | Engagement quality assessment for variant scoring |
| `cart_value` | float | Revenue attribution for conversion-based optimization |
| `additional_data` | Dict | Flexible event data for advanced analytics |

#### InteractionEvent
**Use Case**: Core event model that links visitor actions to variant performance for AI training and effectiveness measurement.

| Field | Type | Use Case |
|-------|------|----------|
| `event_id` | str | Unique tracking and deduplication identifier |
| `user_id` | str | Cross-session behavior analysis and personalization |
| `session_id` | str | Interaction sequence analysis within sessions |
| `experiment_id` | str | A/B test performance measurement and attribution |
| `variant_id` | str | Variant effectiveness measurement and comparison |
| `event_type` | EventType | Conversion funnel analysis and goal tracking |
| `timestamp` | int | Temporal performance analysis and trend identification |
| `context` | EventContext | Detailed variant performance insights and context |
| `personalization_profile_id` | str | Links outcomes to behavioral profiles for AI learning |
| `personalization_reasoning` | str | AI decision transparency and debugging |
| `is_personalized` | bool | Performance comparison between AI and standard selection |
| `ttl` | int | Automated data retention for serverless cleanup |

#### EventBatch
**Use Case**: Efficient serverless processing by grouping multiple events to reduce invocation costs.

| Field | Type | Use Case |
|-------|------|----------|
| `batch_id` | str | Batch processing tracking and status monitoring |
| `events` | List[InteractionEvent] | Event collection for efficient serverless processing |
| `created_at` | int | Processing order and debugging timestamp |

#### ConversionEvent
**Use Case**: Specialized high-value event for measuring A/B test ROI and conversion success.

| Field | Type | Use Case |
|-------|------|----------|
| `conversion_value` | float | ROI calculation and revenue attribution |
| `conversion_type` | str | Segmented conversion analysis by category |

#### PageViewEvent
**Use Case**: Tracks page visits for impression-based A/B testing metrics and reach analysis.

| Field | Type | Use Case |
|-------|------|----------|
| `page_title` | str | Content-based variant analysis and categorization |
| `page_category` | str | Segmented A/B testing insights by content type |

---

## 3. Experiment Models (`experiment.py`)

### Purpose
Defines A/B test configurations and variant specifications that guide AI-driven personalization decisions.

### Models

#### ExperimentStatus (Enum)
**Use Case**: Controls experiment lifecycle and AI participation in variant selection.

| Value | Use Case |
|-------|----------|
| `DRAFT` | Experiment setup and configuration phase |
| `ACTIVE` | Live experiment with AI variant selection |
| `PAUSED` | Temporary halt without losing configuration |
| `COMPLETED` | Finished experiment with results analysis |

#### ExperimentGoal (Enum)
**Use Case**: Defines optimization objectives that guide AI variant selection strategies.

| Value | Use Case |
|-------|----------|
| `INCREASE_CONVERSIONS` | Revenue and conversion rate optimization |
| `INCREASE_ENGAGEMENT` | User interaction and engagement improvement |
| `REDUCE_BOUNCE_RATE` | Retention and content effectiveness optimization |
| `INCREASE_AOV` | Average order value and revenue per visitor |
| `IMPROVE_UX` | User experience and satisfaction enhancement |

#### VariantTheme (Enum)
**Use Case**: AI-interpretable design concepts for intelligent variant-visitor matching.

| Value | Use Case |
|-------|----------|
| `MINIMAL` | Clean, simple designs for focused users |
| `BOLD` | High-impact visuals for attention-seeking users |
| `URGENT` | Time-sensitive messaging for quick decision makers |
| `CALM` | Relaxed designs for thoughtful users |
| `PREMIUM` | Luxury aesthetics for high-value customers |
| `FRIENDLY` | Approachable designs for relationship-focused users |

#### MessagingTone (Enum)
**Use Case**: Communication styles for AI-driven message personalization.

| Value | Use Case |
|-------|----------|
| `NEUTRAL` | Balanced messaging for general audiences |
| `URGENT` | Time-sensitive communications for quick action |
| `FRIENDLY` | Personal, warm messaging for relationship building |
| `PROFESSIONAL` | Formal communications for business contexts |
| `CASUAL` | Relaxed messaging for informal interactions |
| `PERSUASIVE` | Compelling messaging for conversion optimization |

#### VariantConfig
**Use Case**: AI-interpretable variant characteristics for intelligent personalization matching.

| Field | Type | Use Case |
|-------|------|----------|
| `style_theme` | VariantTheme | Visual theme matching to visitor preferences |
| `messaging_tone` | MessagingTone | Communication style matching to personality |
| `cta_text` | str | Call-to-action optimization testing |
| `headline` | str | Attention and engagement testing |
| `description` | str | Information density and clarity testing |
| `custom_overrides` | Dict | Flexible configuration for complex variants |

#### VariantPerformance
**Use Case**: Real-time performance metrics for AI optimization and dynamic traffic allocation.

| Field | Type | Use Case |
|-------|------|----------|
| `impressions` | int | Reach measurement and exposure tracking |
| `clicks` | int | Engagement measurement and interaction rates |
| `conversions` | int | Success measurement and effectiveness tracking |
| `conversion_rate` | float | Performance comparison and AI optimization |
| `confidence` | float | Statistical reliability for AI recommendations |
| `last_updated` | int | Metrics freshness for real-time decisions |

#### Variant
**Use Case**: Individual A/B test variation with AI-interpretable characteristics for intelligent selection.

| Field | Type | Use Case |
|-------|------|----------|
| `variant_id` | str | Unique identification for tracking and selection |
| `name` | str | Human-readable identification for management |
| `description` | str | Hypothesis documentation and testing objective |
| `config` | VariantConfig | AI-interpretable characteristics for matching |
| `performance` | VariantPerformance | Real-time metrics for optimization |
| `weight` | float | AI-adjustable selection probability |
| `is_control` | bool | Baseline identification for comparison |

#### Experiment
**Use Case**: Complete A/B test definition that guides AI decision-making and performance measurement.

| Field | Type | Use Case |
|-------|------|----------|
| `experiment_id` | str | Unique identification for tracking and management |
| `name` | str | Human-readable identification and organization |
| `description` | str | Purpose documentation and testing rationale |
| `goal` | ExperimentGoal | AI guidance for variant selection strategy |
| `hypothesis` | str | Expected outcome documentation for validation |
| `target_page` | str | Context-aware variant selection by page |
| `target_audience` | str | Personalization targeting criteria |
| `status` | ExperimentStatus | Operational control for AI participation |
| `variants` | List[Variant] | Test variations for AI-driven selection |
| `traffic_split` | Dict | Base allocation before AI optimization |
| `created_at` | int | Experiment tracking and lifecycle management |
| `updated_at` | int | Change tracking and version control |
| `created_by` | str | Access control and ownership tracking |
| `ttl` | int | Automated cleanup for serverless resources |

---

## 4. Personalization Models (`personalization.py`)

### Purpose
Enables AI-driven behavioral profiling and intelligent variant selection based on visitor patterns and preferences.

### Models

#### PersonalizationProfile
**Use Case**: Comprehensive visitor behavioral profile for AI-driven variant selection and personalization.

| Field | Type | Use Case |
|-------|------|----------|
| `user_id` | str | Unique visitor identification across sessions |
| `engagement_score` | float | Content complexity variant selection |
| `content_preferences` | List[str] | Topic-based variant selection |
| `interaction_style` | str | UI layout variant selection |
| `conversion_likelihood` | float | CTA variant selection optimization |
| `attention_span` | str | Content length variant determination |
| `visual_preference` | str | Design variant selection |
| `cta_responsiveness` | float | Button variant selection |
| `reading_depth` | float | Content depth variant selection |
| `social_proof_sensitivity` | float | Testimonial variant selection |
| `urgency_sensitivity` | float | Time-sensitive variant selection |
| `device_type` | str | Responsive variant selection |
| `visit_frequency` | str | Onboarding vs returning user variants |
| `preferred_content_length` | str | Article variant selection |
| `similarity_cluster` | str | Group-based variant recommendations |
| `similar_user_ids` | List[str] | Collaborative filtering for variants |
| `current_assignments` | Dict | Active experiment variant tracking |
| `assignment_timestamps` | Dict | Assignment timing for consistency |
| `assignment_methods` | Dict | Assignment method tracking |
| `successful_variants` | List[str] | High-performing variant identification |
| `variant_performance` | Dict | Conversion rates by variant |
| `last_updated` | int | Profile freshness for AI decisions |
| `confidence_score` | float | AI confidence in profile accuracy |

#### SessionContext
**Use Case**: Real-time session state for immediate AI variant selection decisions.

| Field | Type | Use Case |
|-------|------|----------|
| `session_duration` | int | Content complexity variant selection |
| `pages_visited` | int | Engagement level assessment for variants |
| `current_intent` | str | Intent-based variant strategy selection |
| `referrer_type` | str | Landing page variant selection |
| `time_of_day` | int | Temporal variant selection optimization |
| `is_mobile` | bool | Responsive variant selection |
| `scroll_depth` | float | Content engagement variant tuning |
| `engagement_signals` | List[str] | Real-time variant adjustment |

#### PersonalizationEvent
**Use Case**: Tracks variant display outcomes for AI model training and performance measurement.

| Field | Type | Use Case |
|-------|------|----------|
| `event_id` | str | Unique A/B test result tracking |
| `timestamp` | int | Temporal analysis and reporting |
| `variant_shown` | str | Performance tracking by variant |
| `outcome` | str | Result measurement for AI learning |
| `confidence` | float | AI model improvement feedback |

#### PersonalizationDecision
**Use Case**: AI decision transparency and debugging for variant selection process.

| Field | Type | Use Case |
|-------|------|----------|
| `user_id` | str | Decision effectiveness tracking |
| `selected_variant` | str | AI-selected variant identification |
| `confidence_score` | float | Selection accuracy measurement |
| `reasoning_factors` | List[str] | Decision transparency and debugging |
| `alternative_variants` | List[Dict] | Alternative options with scores |
| `decision_timestamp` | int | Performance analysis timing |

#### SimilarUser
**Use Case**: Collaborative filtering for variant recommendations based on behavioral similarity.

| Field | Type | Use Case |
|-------|------|----------|
| `user_id` | str | Similar visitor identification |
| `similarity_score` | float | Recommendation weighting |
| `shared_characteristics` | List[str] | Similarity explanation |
| `conversion_rate` | float | Recommendation confidence |
| `successful_variants` | List[str] | Variant recommendations |
| `variant_conversion_rates` | Dict | Specific variant performance |
| `engagement_score` | float | Behavioral similarity matching |
| `interaction_style` | str | UI variant alignment |

#### SimilarityRecommendation
**Use Case**: Explainable AI recommendations based on collaborative filtering analysis.

| Field | Type | Use Case |
|-------|------|----------|
| `target_user_id` | str | Recommendation recipient identification |
| `recommended_variant` | str | AI-recommended variant |
| `confidence_score` | float | Recommendation reliability |
| `similar_users_count` | int | Recommendation basis strength |
| `avg_conversion_rate` | float | Expected performance |
| `top_similar_users` | List[SimilarUser] | Recommendation evidence |
| `similarity_factors` | List[str] | Behavioral similarity explanation |
| `recommendation_reasoning` | str | Human-readable explanation |

---

## 5. User Context Models (`user_context.py`)

### Purpose
Captures real-time visitor context to inform AI variant selection decisions with immediate environmental factors.

### Models

#### SessionData
**Use Case**: Real-time session context for context-aware A/B testing variant selection.

| Field | Type | Use Case |
|-------|------|----------|
| `current_page` | str | Context-aware variant selection by page |
| `referrer_type` | str | Traffic source-based variant strategy |
| `previous_variants` | List[str] | Variant repetition prevention |

#### UserContext
**Use Case**: Complete visitor context aggregation for AI-powered A/B testing decisions.

| Field | Type | Use Case |
|-------|------|----------|
| `user_id` | str | Cross-session visitor tracking |
| `session_id` | str | Variant consistency within sessions |
| `device_type` | str | Responsive variant selection |
| `is_mobile` | bool | Quick mobile variant decisions |
| `current_session` | SessionData | Real-time context for selection |
| `timestamp` | int | Temporal analysis and timing |
| `personalization_profile_id` | str | Behavioral profile linking |
| `personalization_enabled` | bool | AI personalization control |

---

## 6. Utility Functions (`utils.py`)

### Purpose
Provides data processing, validation, and AI personalization support functions for the entire system.

### Key Functions

#### Data Serialization & Validation
- `serialize_model()` - Convert Pydantic models to dictionaries
- `deserialize_model()` - Create models from dictionaries with validation
- `validate_model_data()` - Validate data without creating instances
- `sanitize_for_dynamodb()` - Prepare data for DynamoDB storage

#### AI Personalization Support
- `calculate_user_similarity()` - Collaborative filtering similarity scores
- `extract_personalization_features()` - AI feature extraction
- `generate_variant_recommendation_reasoning()` - Explainable AI reasoning
- `create_similarity_cluster_id()` - Behavioral clustering
- `optimize_variant_weights()` - Performance-based weight optimization

#### Data Processing
- `merge_user_context()` - Context data merging
- `convert_timestamps_to_iso()` - Timestamp formatting
- `validate_personalization_profile()` - Profile data validation
- `validate_model_consistency()` - Cross-model validation

---

## Model Relationships

```
Experiment
├── Contains multiple Variants
├── Tracked by VariantAssignments
└── Measured by InteractionEvents

PersonalizationProfile
├── Linked to UserContext
├── Influences PersonalizationDecisions
└── Connected to SimilarUsers

InteractionEvent
├── References Experiment and Variant
├── Links to PersonalizationProfile
└── Captured in EventBatches

UserContext
├── Contains SessionData
├── Links to PersonalizationProfile
└── Influences variant selection
```

## Usage Patterns

### 1. Variant Selection Flow
1. **UserContext** provides real-time visitor state
2. **PersonalizationProfile** offers behavioral insights
3. **Experiment** defines available variants
4. **PersonalizationDecision** records AI choice
5. **VariantAssignment** tracks the assignment

### 2. Performance Measurement
1. **InteractionEvent** captures visitor actions
2. **VariantPerformance** aggregates metrics
3. **PersonalizationEvent** tracks AI outcomes
4. **EventBatch** processes events efficiently

### 3. AI Learning Loop
1. **PersonalizationProfile** learns from events
2. **SimilarUser** identifies behavioral patterns
3. **SimilarityRecommendation** suggests variants
4. **PersonalizationDecision** applies AI insights

This model architecture enables comprehensive A/B testing with AI-powered personalization, real-time decision making, and detailed performance measurement across all visitor interactions.