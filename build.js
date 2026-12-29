/**
 * Builds the frontend assets into build/, where Django collects them from.
 * Usage: node build.js [--watch]
 */
import { rm } from 'node:fs/promises';
import path from 'node:path';
import * as esbuild from 'esbuild';
import * as sass from 'sass';

const root = import.meta.dirname;

// Allows importing scripts between apps, e.g. import 'dbase/app'
const alias = Object.fromEntries(
  ['booking', 'camera', 'catalog', 'dbase'].map(
    app => [app, path.join(root, app, 'static', app, 'js')]
  )
);

const sassPlugin = {
  name: 'sass',
  setup(build) {
    build.onLoad({ filter: /\.scss$/ }, async args => {
      try {
        const { css, loadedUrls } = await sass.compileAsync(args.path, { loadPaths: [root] });
        return {
          contents: css,
          loader: 'css',
          resolveDir: path.dirname(args.path),
          watchFiles: loadedUrls.map(url => url.pathname),
        };
      } catch (error) {
        return { errors: [{ text: error.message }], watchFiles: [args.path] };
      }
    });
  },
};

const options = {
  absWorkingDir: root,
  entryPoints: [
    ...Object.keys(alias).flatMap(app => [
      { in: `${app}/static/${app}/js/app.js`, out: `${app}/js/app.min` },
      { in: `${app}/static/${app}/css/app.scss`, out: `${app}/css/app.min` },
    ]),
    { in: 'dbase/static/dbase/js/icons.js', out: 'dbase/js/icons.min' },
    { in: 'dbase/static/dbase/js/editor.js', out: 'dbase/js/editor.min' },
  ],
  outdir: 'build',
  alias,
  plugins: [sassPlugin],
  bundle: true,
  minify: true,
  sourcemap: true,
  legalComments: 'linked',
  target: ['chrome109', 'edge109', 'firefox115', 'safari15.6'],
  logLevel: 'info',
};

await rm(path.join(root, 'build'), { recursive: true, force: true });

if (process.argv.includes('--watch')) {
  const context = await esbuild.context(options);
  await context.watch();
} else {
  await esbuild.build(options);
}
