/* EduHealth — IndexedDB layer.
 *
 * Mirrors the server's tables onto the phone so every CHW and supervisor screen
 * can be rebuilt with no connection. Writes made offline are appended to
 * `outbox` and replayed by sync.js once the server is reachable again.
 *
 * Every call resolves on transaction *completion*, not on request success, so a
 * resolved promise means the data is durable — it survives the phone switching
 * off mid-write, which is the ordinary case for a CHW charging irregularly
 * (NFR 7).
 */
(function (global) {
  'use strict';

  var NAME = 'eduhealth';
  var VERSION = 1;

  var STORES = {
    meta:            { keyPath: 'key',  indexes: [] },
    modules:         { keyPath: 'id',   indexes: [] },
    units:           { keyPath: 'id',   indexes: ['module_id'] },
    screens:         { keyPath: 'id',   indexes: ['unit_id'] },
    questions:       { keyPath: 'id',   indexes: ['unit_id', 'screen_id'] },
    job_aids:        { keyPath: 'id',   indexes: ['module_id'] },
    checklist_items: { keyPath: 'id',   indexes: ['module_id'] },
    scenarios:       { keyPath: 'id',   indexes: ['module_id'] },
    attempts:        { keyPath: 'id',   indexes: ['unit_id', 'module_id', 'user_id'] },
    progress:        { keyPath: 'id',   indexes: ['unit_id'] },
    certificates:    { keyPath: 'id',   indexes: ['module_id'] },
    checklists:      { keyPath: 'id',   indexes: ['module_id', 'chw_id'] },
    practice:        { keyPath: 'id',   indexes: ['scenario_id'] },
    feedback:        { keyPath: 'id',   indexes: ['unit_id'] },
    outbox:          { keyPath: 'uuid', indexes: ['state', 'entity'] }
  };

  var dbPromise = null;

  function open() {
    if (dbPromise) return dbPromise;
    dbPromise = new Promise(function (resolve, reject) {
      if (!global.indexedDB) {
        reject(new Error('IndexedDB is not available on this phone'));
        return;
      }
      var req = indexedDB.open(NAME, VERSION);
      req.onupgradeneeded = function (event) {
        var db = event.target.result;
        var upgradeTx = event.target.transaction;
        Object.keys(STORES).forEach(function (name) {
          var spec = STORES[name];
          var store = db.objectStoreNames.contains(name)
            ? upgradeTx.objectStore(name)
            : db.createObjectStore(name, { keyPath: spec.keyPath });
          spec.indexes.forEach(function (ix) {
            if (!store.indexNames.contains(ix)) store.createIndex(ix, ix, { unique: false });
          });
        });
      };
      req.onsuccess = function () { resolve(req.result); };
      req.onerror = function () { reject(req.error); };
      req.onblocked = function () { reject(new Error('Database upgrade blocked by another tab')); };
    });
    return dbPromise;
  }

  /* Runs `fn(store, set)` inside one transaction. `set(value)` records what the
   * returned promise resolves with once the transaction completes. */
  function run(storeName, mode, fn) {
    return open().then(function (db) {
      return new Promise(function (resolve, reject) {
        var tx = db.transaction(storeName, mode);
        var result = null;
        var failed = false;

        tx.oncomplete = function () { if (!failed) resolve(result); };
        tx.onerror = function () { failed = true; reject(tx.error); };
        tx.onabort = function () { failed = true; reject(tx.error || new Error('transaction aborted')); };

        try {
          fn(tx.objectStore(storeName), function (value) { result = value; });
        } catch (err) {
          failed = true;
          try { tx.abort(); } catch (ignored) { /* already dead */ }
          reject(err);
        }
      });
    });
  }

  var API = {
    open: open,

    put: function (store, value) {
      return run(store, 'readwrite', function (s, set) {
        s.put(value).onsuccess = function (e) { set(e.target.result); };
      });
    },

    get: function (store, key) {
      return run(store, 'readonly', function (s, set) {
        s.get(key).onsuccess = function (e) { set(e.target.result); };
      });
    },

    all: function (store) {
      return run(store, 'readonly', function (s, set) {
        s.getAll().onsuccess = function (e) { set(e.target.result || []); };
      });
    },

    remove: function (store, key) {
      return run(store, 'readwrite', function (s, set) {
        s.delete(key).onsuccess = function () { set(true); };
      });
    },

    /* Replaces a store's contents in one transaction, so a half-applied
     * snapshot can never be observed by a screen reading at the same time. */
    replaceAll: function (store, values) {
      return run(store, 'readwrite', function (s, set) {
        s.clear();
        (values || []).forEach(function (v) { s.put(v); });
        set((values || []).length);
      });
    },

    /* Like replaceAll, but keeps rows the phone created and the server has not
     * accepted yet. Those carry a negative id — see sync.js. */
    mergeKeepingLocal: function (store, values) {
      return API.all(store).then(function (existing) {
        var serverUuids = {};
        (values || []).forEach(function (v) {
          if (v.client_uuid) serverUuids[v.client_uuid] = true;
        });
        var localOnly = existing.filter(function (r) {
          return r.id < 0 && !(r.client_uuid && serverUuids[r.client_uuid]);
        });
        return API.replaceAll(store, (values || []).concat(localOnly));
      });
    },

    /* ---------------- meta ---------------- */

    setMeta: function (key, value) { return API.put('meta', { key: key, value: value }); },

    getMeta: function (key) {
      return API.get('meta', key).then(function (row) { return row ? row.value : null; });
    },

    /* ---------------- outbox ---------------- */

    uuid: function () {
      if (global.crypto && global.crypto.randomUUID) return global.crypto.randomUUID();
      return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function (c) {
        var r = (Math.random() * 16) | 0;
        return (c === 'x' ? r : ((r & 0x3) | 0x8)).toString(16);
      });
    },

    /** Queue a write for the server. The uuid is the server's dedupe key, so
     *  replaying a sync that failed half way can never create a duplicate. */
    enqueue: function (entity, op, payload) {
      var item = {
        uuid: payload.client_uuid || API.uuid(),
        entity: entity,        // attempt | progress | checklist | feedback | practice
        op: op || 'create',
        payload: payload,
        state: 'pending',
        attempts: 0,
        last_error: null,
        queued_at: new Date().toISOString()
      };
      return API.put('outbox', item).then(function () { return item; });
    },

    pending: function () {
      return run('outbox', 'readonly', function (s, set) {
        s.index('state').getAll('pending').onsuccess = function (e) { set(e.target.result || []); };
      });
    },

    pendingCount: function () {
      return API.pending().then(function (rows) { return rows.length; });
    },

    /* The on-device PIN check (FR 1.2). This is an app lock so a second person
     * holding the phone cannot open a CHW's records — the session cookie is
     * still the authentication boundary. See the README. */
    checkPin: function (pin) {
      return API.getMeta('user').then(function (user) {
        if (!user || !user.pin_salt || !user.pin_check) return false;
        if (!global.crypto || !global.crypto.subtle) return false;
        var data = new TextEncoder().encode(String(user.pin_salt) + String(pin));
        return crypto.subtle.digest('SHA-256', data).then(function (buf) {
          var hex = Array.prototype.map.call(new Uint8Array(buf), function (b) {
            return ('0' + b.toString(16)).slice(-2);
          }).join('');
          return hex === user.pin_check;
        });
      }).catch(function () { return false; });
    }
  };

  global.EduDB = API;
})(window);
