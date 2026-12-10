import type { Metadata } from 'next';
import './globals.css';
export const metadata: Metadata = { title:'VeriClaim · CELLUNOVA', description:'Démonstration de traitement traçable de sinistres fictifs.' };
export default function RootLayout({children}:Readonly<{children:React.ReactNode}>){return <html lang="fr"><body>{children}</body></html>}
