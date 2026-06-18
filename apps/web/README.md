# @loyalty/web

React 18 + TypeScript storefront powered by Vite. Talks to `@loyalty/api`
via a thin axios wrapper and uses TanStack Query for server-state caching.
The build output is hosted on Azure Static Web Apps; the API is reverse
proxied during local dev through the Vite proxy in `vite.config.ts`.
