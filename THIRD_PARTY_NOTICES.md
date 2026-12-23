# Third-Party Notices

This file lists material in this repository that comes from third parties or
was generated with AI tools, and the terms that apply to it. It does not grant
any license to the rest of the SubSync project. A copy scoped to the frontend
is in `frontend/THIRD_PARTY_NOTICES.md`.

## shadcn/ui

- **Source:** https://github.com/shadcn-ui/ui
- **License:** MIT (reproduced below)
- **Files covered:**
  - all files under `frontend/src/components/ui/`
  - `frontend/src/hooks/use-toast.ts`
  - `frontend/src/hooks/use-mobile.tsx`
  - `frontend/src/lib/utils.ts`
- **Partly derived:** the theme variables in `frontend/src/index.css` and
  `frontend/tailwind.config.ts`, and `frontend/components.json`, follow
  shadcn/ui's setup.
- **Origin in this project:** these files were included in the frontend
  generated with Lovable (see below). They are derived from shadcn/ui's
  "default" style, and some correspond to older upstream releases.
- **Modifications:** compared with the April 2, 2026 scaffold, 46 of the 48
  files under `frontend/src/components/ui/` are unchanged; `command.tsx` and
  `textarea.tsx` replace an empty interface with a type alias. Some files also
  differ from upstream (for example, `sonner.tsx` re-exports `toast`).

```text
MIT License

Copyright (c) 2023 shadcn

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Lovable-generated frontend

- **Tool:** Lovable (https://lovable.dev)
- **When:** April 2026. The exact date was not recorded. The generated code is
  in the first commit of the original `subsync-app` repository,
  `01a8bd941f439f5209cf632103aa7f16c8935a3d` (April 2, 2026), at the
  repository root. It was moved into `frontend/` on April 18, 2026.
- **Applicable terms:** Lovable Terms of Service dated January 19, 2026,
  effective January 20, 2026. Under them, the user owns Customer Data and AI
  Output as between Lovable and the user, subject to third-party rights, and
  Lovable keeps ownership of Lovable Materials. The terms are not a license
  for third-party material such as shadcn/ui.
- **Generated files still unchanged since April 2, 2026** (besides the
  shadcn/ui files above): `frontend/components.json`,
  `frontend/eslint.config.js`, `frontend/postcss.config.js`,
  `frontend/tsconfig.json`, `frontend/vitest.config.ts`,
  `frontend/src/main.tsx`, `frontend/src/pages/NotFound.tsx`,
  `frontend/src/vite-env.d.ts`, `frontend/src/test/example.test.ts`,
  `frontend/public/robots.txt`. These are generic starter files. The terms do
  not state whether such files are Customer Data or Lovable Materials, so
  their classification is unresolved. The SubSync license does not claim
  ownership of any Lovable Materials.
- **Removed:** the Lovable-specific packages and files
  (`lovable-tagger`, `lovable-agent-playwright-config`,
  `playwright-fixture.ts`, `public/placeholder.svg`, links to Lovable's Open
  Graph image) were removed in November 2026 and are not in this repository.

## Logo and favicon

- **Files:** `frontend/public/logo.png` and `frontend/public/favicon.ico`
  (the same PNG image under two names).
- **Origin:** generated with an AI image-generation tool. Which tool was not
  recorded, and neither were the prompt or the tool's terms. The image is in
  the April 2, 2026 commit and has not changed since.
- **Rights:** no third-party license is known to apply. The rights in the
  image depend on the terms of the tool used, which cannot now be identified.
  The SubSync license covers it only to the extent that the author holds
  rights in it.

## Package dependencies

npm and PyPI packages are not included in this repository. They are installed
from `frontend/package-lock.json` and `backend/requirements*.txt` under their
own licenses. A production build (`frontend/dist`, not committed) bundles npm
packages, and distributing a build should include their notices.
