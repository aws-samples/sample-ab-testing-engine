// API service for backend endpoints
import { config } from '../config';
const API_BASE = config.apiEndpoint;
// Variant Selection
export const selectVariant = async (experimentId, userContext) => {
    const response = await fetch(`${API_BASE}/api/v1/select-variant`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ experiment_id: experimentId, user_context: userContext })
    });
    return response.json();
};
// Performance Analysis
export const analyzePerformance = async (experimentId) => {
    const response = await fetch(`${API_BASE}/api/v1/analyze-performance?experiment_id=${experimentId}`, {
        method: 'POST'
    });
    return response.json();
};
// Optimization
export const optimizeExperiment = async (experimentId) => {
    const response = await fetch(`${API_BASE}/api/v1/optimize?experiment_id=${experimentId}`, {
        method: 'POST'
    });
    return response.json();
};
// Business Rules
export const getBusinessRules = async () => {
    const response = await fetch(`${API_BASE}/api/v1/business-rules`);
    return response.json();
};
// Batch Analysis
export const getBatchAnalysis = async (experimentId, startDate, endDate) => {
    const params = new URLSearchParams();
    if (startDate)
        params.append('start_date', startDate);
    if (endDate)
        params.append('end_date', endDate);
    const response = await fetch(`${API_BASE}/api/v1/experiments/${experimentId}/batch-analysis?${params}`);
    return response.json();
};
// Context Enrichment
export const enrichContext = async (userId, currentContext) => {
    const response = await fetch(`${API_BASE}/api/v1/enrich-context?user_id=${userId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(currentContext)
    });
    return response.json();
};
