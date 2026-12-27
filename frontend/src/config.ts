export interface AppConfig {
  apiBaseUrl: string
}

export function loadConfig(env: Record<string, string | undefined>, production = false): AppConfig {
  return { apiBaseUrl: env.VITE_API_BASE_URL?.trim() || (production ? '' : 'http://localhost:3000') }
}

export const config = loadConfig(import.meta.env, import.meta.env.PROD)