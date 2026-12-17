import { usingFixtures } from './api'

export function App() {
  return (
    <main>
      <h1>Handshake review desk</h1>
      <p>{usingFixtures ? 'Running on fixtures (no service).' : 'Connected to the extraction service at /api.'}</p>
    </main>
  )
}
