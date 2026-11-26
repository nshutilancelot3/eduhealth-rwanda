/* EduHealth — Service Worker.
 *
 * Strategy per request type:
 *   navigations  network-first, then the offline shell. The shell rebuilds any
 *                learner screen from IndexedDB, so a unit the phone has never
 *                opened still plays with no connection.
 *   /static/*    cache-first with a quiet background refresh (app code, styles).
 *   /api/*       network-only — the page's JavaScript decides what to do when
 *                it fails, and a cached /api/bootstrap would be a stale,
 *                possibly another user's, snapshot.
 */

// Bump on every change to the shell or the scripts below. Activation clears the
// old caches, so phones pick up new code on their next visit instead of serving
// last month's app indefinitely.
var VERSION = 'v1';
var SHELL_CACHE = 'eduhealth-shell-' + VERSION;

var SHELL_URL = '/offline-shell';

var PRECACHE = [
  SHELL_URL,
  '/static/style.css',
  '/static/js/db.js',
  '/static/js/sync.js',
  '/static/js/shell.js',
  '/static/js/ui.js',
  '/static/manifest.webmanifest',
  '/static/icons/icon-192.png',
  '/static/icons/icon-512.png'
];

self.addEventListener('install', function (event) {
  event.waitUntil(
    caches.open(SHELL_CACHE).then(function (cache) {
      // addAll is atomic: one 404 would discard the whole shell. Fetch each
      // entry on its own and keep whatever succeeds.
      return Promise.all(PRECACHE.map(function (url) {
        return fetch(url, { credentials: 'same-origin', cache: 'reload' })
          .then(function (res) { if (res.ok) return cache.put(url, res); })
          .catch(function () { /* retried on the next activation */ });
      }));
    }).then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener('activate', function (event) {
  event.waitUntil(
    caches.keys().then(function (names) {
      return Promise.all(names.map(function (name) {
        if (name.indexOf('eduhealth-') === 0 && name !== SHELL_CACHE) {
          return caches.delete(name);
        }
      }));
    }).then(function () { return self.clients.claim(); })
  );
});

function isNavigation(request) {
  if (request.mode === 'navigate') return true;
  var accept = request.headers.get('accept') || '';
  return accept.indexOf('text/html') !== -1;
}

/* Pages: try the server, otherwise hand over to the shell.
 *
 * Deliberately no cache of server-rendered pages. Replaying one offline looks
 * like it worked but is not: its forms post to a server that cannot answer and
 * its CSRF token is stale, so a CHW would finish a post-test and lose it on
 * submit. The shell knows what it can and cannot do offline, and says so. */
function handleNavigation(request) {
  return fetch(request).catch(function () {
    return caches.match(SHELL_URL).then(function (shell) {
      if (shell) return shell;
      return new Response(
        '<!doctype html><meta charset="utf-8"><title>EduHealth</title>' +
        '<p style="font:17px system-ui;padding:24px">EduHealth has not finished ' +
        'installing on this phone yet. Connect once, then try again.</p>',
        { status: 503, headers: { 'Content-Type': 'text/html; charset=utf-8' } }
      );
    });
  });
}

/* App code and styles: serve instantly, refresh quietly in the background. */
function handleStatic(request) {
  return caches.match(request).then(function (hit) {
    var network = fetch(request).then(function (response) {
      if (response && response.ok) {
        var copy = response.clone();
        caches.open(SHELL_CACHE).then(function (c) { c.put(request, copy); });
      }
      return response;
    }).catch(function () { return hit; });
    return hit || network;
  });
}

self.addEventListener('fetch', function (event) {
  var request = event.request;

  if (request.method !== 'GET') return;                 // POSTs are queued by the page
  var url = new URL(request.url);
  if (url.origin !== self.location.origin) return;      // nothing external to begin with
  if (url.pathname.indexOf('/api/') === 0) return;      // network-only; JS handles failure

  if (url.pathname.indexOf('/static/') === 0) {
    event.respondWith(handleStatic(request));
  } else if (isNavigation(request)) {
    event.respondWith(handleNavigation(request));
  }
});

self.addEventListener('message', function (event) {
  if (event.data && event.data.action === 'skipWaiting') self.skipWaiting();
});
