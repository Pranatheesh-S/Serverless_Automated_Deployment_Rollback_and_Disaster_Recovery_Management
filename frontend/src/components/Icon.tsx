import type { ReactNode } from 'react'

const paths: Record<string, ReactNode> = {
  overview: <><rect x="3" y="3" width="8" height="8" rx="2"/><rect x="13" y="3" width="8" height="8" rx="2"/><rect x="3" y="13" width="8" height="8" rx="2"/><rect x="13" y="13" width="8" height="8" rx="2"/></>,
  deployments: <><path d="m12 3 8 4.5v9L12 21l-8-4.5v-9z"/><path d="m4 7.5 8 4.5 8-4.5M12 12v9"/></>,
  rollbacks: <><path d="M4 10a8 8 0 1 1 2 8M4 4v6h6"/></>,
  backups: <><ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v7c0 4 16 4 16 0V5M4 12v7c0 4 16 4 16 0v-7"/></>,
  recoveries: <><path d="M12 3 4 6v6c0 5 4 8 8 10 4-2 8-5 8-10V6z"/><path d="m8 12 3 3 5-6"/></>,
  reports: <><path d="M6 3h9l4 4v14H6zM14 3v5h5M9 12h7M9 16h7"/></>,
  health: <><path d="M2 12h5l3-8 4 16 3-8h5"/></>,
  audit: <><rect x="5" y="4" width="14" height="17" rx="2"/><path d="M9 4V2h6v2M9 10h6M9 14h6M9 18h4"/></>,
  settings: <><circle cx="12" cy="12" r="4"/><path d="m10 3-1 3-3 1-2 3 2 2-1 3 2 3 3-1 2 4 3-1 1-3 3-1 2-3-2-2 1-3-2-3-3 1-2-3z"/></>,
  refresh: <><path d="M20 8a8 8 0 0 0-14-2L3 9m0-5v5h5M4 16a8 8 0 0 0 14 2l3-3m0 5v-5h-5"/></>,
  globe: <><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c-5 5-5 13 0 18 5-5 5-13 0-18"/></>,
  bell: <><path d="M5 17h14l-2-3V9a5 5 0 0 0-10 0v5zM10 20h4"/></>,
  check: <path d="m5 12 4 4L19 6"/>,
  chevron: <path d="m9 18 6-6-6-6"/>,
  logout: <><path d="M10 4H5v16h5M9 12h12m-5-5 5 5-5 5"/></>,
  menu: <path d="M3 6h18M3 12h18M3 18h18"/>,
  clock: <><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></>,
}
export function Icon({ name, size = 20 }: { name: string; size?: number }) {
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name] || paths.overview}</svg>
}
export function BrandMark() {
  return <svg className="brand-mark" viewBox="0 0 40 40" fill="none" aria-hidden="true">
    <path d="M20 2 37 11.5v17L20 38 3 28.5v-17z" fill="#173e50" stroke="#55dfcb" strokeWidth="2"/>
    <path d="m10 23 10-13 10 13-10 6z" fill="#55dfcb"/>
    <path d="m10 23 10-4 10 4-10 6z" fill="#18a99e"/>
  </svg>
}