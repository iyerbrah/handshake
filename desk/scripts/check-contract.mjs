// Fails if src/api/contract.d.ts is not exactly what openapi-typescript
// produces from ../contract/openapi.yaml today. Run `npm run gen:types` to fix.
import { execFileSync } from 'node:child_process'
import { mkdtempSync, readFileSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

const committed = 'src/api/contract.d.ts'
const dir = mkdtempSync(join(tmpdir(), 'desk-contract-'))
const fresh = join(dir, 'contract.d.ts')

try {
  execFileSync('node_modules/.bin/openapi-typescript', ['../contract/openapi.yaml', '-o', fresh], {
    stdio: 'pipe',
  })
  if (readFileSync(fresh, 'utf8') !== readFileSync(committed, 'utf8')) {
    console.error(`${committed} is stale: it does not match contract/openapi.yaml.`)
    console.error('Run `npm run gen:types` and commit the result with the spec change.')
    process.exit(1)
  }
  console.log(`${committed} matches contract/openapi.yaml.`)
} finally {
  rmSync(dir, { recursive: true, force: true })
}
