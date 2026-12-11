import type { Metadata } from 'next';
import './globals.css';
export const metadata: Metadata = { title:'VeriClaim · CELLUNOVA', description:'Déclarez votre sinistre, suivez votre dossier et consultez vos courriers avec VeriClaim.' };
export default function RootLayout({children}:Readonly<{children:React.ReactNode}>){return <html lang="fr"><body>{children}</body></html>}
