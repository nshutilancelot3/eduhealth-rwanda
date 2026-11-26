/* EduHealth — connectivity, bootstrap and synchronisation (FR 8).
 *
 * Runs on every signed-in page. Four jobs:
 *   1. Register the service worker so the shell survives a cold start.
 *   2. Keep a truthful online/offline reading and show it in the app bar.
 *   3. Mirror the server into IndexedDB, downloading module packages one unit
 *      at a time and resuming from the last unit the phone confirmed (FR 2.3).
 *   4. Replay the outbox once the server is reachable, in batches, clearing an
 *      item only after the server confirms it (FR 8.2, FR 8.4).
 *
 * A failed sync leaves local data untouched and retries later. Nothing a CHW
 * did offline is ever discarded because an upload went wrong.
 */
(function (global) {
  'use strict';

  var PING = '/api/ping';
  var BOOTSTRAP = '/api/bootstrap';
  var SYNC = '/api/sync';
  var PACKAGE = '/api/package/';
  var POLL_MS = 25000;
  var BATCH = 25;

  var state = {
    online: null,          // null = not yet determined
    syncing: false,
    pending: 0,
    lastSync: null
  };

  var STR = { online: 'Online', offline: 'Offline', syncing: 'Syncing…' };

  /* ------------------------------------------------------------------ net */

  function withTimeout(promise, ms) {
    return new Promise(function (resolve, reject) {
      var timer = setTimeout(function () { reject(new Error('timeout')); }, ms);
      promise.then(
        function (v) { clearTimeout(timer); resolve(v); },
        function (e) { clearTimeout(timer); reject(e); }
      );
    });
  }

  /* navigator.onLine only proves a link exists, not that the server answers.
   * A phone attached to a health centre access point with no uplink reports
   * "online", so we ask the server directly. */
  function probe() {
    if (global.navigator && navigator.onLine === false) return Promise.resolve(false);
    return withTimeout(
      fetch(PING, { method: 'GET', cache: 'no-store', credentials: 'same-origin' }), 5000
    ).then(function (res) { return res.ok; }).catch(function () { return false; });
  }

  function setOnline(value) {
    if (state.online === value) return Promise.resolve(value);
    state.online = value;
    render();
    emit('eduhealth:netchange', { online: value });
    if (value) return cycle();
    return Promise.resolve(value);
  }

  function emit(name, detail) {
    try {
      global.dispatchEvent(new CustomEvent(name, { detail: detail || {} }));
    } catch (e) { /* older browsers */ }
  }

  /* ------------------------------------------------------------ indicator */

  function indicator() {
    var el = document.getElementById('net-indicator');
    if (el) return el;
    var host = document.querySelector('.top nav');
    if (!host) return null;
    el = document.createElement('span');
    el.id = 'net-indicator';
    el.className = 'netpill';
    el.innerHTML = '<span class="netdot"></span><span class="nettext"></span>' +
                   '<span class="netbadge" hidden></span>';
    host.insertBefore(el, host.firstChild);
    return el;
  }

  function render() {
    var el = indicator();
    if (!el) return;
    var mode = state.online === false ? 'offline' : (state.syncing ? 'syncing' : 'online');

    el.setAttribute('data-state', mode);
    el.querySelector('.nettext').textContent = STR[mode];

    var badge = el.querySelector('.netbadge');
    if (state.pending > 0) {
      badge.textContent = state.pending;
      badge.hidden = false;
      el.title = state.pending + ' record(s) waiting to reach e-Ubumenyi';
    } else {
      badge.hidden = true;
      el.title = mode === 'offline'
        ? 'Working offline — your work is saved on this phone'
        : 'Connected. Everything is saved.';
    }
    document.documentElement.setAttribute('data-net', mode);

    var stamp = document.querySelector('[data-last-sync]');
    if (stamp) {
      stamp.textContent = 'Last sync: ' +
        (state.lastSync ? new Date(state.lastSync).toLocaleString() : 'never');
    }
  }

  function refreshPending() {
    return global.EduDB.pendingCount().then(function (n) {
      state.pending = n;
      render();
      return n;
    }).catch(function () { return 0; });
  }

  /* ------------------------------------------------------------ bootstrap */

  function bootstrap() {
    return fetch(BOOTSTRAP, { credentials: 'same-origin', cache: 'no-store' })
      .then(function (res) {
        if (res.status === 401) throw new Error('signed out');
        if (!res.ok) throw new Error('bootstrap failed: ' + res.status);
        return res.json();
      })
      .then(function (data) {
        var D = global.EduDB;
        return Promise.all([
          D.replaceAll('modules', data.modules),
          D.replaceAll('units', data.units),
          D.replaceAll('screens', data.screens),
          D.replaceAll('questions', data.questions),
          D.replaceAll('job_aids', data.job_aids),
          D.replaceAll('checklist_items', data.checklist_items),
          D.replaceAll('scenarios', data.scenarios),
          D.replaceAll('certificates', data.certificates || []),
          // Locally-created rows carry a negative id; keep any the server has
          // not accepted yet so a refresh never loses a submitted test.
          D.mergeKeepingLocal('attempts', data.attempts || []),
          D.mergeKeepingLocal('progress', data.progress || []),
          D.mergeKeepingLocal('checklists', data.checklists || []),
          D.setMeta('user', data.user),
          D.setMeta('cohort', data.cohort || []),
          D.setMeta('lang', (data.user && data.user.language) || 'rw'),
          D.setMeta('unit_kb', data.unit_kb || 320),
          D.setMeta('last_sync', new Date().toISOString())
        ]).then(function () {
          // Drop queued items the server has already absorbed, so a phone that
          // synced from another tab does not send them twice.
          return D.pending().then(function (rows) {
            var known = {};
            (data.attempts || []).forEach(function (a) {
              if (a.client_uuid) known[a.client_uuid] = true;
            });
            (data.checklists || []).forEach(function (c) {
              if (c.client_uuid) known[c.client_uuid] = true;
            });
            return Promise.all(rows.map(function (row) {
              return known[row.uuid] ? D.remove('outbox', row.uuid) : null;
            }));
          });
        }).then(function () {
          state.lastSync = new Date().toISOString();
          emit('eduhealth:data', {});
        });
      });
  }

  /* FR 2.1, FR 2.3 — fetch a module one unit at a time and remember how far it
   * got. A dropped connection costs one unit, not the whole module, and the
   * next attempt continues from the last unit the phone confirmed. */
  function downloadModule(moduleId, onProgress) {
    var D = global.EduDB;
    var key = 'download:' + moduleId;

    return D.getMeta(key).then(function (saved) {
      var from = (saved && saved.next) || 0;

      function step(offset) {
        return fetch(PACKAGE + moduleId + '?from=' + offset, {
          credentials: 'same-origin', cache: 'no-store'
        }).then(function (res) {
          if (!res.ok) throw new Error('package failed: ' + res.status);
          return res.json();
        }).then(function (part) {
          var writes = (part.units || []).map(function (u) { return D.put('units', u); })
            .concat((part.screens || []).map(function (s) { return D.put('screens', s); }))
            .concat((part.questions || []).map(function (q) { return D.put('questions', q); }));

          return Promise.all(writes).then(function () {
            // The checkpoint is written only after the unit is durably stored,
            // so a crash between the two re-fetches one unit rather than
            // skipping it.
            return D.setMeta(key, {
              next: part.next, total: part.total_units,
              done: part.next === null, at: new Date().toISOString()
            });
          }).then(function () {
            if (onProgress) {
              onProgress(Math.min(part.from + 1, part.total_units), part.total_units);
            }
            if (part.next === null) return { done: true, units: part.total_units };
            return step(part.next);
          });
        });
      }

      return step(from);
    });
  }

  /* ----------------------------------------------------------------- push */

  function flush() {
    var D = global.EduDB;
    return D.pending().then(function (items) {
      if (!items.length) return { sent: 0 };
      var batch = items.slice(0, BATCH);

      return fetch(SYNC, {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json', 'X-EduHealth-Sync': '1' },
        body: JSON.stringify({
          items: batch.map(function (i) {
            return { uuid: i.uuid, entity: i.entity, op: i.op, payload: i.payload };
          })
        })
      }).then(function (res) {
        if (res.status === 401) throw new Error('signed out');
        if (!res.ok) throw new Error('sync rejected: ' + res.status);
        return res.json();
      }).then(function (data) {
        var byUuid = {};
        batch.forEach(function (i) { byUuid[i.uuid] = i; });

        return Promise.all((data.results || []).map(function (r) {
          var item = byUuid[r.uuid];
          if (!item) return null;
          // 'duplicate' means the server already has it — as final as 'applied'.
          if (r.status === 'applied' || r.status === 'duplicate') {
            return D.remove('outbox', r.uuid);
          }
          // Keep it. A CHW's work is never discarded because a sync failed.
          item.attempts = (item.attempts || 0) + 1;
          item.last_error = r.error || 'unknown error';
          return D.put('outbox', item);
        })).then(function () {
          // More waiting? Keep going — each batch that lands stays landed, so a
          // connection that lasts two minutes still makes progress.
          if (items.length > batch.length) return flush();
          return { sent: batch.length };
        });
      });
    });
  }

  /** One full round trip: push queued work, then pull the server's state. */
  function cycle() {
    if (state.syncing) return Promise.resolve();
    state.syncing = true;
    render();
    return flush()
      .then(bootstrap)
      .then(refreshPending)
      .then(function () {
        state.syncing = false;
        state.online = true;   // a completed round trip proves reachability
        render();
        emit('eduhealth:sync', { ok: true });
      })
      .catch(function (err) {
        state.syncing = false;
        if (String(err && err.message).indexOf('signed out') === -1) {
          state.online = false;
        }
        render();
        refreshPending();
        emit('eduhealth:sync', { ok: false, error: String((err && err.message) || err) });
      });
  }

  /* ----------------------------------------------------------------- init */

  function registerWorker() {
    if (!('serviceWorker' in navigator)) return Promise.resolve();
    return navigator.serviceWorker.register('/sw.js', { scope: '/' })
      .catch(function (err) { console.warn('[EduHealth] service worker failed:', err); });
  }

  var Sync = {
    state: state,
    cycle: cycle,
    flush: flush,
    bootstrap: bootstrap,
    downloadModule: downloadModule,
    refreshPending: refreshPending,
    isOnline: function () { return state.online !== false; },

    setStrings: function (strings) {
      if (strings) {
        STR.online = strings.online || STR.online;
        STR.offline = strings.offline || STR.offline;
        STR.syncing = strings.syncing || STR.syncing;
      }
      render();
    },

    init: function () {
      registerWorker();
      render();
      refreshPending();

      global.addEventListener('online', function () { probe().then(setOnline); });
      global.addEventListener('offline', function () { setOnline(false); });

      document.addEventListener('visibilitychange', function () {
        if (!document.hidden) probe().then(setOnline);
      });
      setInterval(function () { probe().then(setOnline); }, POLL_MS);

      document.addEventListener('click', function (e) {
        var btn = e.target.closest ? e.target.closest('[data-sync-now]') : null;
        if (!btn) return;
        e.preventDefault();
        probe().then(function (up) { if (up) cycle(); else render(); });
      });

      return probe().then(setOnline);
    }
  };

  global.EduSync = Sync;

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () { Sync.init(); });
  } else {
    Sync.init();
  }
})(window);
