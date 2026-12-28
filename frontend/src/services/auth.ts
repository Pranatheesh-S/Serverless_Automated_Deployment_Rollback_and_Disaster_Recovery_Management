import type { AppConfig } from '../config'

const TOKEN_KEY = 'dr_cognito_tokens'
const VERIFIER_KEY = 'dr_pkce_verifier'

export interface CognitoTokens {
  idToken: string
  accessToken: string
  expiresAt: number
}

function base64UrlEncode(bytes: Uint8Array): string {
  let binary = ''
  for (const b of bytes) binary += String.fromCharCode(b)
  return btoa(binary).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '')
}

async function sha256(plain: string): Promise<string> {
  const data = new TextEncoder().encode(plain)
  const digest = await crypto.subtle.digest('SHA-256', data)
  return base64UrlEncode(new Uint8Array(digest))
}

export function isCognitoConfigured(cfg: AppConfig): boolean {
  return Boolean(cfg.cognitoDomainUrl && cfg.cognitoClientId)
}

export function getStoredTokens(): CognitoTokens | null {
  try {
    const raw = sessionStorage.getItem(TOKEN_KEY)
    if (!raw) return null
    const parsed = JSON.parse(raw) as CognitoTokens
    if (!parsed.idToken || !parsed.accessToken || Date.now() >= parsed.expiresAt) {
      sessionStorage.removeItem(TOKEN_KEY)
      return null
    }
    return parsed
  } catch {
    return null
  }
}

export function clearTokens(): void {
  sessionStorage.removeItem(TOKEN_KEY)
  sessionStorage.removeItem(VERIFIER_KEY)
}

export async function startLogin(cfg: AppConfig): Promise<void> {
  const verifierBytes = new Uint8Array(32)
  crypto.getRandomValues(verifierBytes)
  const verifier = base64UrlEncode(verifierBytes)
  sessionStorage.setItem(VERIFIER_KEY, verifier)
  const challenge = await sha256(verifier)
  const params = new URLSearchParams({
    response_type: 'code',
    client_id: cfg.cognitoClientId,
    redirect_uri: cfg.cognitoRedirectUri,
    scope: 'openid email profile',
    code_challenge_method: 'S256',
    code_challenge: challenge,
  })
  window.location.assign(`${cfg.cognitoDomainUrl}/oauth2/authorize?${params.toString()}`)
}

export async function exchangeCodeForTokens(cfg: AppConfig, code: string): Promise<CognitoTokens> {
  const verifier = sessionStorage.getItem(VERIFIER_KEY)
  if (!verifier) throw new Error('Missing PKCE verifier.')
  const body = new URLSearchParams({
    grant_type: 'authorization_code',
    client_id: cfg.cognitoClientId,
    code,
    redirect_uri: cfg.cognitoRedirectUri,
    code_verifier: verifier,
  })
  const res = await fetch(`${cfg.cognitoDomainUrl}/oauth2/token`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: body.toString(),
  })
  if (!res.ok) throw new Error('Cognito token exchange failed.')
  const data = (await res.json()) as { id_token: string; access_token: string; expires_in: number }
  const tokens: CognitoTokens = {
    idToken: data.id_token,
    accessToken: data.access_token,
    expiresAt: Date.now() + (data.expires_in - 30) * 1000,
  }
  sessionStorage.removeItem(VERIFIER_KEY)
  sessionStorage.setItem(TOKEN_KEY, JSON.stringify(tokens))
  return tokens
}

export function logoutUrl(cfg: AppConfig): string {
  const params = new URLSearchParams({
    client_id: cfg.cognitoClientId,
    logout_uri: cfg.cognitoRedirectUri,
  })
  return `${cfg.cognitoDomainUrl}/logout?${params.toString()}`
}
