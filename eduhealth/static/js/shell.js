/* EduHealth — offline application shell.
 *
 * Served by the service worker whenever a page request cannot reach the server.
 * It reads the mirrored content out of IndexedDB and rebuilds the screen the
 * user asked for, using the same markup and the same classes as the server
 * templates — so the app looks and behaves identically with or without a
 * connection, which is the whole point of an offline-first design (SRS 2.5).
 *
 * Because it routes on location.pathname rather than replaying a cached
 * response, a unit or test the phone has never opened still works.
 *
 * What it can do offline: play units, resume at the saved screen, mark pre- and
 * post-tests, record a supervisor's skills checklist, run the practice
 * simulator, show job aids, certificates and progress. What it cannot: anything
 * that is the server's job — creating accounts, editing content, TWG approval.
 * Each of those says so rather than failing silently.
 */
(function (global) {
  'use strict';

  var D = global.EduDB;
  var STR = {};
  var LANG = 'rw';
  var user = null;

  var cache = {
    modules: [], units: [], screens: [], questions: [], job_aids: [],
    checklist_items: [], scenarios: [], attempts: [], progress: [],
    certificates: [], checklists: [], practice: []
  };

  /* ------------------------------------------------------------- helpers */

  function t(key) {
    var entry = STR[key];
    if (!entry) return key;
    return entry[LANG] || entry.en || key;
  }

  function esc(value) {
    return String(value === null || value === undefined ? '' : value)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }

  /* The bilingual column picker, same rule as loc() on the server: the chosen
   * language, falling back to English so a half-translated unit still renders. */
  function L(row, field) {
    if (!row) return '';
    return row[field + '_' + LANG] || row[field + '_en'] || '';
  }

  function el(id) { return document.getElementById(id); }

  function icon(name, size) {
    var paths = {
      learn: '<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 19V5"/>',
      aid: '<path d="M5 3h10l4 4v14H5z"/><path d="M15 3v4h4"/><path d="M9 12h6"/><path d="M9 16h6"/>',
      practice: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4"/>',
      me: '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
      shield: '<path d="M12 3 20 6v6c0 5-3.4 8.1-8 9-4.6-.9-8-4-8-9V6z"/><path d="m9 12 2 2 4-4"/>',
      check: '<path d="m4 12.5 5 5L20 6.5"/>',
      x: '<path d="M5 5l14 14"/><path d="M19 5 5 19"/>',
      clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2"/>',
      'arrow-left': '<path d="M19 12H5"/><path d="m12 19-7-7 7-7"/>',
      'arrow-right': '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
      award: '<circle cx="12" cy="9" r="5.5"/><path d="m8.5 13.5-1.5 7 5-2.5 5 2.5-1.5-7"/>',
      send: '<path d="m22 2-7 20-4-9-9-4z"/><path d="M22 2 11 13"/>',
      sync: '<path d="M21 12a9 9 0 0 1-15.5 6.2"/><path d="M3 12a9 9 0 0 1 15.5-6.2"/><path d="M18 2.5v4h-4"/><path d="M6 21.5v-4h4"/>',
      'wifi-off': '<path d="m2 2 20 20"/><path d="M8.6 16.6a5 5 0 0 1 6.8 0"/><path d="M5 12.9a10 10 0 0 1 5.2-2.8"/><path d="M12 20h.01"/>',
      alert: '<path d="M12 3 2 20h20z"/><path d="M12 9v5"/><path d="M12 17.5h.01"/>',
      lock: '<rect x="4.5" y="10" width="15" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/>',
      users: '<circle cx="9" cy="8" r="3.6"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><path d="M16 4.6a3.6 3.6 0 0 1 0 6.8"/>',
      play: '<path d="M7 4.5v15l13-7.5z"/>',
      text: '<path d="M4 6h16"/><path d="M4 11h16"/><path d="M4 16h10"/>'
    };
    var s = size || 20;
    return '<svg class="icon" width="' + s + '" height="' + s + '" viewBox="0 0 24 24" ' +
      'fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" ' +
      'stroke-linejoin="round" aria-hidden="true">' + (paths[name] || paths.learn) + '</svg>';
  }

  function ring(percent, state) {
    return '<span class="ring" data-state="' + state + '">' +
      '<svg width="54" height="54" viewBox="0 0 54 54" aria-hidden="true">' +
      '<circle class="track" cx="27" cy="27" r="22" fill="none" stroke-width="5"/>' +
      '<circle class="fill" cx="27" cy="27" r="22" fill="none" stroke-width="5" ' +
      'stroke-dasharray="' + (138 * percent / 100).toFixed(1) + ' 138"/></svg>' +
      '<span>' + percent + '%</span></span>';
  }

  function statusChip(state) {
    var key = state === 'done' ? 'done' : (state === 'in_progress' ? 'in_progress' : 'not_started');
    var name = state === 'done' ? 'check' : (state === 'in_progress' ? 'clock' : 'learn');
    return '<span class="status ' + state + '">' + icon(name, 15) + ' ' + esc(t(key)) + '</span>';
  }

  function go(path) {
    history.pushState({}, '', path);
    route();
  }

  /* ----------------------------------------------------------- data reads */

  function loadAll() {
    var names = Object.keys(cache);
    return Promise.all(names.map(function (n) { return D.all(n); }).concat([D.getMeta('user')]))
      .then(function (parts) {
        names.forEach(function (n, i) { cache[n] = parts[i] || []; });
        user = parts[names.length] || null;
      });
  }

  function unitsFor(moduleId) {
    return cache.units.filter(function (u) { return u.module_id === moduleId; })
      .sort(function (a, b) { return a.position - b.position; });
  }

  function screensFor(unitId) {
    return cache.screens.filter(function (s) { return s.unit_id === unitId; })
      .sort(function (a, b) { return a.position - b.position; });
  }

  function questionsFor(unitId, kind) {
    return cache.questions.filter(function (q) {
      return q.unit_id === unitId && q.kind === kind;
    }).sort(function (a, b) { return a.position - b.position; });
  }

  function byId(list, id) {
    for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
    return null;
  }

  function progressFor(unitId) {
    for (var i = 0; i < cache.progress.length; i++) {
      if (cache.progress[i].unit_id === unitId) return cache.progress[i];
    }
    return null;
  }

  /* The offline twin of module_state() on the server. Kept deliberately close
   * to it, because a CHW must see the same percentage and the same wording
   * whether or not they have a signal. */
  function moduleState(module) {
    var units = unitsFor(module.id);
    var teaching = units.filter(function (u) { return u.kind === 'unit'; });
    var pretest = units.filter(function (u) { return u.kind === 'pretest'; })[0] || null;
    var posttest = units.filter(function (u) { return u.kind === 'posttest'; })[0] || null;

    var doneUnits = teaching.filter(function (u) {
      var p = progressFor(u.id);
      return p && p.done;
    }).length;

    function best(unit) {
      if (!unit) return null;
      var mine = cache.attempts.filter(function (a) { return a.unit_id === unit.id; });
      mine.sort(function (a, b) { return b.pct - a.pct; });
      return mine[0] || null;
    }

    var pre = best(pretest);
    var post = best(posttest);
    var used = posttest
      ? cache.attempts.filter(function (a) { return a.unit_id === posttest.id; }).length : 0;
    var checklist = cache.checklists.filter(function (c) {
      return c.module_id === module.id && (!user || c.chw_id === user.id);
    })[0] || null;
    var certificate = cache.certificates.filter(function (c) {
      return c.module_id === module.id;
    })[0] || null;

    var totalSteps = teaching.length + (pretest ? 1 : 0) + (posttest ? 1 : 0);
    var doneSteps = doneUnits + (pre ? 1 : 0) + (post && post.passed ? 1 : 0);

    var state = 'not_started';
    if (doneSteps > 0) state = 'in_progress';
    if (certificate || (post && post.passed && checklist && checklist.complete)) state = 'done';

    return {
      module: module, units: units, teaching: teaching, pretest: pretest, posttest: posttest,
      pre: pre, post: post, attemptsUsed: used,
      attemptsLeft: Math.max(0, (module.max_attempts || 3) - used),
      checklist: checklist, certificate: certificate,
      passed: !!(post && post.passed), state: state,
      percent: totalSteps ? Math.round(100 * doneSteps / totalSteps) : 0
    };
  }

  /* --------------------------------------------------------------- chrome */

  function renderChrome() {
    var bottom = el('shell-bottom');
    if (!bottom) return;
    if (!user || user.role !== 'chw') {
      bottom.hidden = true;
      return;
    }
    var items = [
      ['/learn', 'learn', t('learn')],
      ['/job-aids', 'aid', t('job_aids')],
      ['/practice', 'practice', t('practice')],
      ['/me', 'me', t('me')]
    ];
    var path = location.pathname;
    bottom.innerHTML = items.map(function (it) {
      var on = path === it[0] || path.indexOf(it[0] + '/') === 0 ||
        (it[0] === '/learn' && (path.indexOf('/modules/') === 0 ||
          path.indexOf('/units/') === 0 || path.indexOf('/tests/') === 0));
      return '<a href="' + it[0] + '" data-nav class="' + (on ? 'on' : '') + '">' +
        icon(it[1], 23) + ' ' + esc(it[2]) + '</a>';
    }).join('');
    bottom.hidden = false;
  }

  function banner() {
    return '<div class="flash">' + icon('wifi-off', 18) +
      '<span>' + esc(t('offline')) + ' — ' + esc(t('saved_on_phone')) + '</span></div>';
  }

  function paint(html, opts) {
    var main = el('shell-main');
    main.innerHTML = ((opts && opts.bare) ? '' : banner()) + html;
    renderChrome();
    global.scrollTo(0, 0);
  }

  function warn(message) {
    var main = el('shell-main');
    var box = document.createElement('div');
    box.className = 'flash error';
    box.textContent = message;
    main.insertBefore(box, main.firstChild);
    global.scrollTo(0, 0);
  }

  function backLink(href, label) {
    return '<a class="btn ghost small" href="' + href + '" data-nav>' +
      icon('arrow-left', 16) + ' ' + esc(label) + '</a>';
  }

  /* -------------------------------------------------------- CHW screens */

  function screenLearn() {
    var html = '<h1>' + esc(t('hello')) + ', ' +
      esc(((user && user.full_name) || '').split(' ')[0]) + '</h1><div class="modules">';

    var modules = cache.modules.slice().sort(function (a, b) { return a.position - b.position; });
    if (!modules.length) {
      html += '</div><p class="muted">' + esc(t('not_on_phone')) + '</p>';
      return paint(html);
    }

    modules.forEach(function (m) {
      var s = moduleState(m);
      html += '<a class="module-card" data-state="' + s.state + '" href="/modules/' + m.id +
        '" data-nav>' + ring(s.percent, s.state) +
        '<span class="body"><span class="code">' + esc(m.code) + ' · ' + s.teaching.length +
        ' ' + esc(t('units').toLowerCase()) + '</span>' +
        '<strong>' + esc(L(m, 'title')) + '</strong>' + statusChip(s.state) +
        (s.certificate ? ' <span class="status done">' + icon('award', 15) + ' ' +
          esc(t('certificate')) + '</span>' : '') +
        '</span>' + icon('arrow-right', 20) + '</a>';
    });

    paint(html + '</div>');
  }

  function screenModule(id) {
    var module = byId(cache.modules, id);
    if (!module) return screenMissing(t('not_on_phone'));
    var s = moduleState(module);

    var html = backLink('/learn', t('back')) +
      '<h1>' + esc(L(module, 'title')) + '</h1>' +
      '<p class="muted">' + esc(L(module, 'summary')) + '</p>' +
      '<div class="card" style="display:flex;align-items:center;gap:16px">' + ring(s.percent, s.state) +
      '<div class="grow">' + statusChip(s.state) +
      '<div class="muted">' + esc(t('pass_mark')) + ': ' + module.pass_mark + '%' +
      (s.post ? ' · ' + esc(t('posttest')) + ': ' + s.post.pct + '%' : '') +
      '</div></div></div>';

    if (s.post && s.post.passed && !(s.checklist && s.checklist.complete)) {
      html += '<div class="flash">' + icon('clock', 18) + '<span>' +
        esc(t('cert_pending_checklist')) + '</span></div>';
    }
    if (s.certificate) {
      html += '<a class="btn big" href="/certificates/' + s.certificate.id + '" data-nav>' +
        icon('award') + ' ' + esc(t('certificate')) + '</a>';
    }

    html += '<section class="card flush"><ul class="unit-list">';
    var teachingIndex = 0;
    s.units.forEach(function (u) {
      if (u.kind === 'unit') {
        teachingIndex += 1;
        var p = progressFor(u.id);
        var ustate = (p && p.done) ? 'done' : (p ? 'in_progress' : 'not_started');
        html += '<li><a class="unit-row" data-state="' + ustate + '" href="/units/' + u.id +
          '" data-nav><span class="num">' + teachingIndex + '</span><span class="body">' +
          '<strong>' + esc(L(u, 'title')) + '</strong><span class="muted">' +
          u.duration_min + ' ' + esc(t('minutes')) +
          (p && !p.done ? ' · ' + esc(t('continue_')) : '') +
          '</span></span>' + icon('arrow-right', 18) + '</a></li>';
      } else {
        var attempt = u.kind === 'pretest' ? s.pre : s.post;
        var locked = u.kind === 'posttest' && !s.pre;
        html += '<li><a class="unit-row test' + (locked ? ' locked' : '') + '" data-state="' +
          (attempt ? 'done' : 'not_started') + '" href="' +
          (locked ? '/modules/' + module.id : '/tests/' + u.id) + '" data-nav>' +
          '<span class="num">' + icon(attempt ? 'check' : 'text', 16) + '</span>' +
          '<span class="body"><strong>' + esc(t(u.kind)) + '</strong><span class="muted">' +
          (locked ? esc(t('locked_pretest'))
            : (attempt ? attempt.pct + '%' +
              (u.kind === 'posttest'
                ? ' <span class="tag ' + (attempt.passed ? 'pass' : 'fail') + '">' +
                  esc(attempt.passed ? t('passed') : t('not_passed')) + '</span>'
                : '')
              : u.duration_min + ' ' + esc(t('minutes')))) +
          '</span></span>' + (locked ? '' : icon('arrow-right', 18)) + '</a></li>';
      }
    });

    paint(html + '</ul></section>');
  }

  /* FR 3.1-3.4 offline. Identical markup to chw/unit.html so the screen does
   * not change shape when the signal drops mid-unit. */
  function screenUnit(id) {
    var unit = byId(cache.units, id);
    if (!unit || unit.kind !== 'unit') return screenMissing(t('not_on_phone'));
    var module = byId(cache.modules, unit.module_id);
    var screens = screensFor(id);
    if (!screens.length) return screenMissing(t('not_on_phone'));

    var saved = progressFor(id);
    var params = new URLSearchParams(location.search);
    var index = params.has('s')
      ? parseInt(params.get('s'), 10)
      : ((saved && !saved.done) ? saved.last_screen : 0);
    if (isNaN(index)) index = 0;
    index = Math.max(0, Math.min(index, screens.length - 1));

    var screen = screens[index];
    var question = cache.questions.filter(function (q) {
      return q.kind === 'inunit' && q.screen_id === screen.id;
    })[0] || null;
    var last = index === screens.length - 1;

    var html = backLink('/modules/' + unit.module_id, t('back')) +
      '<h1>' + esc(L(unit, 'title')) + '</h1>' +
      '<section class="card player"><div class="steps">' +
      screens.map(function (_s, i) {
        return '<i class="' + (i <= index ? 'on' : '') + '"></i>';
      }).join('') + '</div>' +
      '<div class="art"></div>' +
      '<div class="body"><p data-unit-text>' + esc(L(screen, 'text')) + '</p></div>' +
      '<div class="player-bar">' +
      '<button type="button" class="audio-btn" data-shell-narrate ' +
      'data-text="' + esc(L(screen, 'narration')) + '" data-lang="' + LANG + '">' +
      icon('play', 24) + '</button>' +
      '<span class="spacer"></span></div></section>' +
      '<p class="muted center">' + esc(t('screen_of')) + ' ' + (index + 1) + ' ' +
      esc(t('of')) + ' ' + screens.length + '</p>';

    if (question) {
      html += '<form class="card" data-inunit><fieldset><legend>' +
        esc(L(question, 'prompt')) + '</legend>';
      ['a', 'b', 'c', 'd'].forEach(function (k) {
        var text = L(question, k);
        if (!text) return;
        html += '<label class="choice"><input type="radio" name="answer" value="' + k + '">' +
          '<span><b>' + k.toUpperCase() + '</b> ' + esc(text) + '</span></label>';
      });
      html += '</fieldset><button type="button" class="big" data-shell-check>' +
        icon('check') + ' ' + esc(t('check_answer')) + '</button>' +
        '<div data-inunit-result></div></form>';
    }

    html += '<button type="button" class="big" data-shell-advance>' +
      (last ? icon('check') + ' ' + esc(t('finish'))
            : esc(t('next')) + ' ' + icon('arrow-right')) + '</button>';
    if (index > 0) {
      html += '<a class="btn quiet small" href="/units/' + id + '?s=' + (index - 1) +
        '" data-nav>' + icon('arrow-left', 16) + ' ' + esc(t('back')) + '</a>';
    }

    paint(html);

    var narrate = document.querySelector('[data-shell-narrate]');
    if (narrate && global.EduUI) {
      narrate.addEventListener('click', function () {
        global.EduUI.speak(narrate.dataset.text, narrate.dataset.lang);
      });
    }

    var check = document.querySelector('[data-shell-check]');
    if (check && question) {
      check.addEventListener('click', function () {
        var picked = document.querySelector('input[name="answer"]:checked');
        var target = document.querySelector('[data-inunit-result]');
        if (!picked) {
          target.innerHTML = '<div class="flash error">' + esc(t('answer_all')) + '</div>';
          return;
        }
        var right = picked.value === question.correct;
        target.innerHTML = '<div class="card review ' + (right ? 'ok' : 'bad') + '">' +
          '<strong>' + esc(right ? t('correct') : t('not_correct')) + '</strong>' +
          '<p class="muted">' + esc(L(question, 'feedback')) + '</p></div>';
        if (global.EduUI) {
          global.EduUI.speak(
            (right ? t('correct') : t('not_correct')) + '. ' + L(question, 'feedback'), LANG
          );
        }
      });
    }

    var advance = document.querySelector('[data-shell-advance]');
    if (advance) {
      advance.addEventListener('click', function () {
        saveProgress(id, last ? index : index + 1, last).then(function () {
          if (last) go('/modules/' + unit.module_id);
          else go('/units/' + id + '?s=' + (index + 1));
        });
      });
    }
  }

  /* FR 3.2 — the resume point. Stored under a stable key so the same unit
   * never accumulates rows, and queued for the server once there is a signal. */
  function saveProgress(unitId, lastScreen, done) {
    var existing = progressFor(unitId);
    var record = existing || {
      id: -(1000000 + unitId),            // negative until the server assigns one
      user_id: user ? user.id : null,
      unit_id: unitId, last_screen: 0, done: 0, sync_status: 'PENDING'
    };
    record.last_screen = Math.max(record.last_screen || 0, lastScreen);
    record.done = Math.max(record.done || 0, done ? 1 : 0);
    record.updated_at = new Date().toISOString();
    record.sync_status = 'PENDING';

    return D.put('progress', record)
      .then(function () {
        return D.enqueue('progress', 'update', {
          unit_id: unitId, last_screen: record.last_screen,
          done: !!record.done, updated_at: record.updated_at
        });
      })
      .then(function () { return loadAll(); })
      .then(afterWrite);
  }

  function afterWrite() {
    if (global.EduSync) {
      global.EduSync.refreshPending();
      if (global.EduSync.isOnline()) global.EduSync.cycle();
    }
  }

  /* FR 4.2 — a post-test marked on the phone, in under the two seconds the
   * performance requirement allows, from the answer key the bootstrap sent. */
  function screenTest(id) {
    var unit = byId(cache.units, id);
    if (!unit || (unit.kind !== 'pretest' && unit.kind !== 'posttest')) {
      return screenMissing(t('not_on_phone'));
    }
    var module = byId(cache.modules, unit.module_id);
    var s = moduleState(module);
    var questions = questionsFor(id, 'test');

    var existing = unit.kind === 'pretest' ? s.pre : (s.post && s.post.passed ? s.post : null);
    if (existing) return renderResult(unit, module, questions, existing, s);

    if (unit.kind === 'posttest' && !s.pre) {
      return screenMissing(t('locked_pretest'));
    }
    if (unit.kind === 'posttest' && s.attemptsLeft <= 0) {
      return screenMissing(t('no_attempts_left'));
    }

    var html = backLink('/modules/' + module.id, t('back')) +
      '<h1>' + esc(t(unit.kind)) + '</h1><p class="muted">' + esc(L(module, 'title')) +
      (unit.kind === 'posttest'
        ? ' · ' + esc(t('pass_mark')) + ' ' + module.pass_mark + '%' +
          ' · ' + esc(t('attempt')) + ' ' + (s.attemptsUsed + 1)
        : '') +
      '</p><form data-shell-test>';

    questions.forEach(function (q, i) {
      html += '<fieldset class="card"><legend>' + (i + 1) + '. ' + esc(L(q, 'prompt')) + '</legend>';
      ['a', 'b', 'c', 'd'].forEach(function (k) {
        var text = L(q, k);
        if (!text) return;
        html += '<label class="choice"><input type="radio" name="q' + q.id + '" value="' + k + '">' +
          '<span><b>' + k.toUpperCase() + '</b> ' + esc(text) + '</span></label>';
      });
      html += '</fieldset>';
    });
    html += '<button class="big">' + icon('send') + ' ' + esc(t('submit')) + '</button></form>';

    paint(html);

    document.querySelector('[data-shell-test]').addEventListener('submit', function (e) {
      e.preventDefault();
      submitTest(unit, module, questions, e.target, s);
    });
  }

  function submitTest(unit, module, questions, form, s) {
    var data = new FormData(form);
    var answers = {};
    var missing = false;
    questions.forEach(function (q) {
      var picked = data.get('q' + q.id);
      if (!picked) missing = true;
      answers[String(q.id)] = picked;
    });
    if (missing) return warn(t('answer_all'));

    var score = questions.reduce(function (n, q) {
      return n + (answers[String(q.id)] === q.correct ? 1 : 0);
    }, 0);
    var total = questions.length;
    var pct = total ? Math.round(100 * score / total) : 0;
    var passed = unit.kind === 'posttest' && pct >= module.pass_mark ? 1 : 0;

    var uuid = D.uuid();
    var record = {
      id: -Date.now(),                     // negative until the server assigns one
      client_uuid: uuid,
      user_id: user ? user.id : null,
      module_id: module.id,
      unit_id: unit.id,
      kind: unit.kind,
      attempt_no: s.attemptsUsed + 1,
      score: score, total: total, pct: pct, passed: passed,
      pass_mark: module.pass_mark,
      answers: JSON.stringify(answers),
      submitted_at: new Date().toISOString(),
      sync_status: 'PENDING'
    };

    // Written to the device first, queued second: if the phone dies between the
    // two, the CHW still has their result and the sync is simply retried.
    D.put('attempts', record)
      .then(function () {
        return D.enqueue('attempt', 'create', {
          client_uuid: uuid, unit_id: unit.id, answers: answers,
          submitted_at: record.submitted_at
        });
      })
      .then(loadAll)
      .then(function () {
        afterWrite();
        renderResult(unit, module, questions, record, moduleState(module));
      })
      .catch(function (err) {
        warn('Could not save your answers on this phone: ' + err.message);
      });
  }

  function renderResult(unit, module, questions, attempt, s) {
    var isPost = unit.kind === 'posttest';
    var good = isPost ? attempt.passed : attempt.pct >= 50;
    var answers = {};
    try { answers = JSON.parse(attempt.answers || '{}'); } catch (e) { answers = {}; }

    var html = '<section class="card score-card ' + (good ? 'pass' : 'fail') + '">' +
      '<p>' + esc(t('your_score')) + '</p>' +
      '<div class="big-score">' + attempt.score + ' / ' + attempt.total + '</div>' +
      '<div class="pct">' + attempt.pct + '%</div>' +
      (isPost
        ? '<p>' + esc(t('pass_mark')) + ' ' + attempt.pass_mark + '% — <strong>' +
          esc(attempt.passed ? t('passed') : t('not_passed')) + '</strong></p>'
        : '<p class="muted">' + esc(t('pretest_done')) + '</p>') +
      '</section>';

    if (attempt.sync_status === 'PENDING') {
      html += '<div class="flash">' + icon('sync', 18) + '<span>' +
        esc(t('saved_on_phone')) + '</span></div>';
    }
    if (isPost && attempt.passed && !(s.checklist && s.checklist.complete)) {
      html += '<div class="flash">' + icon('clock', 18) + '<span>' +
        esc(t('cert_pending_checklist')) + '</span></div>';
    }

    questions.forEach(function (q, i) {
      var mine = answers[String(q.id)];
      var right = mine === q.correct;
      html += '<div class="card review ' + (right ? 'ok' : 'bad') + '">' +
        '<strong>' + (i + 1) + '. ' + esc(L(q, 'prompt')) + '</strong>' +
        '<div class="muted">' + icon(right ? 'check' : 'x', 16) + ' ' +
        esc(right ? t('correct') : t('not_correct')) + ' — ' + esc(t('right_answer')) + ': <b>' +
        q.correct.toUpperCase() + '</b> ' + esc(L(q, q.correct)) + '</div>' +
        (L(q, 'feedback')
          ? '<p class="muted" style="margin-top:8px">' + esc(L(q, 'feedback')) + '</p>' : '') +
        '</div>';
    });

    if (isPost && !attempt.passed) {
      html += s.attemptsLeft > 0
        ? '<a class="btn big" href="/tests/' + unit.id + '" data-nav>' + icon('sync') + ' ' +
          esc(t('retake')) + ' (' + s.attemptsLeft + ')</a>'
        : '<div class="flash error">' + icon('alert', 18) + '<span>' +
          esc(t('no_attempts_left')) + '</span></div>';
    }

    html += '<a class="btn ghost big" href="/modules/' + module.id + '" data-nav>' +
      icon('arrow-left') + ' ' + esc(L(module, 'title')) + '</a>';
    paint(html);
  }

  /* --------------------------------------------------- job aids, practice */

  function screenJobAids() {
    var html = '<h1>' + icon('aid', 24) + ' ' + esc(t('job_aids')) +
      '</h1><section class="card flush"><ul class="unit-list">';
    if (!cache.job_aids.length) {
      html += '</ul><p class="muted" style="padding:16px">' + esc(t('not_on_phone')) + '</p>';
      return paint(html + '</section>');
    }
    cache.job_aids.forEach(function (a) {
      var module = byId(cache.modules, a.module_id) || {};
      html += '<li><a class="unit-row" href="/job-aids/' + a.id + '" data-nav>' +
        '<span class="num">' + icon('aid', 16) + '</span><span class="body"><strong>' +
        esc(L(a, 'title')) + '</strong><span class="muted">' + esc(module.code || '') +
        '</span></span>' + icon('arrow-right', 18) + '</a></li>';
    });
    paint(html + '</ul></section><div class="danger-note">' + icon('alert', 18) + ' ' +
      esc(t('real_signal_note')) + '</div>');
  }

  function screenJobAid(id) {
    var aid = byId(cache.job_aids, id);
    if (!aid) return screenMissing(t('not_on_phone'));
    paint(backLink('/job-aids', t('back')) +
      '<h1>' + esc(L(aid, 'title')) + '</h1>' +
      '<section class="card"><div class="aid-body">' + esc(L(aid, 'body')) + '</div></section>' +
      '<p class="muted">' + esc(t('needs_connection')) + ' (print)</p>');
  }

  function screenPractice() {
    var html = '<div class="practice-flag">' + icon('alert', 16) + ' ' +
      esc(t('practice_banner')) + '</div><h1>' + esc(t('practice_title')) +
      '</h1><section class="card flush"><ul class="unit-list">';

    if (!cache.scenarios.length) {
      html += '</ul><p class="muted" style="padding:16px">' + esc(t('not_on_phone')) + '</p>';
      return paint(html + '</section>');
    }
    cache.scenarios.forEach(function (sc) {
      var module = byId(cache.modules, sc.module_id) || {};
      var done = cache.practice.filter(function (p) { return p.scenario_id === sc.id; })[0];
      html += '<li><a class="unit-row" data-state="' + (done ? 'done' : 'not_started') +
        '" href="/practice/' + sc.id + '" data-nav><span class="num">' +
        icon(done && done.correct ? 'check' : 'practice', 16) + '</span>' +
        '<span class="body"><strong>' + esc(L(sc, 'title')) + '</strong>' +
        '<span class="muted">' + esc(module.code || '') + '</span></span>' +
        icon('arrow-right', 18) + '</a></li>';
    });
    paint(html + '</ul></section><div class="danger-note">' + icon('alert', 18) + ' ' +
      esc(t('real_signal_note')) + '</div>');
  }

  function screenScenario(id) {
    var sc = byId(cache.scenarios, id);
    if (!sc) return screenMissing(t('not_on_phone'));

    paint('<div class="practice-flag">' + icon('alert', 16) + ' ' + esc(t('practice_banner')) +
      '</div>' + backLink('/practice', t('back')) +
      '<h1>' + esc(L(sc, 'title')) + '</h1>' +
      '<section class="card player"><div class="body"><p>' + esc(L(sc, 'signal')) +
      '</p></div></section>' +
      '<form class="card" data-shell-practice>' +
      '<fieldset><legend>' + esc(t('would_you_report')) + '</legend>' +
      '<label class="choice"><input type="radio" name="decision" value="yes"><span>' +
      esc(t('yes_report')) + '</span></label>' +
      '<label class="choice"><input type="radio" name="decision" value="no"><span>' +
      esc(t('no_report')) + '</span></label></fieldset>' +
      '<label>' + esc(t('compose_practice')) +
      '<textarea name="message" rows="5" maxlength="600"></textarea></label>' +
      '<button class="big">' + icon('send') + ' ' + esc(t('compose_practice')) + '</button></form>' +
      '<div class="danger-note">' + icon('alert', 18) + ' ' + esc(t('real_signal_note')) + '</div>');

    document.querySelector('[data-shell-practice]').addEventListener('submit', function (e) {
      e.preventDefault();
      var data = new FormData(e.target);
      var picked = data.get('decision');
      if (!picked) return warn(t('answer_all'));

      var decision = picked === 'yes' ? 1 : 0;
      var correct = decision === sc.should_report ? 1 : 0;
      var uuid = D.uuid();
      var record = {
        id: -Date.now(), client_uuid: uuid, scenario_id: sc.id,
        user_id: user ? user.id : null, decision: decision, correct: correct,
        message: String(data.get('message') || ''), at: new Date().toISOString(),
        sync_status: 'PENDING'
      };

      // FR 7.3: this only ever reaches the phone's own store and, later, RBC's
      // training records. No code path sends it to a reporting channel.
      D.put('practice', record)
        .then(function () {
          return D.enqueue('practice', 'create', {
            client_uuid: uuid, scenario_id: sc.id, decision: decision,
            message: record.message, at: record.at
          });
        })
        .then(loadAll)
        .then(function () {
          afterWrite();
          paint('<div class="practice-flag">' + icon('alert', 16) + ' ' +
            esc(t('practice_banner')) + '</div>' +
            '<section class="card score-card ' + (correct ? 'pass' : 'fail') + '">' +
            icon(correct ? 'check' : 'x', 34) + '<h1 style="margin-top:8px">' +
            esc(correct ? t('correct') : t('not_correct')) + '</h1></section>' +
            '<section class="card"><h2>' + icon('shield', 18) + ' Why</h2><p>' +
            esc(L(sc, 'feedback')) + '</p></section>' +
            (record.message
              ? '<section class="card"><h2>Your practice report</h2>' +
                '<p class="muted" style="white-space:pre-wrap">' + esc(record.message) + '</p>' +
                '<div class="flash">' + icon('lock', 18) + '<span>' + esc(t('practice_sent')) +
                '</span></div></section>'
              : '') +
            '<a class="btn big" href="/practice" data-nav>' + icon('arrow-left') + ' ' +
            esc(t('practice_title')) + '</a>' +
            '<div class="danger-note">' + icon('alert', 18) + ' ' +
            esc(t('real_signal_note')) + '</div>');
        })
        .catch(function (err) { warn('Could not save: ' + err.message); });
    });
  }

  /* ---------------------------------------------------- progress, cert */

  function screenMe() {
    var modules = cache.modules.slice().sort(function (a, b) { return a.position - b.position; });
    var states = modules.map(moduleState);
    var posts = cache.attempts.filter(function (a) { return a.kind === 'posttest'; });
    var avg = posts.length
      ? Math.round(posts.reduce(function (n, a) { return n + a.pct; }, 0) / posts.length) : null;

    return D.pendingCount().then(function (pending) {
      var html = '<h1>' + icon('me', 24) + ' ' + esc(t('my_progress')) + '</h1>' +
        '<p class="muted">' + esc((user && user.full_name) || '') + '</p>' +
        '<div class="stats">' +
        '<div class="stat"><span>' +
        states.filter(function (s) { return s.state === 'done'; }).length + '</span>' +
        esc(t('modules_done')) + '</div>' +
        '<div class="stat"><span>' + (avg === null ? '—' : avg + '%') + '</span>' +
        esc(t('average')) + '</div>' +
        '<div class="stat"><span>' + cache.certificates.length + '</span>' +
        esc(t('certificates')) + '</div></div>' +
        '<section class="card"><div class="row"><div class="grow"><strong>' +
        esc(t('waiting_to_sync')) + '</strong><div class="muted" data-last-sync></div></div>' +
        '<span class="tag ' + (pending ? 'pending' : 'synced') + '">' + pending + '</span></div>' +
        '<button type="button" class="ghost small" data-sync-now>' + icon('sync', 18) + ' ' +
        esc(t('sync_now')) + '</button></section>';

      states.forEach(function (s) {
        html += '<a class="module-card" data-state="' + s.state + '" href="/modules/' +
          s.module.id + '" data-nav>' + ring(s.percent, s.state) +
          '<span class="body"><span class="code">' + esc(s.module.code) + '</span>' +
          '<strong>' + esc(L(s.module, 'title')) + '</strong>' + statusChip(s.state) +
          '</span></a>';
      });

      if (cache.certificates.length) {
        html += '<h2>' + esc(t('certificates')) + '</h2><section class="card flush"><ul class="unit-list">';
        cache.certificates.forEach(function (c) {
          var module = byId(cache.modules, c.module_id) || {};
          html += '<li><a class="unit-row" href="/certificates/' + c.id + '" data-nav>' +
            '<span class="num">' + icon('award', 16) + '</span><span class="body"><strong>' +
            esc(L(module, 'title')) + '</strong><span class="muted">' + esc(c.serial) +
            '</span></span>' + icon('arrow-right', 18) + '</a></li>';
        });
        html += '</ul></section>';
      }

      paint(html);
    });
  }

  function screenCertificate(id) {
    var cert = byId(cache.certificates, id);
    if (!cert) return screenMissing(t('not_on_phone'));
    var module = byId(cache.modules, cert.module_id) || {};

    paint(backLink('/me', t('back')) +
      '<section class="certificate"><div class="seal">' + icon('award', 30) + '</div>' +
      '<h1>' + esc(t('certificate')) + '</h1>' +
      '<p class="muted">EduHealth Rwanda · One Health</p>' +
      '<div class="name">' + esc((user && user.full_name) || '') + '</div>' +
      '<p style="margin-top:18px">' + esc(module.code || '') + ' — <strong>' +
      esc(L(module, 'title')) + '</strong></p>' +
      '<p class="muted">' + esc(t('your_score')) + ': ' + cert.pct + '% · ' +
      esc(String(cert.issued_at).slice(0, 10)) + '</p>' +
      '<p><span class="tag ' + (cert.confirmed_at ? 'synced' : 'pending') + '">' +
      esc(cert.confirmed_at ? t('cert_confirmed') : t('cert_awaiting')) + '</span></p>' +
      '<div class="serial">' + esc(cert.serial) + '</div></section>');
  }

  /* ---------------------------------------------- supervisor offline (FR 5) */
  /* A checklist is recorded during a face-to-face session in a village, which
   * is exactly where there is no signal — so this has to work offline. */

  function screenConsole() {
    return D.getMeta('cohort').then(function (cohort) {
      cohort = cohort || [];
      var html = '<h1>' + icon('users', 24) + ' Cohort</h1>' +
        '<p class="muted">' + cohort.length + ' CHW(s) saved on this device</p>' +
        '<section class="card flush"><ul class="unit-list">';
      if (!cohort.length) {
        html += '</ul><p class="muted" style="padding:16px">' + esc(t('not_on_phone')) + '</p>';
        return paint(html + '</section>');
      }
      cohort.forEach(function (c) {
        html += '<li><a class="unit-row" href="/console/chw/' + c.id + '" data-nav>' +
          '<span class="num">' + icon('me', 16) + '</span><span class="body"><strong>' +
          esc(c.full_name) + '</strong><span class="muted">' + esc(c.district || '') +
          (c.sector ? ' / ' + esc(c.sector) : '') + '</span></span>' +
          icon('arrow-right', 18) + '</a></li>';
      });
      paint(html + '</ul></section>');
    });
  }

  function screenConsoleChw(chwId) {
    return D.getMeta('cohort').then(function (cohort) {
      var chw = (cohort || []).filter(function (c) { return c.id === chwId; })[0];
      if (!chw) return screenMissing(t('not_on_phone'));

      var html = backLink('/console', 'Cohort') + '<h1>' + esc(chw.full_name) + '</h1>' +
        '<p class="muted">' + esc(chw.district || '') + '</p>';

      cache.modules.slice().sort(function (a, b) { return a.position - b.position; })
        .forEach(function (m) {
          var record = cache.checklists.filter(function (c) {
            return c.chw_id === chwId && c.module_id === m.id;
          })[0];
          html += '<section class="card"><div class="row"><div class="grow">' +
            '<strong>' + esc(m.code) + ' — ' + esc(L(m, 'title')) + '</strong>' +
            '<div class="muted">Skills checklist: ' +
            (record ? (record.complete ? 'Complete' : 'Partly recorded') : 'Not recorded') +
            '</div></div><a class="btn small" href="/console/chw/' + chwId + '/checklist/' +
            m.id + '" data-nav>' + icon('check', 16) + ' ' +
            (record ? 'Update' : 'Record') + '</a></div></section>';
        });

      paint(html);
    });
  }

  function screenChecklist(chwId, moduleId) {
    return D.getMeta('cohort').then(function (cohort) {
      var chw = (cohort || []).filter(function (c) { return c.id === chwId; })[0];
      var module = byId(cache.modules, moduleId);
      if (!chw || !module) return screenMissing(t('not_on_phone'));

      var items = cache.checklist_items.filter(function (i) { return i.module_id === moduleId; })
        .sort(function (a, b) { return a.position - b.position; });
      var record = cache.checklists.filter(function (c) {
        return c.chw_id === chwId && c.module_id === moduleId;
      })[0];
      var marked = {};
      if (record) { try { marked = JSON.parse(record.items || '{}'); } catch (e) { marked = {}; } }

      var html = backLink('/console/chw/' + chwId, chw.full_name) +
        '<h1>' + icon('check', 24) + ' Skills checklist</h1>' +
        '<p class="muted">' + esc(chw.full_name) + ' · ' + esc(module.code) + '</p>' +
        '<form data-shell-checklist><section class="card">';

      items.forEach(function (item) {
        html += '<label class="choice"><input type="checkbox" name="i' + item.id + '" value="1"' +
          (marked[String(item.id)] ? ' checked' : '') + '><span><strong>' +
          esc(L(item, 'text')) + '</strong></span></label>';
      });

      html += '</section><button class="big">' + icon('send') + ' Save checklist</button></form>';
      paint(html);

      document.querySelector('[data-shell-checklist]').addEventListener('submit', function (e) {
        e.preventDefault();
        var data = new FormData(e.target);
        var picked = {};
        items.forEach(function (item) { picked[String(item.id)] = data.get('i' + item.id) === '1'; });
        var complete = items.length && items.every(function (item) {
          return picked[String(item.id)];
        }) ? 1 : 0;

        var uuid = D.uuid();
        var row = record || { id: -(2000000 + chwId * 100 + moduleId) };
        row.client_uuid = uuid;
        row.chw_id = chwId;
        row.module_id = moduleId;
        row.observer_id = user ? user.id : null;
        row.items = JSON.stringify(picked);
        row.complete = complete;
        row.observed_at = new Date().toISOString();
        row.sync_status = 'PENDING';

        D.put('checklists', row)
          .then(function () {
            return D.enqueue('checklist', 'create', {
              client_uuid: uuid, chw_id: chwId, module_id: moduleId,
              items: picked, observed_at: row.observed_at
            });
          })
          .then(loadAll)
          .then(function () { afterWrite(); go('/console/chw/' + chwId); })
          .catch(function (err) { warn('Could not save: ' + err.message); });
      });
    });
  }

  /* -------------------------------------------------- PIN lock, fallbacks */

  function screenPin() {
    el('shell-bottom').hidden = true;
    el('shell-main').innerHTML =
      '<section class="card narrow center"><h1>' + icon('lock', 24) + ' ' +
      esc(t('sign_in_pin')) + '</h1><p class="muted">' +
      esc((user && user.full_name) || '') + '</p>' +
      '<form data-shell-pin><label>' + esc(t('pin')) +
      '<input type="password" name="pin" inputmode="numeric" maxlength="6" required autofocus ' +
      'style="font-size:1.6rem;text-align:center;letter-spacing:.5em"></label>' +
      '<button class="big">' + icon('arrow-right') + ' ' + esc(t('sign_in')) +
      '</button></form><div data-pin-error></div></section>';

    document.querySelector('[data-shell-pin]').addEventListener('submit', function (e) {
      e.preventDefault();
      var value = new FormData(e.target).get('pin');
      D.checkPin(value).then(function (ok) {
        if (ok) {
          try { sessionStorage.setItem('eduhealth:unlocked', '1'); } catch (err) { /* private */ }
          go('/learn');
        } else {
          document.querySelector('[data-pin-error]').innerHTML =
            '<div class="flash error">' + esc(t('pin_failed')) + '</div>';
        }
      });
    });
  }

  function screenMissing(message) {
    paint('<section class="card"><h1>' + esc(t('offline')) + '</h1>' +
      '<p class="muted">' + esc(message) + '</p>' +
      '<a class="btn" href="/learn" data-nav>' + icon('learn') + ' ' +
      esc(t('learn')) + '</a></section>');
  }

  function screenSignedOut() {
    var bottom = el('shell-bottom');
    if (bottom) bottom.hidden = true;
    el('shell-main').innerHTML =
      '<section class="card narrow"><h1>' + esc(t('app_name')) + '</h1>' +
      '<p class="muted">This phone has no saved copy yet. Connect once and sign in — ' +
      'after that EduHealth keeps working without a connection.</p></section>';
  }

  /* ---------------------------------------------------------------- route */

  function route() {
    var path = location.pathname;

    if (!user) return screenSignedOut();

    if (path === '/' || path === '') {
      var home = user.role === 'chw' ? '/learn'
        : (user.role === 'supervisor' || user.role === 'trainer' ? '/console' : '/learn');
      history.replaceState({}, '', home);
      return route();
    }

    if (path === '/pin' || path === '/login') return screenPin();

    var m;
    if ((m = path.match(/^\/modules\/(\d+)$/))) return screenModule(parseInt(m[1], 10));
    if ((m = path.match(/^\/units\/(\d+)$/))) return screenUnit(parseInt(m[1], 10));
    if ((m = path.match(/^\/units\/(\d+)\/done$/))) {
      return screenModule(byId(cache.units, parseInt(m[1], 10)).module_id);
    }
    if ((m = path.match(/^\/tests\/(\d+)$/))) return screenTest(parseInt(m[1], 10));
    if ((m = path.match(/^\/job-aids\/(\d+)$/))) return screenJobAid(parseInt(m[1], 10));
    if ((m = path.match(/^\/practice\/(\d+)$/))) return screenScenario(parseInt(m[1], 10));
    if ((m = path.match(/^\/certificates\/(\d+)$/))) return screenCertificate(parseInt(m[1], 10));
    if ((m = path.match(/^\/console\/chw\/(\d+)\/checklist\/(\d+)$/))) {
      return screenChecklist(parseInt(m[1], 10), parseInt(m[2], 10));
    }
    if ((m = path.match(/^\/console\/chw\/(\d+)$/))) return screenConsoleChw(parseInt(m[1], 10));

    if (path === '/learn') return screenLearn();
    if (path === '/job-aids') return screenJobAids();
    if (path === '/practice') return screenPractice();
    if (path === '/me') return screenMe();
    if (path === '/console') return screenConsole();

    return screenMissing(t('needs_connection'));
  }

  /* ----------------------------------------------------------------- boot */

  function boot() {
    var cfg = el('shell-config');
    if (cfg) {
      try { STR = JSON.parse(cfg.textContent).strings || {}; } catch (e) { /* defaults stand */ }
    }

    D.getMeta('lang')
      .then(function (saved) { if (saved) LANG = saved; })
      .then(loadAll)
      .then(function () {
        document.title = t('app_name');
        var brand = el('shell-brand');
        if (brand) {
          brand.innerHTML = icon('shield', 22) + ' <span>EduHealth<small>' +
            esc(t('tagline')) + '</small></span>';
        }
        if (global.EduSync) global.EduSync.setStrings(STR ? {
          online: t('online'), offline: t('offline'), syncing: t('syncing')
        } : null);
        route();
      })
      .catch(function (err) {
        el('shell-main').innerHTML =
          '<div class="flash error">Could not open this phone\'s database: ' +
          esc(err.message) + '</div>';
      });

    // Client-side navigation keeps the shell alive instead of hitting a network
    // that is not there.
    document.addEventListener('click', function (e) {
      var a = e.target.closest ? e.target.closest('a[data-nav]') : null;
      if (!a) return;
      var href = a.getAttribute('href');
      if (!href || href.charAt(0) !== '/') return;
      e.preventDefault();
      go(href);
    });

    global.addEventListener('popstate', route);

    // When the server comes back, hand control to the real pages.
    //
    // Only from a path the server can actually serve. The worker serves this
    // shell *at the requested URL*, so a reachable server means /units/7 will
    // now render for real. But at /offline-shell itself there is nothing better
    // to reload into — the first probe would succeed, reload, probe, reload,
    // and the app would spin forever on a phone that simply has a signal.
    global.addEventListener('eduhealth:netchange', function (e) {
      if (e.detail && e.detail.online && location.pathname !== '/offline-shell') {
        location.reload();
      }
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }
})(window);
