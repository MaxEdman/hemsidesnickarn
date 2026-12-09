import { defineConfig } from 'astro/config';

// CLIENT=<slug>            which clients/<slug>.json to build
// BASE=/<slug>/            set when building into the shared preview site (default "/")
// OUT=<dir>                output directory (default dist/<slug>)
const client = process.env.CLIENT || 'unknown';

export default defineConfig({
  base: process.env.BASE || '/',
  outDir: process.env.OUT || `./dist/${client}`,
  trailingSlash: 'always',
  compressHTML: true,
  build: { format: 'directory', inlineStylesheets: 'always' }, // one request less -> faster first paint
});