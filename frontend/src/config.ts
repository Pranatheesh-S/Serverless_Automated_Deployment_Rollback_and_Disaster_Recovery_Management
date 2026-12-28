export interface AppConfig {
  apiBaseUrl: string
  cognitoDomainUrl: string
  cognitoClientId: string
  cognitoRedirectUri: string
}

export function loadConfig(env: Record<string, string | undefined>, production = false): AppConfig {
  const origin = typeof window !== 'undefined' ? window.location.origin : ''
  return {
    apiBaseUrl: env.VITE_API_BASE_URL?.trim() || (production ? '' : 'http://localhost:3000'),
    cognitoDomainUrl: env.VITE_COGNITO_DOMAIN_URL?.trim().replace(/\/+$/, '') || '',
    cognitoClientId: env.VITE_COGNITO_CLIENT_ID?.trim() || '',
    cognitoRedirectUri: env.VITE_COGNITO_REDIRECT_URI?.trim() || origin,
  }
}

export const config = loadConfig(import.meta.env, import.meta.env.PROD)
