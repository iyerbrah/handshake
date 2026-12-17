import type { Api } from './api'
import { httpApi } from './client'
import { createFixtureApi } from './fixtureClient'

/** Set by `npm run dev:fixtures` (.env.fixtures). */
export const usingFixtures = import.meta.env.VITE_USE_FIXTURES === 'true'

export const api: Api = usingFixtures ? createFixtureApi() : httpApi

export { ApiError } from './api'
export type { Api, UploadResult } from './api'
