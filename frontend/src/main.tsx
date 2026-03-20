import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'

import { MasteringApp } from '@/app/MasteringApp'
import { Toaster } from '@/components/ui/sonner'

import './index.css'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <>
      <MasteringApp />
      <Toaster position="bottom-center" richColors closeButton />
    </>
  </StrictMode>,
)
