/**
 * API Configuration
 * Configure base URL and endpoints for the solar forecasting backend
 */

export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api/v1';

export const API_ENDPOINTS = {
  predict: `${API_BASE_URL}/predict`,
  forecast: `${API_BASE_URL}/forecast`,
} as const;

export default {
  baseURL: API_BASE_URL,
  endpoints: API_ENDPOINTS,
};
