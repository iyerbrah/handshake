import { usingFixtures } from './api'
import { DocumentList } from './pages/DocumentList'
import { Review } from './pages/Review'
import { LIST_HREF, useRoute } from './lib/route'

export function App() {
  const route = useRoute()
  return (
    <>
      <header className="topbar">
        <h1>
          <a href={LIST_HREF}>Handshake review desk</a>
        </h1>
        {usingFixtures && <span className="badge">Fixture data: no service connected</span>}
      </header>
      <main>{route.page === 'document' ? <Review key={route.documentId} documentId={route.documentId} /> : <DocumentList />}</main>
    </>
  )
}
