import gulp from 'gulp';
// JavaScript
import { Readable } from 'node:stream';
import { finished } from 'node:stream/promises';
import path from 'node:path';
import { rollup } from 'rollup';
import Vinyl from 'vinyl';
import { babel } from '@rollup/plugin-babel';
import terser from 'gulp-terser';
import rename from 'gulp-rename';
import sourcemaps from 'gulp-sourcemaps';
import resolve from '@rollup/plugin-node-resolve';
import commonjs from '@rollup/plugin-commonjs';
import inject from '@rollup/plugin-inject';
import alias from '@rollup/plugin-alias';
import merge from 'merge-stream';
// sass
import postcss from 'gulp-postcss';
import sass from 'gulp-dart-sass';
import cssnano from 'cssnano';
import autoprefixer from 'autoprefixer';
import atImport from 'postcss-import';
// other
import { deleteAsync as del } from 'del';
import browserSync from 'browser-sync';

import booking from './booking/static/booking/config.gulp.js';
import dbase from './dbase/static/dbase/config.gulp.js';
import camera from './camera/static/camera/config.gulp.js';
import catalog from './catalog/static/catalog/config.gulp.js';

const configs = [booking, dbase, camera, catalog];

const aliases = configs.filter(config => config.alias).map(config => {
  const scripts = Array.isArray(config.scripts) ? config.scripts[0] : config.scripts;
  return {
    ...config.alias,
    replacement: path.resolve(scripts.srcDir, config.alias.replacement),
  };
});

const server = browserSync.create();

function serve(done) {
  server.init({
    notify: false,
    proxy: '127.0.0.1:8000',
    reloadDelay: 300,
    reloadDebounce: 500,
  });
  done();
}

function reload(done) {
  server.reload();
  done();
}

// Flatten an array with potential subarrays
const flatten = (arr) => arr.reduce((flat, next) => flat.concat(next), []);

function extract_tasks_from_configs(task_type) {
  // Get the configs that have a task with the specified type and return the tasks therefore
  const tasks_per_config = configs.filter(config => config[task_type]).map(config => config[task_type]);
  // Flatten the tasks as some tasks may be arrays of tasks
  return flatten(tasks_per_config);
}

async function scripts() {
  for (const config of extract_tasks_from_configs('scripts')) {
    const bundle = await rollup({
      input: path.resolve(config.srcDir, config.entry),
      context: 'window',
      plugins: [
        inject(
          {
            $: 'jquery',
            jQuery: 'jquery'
          }
        ),
        alias({
          entries: aliases
        }),
        babel({
          babelHelpers: 'bundled',
          exclude: 'node_modules/**'
        }),
        resolve(), commonjs()
      ],
    });

    let output;
    try {
      ({ output } = await bundle.generate({
        sourcemap: 'inline',
        format: 'umd',
      }));
    } finally {
      await bundle.close();
    }

    if (output.length !== 1 || output[0].type !== 'chunk' || !output[0].map) {
      throw new Error(`Expected a single JavaScript bundle with a source map for ${config.entry}`);
    }

    const chunk = output[0];
    const base = path.resolve(config.srcDir);
    const filePath = path.resolve(config.srcDir, config.entry);
    const sourceMap = JSON.parse(chunk.map.toString());
    const minifiedCode = chunk.code.replace(/(?:\r?\n)?\/\/# sourceMappingURL=.*(?:\r?\n)?$/, '');
    const unminifiedFile = new Vinyl({
      cwd: process.cwd(),
      base,
      path: filePath,
      contents: Buffer.from(chunk.code),
    });
    const minifiedFile = new Vinyl({
      cwd: process.cwd(),
      base,
      path: filePath,
      contents: Buffer.from(minifiedCode),
    });
    unminifiedFile.sourceMap = sourceMap;
    minifiedFile.sourceMap = sourceMap;

    await finished(
      Readable.from([unminifiedFile], { objectMode: true }).pipe(gulp.dest(config.dest))
    );
    await finished(
      Readable.from([minifiedFile], { objectMode: true })
        .pipe(terser())
        .pipe(rename({ suffix: '.min' }))
        .pipe(sourcemaps.write('.'))
        .pipe(gulp.dest(config.dest))
    );
  }
}

function styles() {
  const processors = [
    atImport,
    autoprefixer,
    cssnano
  ];

  const tasks = extract_tasks_from_configs('styles').map(config => {
    return gulp.src(config.src)
      .pipe(sourcemaps.init())
      .pipe(sass({
        includePaths: ['node_modules']
      }).on('error', sass.logError))
      .pipe(postcss(processors))
      .pipe(rename({ suffix: '.min' }))
      .pipe(sourcemaps.write('.'))
      .pipe(gulp.dest(config.dest))
      .pipe(server.stream());
  });

  return merge(tasks);
}

function images() {
  const tasks = extract_tasks_from_configs('images').map(config => {
    return gulp.src(config.src)
      // .pipe(imagemin())
      .pipe(gulp.dest(config.dest));
  });

  return merge([gulp.src('.', { allowEmpty: true }), ...tasks]);
}

function staticFiles() {
  let tasks = [];
  configs.filter(config => config.staticFiles).map(config => config.staticFiles).map(config => {
    config.map(files => {
      tasks.push(gulp.src(files.src)
        .pipe(gulp.dest(files.dest)));
    });
  });

  return merge(tasks);
}

function watch() {
  // Scripts
  gulp.watch(
    ['**/static/**/*.js'],
    gulp.series(scripts, reload)
  );
  // Styles
  gulp.watch(
    ['**/static/**/*.css', '**/static/**/*.scss'],
    styles
  );
  // Pages
  gulp.watch(
    ['**/*.html'],
    reload
  );
}

const clean = () => del(['build']);
const build = gulp.parallel(scripts, styles, images, staticFiles);

const dev = gulp.series(serve, watch);

export { scripts, styles, images, staticFiles, clean, build, dev };
export default build;
