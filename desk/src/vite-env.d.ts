/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** "true" runs the desk on the typed fixtures in src/fixtures instead of the service. */
  readonly VITE_USE_FIXTURES?: string
}
