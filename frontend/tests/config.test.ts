import { describe, expect, it } from 'vitest'
import { loadConfig } from '../src/config'

describe('configuration', () => {
  it('provides a local API default', () => {
    expect(loadConfig({}).apiBaseUrl).toBe('http://localhost:3000')
  })

  it('accepts an API URL override', () => {
    expect(loadConfig({ VITE_API_BASE_URL: ' http://localhost:4000 ' }).apiBaseUrl)
      .toBe('http://localhost:4000')
  })
})
describe('production configuration', () => {
  it('uses the hosting origin by default', () => {
    expect(loadConfig({}, true).apiBaseUrl).toBe('')
  })

  it('allows a public API address override', () => {
    expect(loadConfig({ VITE_API_BASE_URL: 'https://api.example.com' }, true).apiBaseUrl)
      .toBe('https://api.example.com')
  })
})
