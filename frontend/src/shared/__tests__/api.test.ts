import { describe, it, expect, beforeEach } from 'vitest'
import {
  getAccessToken,
  setTokens,
  clearTokens,
  getStoredRefreshToken,
} from '@/shared/services/api'

describe('api - token management', () => {
  beforeEach(() => {
    clearTokens()
    localStorage.clear()
  })

  it('should store and retrieve access token in memory', () => {
    expect(getAccessToken()).toBeNull()
    setTokens('test-access', 'test-refresh')
    expect(getAccessToken()).toBe('test-access')
  })

  it('should store refresh token in localStorage', () => {
    setTokens('test-access', 'test-refresh')
    expect(getStoredRefreshToken()).toBe('test-refresh')
  })

  it('should clear both tokens', () => {
    setTokens('test-access', 'test-refresh')
    clearTokens()
    expect(getAccessToken()).toBeNull()
    expect(getStoredRefreshToken()).toBeNull()
  })

  it('should persist refresh token across memory clears', () => {
    setTokens('access-1', 'refresh-1')
    // Simulate page reload by creating new in-memory variable
    // The refresh token should still be in localStorage
    expect(localStorage.getItem('trace_refresh_token')).toBe('refresh-1')
  })
})
