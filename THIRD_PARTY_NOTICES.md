# Third-Party Notices

This repository contains source code derived from a third-party open-source
project. That code remains subject to its original license, reproduced below.

This notice applies only to the files identified in this document. It does not
grant any license to the rest of the SubSync project.

## shadcn/ui

- **Source:** https://github.com/shadcn-ui/ui
- **License:** MIT
- **Files covered:**
  - all files under `frontend/src/components/ui/`
  - `frontend/src/hooks/use-toast.ts`
  - `frontend/src/hooks/use-mobile.tsx`
  - `frontend/src/lib/utils.ts`
- **Origin in this project:** these files were included in the frontend
  scaffold generated with [Lovable](https://lovable.dev) (see "Provenance" in
  `README.md`). They are derived from shadcn/ui's "default" style.
- **Modifications:** some files contain formatting changes and small
  modifications (for example, `frontend/src/components/ui/sonner.tsx` also
  re-exports `toast`). Some files correspond to older upstream releases.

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
